"""Mécanisme 10 (FinOps) : ranger chaque table en stockage chaud, tiède ou froid selon son usage.

Le 1er de chaque mois, à partir de la seule histoire passée, chaque table reçoit un niveau :
- chaud  = Scaleway Standard Multi-AZ ;
- tiède  = Scaleway Standard One Zone (moins résilient, même accès) ;
- froid  = Scaleway Glacier (6 fois moins cher, mais chaque lecture impose une restauration payante).

Rien n'est supprimé. Une table lue pendant qu'elle est en froid est restaurée (frais facturés,
« erreur grave ») et repasse en chaud jusqu'à la décision suivante.

Méthodes : R tout en chaud ; A règle des 30/90 jours ; B classifieur qui estime la probabilité
qu'une table ne soit PAS lue dans les 90 prochains jours (HistGradientBoosting) ; C = B +
prudence calendaire, chaque passage en froid étant soumis au Data Owner.

Le tiède suit la même règle pour toutes les méthodes (pas lue depuis 30 jours) : il n'a pas de
frais à la lecture, donc pas de risque. Les méthodes ne diffèrent que sur le FROID, seul choix
risqué. (Mise au point du 07/12/2026 : avec un tiède propre à chaque méthode, la comparaison
mesurait surtout l'appétit pour le tiède.)

Prévoir le NOMBRE de lectures (perte de Poisson) a été essayé puis écarté : sur le jeu de
conception, sa MAE (80) est pire que la prévision naïve « autant que les 90 derniers jours »
(28). Pour la décision, la vraie question est oui / non : AUC 0,977 contre 0,896 pour la
naïve.
"""

from dataclasses import dataclass
from datetime import date

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier

# Tarifs Scaleway hors taxes, en vigueur depuis le 1er juin 2026 (docs/sources.md)
PRICE = {"chaud": 0.01606, "tiede": 0.00803, "froid": 0.00254}      # €/Go/mois
RESTORE = 0.009                                                       # €/Go restauré depuis Glacier
HORIZON = 90                                                          # jours

FEATURES = ["jours_depuis_derniere", "lectures_30", "lectures_90", "lectures_365", "jours_actifs_365",
            "mois_actifs_365", "plus_long_silence_365", "lectures_saison_an_1", "lectures_saison_an_2",
            "lu_cloture_trimestre_400", "log_taille"]


def features(reads: pd.DataFrame, tables: pd.DataFrame, when: pd.Timestamp) -> pd.DataFrame:
    """Variables de chaque table au jour `when`, calculées sur les lectures STRICTEMENT antérieures."""
    past = reads[reads["date"] < when]
    out = []
    for t, size in zip(tables["table"], tables["taille_go"]):
        r = past[past["table"] == t]
        days = r["date"]
        last = (when - days.max()).days if len(r) else 9999
        y1 = r[days >= when - pd.Timedelta(days=365)]

        def window(lo, hi):
            return int(r.loc[(days >= when - pd.Timedelta(days=lo)) & (days < when - pd.Timedelta(days=hi)),
                             "nb_lectures"].sum())

        silence = 365
        if len(y1):
            pts = sorted({when - pd.Timedelta(days=365), *y1["date"], when})
            silence = max((b - a).days for a, b in zip(pts, pts[1:]))
        qc = r[(days >= when - pd.Timedelta(days=400)) & days.dt.month.isin([1, 4, 7, 10]) & (days.dt.day <= 7)]
        out.append({"table": t, "jours_depuis_derniere": min(last, 9999),
                    "lectures_30": window(30, 0), "lectures_90": window(90, 0), "lectures_365": window(365, 0),
                    "jours_actifs_365": int(y1["date"].nunique()),
                    "mois_actifs_365": int(y1["date"].dt.to_period("M").nunique()),
                    "plus_long_silence_365": silence,
                    # même saison l'an dernier et il y a deux ans : la fenêtre des 90 jours à venir
                    "lectures_saison_an_1": window(365, 365 - HORIZON), "lectures_saison_an_2": window(730, 730 - HORIZON),
                    "lu_cloture_trimestre_400": int(len(qc) > 0), "log_taille": float(np.log1p(size))})
    return pd.DataFrame(out)


