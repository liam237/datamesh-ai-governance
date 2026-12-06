"""Mécanisme 3 : évaluation de l'auto-correction.

Usage : `python -m evaluation.evaluate_auto_correction` (appelé aussi par `make all`).

Protocole fixé avant les résultats (journal de bord, « Étape 6b ») :
- on corrige les vraies anomalies des familles concernées, supposées déjà repérées ;
- chaque incident est jugé « juste » ou « faux » d'après la vérité terrain ; un
  montant estimé est juste s'il est à moins de 5 % du vrai ;
- une règle n'est autorisée en automatique que si elle est juste au moins 99 % du
  temps sur le jeu de conception ; sinon elle est seulement proposée ;
- la méthode retenue corrige automatiquement et juste le plus d'anomalies ; en cas
  d'égalité, la plus simple.
Le jeu 2026 sert de vérification ; l'examen 2027 a sa propre commande.
"""

import json
import re

import numpy as np
import pandas as pd

from evaluation.data import ROOT, load_published, load_truth
from mechanisms.cleaning import auto_correction as AC

FAMILIES = ["devise_incoherente", "montant_nul_ou_negatif", "doublon_exact", "valeur_hors_referentiel", "valeur_manquante"]
AUTO_THRESHOLD = 0.99
REL_TOL = 0.05
OUT = ROOT / "results" / "metrics"


def expected_fix(row) -> dict:
    """Ce qu'aurait dû être la ligne, lu dans la description de la vérité terrain."""
    d, f = str(row["description"]), row["famille"]
    if f == "devise_incoherente":
        return {"devise": re.search(r"attendu (\w+)", d).group(1)}
    if f == "montant_nul_ou_negatif":
        return {"montant": float(re.search(r"au lieu de (-?[\d.]+)", d).group(1))}
    if f == "valeur_hors_referentiel":
        m = re.search(r"^(\w+) « .* » hors référentiel \(attendu (.+)\)$", d)
        return {m.group(1): m.group(2)}
    if f == "doublon_exact":
        return {"ligne": "supprimer la copie"}
    return {}                                  # valeur manquante : vraie valeur non conservée


def judge(inc: pd.DataFrame, truth: pd.DataFrame) -> pd.DataFrame:
    inc = inc.copy()
    verdicts = []
    for r in inc.itertuples():
        exp = expected_fix(truth.loc[r.transaction_id])
        if r.valeur_proposee is None or (isinstance(r.valeur_proposee, float) and np.isnan(r.valeur_proposee)):
            verdicts.append("sans_proposition")
        elif r.champ not in exp:
            verdicts.append("non_mesurable")
        elif r.champ == "montant":
            true = exp["montant"]
            verdicts.append("juste" if true and abs(r.valeur_proposee - true) / abs(true) <= REL_TOL else "faux")
        else:
            verdicts.append("juste" if str(r.valeur_proposee) == str(exp[r.champ]) else "faux")
    inc["verdict"] = verdicts
    inc["famille"] = truth.loc[inc["transaction_id"], "famille"].to_numpy()
    return inc


def numeric_errors(inc: pd.DataFrame, truth: pd.DataFrame) -> dict:
    est = inc[(inc["regle"] == "montant_estime") & (inc["verdict"] != "non_mesurable")]
    if est.empty:
        return {}
    true = np.array([expected_fix(truth.loc[t])["montant"] for t in est["transaction_id"]])
    pred = est["valeur_proposee"].to_numpy(float)
    err = pred - true
    return {"n": int(len(est)), "MAE": round(float(np.mean(np.abs(err))), 2),
            "RMSE": round(float(np.sqrt(np.mean(err ** 2))), 2),
            "erreur_relative_mediane": round(float(np.median(np.abs(err) / np.abs(true))), 3)}


def run(dataset: str, method: str) -> tuple[pd.DataFrame, dict, pd.DataFrame]:
    tx, _ = load_published(dataset)
    truth = load_truth(dataset)
    flagged = truth.index[truth["est_anomalie"].astype(bool) & truth["famille"].isin(FAMILIES)].tolist()
    est = AC.AmountEstimator().fit(tx, exclude=set(flagged)) if method == "C_estimation" else None
    inc = judge(AC.diagnose(tx, flagged, method, est), truth)
    extra = {}
    if est is not None:
        z = tx.set_index("transaction_id").loc[inc.loc[inc["regle"] == "montant_estime", "transaction_id"]].reset_index()
        med = est.predict_median(z)
        true = np.array([expected_fix(truth.loc[t]).get("montant", np.nan) for t in z["transaction_id"]])
        ok = ~np.isnan(true)
        if ok.any():
            e = med[ok] - true[ok]
            extra["reference_mediane"] = {"MAE": round(float(np.nanmean(np.abs(e))), 2),
                                          "RMSE": round(float(np.sqrt(np.nanmean(e ** 2))), 2)}
        extra["modele"] = numeric_errors(inc, truth)
    return inc, extra, truth.loc[flagged]


