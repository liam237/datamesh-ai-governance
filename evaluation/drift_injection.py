"""Injection de dérives connues, pour évaluer le mécanisme 2 (étape 6a).

Le générateur ne contient qu'une dérive (prix Maison France, septembre), identique
dans les trois jeux : on ne peut pas évaluer un détecteur sur un seul événement
connu d'avance. Ce module plante donc des dérives tirées au hasard, de quatre
sortes, et renvoie la liste exacte de ce qu'il a planté (la vérité terrain).

Rangé dans evaluation/ car il fabrique la vérité terrain : le mécanisme ne le lit
jamais. Chaque jeu a sa propre graine, donc ses propres dérives.
"""

from dataclasses import dataclass
from datetime import date, timedelta

import numpy as np
import pandas as pd

from data_generation import config as C
from mechanisms.monitoring.drift import CATEGORIES, CHANNELS, COUNTRIES

N_EVENTS = 50
KINDS = ["prix", "volume_baisse", "volume_hausse", "vides", "canal"]
SEEDS = {"conception": 61, "test": 62, "examen": 63}


@dataclass
class Event:
    kind: str
    segment: str
    start: date
    end: date
    magnitude: float
    detail: str = ""


def _segments() -> list[str]:
    return [f"{c} · {p}" for c in CATEGORIES for p in COUNTRIES]


def plan(seed: int, n: int = N_EVENTS) -> list[Event]:
    """Tire n dérives : type, segment, début (entre février et mi-décembre), durée de 7 à 28 jours.
    Deux dérives ne se chevauchent pas dans un même segment."""
    rng = np.random.default_rng(seed)
    segs, out = _segments(), []
    year_start = date(C.START.year, 2, 10)
    while len(out) < n:
        kind, seg = str(rng.choice(KINDS)), str(rng.choice(segs))
        start = year_start + timedelta(days=int(rng.integers(0, 300)))
        end = start + timedelta(days=int(rng.integers(7, 29)))
        if any(e.segment == seg and not (end < e.start - timedelta(days=35) or start > e.end + timedelta(days=35))
               for e in out):
            continue
        if kind == "prix":
            mag = float(rng.uniform(0.08, 0.25)) * float(rng.choice([-1, 1]))
            detail = ""
        elif kind == "volume_baisse":
            mag, detail = float(rng.uniform(0.4, 0.8)), ""
        elif kind == "volume_hausse":
            mag, detail = float(rng.uniform(0.4, 1.0)), ""
        elif kind == "vides":
            mag, detail = float(rng.uniform(0.15, 0.4)), ""
        else:
            mag, detail = float(rng.uniform(0.4, 0.8)), str(rng.choice(CHANNELS))
        out.append(Event(kind, seg, start, end, round(mag, 3), detail))
    return out


def inject(tx: pd.DataFrame, events: list[Event], seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed + 1000)
    tx = tx.copy()
    extra = []
    next_id = int(tx["transaction_id"].str[4:].astype(int).max()) + 1
    for e in events:
        day = pd.to_datetime(tx["date_transaction"]).dt.date        # recalculé : des lignes ont pu être retirées
        seg = tx["categorie"].astype(str) + " · " + tx["pays"].astype(str)
        m = ((tx["type_transaction"] == "vente") & (seg == e.segment) & (day >= e.start) & (day <= e.end)).to_numpy()
        idx = tx.index[m]
        if not len(idx):
            continue
        if e.kind == "prix":
            tx.loc[idx, "montant"] = (tx.loc[idx, "montant"] * (1 + e.magnitude)).round(2)
        elif e.kind == "volume_baisse":
            tx = tx.drop(rng.choice(idx, int(len(idx) * e.magnitude), replace=False))
        elif e.kind == "volume_hausse":
            dup = tx.loc[rng.choice(idx, max(1, int(len(idx) * e.magnitude)), replace=True)].copy()
            dup["date_transaction"] = pd.to_datetime(dup["date_transaction"]) + pd.to_timedelta(
                rng.integers(1, 240, len(dup)), unit="m")
            dup["transaction_id"] = [f"TXN-{next_id + i:08d}" for i in range(len(dup))]
            next_id += len(dup)
            extra.append(dup)
        elif e.kind == "vides":
            tx.loc[rng.choice(idx, int(len(idx) * e.magnitude), replace=False), "client_id"] = np.nan
        else:
            others = [i for i in idx if tx.at[i, "canal"] != e.detail]
            if others:
                tx.loc[rng.choice(others, int(len(others) * e.magnitude), replace=False), "canal"] = e.detail
    if extra:
        tx = pd.concat([tx] + extra, ignore_index=True)
    return tx


def native_events(tx: pd.DataFrame, truth: pd.DataFrame) -> list[Event]:
    """Dérives déjà présentes dans le jeu : le bug de prix (tous les jeux) et, dans le
    jeu d'examen, les lots rejoués (un événement par segment touché et par jour)."""
    bug = C.PRICE_BUG
    out = [Event("prix", f"{bug['categorie']} · {bug['pays']}", bug["start"], bug["end"], bug["factor"] - 1,
                 "dérive native du générateur")]
    replay = truth.index[truth["famille"] == "rejeu_lot"]
    if len(replay):
        r = tx[tx["transaction_id"].isin(replay)]
        for (seg, d), g in r.groupby([r["categorie"] + " · " + r["pays"],
                                      pd.to_datetime(r["date_transaction"]).dt.date]):
            out.append(Event("volume_hausse", seg, d, d, float(len(g)), "lot rejoué (jeu 2027)"))
    return out
