"""Mécanisme 3 : EXAMEN UNIQUE sur le jeu 2027, et mesure de charge sur Online Retail II.

Usage :
  python -m evaluation.final_exam_auto_correction --jeu-2027
  python -m evaluation.final_exam_auto_correction --online-retail

Hors du pipeline et hors des tests ; chaque commande refuse de s'exécuter deux fois.
La liste des règles autorisées en automatique est celle fixée en conception
(results/metrics/auto_correction_design.json).

Online Retail II n'a pas de bonne réponse connue pour les corrections : on y mesure
seulement le VOLUME d'incidents que le mécanisme produirait, donc la charge du
Data Steward, sur des données réelles.
"""

import json
import sys
import unicodedata

import pandas as pd

from evaluation.data import ROOT
from evaluation.evaluate_auto_correction import outcome, rule_accuracy, run
from mechanisms.cleaning import auto_correction as AC

OUT = ROOT / "results" / "metrics"
DESIGN = OUT / "auto_correction_design.json"


def _once(name: str) -> bool:
    if (OUT / f"auto_correction_{name}.json").exists():
        print(f"« {name} » a déjà eu lieu. Il ne se repasse pas.")
        return False
    return True


def exam_2027() -> int:
    if not _once("exam_2027"):
        return 1
    design = json.loads(DESIGN.read_text(encoding="utf-8"))
    auto_rules = set(design["regles_automatiques"])
    res = {"gagnant_fixe": design["gagnant"], "regles_automatiques": sorted(auto_rules), "methodes": {}}
    for m in AC.METHODS:
        inc, extra, anomalies = run("examen", m)
        res["methodes"][m] = {"regles": rule_accuracy(inc), "montants": extra, "issue": outcome(inc, anomalies, auto_rules)}
    (OUT / "auto_correction_exam_2027.json").write_text(json.dumps(res, ensure_ascii=False, indent=2, default=str) + "\n",
                                                       encoding="utf-8")
    md = ["# Mécanisme 3 : examen unique sur le jeu 2027", "",
          "| Méthode | Anomalies | Corrigées juste (auto) | Corrigées faux (auto) | Proposées | Laissées à un humain |",
          "|---|---|---|---|---|---|"]
    for m, r in res["methodes"].items():
        i = r["issue"]
        mark = " **(retenue)**" if m == res["gagnant_fixe"] else ""
        md.append(f"| {AC.LABELS[m]}{mark} | {i['anomalies']} | {i['juste_auto']} ({i['part_corrigee_auto_juste']:.0%}) | "
                  f"{i['faux_auto']} | {i['propose']} | {i['humain']} |")
    mt = res["methodes"]["C_estimation"]["montants"]
    if mt.get("modele"):
        md += ["", f"Montants estimés : modèle MAE {mt['modele']['MAE']} €, RMSE {mt['modele']['RMSE']} € ; "
               f"référence médiane MAE {mt['reference_mediane']['MAE']} €, RMSE {mt['reference_mediane']['RMSE']} €."]
    (OUT / "auto_correction_exam_2027.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    return 0


def _fold(s) -> str:
    return " ".join(unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower().split())


def online_retail() -> int:
    if not _once("online_retail"):
        return 1
    df = pd.read_csv(ROOT / "data_external" / "online_retail_ii" / "online_retail_II.csv.gz",
                     dtype={"Invoice": str, "StockCode": str})
    n = len(df)
    cancel = df["Invoice"].str.startswith("C")
    neg_qty = (df["Quantity"] < 0) & ~cancel
    bad_price = df["Price"] <= 0
    no_client = df["Customer ID"].isna()
    exact_dup = df.duplicated(keep="first")
    desc = df.dropna(subset=["Description"]).groupby("StockCode")["Description"]
    variants = desc.nunique()
    folded = df.dropna(subset=["Description"]).assign(f=lambda d: d["Description"].map(_fold)).groupby("StockCode")["f"].nunique()
    res = {"lignes": n,
           "copies_exactes_suppression_automatique": int(exact_dup.sum()),
           "quantites_negatives_hors_annulations": int(neg_qty.sum()),
           "prix_nuls_ou_negatifs": int(bad_price.sum()),
           "client_manquant_a_traiter_par_un_humain": int(no_client.sum()),
           "codes_produit_avec_plusieurs_libelles": int((variants > 1).sum()),
           "codes_produit_resolus_par_normalisation": int(((variants > 1) & (folded == 1)).sum()),
           "codes_produit": int(variants.size)}
    (OUT / "auto_correction_online_retail.json").write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n",
                                                           encoding="utf-8")
    lines = ["# Mécanisme 3 : charge d'auto-correction sur Online Retail II (données réelles)", ""]
    lines += [f"- {k.replace('_', ' ')} : {v:,}".replace(",", " ") for k, v in res.items()]
    (OUT / "auto_correction_online_retail.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return 0


def main() -> int:
    if "--jeu-2027" in sys.argv:
        return exam_2027()
    if "--online-retail" in sys.argv:
        return online_retail()
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