def rule_accuracy(inc: pd.DataFrame) -> dict:
    out = {}
    for rule, g in inc.groupby("regle"):
        measured = g[g["verdict"].isin(["juste", "faux"])]
        out[rule] = {"incidents": int(len(g)), "mesures": int(len(measured)),
                     "justes": int((measured["verdict"] == "juste").sum()),
                     "justesse": round(float((measured["verdict"] == "juste").mean()), 4) if len(measured) else None}
    return out


def outcome(inc: pd.DataFrame, anomalies: pd.DataFrame, auto_rules: set) -> dict:
    """Pour chaque anomalie : corrigée juste en automatique, corrigée faux en automatique, ou laissée à l'humain."""
    res = {"juste_auto": 0, "faux_auto": 0, "propose": 0, "humain": 0, "non_mesurable_auto": 0}
    per_family = {}
    for tid, fam in anomalies["famille"].items():
        g = inc[inc["transaction_id"] == tid]
        auto = g[g["regle"].isin(auto_rules)]
        if len(auto) and len(auto) == len(g):          # toutes les erreurs de la ligne corrigées automatiquement
            v = set(auto["verdict"])
            k = "faux_auto" if "faux" in v else ("juste_auto" if v == {"juste"} else "non_mesurable_auto")
        elif g["valeur_proposee"].notna().any():
            k = "propose"
        else:
            k = "humain"
        res[k] += 1
        per_family.setdefault(fam, {}).setdefault(k, 0)
        per_family[fam][k] += 1
    n = len(anomalies)
    res["anomalies"] = n
    res["part_corrigee_auto_juste"] = round(res["juste_auto"] / n, 4)
    res["par_famille"] = per_family
    return res


def main() -> int:
    design, dev = {}, {}
    for m in AC.METHODS:
        inc, extra, anomalies = run("conception", m)
        design[m] = {"regles": rule_accuracy(inc), "montants": extra, "_inc": inc, "_anom": anomalies}
    # Politique : règles autorisées en automatique, d'après la conception (toutes méthodes confondues).
    acc = {}
    for m in AC.METHODS:
        for rule, r in design[m]["regles"].items():
            acc[rule] = r
    auto_rules = {r for r, a in acc.items() if a["justesse"] is not None and a["justesse"] >= AUTO_THRESHOLD}
    for m in AC.METHODS:
        design[m]["issue"] = outcome(design[m].pop("_inc"), design[m].pop("_anom"), auto_rules)
    best = max(design[m]["issue"]["juste_auto"] for m in AC.METHODS)
    winner = next(m for m in AC.METHODS if design[m]["issue"]["juste_auto"] == best)
    for m in AC.METHODS:
        inc, extra, anomalies = run("test", m)
        dev[m] = {"regles": rule_accuracy(inc), "montants": extra, "issue": outcome(inc, anomalies, auto_rules)}
    res = {"regles_automatiques": sorted(auto_rules), "gagnant": winner, "conception": design, "developpement": dev}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "auto_correction_design.json").write_text(json.dumps(res, ensure_ascii=False, indent=2, default=str) + "\n",
                                                     encoding="utf-8")
    md = ["# Mécanisme 3 : auto-correction", "",
          "Généré par `python -m evaluation.evaluate_auto_correction`. Ne pas modifier à la main.", "",
          "## Justesse de chaque règle (jeu de conception)", "",
          "| Règle | Incidents | Mesurés | Justes | Justesse | Automatique ? |", "|---|---|---|---|---|---|"]
    for rule in AC.RULES + ["aucune_proposition"]:
        if rule in acc:
            a = acc[rule]
            j = "—" if a["justesse"] is None else f"{a['justesse']:.1%}"
            md.append(f"| {rule} | {a['incidents']} | {a['mesures']} | {a['justes']} | {j} | "
                      f"{'oui' if rule in auto_rules else 'non'} |")
    for key, title in [("conception", "Jeu de conception"), ("developpement", "Jeu 2026 (vérification)")]:
        md += ["", f"## {title} : ce que devient chaque anomalie", "",
               "| Méthode | Anomalies | Corrigées juste (auto) | Corrigées faux (auto) | Proposées au Data Steward | Laissées à un humain |",
               "|---|---|---|---|---|---|"]
        for m in AC.METHODS:
            i = res[key][m]["issue"]
            mark = " **(retenue)**" if m == winner else ""
            md.append(f"| {AC.LABELS[m]}{mark} | {i['anomalies']} | {i['juste_auto']} ({i['part_corrigee_auto_juste']:.0%}) | "
                      f"{i['faux_auto']} | {i['propose']} | {i['humain']} |")
        mt = res[key]["C_estimation"]["montants"]
        if mt.get("modele"):
            md += ["", f"Montants estimés (méthode C, {mt['modele']['n']} montants à zéro mesurables) : modèle MAE "
                   f"{mt['modele']['MAE']} €, RMSE {mt['modele']['RMSE']} €, erreur relative médiane "
                   f"{mt['modele']['erreur_relative_mediane']:.0%} ; référence médiane MAE {mt['reference_mediane']['MAE']} €, "
                   f"RMSE {mt['reference_mediane']['RMSE']} €."]
    (OUT / "auto_correction_design.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
