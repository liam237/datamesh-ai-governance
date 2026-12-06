"""Mécanisme 2 : réglage et vérification de la détection des dérives.

Usage : `python -m evaluation.evaluate_drift` (appelé aussi par `make all`).

Protocole fixé avant les résultats (journal de bord, « Étape 6a ») :
- 50 dérives injectées par jeu (plus la dérive native de prix), chacune avec son
  segment, son début et sa fin ;
- un épisode d'alerte « détecte » une dérive s'il touche le même segment et
  commence entre le début de la dérive et 7 jours après sa fin ; sinon c'est une
  fausse alarme ;
- critère : au plus 12 fausses alarmes par an (une par mois), puis le plus de
  dérives détectées en 7 jours ou moins ; en cas d'égalité, la plus simple ;
- réglage : pour chaque méthode, on essaie quelques seuils sur le jeu de
  conception et on garde le plus sensible qui respecte le plafond.
Le jeu 2026 sert de vérification ; l'examen 2027 a sa propre commande.
"""

import json
import time
from dataclasses import asdict, replace

import numpy as np
import pandas as pd

from evaluation.data import ROOT, load_published, load_truth
from evaluation.drift_injection import SEEDS, inject, native_events, plan
from mechanisms.monitoring import drift as D

FA_PER_YEAR = 12
# Deux niveaux d'alerte (décision de l'étape 6a) : plafond de fausses alarmes par an.
LEVELS = {"niveau_1_signal": 52, "niveau_2_alerte": 12}
LEVEL_LABELS = {"niveau_1_signal": "Niveau 1 · signal « à surveiller » (≤ 52 fausses alarmes / an)",
                "niveau_2_alerte": "Niveau 2 · alerte confirmée (≤ 12 fausses alarmes / an)"}
DETECT_DAYS = 7
OUT = ROOT / "results" / "metrics"

GRID = {
    "A_regles": [D.Settings("A_regles", volume_ratio=v, empty_rise=e, min_count=n)
                 for v in (0.3, 0.5, 0.8, 1.2) for e in (0.05, 0.10, 0.20) for n in (10, 30, 60)],
    "B_tests": [D.Settings("B_tests", psi=p, alpha=a, min_count=n)
                for p in (0.25, 0.5, 1.0, 2.0) for a in (0.01, 0.001, 0.0001) for n in (10, 30, 60)],
    "C_cusum": [D.Settings("C_cusum", cusum_h=h) for h in (5.0, 8.0, 12.0, 20.0, 30.0)],
}
# Quel indicateur doit sonner pour chaque sorte de dérive (ajout de l'étape 6a, déclaré dans le journal).
EXPECTED = {"prix": "prix", "volume_baisse": "volume", "volume_hausse": "volume", "vides": "vides", "canal": "canal"}
VARIANTS = ["A_regles", "A_regles+calendrier", "B_tests", "B_tests+calendrier", "C_cusum", "C_cusum+calendrier"]
LABELS = {"A_regles": "A · règles du contrat", "B_tests": "B · tests (PSI, KS, Poisson)", "C_cusum": "C · CUSUM"}


def label(variant: str) -> str:
    base, _, cal = variant.partition("+")
    return LABELS[base] + (" + calendrier" if cal else "")


def prepare(dataset: str):
    tx, _ = load_published(dataset)
    truth = load_truth(dataset)
    events = plan(SEEDS[dataset])
    tx_drift = inject(tx, events, SEEDS[dataset])
    return tx_drift, events + native_events(tx, truth)


