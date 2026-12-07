"""Usage des tables dans le temps, pour le mécanisme 10 (FinOps, étape 7d).

Usage : `python -m data_generation.storage_usage` (les trois jeux).

Chaque jeu a sa propre graine (81, 82, 83) : les jeux déjà générés ne changent pas.
Écrit, dans le dossier du jeu :
- stockage/tables.csv : les tables, leur domaine et leur taille (publié par la plateforme) ;
- stockage/lectures.csv : nombre de lectures par table et par jour, 2024 à 2026 (publié) ;
- ground_truth/stockage_profils.csv : le profil d'usage de chaque table (vérité terrain,
  lue seulement par evaluation/).

Profils : quotidien, hebdomadaire, clôture mensuelle, trimestriel, annuel (audit),
abandonné, abandonné puis relancé, rare au hasard. L'examen ajoute un profil inconnu pendant
la conception : « biennal », une table lue une seule fois tous les deux ans pour un contrôle
réglementaire.
"""

from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from . import config as C

SEEDS = {"conception": 81, "test": 82, "examen": 83}
ROOTS = {"conception": C.PATHS.root, "test": C.PATHS.test_root, "examen": C.PATHS.exam_root}
START, END = date(2024, 1, 1), date(2026, 12, 31)
DOMAINS = ["ventes", "finance", "service_client", "marketing", "logistique"]
# profil -> nombre de tables (conception et test) ; l'examen remplace 2 tables « rares » par 2 « biennales »
PROFILES = {"quotidien": 8, "hebdomadaire": 6, "cloture_mensuelle": 6, "trimestriel": 5, "annuel": 4,
            "abandonne": 6, "relance": 3, "rare": 2}


def _month_end(d: date) -> bool:
    return (d + timedelta(days=1)).month != d.month or (d + timedelta(days=3)).month != d.month


def _quarter_close(d: date) -> bool:
    """Les 5 premiers jours ouvrés après une fin de trimestre (clôture trimestrielle)."""
    return d.month in (1, 4, 7, 10) and d.day <= 7 and d.weekday() < 5


def daily_rate(profile: str, d: date, p: dict) -> float:
    """Lectures attendues ce jour-là pour une table de ce profil (p : paramètres propres à la table)."""
    weekday = d.weekday() < 5
    if profile == "quotidien":
        return p["base"] * (1.0 if weekday else 0.15)
    if profile == "hebdomadaire":
        return p["base"] if d.weekday() == p["jour"] else 0.0
    if profile == "cloture_mensuelle":
        return p["base"] if _month_end(d) and weekday else 0.0
    if profile == "trimestriel":
        return p["base"] if _quarter_close(d) else 0.0
    if profile == "annuel":                         # audit : une semaine par an, mois propre à la table
        return p["base"] if d.month == p["mois"] and 10 <= d.day <= 16 and weekday else 0.0
    if profile == "abandonne":
        return p["base"] * (1.0 if weekday else 0.1) if d < p["fin"] else 0.0
    if profile == "relance":
        active = d < p["fin"] or d >= p["reprise"]
        return p["base"] * (1.0 if weekday else 0.1) if active else 0.0
    if profile == "rare":
        return p["base"]                            # quelques lectures par an, au hasard
    if profile == "biennal":                        # une semaine tous les deux ans
        return p["base"] if d.year % 2 == p["parite"] and d.month == p["mois"] and 10 <= d.day <= 14 else 0.0
    raise ValueError(profile)


def tables(dataset: str, rng: np.random.Generator) -> pd.DataFrame:
    counts = dict(PROFILES)
    if dataset == "examen":
        counts["rare"] -= 2
        counts["biennal"] = 2
    rows, k = [], 0
    for profile, n in counts.items():
        for _ in range(n):
            k += 1
            domain = DOMAINS[rng.integers(len(DOMAINS))]
            p = {"base": {"quotidien": rng.uniform(5, 40), "hebdomadaire": rng.uniform(2, 8),
                          "cloture_mensuelle": rng.uniform(2, 10), "trimestriel": rng.uniform(1, 6),
                          "annuel": rng.uniform(1, 5), "abandonne": rng.uniform(2, 15), "relance": rng.uniform(2, 10),
                          "rare": rng.uniform(0.004, 0.012), "biennal": rng.uniform(1, 4)}[profile],
                 "jour": int(rng.integers(5)), "mois": int(rng.integers(1, 13)), "parite": int(rng.integers(2))}
            if profile in ("abandonne", "relance"):
                p["fin"] = START + timedelta(days=int(rng.integers(120, 700)))
            if profile == "relance":
                p["reprise"] = p["fin"] + timedelta(days=int(rng.integers(150, 330)))
            size = float(np.clip(rng.lognormal(np.log(40), 1.4), 0.5, 5000))
            rows.append({"table": f"{domain}.table_{k:02d}", "domaine": domain, "taille_go": round(size, 1),
                         "profil": profile, "params": p})
    return pd.DataFrame(rows)


def generate(dataset: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(SEEDS[dataset])
    t = tables(dataset, rng)
    days = [START + timedelta(days=i) for i in range((END - START).days + 1)]
    reads = []
    for row in t.itertuples():
        lam = np.array([daily_rate(row.profil, d, row.params) for d in days])
        n = rng.poisson(lam)
        reads += [(d, row.table, int(x)) for d, x in zip(days, n) if x > 0]
    lectures = pd.DataFrame(reads, columns=["date", "table", "nb_lectures"])
    truth = t[["table", "profil"]].copy()
    truth["fin_usage"] = [p.get("fin") for p in t["params"]]
    truth["reprise"] = [p.get("reprise") for p in t["params"]]
    return t[["table", "domaine", "taille_go"]], lectures, truth


def write(dataset: str) -> None:
    root = Path(__file__).resolve().parents[1] / ROOTS[dataset]
    t, lectures, truth = generate(dataset)
    (root / "stockage").mkdir(parents=True, exist_ok=True)
    (root / "ground_truth").mkdir(parents=True, exist_ok=True)
    t.to_csv(root / "stockage" / "tables.csv", index=False)
    lectures.to_csv(root / "stockage" / "lectures.csv", index=False)
    truth.to_csv(root / "ground_truth" / "stockage_profils.csv", index=False)
    print(f"{dataset} : {len(t)} tables, {lectures['nb_lectures'].sum()} lectures, "
          f"{t['taille_go'].sum():.0f} Go")


if __name__ == "__main__":
    for ds in SEEDS:
        write(ds)
