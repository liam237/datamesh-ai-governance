"""Mécanisme 3 : corriger ce qui peut l'être, et le signaler dans tous les cas.

Décidé à l'étape 6b (journal de bord). Pour chaque ligne repérée comme erronée,
le mécanisme diagnostique ce qui ne va pas et produit un INCIDENT :
- signalé au Data Steward et au domaine producteur (les Ventes), pour qu'il
  corrige à la source (principe de propriété du Data Mesh) ;
- avec la valeur d'origine, la valeur proposée et la règle utilisée (journal d'audit) ;
- appliqué tout de suite si la règle est autorisée en automatique (statut
  « provisoire », réversible), sinon simplement proposé ; s'il n'y a rien à
  proposer, la ligne reste à traiter par un humain.
Principe validé par William : « signaler puis corriger », jamais en silence.

Méthodes :
- A : règles sûres (copie d'un doublon exact, devise d'après le pays, valeur
      absolue d'un montant négatif) ;
- B : A + rapprochement du référentiel (normalisation, puis valeur la plus proche
      avec difflib, fourni avec Python) ;
- C : B + estimation des montants à zéro ou manquants (HistGradientBoosting,
      appris sur les ventes que les règles jugent normales).

Ce module ne lit jamais la vérité terrain.
"""

import difflib
import unicodedata

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from data_generation import config as C

REFERENTIALS = {"categorie": [c.name for c in C.CATEGORIES], "pays": list(C.COUNTRIES),
                "canal": ["Web", "Mobile", "Magasin"]}
DUPLICATE_KEY = ["client_id", "date_transaction", "categorie", "montant"]
RECIPIENTS = "Data Steward Ventes ; domaine producteur Ventes"
METHODS = ["A_regles", "B_referentiel", "C_estimation"]
LABELS = {"A_regles": "A · règles sûres", "B_referentiel": "B · A + référentiel",
          "C_estimation": "C · B + estimation des montants"}
RULES = ["doublon_copie", "devise_selon_pays", "montant_valeur_absolue", "referentiel_normalisation",
         "referentiel_plus_proche", "montant_estime"]
CUTOFF = 0.75                   # similarité minimale pour proposer la valeur la plus proche (difflib)


def expected_currency(country: str) -> str | None:
    if country not in REFERENTIALS["pays"]:
        return None
    return "CHF" if country == "CH" else "EUR"


def _fold(s: str) -> str:
    return unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower().strip()


def match_referential(column: str, value, allow_nearest: bool) -> tuple[str | None, str | None]:
    """(valeur proposée, règle) pour une valeur hors référentiel."""
    refs = REFERENTIALS[column]
    folded = {_fold(r): r for r in refs}
    if _fold(value) in folded:
        return folded[_fold(value)], "referentiel_normalisation"
    if allow_nearest:
        best = difflib.get_close_matches(_fold(value), list(folded), n=1, cutoff=CUTOFF)
        if best:
            return folded[best[0]], "referentiel_plus_proche"
    return None, None


class AmountEstimator:
    """Estime un montant à partir des ventes jugées normales par les règles du contrat."""

    CATS = ["categorie", "pays", "canal", "segment", "devise"]

    def fit(self, tx: pd.DataFrame, exclude: set):
        clean = tx[(tx["type_transaction"] == "vente") & (tx["montant"] > 0) & ~tx["transaction_id"].isin(exclude)
                   & tx["categorie"].isin(REFERENTIALS["categorie"]) & tx["pays"].isin(REFERENTIALS["pays"])]
        self.client_median_ = np.log10(clean["montant"]).groupby(clean["client_id"]).median()
        self.cat_median_ = clean.groupby(["categorie", "pays"])["montant"].median()
        self.levels_ = {c: sorted(clean[c].dropna().astype(str).unique()) for c in self.CATS}
        self.model_ = HistGradientBoostingRegressor(random_state=0, categorical_features=list(range(len(self.CATS)))).fit(
            self._features(clean), np.log10(clean["montant"]))
        return self

    def _features(self, df: pd.DataFrame) -> np.ndarray:
        cols = [df[c].astype(str).map({v: i for i, v in enumerate(self.levels_[c])}).fillna(-1).to_numpy()
                for c in self.CATS]
        cols.append(df["quantite"].to_numpy(float))
        cols.append(df["client_id"].map(self.client_median_).to_numpy(float))
        X = np.column_stack(cols)
        X[:, :len(self.CATS)][X[:, :len(self.CATS)] < 0] = np.nan
        return X

    def predict(self, df: pd.DataFrame) -> np.ndarray:
        return np.round(10 ** self.model_.predict(self._features(df)), 2)

    def predict_median(self, df: pd.DataFrame) -> np.ndarray:
        """Référence simple : médiane de la catégorie dans le pays."""
        keys = list(zip(df["categorie"], df["pays"]))
        return np.array([self.cat_median_.get(k, np.nan) for k in keys])


