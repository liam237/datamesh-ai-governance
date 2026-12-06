"""Journaux d'accès aux produits de données (mécanisme 6, étape 6c).

Usage : `python -m data_generation.access_logs` (les trois jeux).

Chaque jeu a sa propre graine (71, 72, 73) : les jeux déjà générés ne changent pas.
Écrit, dans le dossier du jeu :
- acces/journaux.csv : un accès par ligne (publié, lu par le mécanisme) ;
- acces/droits.csv : les droits accordés dans l'annuaire des accès (publié par la plateforme) ;
- ground_truth/acces_scenarios.csv : les comportements anormaux plantés (vérité terrain) ;
- ground_truth/acces_evenements_scenario.csv : les accès qui font partie d'un scénario.

Comportement normal : chaque rôle a ses produits, ses horaires et ses volumes.
Pièges légitimes : la clôture mensuelle (Finance plus active, plus gros volumes) et
l'astreinte de nuit des ingénieurs data (une personne par semaine, à tour de rôle).
"""

from dataclasses import dataclass
from datetime import date, datetime, timedelta

import numpy as np
import pandas as pd

from . import config as C

SEEDS = {"conception": 71, "test": 72, "examen": 73}
ROOTS = {"conception": C.PATHS.root, "test": C.PATHS.test_root, "examen": C.PATHS.exam_root}
N_SCENARIOS = 30

PRODUCTS = ["ventes.transactions", "finance.reporting", "service_client.clients_finance",
            "service_client.clients_interne", "service_client.tickets", "catalogue.produits"]
PII_PRODUCTS = {"service_client.clients_interne", "service_client.tickets"}


@dataclass
class Role:
    name: str
    count: int
    products: dict          # produit -> poids (habitudes)
    allowed: set            # droits accordés (plus larges que les habitudes, comme souvent en vrai)
    per_day: float          # accès moyens par jour ouvré
    log_rows: float         # log10 du nombre de lignes typique d'une lecture
    export_rate: float


ROLES = [
    Role("finance", 10, {"ventes.transactions": 5, "finance.reporting": 4, "service_client.clients_finance": 2},
         {"ventes.transactions", "finance.reporting", "service_client.clients_finance", "catalogue.produits",
          "service_client.tickets"}, 12, 3.2, 0.06),
    Role("ventes", 8, {"ventes.transactions": 5, "catalogue.produits": 3},
         {"ventes.transactions", "catalogue.produits", "finance.reporting"}, 10, 2.5, 0.04),
    Role("service_client", 15, {"service_client.clients_interne": 4, "service_client.tickets": 5},
         {"service_client.clients_interne", "service_client.tickets", "ventes.transactions"}, 20, 0.8, 0.01),
    Role("data_engineer", 4, {p: 1 for p in PRODUCTS}, set(PRODUCTS), 15, 4.0, 0.10),
    Role("dpd", 1, {"service_client.clients_interne": 1, "service_client.tickets": 1}, set(PRODUCTS), 3, 1.5, 0.05),
]
KINDS = ["export_massif", "horaires_inhabituels", "produit_hors_habitudes", "refus_repetes", "derive_lente"]


def users() -> pd.DataFrame:
    rows, k = [], 1
    for r in ROLES:
        for _ in range(r.count):
            rows.append({"utilisateur": f"U{k:03d}", "role": r.name})
            k += 1
    return pd.DataFrame(rows)


def month_end(d: date) -> bool:
    """Clôture mensuelle : les 3 derniers jours ouvrés et les 2 premiers du mois."""
    nxt = (d.replace(day=28) + timedelta(days=4)).replace(day=1)
    last_days = [nxt - timedelta(days=i) for i in range(1, 8) if (nxt - timedelta(days=i)).weekday() < 5][:3]
    first_days = [d.replace(day=1) + timedelta(days=i) for i in range(7)
                  if (d.replace(day=1) + timedelta(days=i)).weekday() < 5][:2]
    return d in last_days or d in first_days


def on_call(user_rank: int, d: date) -> bool:
    """Astreinte : un ingénieur data par semaine, à tour de rôle."""
    return d.isocalendar()[1] % 4 == user_rank


def _event(rng, user, role, day, hour, product, action=None, rows_factor=1.0):
    action = action or ("export" if rng.random() < role.export_rate else
                        ("requete" if rng.random() < 0.3 else "lecture"))
    base = role.log_rows + (0.8 if action == "export" else 0.0)
    n = int(max(1, round(10 ** rng.normal(base, 0.35) * rows_factor)))
    ts = datetime.combine(day, datetime.min.time()) + timedelta(hours=hour, minutes=float(rng.uniform(0, 60)))
    return {"horodatage": ts, "utilisateur": user, "produit": product, "action": action, "lignes": n,
            "statut": "accorde" if product in role.allowed else "refuse"}


def _mark(ev: dict) -> dict:
    """Marque un accès comme faisant partie d'un scénario (pour la vérité terrain seulement)."""
    ev["_scenario"] = True
    return ev


def grants() -> pd.DataFrame:
    """Droits accordés dans l'annuaire des accès (IAM) : plus larges que les habitudes, comme souvent en vrai.
    Publié par la plateforme : ce n'est pas une vérité terrain."""
    us = users()
    role_of = {r.name: r for r in ROLES}
    return pd.DataFrame([{"utilisateur": u, "role": r, "produit": p}
                         for u, r in us.itertuples(index=False) for p in sorted(role_of[r].allowed)])


