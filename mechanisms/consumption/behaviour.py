"""Mécanisme 6 : analyse des comportements d'accès aux produits de données (UEBA).

Le mécanisme 5 vérifie si l'on a le DROIT d'accéder à une donnée ; celui-ci vérifie
si la FAÇON d'utiliser ce droit est normale. Unité d'analyse : la journée d'un
utilisateur. Le mécanisme ne décide jamais rien sur une personne : il signale une
journée à un humain qui vérifie (position retenue au regard du règlement européen
sur l'IA et du RGPD, voir le journal de bord, « Étape 6c »).

Méthodes :
- A : règles fixes (accès hors heures, gros export, refus répétés) ;
- B : profil de chaque personne, score z robuste par rapport à SES 28 jours précédents ;
- C : Isolation Forest sur les journées utilisateur.

Ce module ne lit jamais la vérité terrain.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

PII_PRODUCTS = {"service_client.clients_interne", "service_client.tickets"}
HISTORY = 28
FEATURES = ["acces", "exports", "log_lignes_max", "log_lignes_export", "refus", "hors_heures",
            "nouveaux_produits", "acces_pii"]


def daily(logs: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par utilisateur et par jour (les jours sans accès valent zéro)."""
    l = logs.copy()
    l["horodatage"] = pd.to_datetime(l["horodatage"])
    l["jour"] = l["horodatage"].dt.normalize()
    h, wd = l["horodatage"].dt.hour, l["horodatage"].dt.weekday
    l["hors"] = (h < 7) | (h >= 21) | (wd >= 5)
    l["exp_lignes"] = np.where(l["action"] == "export", l["lignes"], 0)
    l["pii"] = l["produit"].isin(PII_PRODUCTS)
    # Nouveau produit : jamais consulté par cette personne pendant les 28 jours précédents.
    l = l.sort_values("horodatage")
    first = l.groupby(["utilisateur", "produit"])["jour"].transform(lambda s: s.diff().dt.days)
    l["nouveau"] = first.isna() | (first > HISTORY)
    g = l.groupby(["utilisateur", "jour"])
    d = pd.DataFrame({
        "acces": g.size(), "exports": g["exp_lignes"].apply(lambda x: (x > 0).sum()),
        "log_lignes_max": np.log10(g["lignes"].max()), "log_lignes_export": np.log10(1 + g["exp_lignes"].sum()),
        "refus": g["statut"].apply(lambda x: (x == "refuse").sum()), "hors_heures": g["hors"].sum(),
        "nouveaux_produits": l[l["nouveau"]].groupby(["utilisateur", "jour"])["produit"].nunique(),
        "acces_pii": g["pii"].sum()})
    days = pd.date_range(l["jour"].min(), l["jour"].max())
    idx = pd.MultiIndex.from_product([sorted(l["utilisateur"].unique()), days], names=["utilisateur", "jour"])
    d = d.reindex(idx).fillna(0.0)
    # Le premier mois, tout produit est « nouveau » : on ne le compte pas.
    d.loc[d.index.get_level_values("jour") < days[0] + pd.Timedelta(days=HISTORY), "nouveaux_produits"] = 0
    return d


@dataclass(frozen=True)
class Settings:
    method: str = "A_regles"
    hors_heures: int = 1           # A : accès hors heures pour alerter
    export_lignes: float = 1e5     # A : lignes exportées dans la journée pour alerter
    refus: int = 5                 # A : refus dans la journée pour alerter
    z: float = 5.0                 # B : seuil du score z robuste
    part: float = 0.01             # C : part des journées signalées


def robust_z(d: pd.DataFrame) -> pd.DataFrame:
    """Score z robuste de chaque journée par rapport aux 28 jours précédents de la même personne.
    Écart absolu médian plancher : 1 pour les comptages, 0,25 pour les logarithmes."""
    floors = {f: (0.25 if f.startswith("log_") else 1.0) for f in FEATURES}
    out = []
    for user, g in d.groupby(level="utilisateur"):
        g = g.droplevel(0)
        med = g.shift(1).rolling(HISTORY, min_periods=HISTORY).median()
        mad = (g.shift(1) - med).abs().rolling(HISTORY, min_periods=HISTORY).median()
        z = (g - med) / (mad * 1.4826).clip(lower=pd.Series(floors), axis=1)
        z["utilisateur"] = user
        out.append(z.reset_index().set_index(["utilisateur", "jour"]))
    return pd.concat(out)


def detect(d: pd.DataFrame, s: Settings, z: pd.DataFrame | None = None) -> pd.Index:
    """Les journées utilisateur signalées (index utilisateur, jour)."""
    if s.method == "A_regles":
        m = (d["hors_heures"] >= s.hors_heures) | (10 ** d["log_lignes_export"] - 1 >= s.export_lignes) | (d["refus"] >= s.refus)
        return d.index[m.to_numpy()]
    if s.method == "B_profil":
        z = robust_z(d) if z is None else z
        score = z[FEATURES].clip(lower=0).max(axis=1)
        return score.index[(score > s.z).to_numpy()]
    if s.method == "C_isolation":
        X = d[FEATURES].to_numpy()
        # On ajoute l'écart à la médiane de la personne : sans lui, un gros volume normal
        # pour un ingénieur data paraîtrait anormal.
        rel = (d[FEATURES] - d[FEATURES].groupby(level="utilisateur").transform("median")).to_numpy()
        scores = -IsolationForest(random_state=0, n_jobs=-1).fit(np.hstack([X, rel])).score_samples(np.hstack([X, rel]))
        cut = np.quantile(scores, 1 - s.part)
        return d.index[scores > cut]
    raise ValueError(s.method)
