"""Mécanisme 6 : réglage et vérification de l'analyse des comportements d'accès.

Usage : `python -m evaluation.evaluate_behaviour` (appelé aussi par `make all`).

Protocole fixé avant les résultats (journal de bord, « Étape 6c ») :
- une alerte compte si elle porte sur le bon utilisateur, entre le début du
  scénario et le lendemain de sa fin ; détection « rapide » si l'alerte tombe le
  jour du début ou le lendemain ;
- les autres journées signalées sont des fausses alarmes ; plafond : 5 par
  semaine, soit 260 par an ;
- pour chaque méthode, le réglage le plus sensible sous le plafond (conception),
  puis la méthode qui détecte le plus de scénarios en 1 jour ; égalité : la plus simple.
Le jeu 2026 sert de vérification ; l'examen 2027 a sa propre commande.
"""

import json
from dataclasses import asdict

import numpy as np
import pandas as pd

from data_generation.access_logs import ROOTS, write as write_logs
from evaluation.data import ROOT
from mechanisms.consumption import behaviour as B

FA_PER_YEAR = 260
METHODS = ["A_regles", "B_profil", "C_isolation"]
LABELS = {"A_regles": "A · règles fixes", "B_profil": "B · profil de chaque personne",
          "C_isolation": "C · Isolation Forest"}
GRID = {
    "A_regles": [B.Settings("A_regles", hors_heures=h, export_lignes=t, refus=r)
                 for h in (1, 3, 6) for t in (1e4, 1e5, 1e6) for r in (3, 5, 10)],
    "B_profil": [B.Settings("B_profil", z=k) for k in (3.0, 5.0, 8.0, 12.0, 20.0, 40.0)],
    "C_isolation": [B.Settings("C_isolation", part=p) for p in (0.002, 0.005, 0.01, 0.02, 0.04)],
}
OUT = ROOT / "results" / "metrics"


def load(dataset: str):
    root = ROOT / ROOTS[dataset]
    if not (root / "acces" / "journaux.csv").exists():
        write_logs(dataset)
    logs = pd.read_csv(root / "acces" / "journaux.csv")
    scen = pd.read_csv(root / "ground_truth" / "acces_scenarios.csv", parse_dates=["debut", "fin"])
    return logs, scen


def score(alerts: pd.Index, scen: pd.DataFrame, years: float) -> dict:
    a = pd.DataFrame(list(alerts), columns=["utilisateur", "jour"])
    a["utile"] = False
    fast, any_, per_kind = [], [], {}
    for s in scen.itertuples():
        mine = a["utilisateur"] == s.utilisateur
        win = mine & (a["jour"] >= s.debut) & (a["jour"] <= s.fin + pd.Timedelta(days=1))
        a.loc[win, "utile"] = True
        quick = bool((mine & (a["jour"] >= s.debut) & (a["jour"] <= s.debut + pd.Timedelta(days=1))).any())
        fast.append(quick)
        any_.append(bool(win.any()))
        per_kind.setdefault(s.scenario, []).append(quick)
    fa = int((~a["utile"]).sum())
    return {"scenarios": len(scen), "detectes_1j": int(sum(fast)), "taux_1j": round(float(np.mean(fast)), 4),
            "detectes_total": int(sum(any_)), "journees_signalees": len(a), "fausses_alarmes": fa,
            "fausses_alarmes_par_semaine": round(fa / (52.18 * years), 2),
            "taux_1j_par_scenario": {k: round(float(np.mean(v)), 3) for k, v in sorted(per_kind.items())}}


def run(dataset: str, grid: dict) -> dict:
    logs, scen = load(dataset)
    d = B.daily(logs)
    years = len(d.index.get_level_values("jour").unique()) / 365.25
    z = B.robust_z(d)
    out = {}
    for m, settings in grid.items():
        out[m] = [{"reglage": asdict(s), **score(B.detect(d, s, z), scen, years)} for s in settings]
    return out


def tune(results: dict) -> dict:
    best = {}
    for m, runs in results.items():
        ok = [r for r in runs if r["fausses_alarmes"] <= FA_PER_YEAR]
        best[m] = ({**max(ok, key=lambda r: (r["taux_1j"], r["detectes_total"], -r["fausses_alarmes"])),
                    "respecte_plafond": True} if ok else
                   {**min(runs, key=lambda r: r["fausses_alarmes"]), "respecte_plafond": False})
    return best


def table(best: dict, winner: str | None) -> list[str]:
    lines = ["| Méthode | Réglage | Scénarios détectés en 1 j | Détectés au total | Fausses alarmes / semaine | Sous le plafond |",
             "|---|---|---|---|---|---|"]
    for m in METHODS:
        r, g = best[m], best[m]["reglage"]
        knob = {"A_regles": f"hors heures ≥ {g['hors_heures']}, export ≥ {g['export_lignes']:.0e} lignes, refus ≥ {g['refus']}",
                "B_profil": f"score z > {g['z']}", "C_isolation": f"{g['part']:.1%} des journées"}[m]
        mark = " **(retenue)**" if m == winner else ""
        lines.append(f"| {LABELS[m]}{mark} | {knob} | {r['detectes_1j']} / {r['scenarios']} ({r['taux_1j']:.0%}) | "
                     f"{r['detectes_total']} | {r['fausses_alarmes_par_semaine']} | {'oui' if r['respecte_plafond'] else 'non'} |")
    return lines


def main() -> int:
    best = tune(run("conception", GRID))
    eligible = [m for m in METHODS if best[m]["respecte_plafond"]]
    top = max((best[m]["taux_1j"] for m in eligible), default=None)
    winner = next((m for m in eligible if best[m]["taux_1j"] == top), None)
    frozen = {m: [B.Settings(**best[m]["reglage"])] for m in METHODS}
    dev = {m: {**r[0], "respecte_plafond": r[0]["fausses_alarmes"] <= FA_PER_YEAR}
           for m, r in run("test", frozen).items()}
    res = {"gagnant": winner, "conception": best, "developpement": dev}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "behaviour_design.json").write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md = ["# Mécanisme 6 : comportements d'accès", "",
          "Généré par `python -m evaluation.evaluate_behaviour`. Ne pas modifier à la main.", "",
          "## Jeu de conception (réglage)", ""] + table(best, winner)
    md += ["", f"Retenue : **{LABELS.get(winner, 'aucune')}**.", "", "## Jeu 2026 (vérification, réglages figés)", ""]
    md += table(dev, winner)
    kinds = sorted(dev[METHODS[0]]["taux_1j_par_scenario"])
    md += ["", "Détection en 1 jour par scénario (jeu 2026) :", "", "| Méthode | " + " | ".join(kinds) + " |",
           "|---|" + "---|" * len(kinds)]
    for m in METHODS:
        md.append(f"| {LABELS[m]} | " + " | ".join(f"{dev[m]['taux_1j_par_scenario'][k]:.0%}" for k in kinds) + " |")
    (OUT / "behaviour_design.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
