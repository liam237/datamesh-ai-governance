"""Mécanisme 6 : EXAMEN UNIQUE sur le jeu 2027.

Usage : `python -m evaluation.final_exam_behaviour --jeu-2027`

Hors du pipeline automatique et hors des tests ; refuse de s'exécuter deux fois.
Rejoue exactement les réglages retenus en conception (results/metrics/behaviour_design.json).
"""

import json
import sys

from evaluation.data import ROOT
from evaluation.evaluate_behaviour import FA_PER_YEAR, METHODS, run, table
from mechanisms.consumption import behaviour as B

OUT = ROOT / "results" / "metrics"


def main() -> int:
    if "--jeu-2027" not in sys.argv:
        print(__doc__)
        return 2
    out = OUT / "behaviour_exam_2027.json"
    if out.exists():
        print(f"L'examen a déjà eu lieu ({out.relative_to(ROOT)}). Il ne se repasse pas.")
        return 1
    design = json.loads((OUT / "behaviour_design.json").read_text(encoding="utf-8"))
    frozen = {m: [B.Settings(**design["conception"][m]["reglage"])] for m in METHODS}
    res = {m: {**r[0], "respecte_plafond": r[0]["fausses_alarmes"] <= FA_PER_YEAR} for m, r in run("examen", frozen).items()}
    out.write_text(json.dumps({"gagnant_fixe": design["gagnant"], "resultats": res}, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    kinds = sorted(res[METHODS[0]]["taux_1j_par_scenario"])
    md = ["# Mécanisme 6 : examen unique sur le jeu 2027", ""] + table(res, design["gagnant"])
    md += ["", "| Méthode | " + " | ".join(kinds) + " |", "|---|" + "---|" * len(kinds)]
    for m in METHODS:
        md.append(f"| {m} | " + " | ".join(f"{res[m]['taux_1j_par_scenario'][k]:.0%}" for k in kinds) + " |")
    (OUT / "behaviour_exam_2027.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