def diagnose(tx: pd.DataFrame, flagged: list, method: str, estimator: AmountEstimator | None = None) -> pd.DataFrame:
    """Un incident par erreur trouvée sur les lignes repérées (une ligne peut en avoir plusieurs)."""
    t = tx.set_index("transaction_id")
    copies = set(tx.loc[tx.duplicated(DUPLICATE_KEY, keep="first") & tx["client_id"].notna(), "transaction_id"])
    out = []

    def add(tid, champ, avant, apres, regle):
        out.append({"transaction_id": tid, "champ": champ, "valeur_origine": avant, "valeur_proposee": apres,
                    "regle": regle})

    to_estimate = []
    for tid in flagged:
        if tid not in t.index:
            continue
        r = t.loc[tid]
        if tid in copies:
            add(tid, "ligne", "copie d'une ligne existante", "supprimer la copie", "doublon_copie")
            continue
        exp = expected_currency(r["pays"])
        if exp and r["devise"] != exp:
            add(tid, "devise", r["devise"], exp, "devise_selon_pays")
        if pd.notna(r["montant"]) and r["montant"] < 0 and r["type_transaction"] == "vente":
            add(tid, "montant", r["montant"], abs(r["montant"]), "montant_valeur_absolue")
        if method in ("B_referentiel", "C_estimation"):
            for col in REFERENTIALS:
                if pd.notna(r[col]) and r[col] not in REFERENTIALS[col]:
                    new, rule = match_referential(col, r[col], allow_nearest=True)
                    add(tid, col, r[col], new, rule or "aucune_proposition")
        if (pd.isna(r["montant"]) or r["montant"] == 0) and r["type_transaction"] == "vente":
            if method == "C_estimation":
                to_estimate.append(tid)
            else:
                add(tid, "montant", r["montant"], None, "aucune_proposition")
        if pd.isna(r["client_id"]):
            add(tid, "client_id", None, None, "aucune_proposition")
    if to_estimate:
        sub = t.loc[to_estimate].reset_index()
        for tid, before, value in zip(sub["transaction_id"], sub["montant"], estimator.predict(sub)):
            add(tid, "montant", before, float(value), "montant_estime")
    return pd.DataFrame(out, columns=["transaction_id", "champ", "valeur_origine", "valeur_proposee", "regle"])


def apply(tx: pd.DataFrame, incidents: pd.DataFrame, auto_rules: set) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Signale TOUS les incidents, applique seulement ceux dont la règle est autorisée en automatique."""
    inc = incidents.copy()
    inc["destinataires"] = RECIPIENTS
    inc["statut"] = np.where(inc["regle"].isin(auto_rules), "corrige_provisoire",
                             np.where(inc["valeur_proposee"].notna(), "propose_au_data_steward", "a_traiter_par_un_humain"))
    out = tx.copy().set_index("transaction_id")
    for r in inc[inc["statut"] == "corrige_provisoire"].itertuples():
        if r.champ == "ligne":
            out = out.drop(index=r.transaction_id, errors="ignore")
        else:
            out.loc[r.transaction_id, r.champ] = r.valeur_proposee
    return out.reset_index(), inc
