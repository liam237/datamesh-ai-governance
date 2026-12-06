"""Mécanisme 9 : EXAMENS UNIQUES (jeu 2027 de clients, puis jeu réel CDDB).

Usage :
  python -m evaluation.final_exam_entity_resolution --jeu-2027
  python -m evaluation.final_exam_entity_resolution --cddb

Hors du pipeline automatique et hors des tests ; chaque examen refuse de
s'exécuter une deuxième fois. Le gagnant est celui fixé sur le jeu de conception
(results/metrics/entity_resolution_design.json). Toutes les méthodes sont notées,
par transparence, sans réviser le choix.

CDDB (9 763 CD de freeDB, Institut Hasso Plattner, CC0) décrit des CD et non des
personnes : on y applique le même code avec le schéma CDDB. Les méthodes A et B
n'ont besoin d'aucune étiquette ; la méthode C y est apprise sur une moitié des
paires candidates et notée sur l'autre (2 plis), faute de jeu de conception CD.
"""

import json
import sys

import pandas as pd

from evaluation.data import ROOT
from evaluation.evaluate_entity_resolution import (_key, load_customers, run_methods, to_markdown,
                                                   train_c_on_conception)
from mechanisms.cleaning import entity_resolution as ER

OUT = ROOT / "results" / "metrics"
DESIGN = OUT / "entity_resolution_design.json"
CDDB_DIR = ROOT / "data_external" / "cddb"


def run(name: str, compute) -> int:
    out = OUT / f"entity_resolution_exam_{name}.json"
    if out.exists():
        print(f"L'examen « {name} » a déjà eu lieu ({out.relative_to(ROOT)}). Il ne se repasse pas.")
        return 1
    winner = json.loads(DESIGN.read_text(encoding="utf-8"))["choix"]["gagnant"]
    res = compute()
    out.write_text(json.dumps({"gagnant_fixe": winner, "resultats": res}, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    md = to_markdown(f"Mécanisme 9 : examen « {name} »", {name: res}, winner)
    (OUT / f"entity_resolution_exam_{name}.md").write_text(md, encoding="utf-8")
    print(md)
    return 0


def exam_2027() -> dict:
    c_model, _ = train_c_on_conception()
    clients, truth, homonyms = load_customers("examen")
    return run_methods(clients, ER.CUSTOMERS, truth, homonyms, c_model=c_model)["resultats"]


def exam_cddb() -> dict:
    records = pd.read_csv(CDDB_DIR / "cddb.csv", dtype=str)
    gt = pd.read_csv(CDDB_DIR / "doublons.csv", dtype=str)
    truth = {_key(a, b): None for a, b in gt[["id1", "id2"]].itertuples(index=False)}
    return run_methods(records, ER.CDDB, truth, homonyms=None, c_model=None, c_folds=2)["resultats"]


def main() -> int:
    if "--jeu-2027" in sys.argv:
        return run("2027", exam_2027)
    if "--cddb" in sys.argv:
        return run("cddb", exam_cddb)
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
