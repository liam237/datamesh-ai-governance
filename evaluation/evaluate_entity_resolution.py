"""Mécanisme 9 : comparaison des méthodes de détection des doublons de clients.

Usage : `python -m evaluation.evaluate_entity_resolution` (appelé aussi par `make all`).

Protocole fixé avant les résultats (journal de bord, « Étape 5d ») :
- unité : la paire de fiches ; le rappel compte aussi les doublons perdus au blocage ;
- choix : le meilleur rappel parmi les méthodes à au moins 95 % de précision ; en
  cas d'égalité, la plus simple (A, puis B, puis C) ;
- réglage sur le jeu de conception (la méthode C y est notée en validation croisée,
  5 plis), vérification sur le jeu 2026 (C appris sur toutes les paires de conception).
Les examens (jeu 2027, CDDB réel) ont leur propre commande.

Écrit results/metrics/entity_resolution_design.json et .md.
"""

import json
import time

import numpy as np
import pandas as pd
from sklearn.model_selection import StratifiedKFold

from evaluation.data import ROOT, ensure
from mechanisms.cleaning import entity_resolution as ER

PRECISION_FLOOR = 0.95
OUT = ROOT / "results" / "metrics"


def _key(a, b) -> tuple:
    return (a, b) if str(a) < str(b) else (b, a)


def load_customers(dataset: str):
    root = ensure(dataset)
    clients = pd.read_csv(root / "service_client" / "clients_interne.csv")
    dup = pd.read_csv(root / "ground_truth" / "clients_doublons.csv")
    hom = pd.read_csv(root / "ground_truth" / "clients_homonymes.csv")
    truth = {_key(a, b): v for a, b, v in dup[["client_id_original", "client_id_doublon", "variation"]].itertuples(index=False)}
    homonyms = {_key(a, b) for a, b in hom[["client_id_1", "client_id_2"]].itertuples(index=False)}
    return clients, truth, homonyms


def labels_for(pairs: pd.MultiIndex, truth: dict) -> pd.Series:
    return pd.Series([_key(a, b) in truth for a, b in pairs], index=pairs)


def pair_scores(predicted: pd.Series, truth: dict, n_records: int, pairs: pd.MultiIndex,
                homonyms: set | None = None) -> dict:
    found = {_key(a, b) for a, b in predicted.index[predicted.to_numpy(bool)]}
    true = set(truth)
    vp, fp, fn = len(found & true), len(found - true), len(true - found)
    precision = vp / (vp + fp) if vp + fp else 0.0
    recall = vp / (vp + fn) if vp + fn else 0.0
    cand = {_key(a, b) for a, b in pairs}
    out = {"paires_proposees": vp + fp, "VP": vp, "FP": fp, "FN": fn,
           "precision": round(precision, 4), "rappel": round(recall, 4),
           "F1": round(2 * precision * recall / (precision + recall), 4) if precision + recall else 0.0,
           "blocage_completude": round(len(cand & true) / len(true), 4),
           "blocage_paires_candidates": len(cand),
           "blocage_reduction": round(1 - len(cand) / (n_records * (n_records - 1) / 2), 6)}
    variations = {v for v in truth.values() if isinstance(v, str)}
    if variations:
        out["rappel_par_variation"] = {v: round(np.mean([k in found for k, w in truth.items() if w == v]), 4)
                                       for v in sorted(variations)}
    if homonyms is not None:
        out["homonymes_fusionnes_a_tort"] = f"{len(found & homonyms)} / {len(homonyms)}"
    return out