def normal_day(rng, user, role, rank, day) -> list[dict]:
    weekend = day.weekday() >= 5
    lam = role.per_day * (0.05 if weekend else 1.0) * (2.5 if role.name == "finance" and month_end(day) else 1.0)
    prods, w = list(role.products), np.array(list(role.products.values()), float)
    out = []
    for _ in range(rng.poisson(lam)):
        hour = int(np.clip(rng.normal(13, 2.6), 7, 20))
        factor = 3.0 if role.name == "finance" and month_end(day) else 1.0
        p = prods[rng.choice(len(prods), p=w / w.sum())] if rng.random() > 0.01 else str(rng.choice(PRODUCTS))
        out.append(_event(rng, user, role, day, hour, p, rows_factor=factor))
    if role.name == "data_engineer" and on_call(rank, day):
        for _ in range(rng.poisson(2)):
            out.append(_event(rng, user, role, day, int(rng.integers(0, 6)), str(rng.choice(PRODUCTS))))
    return out


def generate(dataset: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(SEEDS[dataset])
    us = users()
    role_of = {r.name: r for r in ROLES}
    rank = {u: i for i, u in enumerate(us.loc[us["role"] == "data_engineer", "utilisateur"])}
    days = [C.START + timedelta(days=i) for i in range((C.END - C.START).days + 1)]
    events = []
    for u, rname in us.itertuples(index=False):
        for d in days:
            events += normal_day(rng, u, role_of[rname], rank.get(u, -1), d)

    scenarios = []
    taken = {}
    while len(scenarios) < N_SCENARIOS:
        u, rname = us.sample(1, random_state=int(rng.integers(1e9))).iloc[0]
        role = role_of[rname]
        kind = str(rng.choice(KINDS))
        start = date(C.START.year, 2, 15) + timedelta(days=int(rng.integers(0, 290)))
        dur = {"export_massif": 1, "horaires_inhabituels": int(rng.integers(2, 6)), "produit_hors_habitudes":
               int(rng.integers(1, 4)), "refus_repetes": 1, "derive_lente": 28}[kind]
        end = start + timedelta(days=dur - 1)
        if any(not (end < s - timedelta(days=30) or start > e + timedelta(days=30)) for s, e in taken.get(u, [])):
            continue
        taken.setdefault(u, []).append((start, end))
        for i in range(dur):
            d = start + timedelta(days=i)
            if kind == "export_massif":
                for _ in range(int(rng.integers(1, 4))):
                    p = max(role.products, key=role.products.get)
                    events.append(_mark(_event(rng, u, role, d, int(rng.integers(9, 18)), p, "export",
                                               rows_factor=float(rng.uniform(50, 200)))))
            elif kind == "horaires_inhabituels":
                night_or_weekend = d if rng.random() < 0.6 else d + timedelta(days=(5 - d.weekday()) % 7)
                for _ in range(int(rng.integers(3, 8))):
                    events.append(_mark(_event(rng, u, role, night_or_weekend, int(rng.integers(0, 5)),
                                               str(rng.choice(list(role.products))))))
            elif kind == "produit_hors_habitudes":
                outside = [p for p in PRODUCTS if p not in role.products] or PRODUCTS
                pii = [p for p in outside if p in PII_PRODUCTS] or outside
                for _ in range(int(rng.integers(3, 10))):
                    events.append(_mark(_event(rng, u, role, d, int(rng.integers(9, 18)), str(rng.choice(pii)))))
            elif kind == "refus_repetes":
                forbidden = [p for p in PRODUCTS if p not in role.allowed] or ["admin.droits"]
                for _ in range(int(rng.integers(10, 31))):
                    ev = _event(rng, u, role, d, int(rng.integers(9, 18)), str(rng.choice(forbidden)))
                    ev["statut"] = "refuse"
                    events.append(_mark(ev))
            else:                                   # dérive lente : une semaine de plus, un peu plus large
                week = i // 7
                extra = [p for p in PRODUCTS if p not in role.products][:week + 1]
                if d.weekday() < 5 and extra:
                    for _ in range(int(rng.integers(1, 3 + week))):
                        events.append(_mark(_event(rng, u, role, d, int(rng.integers(9, 18)), str(rng.choice(extra)),
                                                   rows_factor=1.5 ** week)))
        scenarios.append({"utilisateur": u, "role": rname, "scenario": kind, "debut": start, "fin": end})

    logs = pd.DataFrame(events).sort_values("horodatage", kind="stable").reset_index(drop=True)
    logs.insert(0, "acces_id", [f"ACC-{i + 1:07d}" for i in range(len(logs))])
    logs = logs.merge(us, on="utilisateur", how="left")
    marked = logs.loc[logs.pop("_scenario").fillna(False).astype(bool), "acces_id"]
    scen = pd.DataFrame(scenarios)
    scen.attrs["acces_scenario"] = marked.tolist()
    return logs, scen


def write(dataset: str) -> None:
    from pathlib import Path
    root = Path(__file__).resolve().parents[1] / ROOTS[dataset]
    logs, scen = generate(dataset)
    (root / "acces").mkdir(parents=True, exist_ok=True)
    (root / "ground_truth").mkdir(parents=True, exist_ok=True)
    logs.to_csv(root / "acces" / "journaux.csv", index=False)
    grants().to_csv(root / "acces" / "droits.csv", index=False)
    scen.to_csv(root / "ground_truth" / "acces_scenarios.csv", index=False)
    pd.Series(scen.attrs["acces_scenario"], name="acces_id").to_csv(
        root / "ground_truth" / "acces_evenements_scenario.csv", index=False)
    print(f"{dataset} : {len(logs)} accès, {len(scen)} scénarios")


if __name__ == "__main__":
    for ds in SEEDS:
        write(ds)
