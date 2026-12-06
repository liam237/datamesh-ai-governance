"""Mécanisme 4 : comparaison des méthodes de repérage des données personnelles.

Usage : `python -m evaluation.evaluate_personal_data` (appelé aussi par `make all`).

Protocole fixé avant les résultats (journal de bord, « Étape 5c ») :
- unité : le ticket (contient-il une donnée personnelle ?), plus le rappel par type ;
- choix : parmi les systèmes complets (B + C, B + D), le meilleur rappel avec au
  moins 90 % de précision ; en cas d'égalité, le plus simple ;
- réglage sur le jeu de conception, vérification sur le jeu 2026. L'examen (jeu
  2027 et tickets externes) a sa propre commande et ne s'exécute qu'une fois.

Écrit results/metrics/personal_data_design.json et .md.
"""

import json
import time

import pandas as pd

from evaluation.data import ROOT, ensure
from evaluation.metrics import scores
from mechanisms.arrival import personal_data as PD

PRECISION_FLOOR = 0.90
OUT = ROOT / "results" / "metrics"


def load_tickets(dataset: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    root = ensure(dataset)
    tickets = pd.read_csv(root / "service_client" / "tickets.csv")
    clients = pd.read_csv(root / "service_client" / "clients_interne.csv")
    truth = pd.read_csv(root / "ground_truth" / "tickets_pii.csv").set_index("ticket_id")
    return tickets, clients, truth


def evaluate_system(system: str, texts: pd.Series, truth: pd.DataFrame, clients: pd.DataFrame) -> dict:
    t0 = time.perf_counter()
    hits = PD.detect(system, texts.tolist(), clients)
    seconds = time.perf_counter() - t0
    idx = texts.index
    flagged = pd.Series([bool(h) for h in hits], index=idx)
    found_types = pd.Series([{h.kind for h in hs} for hs in hits], index=idx)
    t = truth.loc[idx]
    has = t["contient_pii"].astype(bool)
    types = t["types_pii"].fillna("")
    out = {**scores(has, flagged), "secondes": round(seconds, 2)}
    out["rappel_par_type"] = {k: round(float(flagged[types == k].mean()), 4) for k in PD.TYPES if (types == k).any()}
    out["bon_type_trouve"] = {k: round(float(pd.Series([k in f for f in found_types[types == k]]).mean()), 4)
                              for k in PD.TYPES if (types == k).any()}
    traps = t["piege"].astype(bool) & ~has
    out["pieges_signales"] = {"signales": int(flagged[traps].sum()), "pieges": int(traps.sum())}
    # Fausses alertes : quel type de donnée le système a-t-il cru voir ?
    fp = flagged & ~has
    out["fausses_alertes_par_type_cru"] = pd.Series([k for f in found_types[fp] for k in f]).value_counts().to_dict()
    out["exemples_fausses_alertes"] = [{"texte": texts[i], "trouve": [h.text for h in hits[idx.get_loc(i)]]}
                                       for i in idx[fp][:5]]
    out["exemples_manques"] = [{"texte": texts[i], "attendu": t.loc[i, "valeurs_pii"]} for i in idx[has & ~flagged][:5]]
    return out


def evaluate_dataset(dataset: str) -> dict:
    tickets, clients, truth = load_tickets(dataset)
    texts = tickets.set_index("ticket_id")["commentaire"].fillna("")
    return {s: evaluate_system(s, texts, truth, clients) for s in PD.SYSTEMS}


def choose(res: dict) -> dict:
    eligible = {s: r for s, r in res.items() if s in PD.SIMPLICITY and r["precision"] >= PRECISION_FLOOR}
    if not eligible:
        return {"gagnant": None, "raison": f"aucun système complet n'atteint {PRECISION_FLOOR:.0%} de précision"}
    best = max(r["rappel"] for r in eligible.values())
    tied = [s for s in PD.SIMPLICITY if s in eligible and eligible[s]["rappel"] == best]
    return {"gagnant": tied[0], "eligibles": list(eligible), "rappel_max": best,
            "raison": "meilleur rappel parmi les systèmes à au moins 90 % de précision"
                      + (" ; égalité départagée par la simplicité" if len(tied) > 1 else "")}


def to_markdown(design: dict) -> str:
    L = PD.LABELS
    lines = ["# Mécanisme 4 : repérage des données personnelles", "",
             "Généré par `python -m evaluation.evaluate_personal_data`. Ne pas modifier à la main.", ""]
    for key, title in [("conception", "Jeu de conception (réglage)"), ("developpement", "Jeu 2026 (vérification)")]:
        res = design[key]
        lines += [f"## {title}", "",
                  "| Système | Précision | Rappel | F1 | Tickets signalés | Pièges signalés | Temps (s) |",
                  "|---|---|---|---|---|---|---|"]
        for s in PD.SYSTEMS:
            r = res[s]
            lines.append(f"| {L[s]} | {r['precision']:.3f} | {r['rappel']:.3f} | {r['F1']:.3f} | {r['alertes']} | "
                         f"{r['pieges_signales']['signales']} / {r['pieges_signales']['pieges']} | {r['secondes']} |")
        lines += ["", "| Type | " + " | ".join(L[s] for s in PD.SYSTEMS) + " |", "|---|" + "---|" * len(PD.SYSTEMS)]
        for k in PD.TYPES:
            if k in res[PD.SYSTEMS[0]]["rappel_par_type"]:
                lines.append(f"| {k} | " + " | ".join(f"{res[s]['rappel_par_type'][k]:.2f}" for s in PD.SYSTEMS) + " |")
        lines.append("")
    c = design["choix"]
    lines += ["## Choix (règle fixée à l'avance)", "",
              f"- Gagnant : **{L[c['gagnant']] if c['gagnant'] else 'aucun'}** ({c['raison']})."]
    return "\n".join(lines) + "\n"


def main() -> int:
    design = {"conception": evaluate_dataset("conception")}
    design["choix"] = choose(design["conception"])
    design["developpement"] = evaluate_dataset("test")
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "personal_data_design.json").write_text(json.dumps(design, ensure_ascii=False, indent=2, default=str) + "\n",
                                                   encoding="utf-8")
    md = to_markdown(design)
    (OUT / "personal_data_design.md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