def run_methods(records: pd.DataFrame, schema: ER.Schema, truth: dict, homonyms: set | None,
                c_model=None, c_folds: int = 5) -> dict:
    """Les trois méthodes sur une table. Si c_model est donné, C l'applique ; sinon C
    est noté en validation croisée (c_folds plis) sur les paires de cette table."""
    t0 = time.perf_counter()
    rec = ER.prepare(records, schema)
    pairs = ER.candidate_pairs(rec, schema)
    feats = ER.compare(rec, pairs, schema)
    t_prep = time.perf_counter() - t0
    y = labels_for(pairs, truth)
    preds, secs = {}, {}
    t = time.perf_counter(); preds["A_regles"] = ER.rules(rec, pairs, schema); secs["A_regles"] = time.perf_counter() - t
    t = time.perf_counter(); preds["B_fellegi_sunter"] = ER.fellegi_sunter(feats) > 0.5
    secs["B_fellegi_sunter"] = time.perf_counter() - t
    t = time.perf_counter()
    if c_model is not None:
        prob = c_model.predict_proba(feats.to_numpy())[:, 1]
    else:
        prob = np.zeros(len(feats))
        for tr, te in StratifiedKFold(c_folds, shuffle=True, random_state=0).split(feats, y):
            prob[te] = ER.supervised(feats.iloc[tr], y.iloc[tr]).predict_proba(feats.iloc[te].to_numpy())[:, 1]
    preds["C_supervise"] = pd.Series(prob > 0.5, index=pairs)
    secs["C_supervise"] = time.perf_counter() - t
    res = {m: {**pair_scores(p, truth, len(rec), pairs, homonyms),
               "secondes": round(secs[m] + t_prep, 2)} for m, p in preds.items()}
    return {"resultats": res, "_features": feats, "_labels": y}


def choose(res: dict) -> dict:
    eligible = {m: r for m, r in res.items() if r["precision"] >= PRECISION_FLOOR}
    if not eligible:
        return {"gagnant": None, "raison": f"aucune méthode n'atteint {PRECISION_FLOOR:.0%} de précision"}
    best = max(r["rappel"] for r in eligible.values())
    tied = [m for m in ER.METHODS if m in eligible and eligible[m]["rappel"] == best]
    return {"gagnant": tied[0], "eligibles": list(eligible),
            "raison": "meilleur rappel parmi les méthodes à au moins 95 % de précision"
                      + (" ; égalité départagée par la simplicité" if len(tied) > 1 else "")}


def train_c_on_conception():
    clients, truth, homonyms = load_customers("conception")
    out = run_methods(clients, ER.CUSTOMERS, truth, homonyms)
    return ER.supervised(out["_features"], out["_labels"]), out


def to_markdown(title: str, blocks: dict, winner: str | None = None) -> str:
    L = ER.LABELS
    lines = [f"# {title}", "", "Généré automatiquement. Ne pas modifier à la main.", ""]
    for name, res in blocks.items():
        any_r = next(iter(res.values()))
        lines += [f"## {name}", "",
                  f"Blocage : {any_r['blocage_paires_candidates']} paires candidates "
                  f"(réduction {any_r['blocage_reduction']:.4%}), complétude {any_r['blocage_completude']:.3f}.", "",
                  "| Méthode | Précision | Rappel | F1 | Paires proposées | Fausses fusions | Homonymes fusionnés | Temps (s) |",
                  "|---|---|---|---|---|---|---|---|"]
        for m in ER.METHODS:
            r = res[m]
            mark = " **(retenue)**" if m == winner else ""
            lines.append(f"| {L[m]}{mark} | {r['precision']:.3f} | {r['rappel']:.3f} | {r['F1']:.3f} | "
                         f"{r['paires_proposees']} | {r['FP']} | {r.get('homonymes_fusionnes_a_tort', '—')} | {r['secondes']} |")
        if "rappel_par_variation" in any_r:
            vars_ = list(any_r["rappel_par_variation"])
            lines += ["", "| Variation | " + " | ".join(L[m] for m in ER.METHODS) + " |", "|---|" + "---|" * 3]
            for v in vars_:
                lines.append(f"| {v} | " + " | ".join(f"{res[m]['rappel_par_variation'][v]:.2f}" for m in ER.METHODS) + " |")
        lines.append("")
    return "\n".join(lines) + "\n"


def main() -> int:
    c_model, design = train_c_on_conception()
    choice = choose(design["resultats"])
    clients, truth, homonyms = load_customers("test")
    dev = run_methods(clients, ER.CUSTOMERS, truth, homonyms, c_model=c_model)
    res = {"conception": design["resultats"], "developpement": dev["resultats"], "choix": choice}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "entity_resolution_design.json").write_text(json.dumps(res, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md = to_markdown("Mécanisme 9 : doublons de clients", {"Jeu de conception (réglage, C en validation croisée)":
                                                             res["conception"],
                                                             "Jeu 2026 (vérification)": res["developpement"]},
                     choice["gagnant"])
    md += f"\n## Choix (règle fixée à l'avance)\n\n- Gagnant : **{ER.LABELS.get(choice['gagnant'], 'aucun')}** ({choice['raison']}).\n"
    (OUT / "entity_resolution_design.md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
