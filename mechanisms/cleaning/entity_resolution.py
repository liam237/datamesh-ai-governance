"""Mécanisme 9 : retrouver les doublons (résolution d'entités).

Décidé à l'étape 5d (journal de bord). Trois étapes :
1. BLOCAGE : on ne compare que les fiches qui se ressemblent sur une clé, sinon
   3 060 fiches donneraient 4,7 millions de paires ;
2. COMPARAISON de chaque paire candidate, champ par champ ;
3. DÉCISION, par l'une des trois méthodes :
   - A : règles d'expert (égalité exacte de champs normalisés) ;
   - B : modèle probabiliste de Fellegi et Sunter (1969), appris SANS étiquettes
         (algorithme ECM de la bibliothèque recordlinkage) ;
   - C : modèle supervisé (HistGradientBoosting) appris sur des paires étiquetées
         par le Data Steward.

Le même code sert pour les fiches clients et pour le jeu réel CDDB : seul le
« schéma » (quels champs, comment les comparer, sur quoi bloquer) change. Ce
module ne lit jamais la vérité terrain.
"""

import re
import unicodedata
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import recordlinkage as rl
from recordlinkage.classifiers import ECMClassifier
from sklearn.ensemble import HistGradientBoostingClassifier

STRING_THRESHOLD = 0.85     # au-delà, deux textes sont « ressemblants » pour le modèle B (binaire)


def normalize(s) -> str:
    """Minuscules, sans accents, sans ponctuation, espaces simplifiés."""
    if not isinstance(s, str):
        return ""
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^\w@.+ ]", " ", s)).strip()


def digits(s) -> str:
    return re.sub(r"\D", "", s) if isinstance(s, str) else ""


@dataclass
class Schema:
    """Comment traiter une table : identifiant, champs comparés, clés de blocage, règles A."""
    id_col: str
    strings: list[str]                       # comparés par similarité de Jaro-Winkler
    exacts: list[str] = field(default_factory=list)       # comparés par égalité
    long_strings: list[str] = field(default_factory=list)  # textes longs : similarité cosinus sur trigrammes
    digit_fields: list[str] = field(default_factory=list)  # ne garder que les chiffres (téléphone)
    sorted_keys: list[str] = field(default_factory=list)   # blocage par voisinage trié
    block_keys: list[str] = field(default_factory=list)    # blocage par égalité exacte
    rules: list[list[str]] = field(default_factory=list)   # A : doublon si TOUS les champs d'une règle sont égaux
    window: int = 7


CUSTOMERS = Schema(
    id_col="client_id",
    strings=["prenom", "nom"], exacts=["email", "telephone", "ville"], digit_fields=["telephone"],
    sorted_keys=["nom", "prenom_nom"], block_keys=["email", "telephone"],
    rules=[["prenom", "nom"], ["email"]],
)

CDDB = Schema(
    id_col="id",
    strings=["artist", "title"], exacts=["year", "category", "genre"], long_strings=["tracks"],
    sorted_keys=["artist", "title"],
    rules=[["artist", "title"]],
)


def prepare(df: pd.DataFrame, schema: Schema) -> pd.DataFrame:
    out = df.set_index(schema.id_col)
    keep = schema.strings + schema.exacts + schema.long_strings
    out = out[keep].copy()
    for c in keep:
        out[c] = out[c].map(digits if c in schema.digit_fields else normalize)
    if "prenom_nom" in schema.sorted_keys:
        out["prenom_nom"] = out["prenom"].str[:1] + " " + out["nom"]
    return out.replace("", np.nan)


def candidate_pairs(rec: pd.DataFrame, schema: Schema) -> pd.MultiIndex:
    """Étape 1, le blocage : l'union de plusieurs clés, pour rattraper ce qu'une seule rate."""
    pairs = []
    for k in schema.sorted_keys:
        idx = rl.Index(); idx.sortedneighbourhood(k, window=schema.window); pairs.append(idx.index(rec))
    for k in schema.block_keys:
        sub = rec[rec[k].notna()]
        idx = rl.Index(); idx.block(k); pairs.append(idx.index(sub))
    out = pairs[0]
    for p in pairs[1:]:
        out = out.union(p)
    # une seule orientation par paire
    a, b = out.get_level_values(0), out.get_level_values(1)
    lo, hi = np.where(a.astype(str) < b.astype(str), a, b), np.where(a.astype(str) < b.astype(str), b, a)
    return pd.MultiIndex.from_arrays([lo, hi]).unique()


def compare(rec: pd.DataFrame, pairs: pd.MultiIndex, schema: Schema) -> pd.DataFrame:
    """Étape 2 : une colonne par champ, entre 0 (différent) et 1 (identique)."""
    cmp = rl.Compare(n_jobs=1)
    for c in schema.strings:
        cmp.string(c, c, method="jarowinkler", missing_value=0, label=c)
    for c in schema.long_strings:
        cmp.string(c, c, method="cosine", missing_value=0, label=c)
    for c in schema.exacts:
        cmp.exact(c, c, missing_value=0, label=c)
    return cmp.compute(pairs, rec)


def rules(rec: pd.DataFrame, pairs: pd.MultiIndex, schema: Schema) -> pd.Series:
    """Méthode A : doublon si tous les champs d'au moins une règle sont égaux (et non vides)."""
    left, right = rec.reindex(pairs.get_level_values(0)), rec.reindex(pairs.get_level_values(1))
    hit = np.zeros(len(pairs), dtype=bool)
    for rule in schema.rules:
        ok = np.ones(len(pairs), dtype=bool)
        for c in rule:
            l, r = left[c].to_numpy(), right[c].to_numpy()
            ok &= pd.notna(l) & (l == r)
        hit |= ok
    return pd.Series(hit, index=pairs)


def fellegi_sunter(features: pd.DataFrame) -> pd.Series:
    """Méthode B : modèle probabiliste appris sans étiquettes (algorithme ECM).

    Le modèle ne connaît que « ressemble / ne ressemble pas » pour chaque champ ;
    il estime seul, sur les données, à quel point chaque ressemblance est un
    indice de doublon. Renvoie la probabilité d'être un doublon.
    """
    binary = (features >= STRING_THRESHOLD).astype(int)
    ecm = ECMClassifier(binarize=None)
    ecm.fit(binary)
    return pd.Series(np.asarray(ecm.prob(binary)), index=features.index)


def supervised(train_features: pd.DataFrame, train_labels: pd.Series, seed: int = 0) -> HistGradientBoostingClassifier:
    """Méthode C : modèle appris sur des paires étiquetées par le Data Steward."""
    return HistGradientBoostingClassifier(class_weight="balanced", random_state=seed).fit(
        train_features.to_numpy(), train_labels.astype(int).to_numpy())


METHODS = ["A_regles", "B_fellegi_sunter", "C_supervise"]
LABELS = {"A_regles": "A · règles d'expert", "B_fellegi_sunter": "B · Fellegi-Sunter (sans étiquettes)",
          "C_supervise": "C · supervisé (HistGradientBoosting)"}