def label(reads: pd.DataFrame, tables: pd.DataFrame, when: pd.Timestamp) -> np.ndarray:
    """Vérité de l'apprentissage : lectures des 90 jours suivants."""
    fut = reads[(reads["date"] >= when) & (reads["date"] < when + pd.Timedelta(days=HORIZON))]
    n = fut.groupby("table")["nb_lectures"].sum()
    return tables["table"].map(n).fillna(0).to_numpy()


def decision_dates(first: str, last: str) -> list[pd.Timestamp]:
    return list(pd.date_range(first, last, freq="MS"))


@dataclass
class Settings:
    method: str = "A"              # R, A, B, C
    cold_days: int = 90            # A : pas lue depuis plus de N jours -> froid
    warm_days: int = 30            # toutes : pas lue depuis plus de N jours -> au moins tiède
    p_zero: float = 0.9            # B, C : froid si P(aucune lecture en 90 j) >= p_zero


class ZeroReadModel:
    """B : probabilité qu'une table ne soit lue AUCUNE fois dans les 90 prochains jours."""

    def __init__(self, seed: int = 0):
        self.model = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, min_samples_leaf=20,
                                                    random_state=seed)

    def fit(self, X: pd.DataFrame, y: np.ndarray) -> "ZeroReadModel":
        self.model.fit(X[FEATURES], np.asarray(y) == 0)
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        return self.model.predict_proba(X[FEATURES])[:, 1]


def calendar_guard(X: pd.DataFrame) -> np.ndarray:
    """C : prudence calendaire. Refuse le froid à une table lue à une clôture trimestrielle dans les
    400 derniers jours, ou lue pendant la même saison l'an dernier."""
    return (X["lu_cloture_trimestre_400"] > 0).to_numpy() | (X["lectures_saison_an_1"] > 0).to_numpy()


def decide(X: pd.DataFrame, s: Settings, p0: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray]:
    """Niveau de chaque table, et pour C la liste des passages en froid soumis au Data Owner."""
    n = len(X)
    if s.method == "R":
        return np.full(n, "chaud", dtype=object), np.zeros(n, bool)
    days = X["jours_depuis_derniere"].to_numpy()
    warm = days > s.warm_days
    if s.method == "A":
        cold = days > s.cold_days
        proposed = np.zeros(n, bool)
    else:
        cold = p0 >= s.p_zero
        proposed = cold.copy() if s.method == "C" else np.zeros(n, bool)
        if s.method == "C":
            cold = cold & ~calendar_guard(X)
    tier = np.where(cold, "froid", np.where(warm, "tiede", "chaud")).astype(object)
    return tier, proposed


def simulate(reads: pd.DataFrame, tables: pd.DataFrame, plan: dict, start: str, end: str) -> dict:
    """Rejoue jour par jour : coût de stockage, restaurations, erreurs graves.

    plan : {date de décision: {table: niveau}}. Une lecture sur une table froide la restaure
    (frais = taille × 0,009 €) et la remet en chaud jusqu'à la décision suivante.
    """
    size = dict(zip(tables["table"], tables["taille_go"]))
    daily = reads.groupby(["date", "table"])["nb_lectures"].sum()
    read_on = {d: set(g.index.get_level_values(1)) for d, g in daily.groupby(level=0)}
    dates = sorted(plan)
    state = {t: "chaud" for t in size}
    storage, restore, errors, by_month = 0.0, 0.0, [], {}
    for day in pd.date_range(start, end, freq="D"):
        if day in plan:
            state = dict(plan[day])
        dim = day.days_in_month
        for t, tier in state.items():
            c = PRICE[tier] * size[t] / dim
            storage += c
            by_month[day.strftime("%Y-%m")] = by_month.get(day.strftime("%Y-%m"), 0.0) + c
        for t in read_on.get(day, ()):
            if state.get(t) == "froid":
                restore += RESTORE * size[t]
                errors.append({"date": day.date().isoformat(), "table": t})
                state[t] = "chaud"
    del dates
    return {"stockage": storage, "restauration": restore, "total": storage + restore,
            "erreurs_graves": errors, "par_mois": by_month}
