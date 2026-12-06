"""Mécanisme 2 : essai unique sur des données réelles (Online Retail II).

Usage : `python -m evaluation.online_retail_drift`

Protocole fixé avant l'exécution (journal de bord, « Étape 6a — Examen 2027 du
mécanisme 2, et protocole de l'essai sur Online Retail II »). Hors pipeline et
hors tests ; refuse de s'exécuter deux fois.

Données : Chen, D. (2012). Online Retail II. UCI Machine Learning Repository,
https://doi.org/10.24432/C5CG6D, licence CC BY 4.0 (voir data_external/online_retail_ii/).
"""

import json
from dataclasses import asdict

import numpy as np
import pandas as pd

from evaluation.data import ROOT
from evaluation.drift_injection import Event
from evaluation.evaluate_drift import score
from mechanisms.monitoring import drift as D

SRC = ROOT / "data_external" / "online_retail_ii"
OUT = ROOT / "results" / "metrics"
MIN_LINES = 5000
N_EVENTS, SEED = 30, 64
KINDS = ["prix", "volume_baisse", "volume_hausse", "vides"]


def load_rows() -> tuple[pd.DataFrame, float]:
    cache = SRC / "online_retail_II.csv.gz"
    if cache.exists():
        df = pd.read_csv(cache, dtype={"Invoice": str, "StockCode": str}, parse_dates=["InvoiceDate"])
    else:
        df = pd.concat(pd.read_excel(SRC / "online_retail_II.xlsx", sheet_name=None,
                                     dtype={"Invoice": str, "StockCode": str}).values(), ignore_index=True)
    df = df[(df["Quantity"] > 0) & (df["Price"] > 0) & ~df["Invoice"].str.startswith("C")].copy()
    big = df["Country"].value_counts()
    df = df[df["Country"].isin(big[big >= MIN_LINES].index)]
    log_price = np.log10(df["Price"])
    rows = pd.DataFrame({
        "transaction_id": np.arange(len(df)),
        "jour": df["InvoiceDate"].dt.normalize().to_numpy(),
        "segment": df["Country"].to_numpy(),
        "vide": df["Customer ID"].isna().to_numpy(),
        "log_prix": log_price.to_numpy(),
        # Prix par produit : écart au prix médian du même produit (StockCode) sur toute la période.
        "log_prix_produit": (log_price - log_price.groupby(df["StockCode"]).transform("median")).to_numpy(),
        "canal": "Web",                               # pas de canal dans ce jeu : indicateur neutre
    })
    years = (rows["jour"].max() - rows["jour"].min()).days / 365.25
    return rows, years


def plan(rows: pd.DataFrame) -> list[Event]:
    rng = np.random.default_rng(SEED)
    segs = sorted(rows["segment"].unique())
    d0 = rows["jour"].min() + pd.Timedelta(days=D.WINDOW + D.REFERENCE + 5)
    span = (rows["jour"].max() - d0).days - 30
    out = []
    while len(out) < N_EVENTS:
        kind, seg = str(rng.choice(KINDS)), str(rng.choice(segs))
        start = (d0 + pd.Timedelta(days=int(rng.integers(0, span)))).date()
        end = start + pd.Timedelta(days=int(rng.integers(7, 29)))
        if any(e.segment == seg and not (end < e.start - pd.Timedelta(days=35) or start > e.end + pd.Timedelta(days=35))
               for e in out):
            continue
        mag = {"prix": float(rng.uniform(0.08, 0.25)) * float(rng.choice([-1, 1])),
               "volume_baisse": float(rng.uniform(0.4, 0.8)), "volume_hausse": float(rng.uniform(0.4, 1.0)),
               "vides": float(rng.uniform(0.15, 0.4))}[kind]
        out.append(Event(kind, seg, start, end, round(mag, 3)))
    return out


def inject(rows: pd.DataFrame, events: list[Event]) -> pd.DataFrame:
    rng = np.random.default_rng(SEED + 1000)
    rows = rows.copy()
    extra = []
    for e in events:
        m = (rows["segment"] == e.segment) & (rows["jour"] >= pd.Timestamp(e.start)) & (rows["jour"] <= pd.Timestamp(e.end))
        idx = rows.index[m]
        if not len(idx):
            continue
        if e.kind == "prix":
            rows.loc[idx, ["log_prix", "log_prix_produit"]] += np.log10(1 + e.magnitude)
        elif e.kind == "volume_baisse":
            rows = rows.drop(rng.choice(idx, int(len(idx) * e.magnitude), replace=False))
        elif e.kind == "volume_hausse":
            extra.append(rows.loc[rng.choice(idx, max(1, int(len(idx) * e.magnitude)), replace=True)])
        else:
            rows.loc[rng.choice(idx, int(len(idx) * e.magnitude), replace=False), "vide"] = True
    return pd.concat([rows] + extra, ignore_index=True)


def main() -> int:
    out = OUT / "drift_online_retail.json"
    if out.exists():
        print(f"L'essai a déjà eu lieu ({out.relative_to(ROOT)}). Il ne se repasse pas.")
        return 1
    design = json.loads((OUT / "drift_design.json").read_text(encoding="utf-8"))
    settings = {}
    for level in design["niveaux"].values():
        for v, r in level["conception"].items():
            s = D.Settings(**{**r["reglage"], "calendar": False})
            settings.setdefault(s.method, [])
            if s not in settings[s.method]:
                settings[s.method].append(s)
    rows, years = load_rows()
    events = plan(rows)
    drifted = inject(rows, events)
    res = {"lignes": len(rows), "segments": sorted(rows["segment"].unique()), "annees": round(years, 2),
           "derives": [asdict(e) | {"start": str(e.start), "end": str(e.end)} for e in events], "resultats": []}
    for price in ("brut", "par_produit"):
        r = drifted.copy()
        if price == "par_produit":
            r["log_prix"] = r["log_prix_produit"]
        ws = D.window_stats(r)
        for method, ss in settings.items():
            for s in ss:
                alerts = D.raw_alerts(r, s, ws=ws if method != "C_cusum" else None)
                sc = score(D.episodes(alerts), events, months=12 * years)
                res["resultats"].append({"prix": price, "reglage": asdict(s), **sc,
                                         "fausses_alarmes_par_an": round(sc["fausses_alarmes"] / years, 1)})
    out.write_text(json.dumps(res, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    md = ["# Mécanisme 2 : essai sur Online Retail II (données réelles)", "",
          f"{len(rows)} lignes vendues, {len(res['segments'])} pays ({', '.join(res['segments'])}), "
          f"{years:.1f} ans, {len(events)} dérives injectées.", "",
          "| Prix suivi | Méthode et réglage | Détectées en 7 j | Dont prix | Fausses alarmes / an |", "|---|---|---|---|---|"]
    for r in res["resultats"]:
        g = r["reglage"]
        knob = {"A_regles": f"A · volume ±{g['volume_ratio']:.0%}, vides +{g['empty_rise']:.0%}, ≥ {g['min_count']}",
                "B_tests": f"B · PSI > {g['psi']}, α = {g['alpha']}, ≥ {g['min_count']}",
                "C_cusum": f"C · h = {g['cusum_h']}"}[g["method"]]
        md.append(f"| {r['prix'].replace('_', ' ')} | {knob} | {r['detectees_7j']} / {r['derives']} ({r['taux_7j']:.0%}) | "
                  f"{r['taux_7j_par_type'].get('prix', 0):.0%} | {r['fausses_alarmes_par_an']} |")
    (OUT / "drift_online_retail.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
