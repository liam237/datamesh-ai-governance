"""Mécanisme 4 : analyse complémentaire de l'examen externe (tickets écrits par William).

Usage : `python -m evaluation.analyse_external_personal_data`

L'examen (evaluation/final_exam_personal_data.py) note les tickets : un ticket est
« trouvé » dès qu'UNE donnée personnelle y est repérée. Mais si le ticket contient
un téléphone ET un nom, et que seul le téléphone est masqué, le nom part quand même
vers la Finance. Cette analyse mesure donc ce qui compte pour le RGPD : la part des
VALEURS personnelles effectivement masquées. Elle ne change pas le gagnant, fixé
avant l'examen ; elle s'ajoute aux résultats, avec les marges d'incertitude
(intervalle de Wilson à 95 %), car 50 tickets, c'est peu.
"""

import json
import math

import pandas as pd

from evaluation.data import ROOT
from evaluation.evaluate_personal_data import load_tickets
from evaluation.final_exam_personal_data import load_external
from mechanisms.arrival import personal_data as PD

SOURCE = ROOT / "data_external" / "tickets_externes.xlsx"
OUT = ROOT / "results" / "metrics"


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p, d = k / n, 1 + z * z / n
    c, r = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return round((c - r) / d, 3), round((c + r) / d, 3)


def main() -> int:
    texts, truth = load_external(str(SOURCE))
    values = pd.read_excel(SOURCE, sheet_name="Tickets", header=3)
    values = values[values["n°"].fillna(0).astype(int) > 0].dropna(subset=["commentaire"])["valeurs"].tolist()
    _, clients, _ = load_tickets("conception")
    has = truth["contient_pii"].to_numpy()
    res = {}
    for s in PD.SYSTEMS:
        hits = PD.detect(s, texts.tolist(), clients)
        total = masked = 0
        missed = []
        for text, hs, vals in zip(texts, hits, values):
            if not isinstance(vals, str):
                continue
            for v in (x.strip() for x in vals.split(";") if x.strip()):
                a = text.find(v)
                ok = a >= 0 and any(h.start < a + len(v) and h.end > a for h in hs)
                total += 1
                masked += ok
                if not ok:
                    missed.append(v)
        found = int(sum(bool(h) for h, y in zip(hits, has) if y))
        res[s] = {"tickets_trouves": f"{found}/{int(has.sum())}", "ic95_tickets": wilson(found, int(has.sum())),
                  "valeurs_masquees": f"{masked}/{total}", "part_valeurs_masquees": round(masked / total, 3),
                  "ic95_valeurs": wilson(masked, total), "valeurs_qui_fuient": missed}
    (OUT / "personal_data_exam_externe_valeurs.json").write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n",
                                                                 encoding="utf-8")
    lines = ["# Mécanisme 4 : examen externe, valeurs réellement masquées", "",
             "Généré par `python -m evaluation.analyse_external_personal_data`. Ne pas modifier à la main.", "",
             "| Système | Tickets trouvés (IC 95 %) | Valeurs masquées (IC 95 %) | Valeurs qui fuient |", "|---|---|---|---|"]
    for s, r in res.items():
        lines.append(f"| {PD.LABELS[s]} | {r['tickets_trouves']} {r['ic95_tickets']} | {r['valeurs_masquees']} "
                     f"{r['ic95_valeurs']} | {', '.join(r['valeurs_qui_fuient'])} |")
    md = "\n".join(lines) + "\n"
    (OUT / "personal_data_exam_externe_valeurs.md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