def score(eps: pd.DataFrame, events: list, months: float = 12.0) -> dict:
    """Associe chaque épisode d'alerte aux dérives plantées ; le reste est fausse alarme."""
    eps = eps.copy()
    eps["utile"] = False
    eps["neutre"] = False
    delays, per_kind = [], {}
    for e in events:
        s, f = pd.Timestamp(e.start), pd.Timestamp(e.end) + pd.Timedelta(days=DETECT_DAYS)
        same = eps["segment"] == e.segment
        m = same & (eps["indicateur"] == EXPECTED[e.kind]) & (eps["debut"] >= s) & (eps["debut"] <= f)
        eps.loc[m, "utile"] = True
        # Zone « retour à la normale » : tant que la dérive est dans la fenêtre ou la référence,
        # le segment peut sonner sans que ce soit une vraie fausse alarme.
        back = pd.Timestamp(e.end) + pd.Timedelta(days=D.WINDOW + D.REFERENCE)
        eps.loc[same & (eps["debut"] >= s) & (eps["debut"] <= back), "neutre"] = True
        delay = (eps.loc[m, "debut"].min() - s).days if m.any() else None
        delays.append(delay)
        per_kind.setdefault(e.kind, []).append(delay is not None and delay <= DETECT_DAYS)
    ok = [d is not None and d <= DETECT_DAYS for d in delays]
    found = [d for d in delays if d is not None]
    fa = int((~eps["utile"] & ~eps["neutre"]).sum())
    return {"derives": len(events), "detectees_7j": int(sum(ok)), "taux_7j": round(float(np.mean(ok)), 4),
            "detectees_total": len(found), "delai_median_jours": float(np.median(found)) if found else None,
            "episodes": len(eps), "fausses_alarmes": fa, "fausses_alarmes_par_mois": round(fa / months, 2),
            "taux_7j_par_type": {k: round(float(np.mean(v)), 3) for k, v in sorted(per_kind.items())}}


def run_all_settings(tx: pd.DataFrame, events: list, settings_by_method: dict) -> dict:
    """Résultats de chaque réglage, avec et sans calendrier. Les statistiques de fenêtre
    ne sont calculées qu'une fois."""
    rows = D.monitored_rows(tx)
    t0 = time.perf_counter()
    ws = D.window_stats(rows)
    t_ws = time.perf_counter() - t0
    out = {}
    for method, settings in settings_by_method.items():
        for s in settings:
            t = time.perf_counter()
            alerts = D.raw_alerts(rows, replace(s, calendar=False), ws=ws if method != "C_cusum" else None)
            secs = time.perf_counter() - t + (t_ws if method != "C_cusum" else 0)
            for cal in (False, True):
                a = [x for x in alerts if not (cal and D.in_commercial_period(x["jour"]))]
                key = method + ("+calendrier" if cal else "")
                out.setdefault(key, []).append({"reglage": asdict(replace(s, calendar=cal)),
                                                **score(D.episodes(a), events), "secondes": round(secs, 1)})
    return out


def tune(results: dict, cap: int = FA_PER_YEAR) -> dict:
    """Pour chaque variante : le réglage le plus sensible qui respecte le plafond de fausses alarmes."""
    best = {}
    for v, runs in results.items():
        ok = [r for r in runs if r["fausses_alarmes"] <= cap]
        if ok:
            best[v] = {**max(ok, key=lambda r: (r["taux_7j"], -r["fausses_alarmes"])), "respecte_plafond": True}
        else:
            best[v] = {**min(runs, key=lambda r: (r["fausses_alarmes"], -r["taux_7j"])), "respecte_plafond": False}
    return best


def choose(best: dict, cap: int = FA_PER_YEAR) -> dict:
    eligible = [v for v in VARIANTS if best[v]["respecte_plafond"]]
    if not eligible:
        return {"gagnant": None, "raison": f"aucune variante ne reste sous {cap} fausses alarmes par an"}
    top = max(best[v]["taux_7j"] for v in eligible)
    winner = next(v for v in eligible if best[v]["taux_7j"] == top)
    return {"gagnant": winner, "eligibles": eligible,
            "raison": f"le plus de dérives détectées en {DETECT_DAYS} jours parmi les variantes à au plus "
                      f"{cap} fausses alarmes par an"}


