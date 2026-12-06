"""Mécanisme 5 : évaluation du contrôle d'accès dérivé des contrats.

Usage : `python -m evaluation.evaluate_access_control` (appelé aussi par `make all`).
        `python -m evaluation.evaluate_access_control --examen-2027` (une seule fois, à la main).

Protocole fixé avant les résultats (journal de bord, « Étape 7a ») :
- on rejoue les journaux d'accès en appliquant chaque politique ; les 90 premiers
  jours servent à apprendre l'usage, l'évaluation porte sur le reste de l'année ;
- accès légitime bloqué à tort : accès hors scénario, aujourd'hui accordé, que la
  politique refuserait ; plafond : 0,5 % ;
- puis la méthode qui bloque la plus grande part des accès des scénarios ;
  égalité : la plus simple (A, puis B, puis C).
"""

import json
import sys

import pandas as pd

from data_generation.access_logs import ROOTS, write as write_logs
from evaluation.data import ROOT
from mechanisms.consumption import access_control as AC

FALSE_BLOCK = 0.005
OUT = ROOT / "results" / "metrics"


def load(dataset: str):
    root = ROOT / ROOTS[dataset]
    if not (root / "acces" / "droits.csv").exists() or not (root / "ground_truth" / "acces_evenements_scenario.csv").exists():
        write_logs(dataset)
    logs = pd.read_csv(root / "acces" / "journaux.csv")
    grants = pd.read_csv(root / "acces" / "droits.csv")
    scen_ids = set(pd.read_csv(root / "ground_truth" / "acces_evenements_scenario.csv")["acces_id"])
    scen = pd.read_csv(root / "ground_truth" / "acces_scenarios.csv", parse_dates=["debut", "fin"])
    return logs, grants, scen_ids, scen


def evaluate(dataset: str) -> dict:
    logs, grants, scen_ids, scen = load(dataset)
    day = pd.to_datetime(logs["horodatage"]).dt.normalize()
    period = day >= day.min() + pd.Timedelta(days=AC.USAGE_DAYS)
    is_scen = logs["acces_id"].isin(scen_ids)
    granted = logs["statut"] == "accorde"
    # Type de scénario de chaque accès de scénario (par utilisateur et par période).
    kind = pd.Series("", index=logs.index)
    for s in scen.itertuples():
        m = is_scen & (logs["utilisateur"] == s.utilisateur) & (day >= s.debut) & (day <= s.fin + pd.Timedelta(days=7))
        kind[m] = s.scenario
    excess = AC.excess_privileges(grants)
    res = {"privileges_en_trop": int(len(excess)), "dont_donnees_personnelles": int(excess["donnees_personnelles"].sum()),
           "droits_accordes": int(len(grants)),
           "exemples_privileges_en_trop": excess.drop_duplicates(["role", "produit"])[["role", "produit"]]
           .to_dict(orient="records"), "methodes": {}}
    legit = period & ~is_scen & granted
    sc = period & is_scen
    for m in AC.METHODS:
        allowed = AC.decide(logs, AC.Settings(m))
        blocked = ~allowed
        per_kind = {k: round(float(blocked[sc & (kind == k)].mean()), 3) for k in sorted(set(kind[sc]) - {""})}
        res["methodes"][m] = {
            "acces_legitimes": int(legit.sum()), "legitimes_bloques": int((legit & blocked).sum()),
            "taux_legitimes_bloques": round(float((legit & blocked).sum() / legit.sum()), 5),
            "acces_scenarios": int(sc.sum()), "scenarios_bloques": int((sc & blocked).sum()),
            "taux_scenarios_bloques": round(float((sc & blocked).sum() / sc.sum()), 4),
            "scenarios_deja_refuses_par_l_annuaire": int((sc & ~granted).sum()),
            "scenarios_bloques_en_plus_de_l_annuaire": int((sc & granted & blocked).sum()),
            "taux_bloques_par_scenario": per_kind}
    return res


def choose(res: dict) -> dict:
    ok = [m for m in AC.METHODS if res["methodes"][m]["taux_legitimes_bloques"] <= FALSE_BLOCK]
    if not ok:
        return {"gagnant": None, "raison": "aucune méthode ne reste sous 0,5 % d'accès légitimes bloqués"}
    top = max(res["methodes"][m]["taux_scenarios_bloques"] for m in ok)
    return {"gagnant": next(m for m in ok if res["methodes"][m]["taux_scenarios_bloques"] == top), "eligibles": ok}


def table(res: dict, winner) -> list[str]:
    lines = ["| Méthode | Accès légitimes bloqués à tort | Accès des scénarios bloqués | Dont bloqués en plus de l'annuaire actuel |",
             "|---|---|---|---|"]
    for m in AC.METHODS:
        r = res["methodes"][m]
        mark = " **(retenue)**" if m == winner else ""
        lines.append(f"| {AC.LABELS[m]}{mark} | {r['legitimes_bloques']} / {r['acces_legitimes']} "
                     f"({r['taux_legitimes_bloques']:.2%}) | {r['scenarios_bloques']} / {r['acces_scenarios']} "
                     f"({r['taux_scenarios_bloques']:.0%}) | {r['scenarios_bloques_en_plus_de_l_annuaire']} |")
    kinds = sorted(res["methodes"][AC.METHODS[0]]["taux_bloques_par_scenario"])
    lines += ["", "| Méthode | " + " | ".join(kinds) + " |", "|---|" + "---|" * len(kinds)]
    for m in AC.METHODS:
        lines.append(f"| {AC.LABELS[m]} | " + " | ".join(
            f"{res['methodes'][m]['taux_bloques_par_scenario'][k]:.0%}" for k in kinds) + " |")
    return lines


def main() -> int:
    if "--examen-2027" in sys.argv:
        out = OUT / "access_control_exam_2027.json"
        if out.exists():
            print("L'examen a déjà eu lieu. Il ne se repasse pas.")
            return 1
        winner = json.loads((OUT / "access_control_design.json").read_text(encoding="utf-8"))["choix"]["gagnant"]
        res = evaluate("examen")
        out.write_text(json.dumps({"gagnant_fixe": winner, **res}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        md = ["# Mécanisme 5 : examen unique sur le jeu 2027", ""] + table(res, winner)
        (OUT / "access_control_exam_2027.md").write_text("\n".join(md) + "\n", encoding="utf-8")
        print("\n".join(md))
        return 0
    design = evaluate("conception")
    choice = choose(design)
    dev = evaluate("test")
    res = {"choix": choice, "conception": design, "developpement": dev}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "access_control_design.json").write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    examples = ", ".join(f"{x['role']} → {x['produit']}" for x in design["exemples_privileges_en_trop"])
    md = ["# Mécanisme 5 : contrôle d'accès dérivé des contrats", "",
          "Généré par `python -m evaluation.evaluate_access_control`. Ne pas modifier à la main.", "",
          f"Privilèges en trop dans l'annuaire : {design['privileges_en_trop']} sur {design['droits_accordes']} droits "
          f"accordés, dont {design['dont_donnees_personnelles']} sur des données personnelles "
          f"({examples}).", "",
          "## Jeu de conception", ""] + table(design, choice["gagnant"])
    md += ["", "## Jeu 2026 (vérification)", ""] + table(dev, choice["gagnant"])
    (OUT / "access_control_design.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
