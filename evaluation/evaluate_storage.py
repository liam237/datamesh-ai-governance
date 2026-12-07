"""Mécanisme 10 (FinOps) : conception, vérification et examen du rangement chaud / tiède / froid.

Usage :
    python -m evaluation.evaluate_storage                 # conception (réglage) puis jeu 2026
    python -m evaluation.evaluate_storage --examen-2027   # examen, une seule fois

Protocole (journal, étape 7d) : décisions le 1er de chaque mois de janvier 2025 à décembre 2026,
à partir de la seule histoire passée. Méthode retenue = celle qui économise le plus parmi celles
qui font au plus 1 erreur grave par trimestre (8 sur les deux ans).

B est entraîné sur le jeu de conception. Sur ce jeu, ses prévisions viennent d'une validation
croisée par groupes de tables (une table n'est jamais prévue par un modèle qui l'a vue).
"""

import argparse
import json
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold

from data_generation import storage_usage as G
from evaluation.data import ROOT
from mechanisms.monitoring import storage_tiering as S

OUT = ROOT / "results"
EVAL_FIRST, EVAL_LAST = "2025-01-01", "2026-12-01"
SIM_END = "2026-12-31"
TRAIN_FIRST, TRAIN_LAST = "2024-07-01", "2026-10-01"          # dernière date dont les 90 jours suivants sont connus
CAP = 8                                                        # 1 erreur grave par trimestre, 8 trimestres
GRID = [0.5, 0.6, 0.7, 0.8, 0.85, 0.9, 0.95, 0.97, 0.99]


