"""Figure 20 : combien de cases du tableau de la Finance sont fausses, selon la façon de publier.

Usage : `python -m evaluation.end_to_end_figure` (lit les résultats de evaluation.end_to_end).
"""

import json

import matplotlib.pyplot as plt

from evaluation.data import ROOT
from notebooks import viz

LABELS = {"sans_controle": "Je publie tout, sans contrôle",
          "contrat_seul": "Le contrat écarte les lignes douteuses,\npersonne ne les regarde",
          "chaine_complete": "Chaîne complète, le jour de la clôture",
          "chaine_complete_apres_retour": "Chaîne complète, après retour\ndes ventes corrigées par les équipes"}


def main(argv=None) -> int:
    runs = {"Jeu 2026 (mise au point)": "end_to_end_test.json", "Jeu 2027 (examen, une seule fois)": "end_to_end_exam.json"}
    data = {k: json.loads((ROOT / "results" / "metrics" / f).read_text(encoding="utf-8")) for k, f in runs.items()}
    viz.setup()
    fig, ax = plt.subplots(figsize=(10, 5.2))
    keys = list(LABELS)[::-1]
    h = 0.36
    for j, (name, r) in enumerate(data.items()):
        vals = [100 * r["configurations"][k]["cases_fausses_plus_de_1_pct"] / r["configurations"][k]["cases"] for k in keys]
        ys = [i + (h / 2 if j == 0 else -h / 2) for i in range(len(keys))]
        ax.barh(ys, vals, height=h - 0.04, color=viz.PALETTE[j], label=name)
        for y, v in zip(ys, vals):
            ax.text(v + 0.6, y, f"{v:.0f} %", va="center", fontsize=9, color=viz.INK)
    ax.set_yticks(range(len(keys)), [LABELS[k] for k in keys], fontsize=9.5)
    ax.set_xlabel("Part des cases (mois × pays × rayon) fausses de plus de 1 %")
    ax.set_xlim(0, 55)
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    ax.set_title("Mon tableau du chiffre d'affaires : combien de cases sont fausses ?")
    viz.save(fig, "20_justesse_chiffre_affaires", "architecture")
    plt.close(fig)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
