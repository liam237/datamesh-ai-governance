"""Mécanisme 2 : EXAMEN UNIQUE sur le jeu 2027.

Usage : `python -m evaluation.final_exam_drift --jeu-2027`

Hors du pipeline automatique et hors des tests ; refuse de s'exécuter deux fois.
Rejoue exactement les réglages retenus en conception pour chaque niveau d'alerte
(results/metrics/drift_design.json). Le jeu 2027 contient 50 dérives injectées
(graine propre), la dérive native de prix et les lots rejoués (famille inconnue
du mécanisme 1).
"""

import json
import sys

from evaluation.data import ROOT
from evaluation.evaluate_drift import LEVEL_LABELS, LEVELS, label, prepare, replay, table

OUT = ROOT / "results" / "metrics"
DESIGN = OUT / "drift_design.json"


def main() -> int:
    if "--jeu-2027" not in sys.argv:
        print(__doc__)
        return 2
    out = OUT / "drift_exam_2027.json"
    if out.exists():
        print(f"L'examen a déjà eu lieu ({out.relative_to(ROOT)}). Il ne se repasse pas.")
        return 1
    design = json.loads(DESIGN.read_text(encoding="utf-8"))
    tx, events = prepare("examen")
    res = {"n_derives": len(events), "niveaux": {}}
    for level, cap in LEVELS.items():
        best = design["niveaux"][level]["conception"]
        res["niveaux"][level] = {"gagnant_fixe": design["niveaux"][level]["choix"]["gagnant"],
                                 "resultats": replay(tx, events, best, cap)}
    out.write_text(json.dumps(res, ensure_ascii=False, indent=2, default=str) + "\n", encoding="utf-8")
    md = ["# Mécanisme 2 : examen unique sur le jeu 2027", "",
          f"{len(events)} dérives à trouver (50 injectées, la dérive native de prix, les lots rejoués).", ""]
    for level, r in res["niveaux"].items():
        md += [f"## {LEVEL_LABELS[level]}", ""] + table(r["resultats"], r["gagnant_fixe"])
        kinds = sorted(r["resultats"][r["gagnant_fixe"]]["taux_7j_par_type"])
        md += ["", f"Retenue ({label(r['gagnant_fixe'])}), détection en 7 jours par type : "
               + ", ".join(f"{k} {r['resultats'][r['gagnant_fixe']]['taux_7j_par_type'][k]:.0%}" for k in kinds), ""]
    (OUT / "drift_exam_2027.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