def table(best: dict, winner: str | None) -> list[str]:
    lines = ["| Variante | Réglage | Dérives détectées en 7 j | Délai médian (j) | Fausses alarmes / an | Sous le plafond | Temps (s) |",
             "|---|---|---|---|---|---|---|"]
    for v in VARIANTS:
        r = best[v]
        g = r["reglage"]
        knob = {"A_regles": f"volume ±{g['volume_ratio']:.0%}, vides +{g['empty_rise']:.0%}, ≥ {g['min_count']} ventes",
                "B_tests": f"PSI > {g['psi']}, α = {g['alpha']}, ≥ {g['min_count']} ventes",
                "C_cusum": f"h = {g['cusum_h']}"}[g["method"]]
        mark = " **(retenue)**" if v == winner else ""
        lines.append(f"| {label(v)}{mark} | {knob} | {r['detectees_7j']} / {r['derives']} ({r['taux_7j']:.0%}) | "
                     f"{r['delai_median_jours']} | {r['fausses_alarmes']} | {'oui' if r['respecte_plafond'] else 'non'} | {r['secondes']} |")
    return lines


def frozen_settings(best: dict) -> dict:
    """Les réglages retenus en conception, regroupés par méthode, pour les rejouer sur un autre jeu."""
    out = {}
    for v, r in best.items():
        st = D.Settings(**{**r["reglage"], "calendar": False})
        if st not in out.setdefault(st.method, []):
            out[st.method].append(st)
    return out


def replay(tx, events, best: dict, cap: int) -> dict:
    """Rejoue sur un autre jeu, pour chaque variante, exactement le réglage retenu en conception."""
    runs = run_all_settings(tx, events, frozen_settings(best))
    out = {}
    for v in VARIANTS:
        want = best[v]["reglage"]
        r = next(x for x in runs[v] if x["reglage"] == want)
        out[v] = {**r, "respecte_plafond": r["fausses_alarmes"] <= cap}
    return out


def design() -> dict:
    tx_c, ev_c = prepare("conception")
    results = run_all_settings(tx_c, ev_c, GRID)
    tx_t, ev_t = prepare("test")
    res = {"n_derives": {"conception": len(ev_c), "test": len(ev_t)}, "niveaux": {}}
    for level, cap in LEVELS.items():
        best = tune(results, cap)
        res["niveaux"][level] = {"plafond": cap, "conception": best, "choix": choose(best, cap),
                                 "developpement": replay(tx_t, ev_t, best, cap)}
    return res


def main() -> int:
    res = design()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "drift_design.json").write_text(json.dumps(res, ensure_ascii=False, indent=2, default=str) + "\n",
                                           encoding="utf-8")
    md = ["# Mécanisme 2 : détection des dérives, deux niveaux d'alerte", "",
          "Généré par `python -m evaluation.evaluate_drift`. Ne pas modifier à la main.", "",
          f"Dérives à trouver : {res['n_derives']['conception']} en conception, {res['n_derives']['test']} en 2026 "
          "(50 injectées + la dérive native de prix). Détection comptée si l'alerte porte sur le bon segment et le "
          "bon indicateur, dans les 7 jours.", ""]
    for level, r in res["niveaux"].items():
        w = r["choix"]["gagnant"]
        md += [f"## {LEVEL_LABELS[level]}", "", "### Jeu de conception (réglage)", ""]
        md += table(r["conception"], w)
        md += ["", f"Choix : **{label(w) if w else 'aucun'}** ({r['choix']['raison']}).", "",
               "### Jeu 2026 (vérification, réglages figés)", ""]
        md += table(r["developpement"], w)
        dev = r["developpement"]
        kinds = sorted(dev[VARIANTS[0]]["taux_7j_par_type"])
        md += ["", "Détection en 7 jours par type de dérive (jeu 2026) :", "",
               "| Variante | " + " | ".join(kinds) + " |", "|---|" + "---|" * len(kinds)]
        for v in VARIANTS:
            md.append(f"| {label(v)} | " + " | ".join(f"{dev[v]['taux_7j_par_type'][k]:.0%}" for k in kinds) + " |")
        md.append("")
    (OUT / "drift_design.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