def load(dataset: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    root = ROOT / G.ROOTS[dataset]
    if not (root / "stockage" / "lectures.csv").exists():
        G.write(dataset)
    tables = pd.read_csv(root / "stockage" / "tables.csv")
    reads = pd.read_csv(root / "stockage" / "lectures.csv", parse_dates=["date"])
    truth = pd.read_csv(root / "ground_truth" / "stockage_profils.csv")
    return tables, reads, truth


def matrix(tables, reads, first, last, with_label=True) -> pd.DataFrame:
    rows = []
    for when in S.decision_dates(first, last):
        X = S.features(reads, tables, when)
        X["date"] = when
        if with_label:
            X["y"] = S.label(reads, tables, when)
        rows.append(X)
    return pd.concat(rows, ignore_index=True)


def cv_predictions(train: pd.DataFrame, evalm: pd.DataFrame) -> np.ndarray:
    """Prévisions de B sur le jeu de conception : chaque table est prévue par un modèle qui ne l'a pas vue."""
    p0 = np.zeros(len(evalm))
    tabs = train["table"].unique()
    for k, (tr, te) in enumerate(GroupKFold(5).split(tabs, groups=tabs)):
        model = S.ZeroReadModel(seed=k).fit(train[train["table"].isin(tabs[tr])],
                                             train.loc[train["table"].isin(tabs[tr]), "y"])
        mask = evalm["table"].isin(tabs[te]).to_numpy()
        p0[mask] = model.predict(evalm[mask])
    return p0


def run(tables, reads, truth, evalm, s: S.Settings, lam=None) -> dict:
    plan, proposals = {}, []
    for when, g in evalm.groupby("date"):
        idx = g.index.to_numpy()
        tier, proposed = S.decide(g, s, None if lam is None else lam[idx])
        plan[when] = dict(zip(g["table"], tier))
        proposals.append(int(proposed.sum()))
    sim = S.simulate(reads, tables, plan, EVAL_FIRST, SIM_END)
    prof = dict(zip(truth["table"], truth["profil"]))
    errs = pd.DataFrame(sim["erreurs_graves"], columns=["date", "table"])
    return {"methode": s.method, "reglage": {k: v for k, v in s.__dict__.items() if k != "method"},
            "cout_total_eur": round(sim["total"], 2), "stockage_eur": round(sim["stockage"], 2),
            "restauration_eur": round(sim["restauration"], 2), "erreurs_graves": len(errs),
            "erreurs_par_profil": errs["table"].map(prof).value_counts().to_dict() if len(errs) else {},
            "propositions_data_owner_par_mois": round(float(np.mean(proposals)), 1) if s.method == "C" else None,
            "part_froid_moyenne": round(float(np.mean([np.mean([v == "froid" for v in p.values()])
                                                       for p in plan.values()])), 3)}


def summarize(results: list[dict], months: int) -> list[dict]:
    ref = next(r for r in results if r["methode"] == "R")["cout_total_eur"]
    for r in results:
        r["economie_eur_par_mois"] = round((ref - r["cout_total_eur"]) / months, 2)
        r["economie_pct"] = round(100 * (ref - r["cout_total_eur"]) / ref, 1)
        r["respecte_le_plafond"] = r["erreurs_graves"] <= CAP
    return results


def choose(results: list[dict]) -> dict:
    ok = [r for r in results if r["respecte_le_plafond"]]
    return max(ok, key=lambda r: r["cout_total_eur"] * -1)


def design() -> dict:
    tables, reads, truth = load("conception")
    train = matrix(tables, reads, TRAIN_FIRST, TRAIN_LAST)
    evalm = matrix(tables, reads, EVAL_FIRST, EVAL_LAST, with_label=False)
    lam = cv_predictions(train, evalm)
    lab = evalm.merge(train[["table", "date", "y"]], on=["table", "date"], how="left")["y"].to_numpy()
    known = ~np.isnan(lab)
    auc = roc_auc_score(lab[known] == 0, lam[known])
    auc_naive = roc_auc_score(lab[known] == 0, -evalm["lectures_90"].to_numpy()[known])
    mae_naive = float(np.mean(np.abs(evalm["lectures_90"].to_numpy()[known] - lab[known])))
    months = len(S.decision_dates(EVAL_FIRST, EVAL_LAST))
    res = [run(tables, reads, truth, evalm, S.Settings("R")), run(tables, reads, truth, evalm, S.Settings("A"))]
    for m in ("B", "C"):
        res += [run(tables, reads, truth, evalm, S.Settings(m, p_zero=p), lam) for p in GRID]
    res = summarize(res, months)
    best = {m: choose([r for r in res if r["methode"] == m]) if any(r["respecte_le_plafond"] for r in res
            if r["methode"] == m) else None for m in ("B", "C")}
    return {"jeu": "conception", "auc_B": round(auc, 3), "auc_naive": round(auc_naive, 3),
            "mae_naive_90_derniers_jours": round(mae_naive, 2),
            "resultats": res, "reglage_retenu": {m: (b["reglage"] if b else None) for m, b in best.items()}}


def replay(dataset: str, chosen: dict) -> dict:
    """Jeu 2026 ou examen 2027 : B entraîné sur TOUT le jeu de conception, réglages figés."""
    ct, cr, _ = load("conception")
    model = S.ZeroReadModel().fit(train := matrix(ct, cr, TRAIN_FIRST, TRAIN_LAST), train["y"])
    tables, reads, truth = load(dataset)
    evalm = matrix(tables, reads, EVAL_FIRST, EVAL_LAST, with_label=False)
    lam = model.predict(evalm)
    lab_m = matrix(tables, reads, EVAL_FIRST, TRAIN_LAST)
    lab = evalm.merge(lab_m[["table", "date", "y"]], on=["table", "date"], how="left")["y"].to_numpy()
    known = ~np.isnan(lab)
    months = len(S.decision_dates(EVAL_FIRST, EVAL_LAST))
    res = [run(tables, reads, truth, evalm, S.Settings("R")), run(tables, reads, truth, evalm, S.Settings("A"))]
    for m in ("B", "C"):
        if chosen.get(m):
            res.append(run(tables, reads, truth, evalm, S.Settings(m, **chosen[m]), lam))
    return {"jeu": dataset, "auc_B": round(float(roc_auc_score(lab[known] == 0, lam[known])), 3),
            "auc_naive": round(float(roc_auc_score(lab[known] == 0, -evalm["lectures_90"].to_numpy()[known])), 3),
            "resultats": summarize(res, months)}


def table_md(d: dict) -> list[str]:
    md = ["| Méthode | Réglage | Économie €/mois | Économie | Restaurations € | Erreurs graves | Plafond | "
          "Propositions/mois |", "|---|---|---|---|---|---|---|---|"]
    for r in d["resultats"]:
        reg = ", ".join(f"{k}={v}" for k, v in r["reglage"].items() if r["methode"] in "BC" and k in ("p_zero",)) \
            or ("90/30 j" if r["methode"] == "A" else "")
        md.append(f"| {r['methode']} | {reg} | {r['economie_eur_par_mois']} | {r['economie_pct']} % | "
                  f"{r['restauration_eur']} | {r['erreurs_graves']} {r['erreurs_par_profil'] or ''} | "
                  f"{'oui' if r['respecte_le_plafond'] else 'non'} | {r['propositions_data_owner_par_mois'] or ''} |")
    return md


def figure(d: dict, t: dict) -> None:
    """Figure 17 : économie contre erreurs graves, jeu de conception (réglages essayés) et jeu 2026."""
    import matplotlib.pyplot as plt
    from notebooks import viz

    viz.setup()
    color = {"A": viz.PALETTE[0], "B": viz.PALETTE[1], "C": viz.PALETTE[2]}
    name = {"A": "A : règle des 90 jours", "B": "B : classifieur", "C": "C : B + prudence + Data Owner"}
    fig, ax = plt.subplots(figsize=(9, 5.5))
    ax.axhline(CAP, color=viz.MUTED, lw=1, ls=(0, (4, 3)))
    ax.text(0.3, CAP + 0.4, "plafond : 1 erreur grave par trimestre", color=viz.INK_2, fontsize=9)
    for m in ("A", "B", "C"):
        pts = [r for r in d["resultats"] if r["methode"] == m]
        ax.scatter([r["economie_pct"] for r in pts], [r["erreurs_graves"] for r in pts], s=26, color=color[m],
                   alpha=0.35, edgecolor="none")
        r26 = next(r for r in t["resultats"] if r["methode"] == m)
        ax.scatter([r26["economie_pct"]], [r26["erreurs_graves"]], s=90, color=color[m], edgecolor="white",
                   linewidth=2, zorder=3, label=name[m])
        ax.annotate(f"{r26['erreurs_graves']} erreurs, {r26['economie_pct']} %",
                    (r26["economie_pct"], r26["erreurs_graves"]), xytext=(8, 4), textcoords="offset points",
                    fontsize=9, color=viz.INK)
    ax.set_xlabel("Économie de stockage face à « tout en chaud » (%)")
    ax.set_ylabel("Erreurs graves sur deux ans")
    ax.set_xlim(0, 32)
    ax.set_ylim(-0.8, max(22, max(r["erreurs_graves"] for r in t["resultats"]) + 2))
    ax.legend(loc="upper left", frameon=False, fontsize=9,
              title="Gros points : jeu 2026, réglages figés. Petits : réglages essayés en conception.",
              title_fontsize=8.5, alignment="left")
    ax.set_title("Mécanisme 10 : économiser sans envoyer au froid une table encore utile")
    viz.save(fig, "17_compromis_stockage", "finops")
    plt.close(fig)


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--examen-2027", action="store_true")
    a = p.parse_args(argv if argv is not None else sys.argv[1:])
    (OUT / "metrics").mkdir(parents=True, exist_ok=True)
    design_file = OUT / "metrics" / "storage_design.json"
    if a.examen_2027:
        exam_file = OUT / "metrics" / "storage_exam.json"
        if exam_file.exists():
            sys.exit("L'examen 2027 du mécanisme 10 a déjà été passé : il ne se repasse pas.")
        d = json.loads(design_file.read_text(encoding="utf-8"))
        r = replay("examen", d["reglage_retenu"])
        exam_file.write_text(json.dumps(r, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        print("\n".join(table_md(r)), "\nAUC B :", r["auc_B"], "naïve :", r["auc_naive"])
        return 0
    d = design()
    design_file.write_text(json.dumps(d, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    t = replay("test", d["reglage_retenu"])
    (OUT / "metrics" / "storage_test.json").write_text(json.dumps(t, ensure_ascii=False, indent=1, default=str),
                                                       encoding="utf-8")
    md = ["# Mécanisme 10 : rangement chaud / tiède / froid (FinOps)", "",
          "Généré par `python -m evaluation.evaluate_storage`. Ne pas modifier à la main.", "",
          f"## Conception (AUC « aucune lecture en 90 j » : B {d['auc_B']}, naïve {d['auc_naive']} ; "
          f"MAE de la prévision naïve du nombre de lectures : {d['mae_naive_90_derniers_jours']})", "",
          *table_md(d), "",
          f"Réglages retenus : {d['reglage_retenu']}", "",
          f"## Jeu 2026 (réglages figés ; AUC B {t['auc_B']}, naïve {t['auc_naive']})", "", *table_md(t)]
    (OUT / "metrics" / "storage_design.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    figure(d, t)
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
