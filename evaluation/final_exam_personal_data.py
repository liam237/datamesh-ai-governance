"""Mécanisme 4 : EXAMENS UNIQUES (jeu 2027, puis tickets externes écrits par William).

Usage :
  python -m evaluation.final_exam_personal_data --jeu-2027
  python -m evaluation.final_exam_personal_data --externe chemin/vers/tickets_externes.xlsx

Hors du pipeline automatique et hors des tests. Chaque examen refuse de
s'exécuter une deuxième fois. Le gagnant est celui fixé sur le jeu de conception
(results/metrics/personal_data_design.json) ; tous les systèmes sont notés,
par transparence, mais le choix n'est pas révisé.
"""

import json
import sys

import pandas as pd

from evaluation.data import ROOT
from evaluation.evaluate_personal_data import evaluate_system, load_tickets
from mechanisms.arrival import personal_data as PD

OUT = ROOT / "results" / "metrics"
DESIGN = OUT / "personal_data_design.json"


def _summary(res: dict, winner: str) -> str:
    lines = ["| Système | Précision | Rappel | F1 | Tickets signalés |", "|---|---|---|---|---|"]
    for s, r in res.items():
        mark = " **(retenu)**" if s == winner else ""
        lines.append(f"| {PD.LABELS[s]}{mark} | {r['precision']:.3f} | {r['rappel']:.3f} | {r['F1']:.3f} | {r['alertes']} |")
    return "\n".join(lines)


def load_external(path: str) -> tuple[pd.Series, pd.DataFrame]:
    """Lit le modèle Excel rempli : onglet « Tickets », la ligne d'exemple n° 0 est ignorée."""
    df = pd.read_excel(path, sheet_name="Tickets", header=3)
    df = df[df["n°"].fillna(0).astype(int) > 0].dropna(subset=["commentaire"])
    ids = [f"EXT-{int(n):03d}" for n in df["n°"]]
    texts = pd.Series(df["commentaire"].astype(str).to_numpy(), index=ids)
    has = df["contient_pii"].astype(str).str.strip().str.lower().eq("oui").to_numpy()
    # Un ticket peut contenir plusieurs types : on garde le premier pour le rappel par type.
    first_type = df["types"].fillna("").astype(str).str.split(";").str[0].str.strip().to_numpy()
    truth = pd.DataFrame({"contient_pii": has, "types_pii": [t or None for t in first_type],
                          "valeurs_pii": df["valeurs"].to_numpy(),
                          "piege": df["categorie"].astype(str).str.strip().eq("piege").to_numpy()}, index=ids)
    return texts, truth


def run(name: str, texts: pd.Series, truth: pd.DataFrame, clients: pd.DataFrame) -> int:
    out = OUT / f"personal_data_exam_{name}.json"
    if out.exists():
        print(f"L'examen « {name} » a déjà eu lieu ({out.relative_to(ROOT)}). Il ne se repasse pas.")
        return 1
    winner = json.loads(DESIGN.read_text(encoding="utf-8"))["choix"]["gagnant"]
    res = {s: evaluate_system(s, texts, truth, clients) for s in PD.SYSTEMS}
    out.write_text(json.dumps({"gagnant_fixe": winner, "resultats": res}, ensure_ascii=False, indent=2, default=str)
                   + "\n", encoding="utf-8")
    md = f"# Mécanisme 4 : examen « {name} »\n\n{_summary(res, winner)}\n"
    (OUT / f"personal_data_exam_{name}.md").write_text(md, encoding="utf-8")
    print(md)
    return 0


def main() -> int:
    if "--jeu-2027" in sys.argv:
        tickets, clients, truth = load_tickets("examen")
        return run("2027", tickets.set_index("ticket_id")["commentaire"].fillna(""), truth, clients)
    if "--externe" in sys.argv:
        texts, truth = load_external(sys.argv[sys.argv.index("--externe") + 1])
        # L'annuaire utilisé est celui du jeu de conception : les tickets externes
        # parlent de personnes qu'aucun annuaire ne connaît d'avance.
        _, clients, _ = load_tickets("conception")
        return run("externe", texts, truth, clients)
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
