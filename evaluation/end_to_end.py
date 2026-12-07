"""Étape 8 : les mécanismes reliés de bout en bout, et ce que ça change pour les chiffres de la Finance.

Usage : `python -m evaluation.end_to_end [--jeu test|examen|conception]`

Trois façons de publier les ventes, comparées au chiffre d'affaires de référence :
- « sans contrôle » : tout est publié tel quel ;
- « contrat seul » : les lignes qui violent le contrat sont mises de côté, sans personne pour
  les regarder ;
- « chaîne complète » : contrat + mécanisme 1 (règles, IA qui apprend, filet) + mécanisme 3
  (corrections sûres) ; le responsable des données examine tout ce qui lui est envoyé.
  Je la mesure deux fois : à la clôture (les ventes renvoyées à l'équipe productrice manquent
  encore) et après le retour de ces ventes corrigées (borne haute, retour supposé parfait).

Le chiffre de référence est celui qu'aurait publié une équipe parfaite (journal, étape 8) :
- comptées telles quelles : ventes normales ou inhabituelles mais vraies, et ventes dont seule une
  étiquette est fausse (devise, canal, quantité, pays ou rayon : avec la bonne étiquette) ;
- comptées avec la bonne valeur : montants à 0, négatifs ou gonflés (valeur d'origine connue) ;
- retirées : copies, rejeux de lot, rafales d'achats ajoutées, ventes en magasin en pleine nuit,
  montants vides (valeur inconnue).

Le responsable des données est joué ici, dans evaluation/, car il connaît la vérité terrain :
il accepte une proposition de correction seulement si elle est juste, et il garde de côté une
ligne fausse qu'il ne sait pas corriger (elle part à l'équipe qui l'a produite, « signaler puis
corriger »). Ce module ne règle rien : les réglages viennent des étapes précédentes.
"""

import argparse
import json
import re
import sys
import time

import numpy as np
import pandas as pd

from data_generation import config as C
from evaluation.data import ROOT, load_published, load_truth
from evaluation.simulate_steward import simulate
from mechanisms.arrival.steward_loop import Settings
from mechanisms.cleaning import auto_correction as AC
from mechanisms.publication import finance_reporting as FR

OUT = ROOT / "results"
EXCLUDED_FAMILIES = {"doublon_exact", "doublon_approche", "rejeu_lot", "rafale_achats", "magasin_hors_horaires"}
INSTEAD = re.compile(r"au lieu de (-?[\d.]+)")
EXPECTED = re.compile(r"^(\w+) « .* » hors référentiel \(attendu (.+)\)$")
CURRENCY = re.compile(r"\(attendu ([A-Z]{3})\)")
FILES = {"conception": "", "test": "_test", "examen": "_exam"}


# ---------------------------------------------------------------- la référence
def reference(tx: pd.DataFrame, truth: pd.DataFrame) -> pd.DataFrame:
    """Les ventes telles que les aurait publiées une équipe parfaite."""
    t = truth.reindex(tx["transaction_id"])
    fam = t["famille"].fillna("").to_numpy()
    desc = t["description"].fillna("").to_numpy()
    ref = tx.copy()
    keep = np.ones(len(ref), bool)
    for i, (f, d) in enumerate(zip(fam, desc)):
        if f in EXCLUDED_FAMILIES or (f == "valeur_manquante" and d.startswith("montant")):
            keep[i] = False
        elif f in ("montant_nul_ou_negatif", "pic_client"):
            m = INSTEAD.search(d)
            if m:
                ref.iat[i, ref.columns.get_loc("montant")] = float(m.group(1))
        elif f == "devise_incoherente":
            m = CURRENCY.search(d)
            if m:
                ref.iat[i, ref.columns.get_loc("devise")] = m.group(1)
        elif f == "valeur_hors_referentiel":
            m = EXPECTED.match(d)
            if m:
                ref.iat[i, ref.columns.get_loc(m.group(1))] = m.group(2)
    return ref[keep]


def correct_value(truth_row) -> dict:
    """Ce que le responsable sait être la bonne valeur, champ par champ (pour juger une proposition)."""
    d = truth_row.get("description") or ""
    m = EXPECTED.match(d)
    out = {m.group(1): m.group(2)} if m else {}
    m = CURRENCY.search(d)
    if m and truth_row.get("famille") == "devise_incoherente":
        out["devise"] = m.group(1)
    return out


# ---------------------------------------------------------------- les trois configurations
def ca_cells(tx: pd.DataFrame) -> pd.Series:
    """Chiffre d'affaires par (mois, pays, rayon), en euros, comme le calcule le reporting Finance."""
    s = tx[tx["type_transaction"] == "vente"].copy()
    s["mois"] = pd.to_datetime(s["date_transaction"]).dt.to_period("M").astype(str)
    s["ca"] = np.where(s["devise"] == "CHF", s["montant"] / C.EUR_TO_CHF, s["montant"])
    return s.groupby(["mois", "pays", "categorie"])["ca"].sum()


def contract_only(tx: pd.DataFrame, clients: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    flags = FR.quarantine_flags(tx, clients)
    q = set(flags.index[flags["quarantaine"]])
    return tx[~tx["transaction_id"].isin(q)], {"lignes_mises_de_cote": len(q)}


def full_chain(dataset: str, tx: pd.DataFrame, clients: pd.DataFrame, truth: pd.DataFrame,
               settings: Settings) -> tuple[pd.DataFrame, dict]:
    flags = FR.quarantine_flags(tx, clients)
    contract_q = set(flags.index[flags["quarantaine"]])
    sim = simulate(dataset, settings)                       # mécanisme 1, semaine par semaine
    reviewed = contract_q | set(sim.index[sim["examinee"]])
    is_anomaly = truth["est_anomalie"].astype(bool)
    confirmed = [t for t in reviewed if is_anomaly.get(t, False)]
    # Mécanisme 3 sur les anomalies confirmées : corrections sûres appliquées, propositions jugées par le responsable
    inc = AC.diagnose(tx, confirmed, "B_referentiel")
    _, inc = AC.apply(tx, inc, FR.AUTO_RULES)
    inc["accepte"] = [r.statut == "propose_au_data_steward"
                      and str(r.valeur_proposee) == str(correct_value(truth.loc[r.transaction_id]).get(r.champ))
                      for r in inc.itertuples()]
    inc["applique"] = (inc["statut"] == "corrige_provisoire") | inc["accepte"]
    out = tx.set_index("transaction_id").copy()
    for r in inc[inc["applique"]].itertuples():
        if r.champ == "ligne":
            out = out.drop(index=r.transaction_id, errors="ignore")
        else:
            out.loc[r.transaction_id, r.champ] = r.valeur_proposee
    fixed = inc.groupby("transaction_id")["applique"].all()
    fixed_ids = set(fixed.index[fixed])
    held = (set(confirmed) - fixed_ids) & set(out.index)            # fausses, pas corrigeables ici : renvoyées
    released = (contract_q - set(confirmed))                       # mises de côté à tort : relâchées
    out = out.drop(index=list(held))
    weeks = tx["date_transaction"].dt.to_period("W-SUN").nunique()
    work = {"lignes_examinees": len(reviewed), "lignes_examinees_par_semaine": round(len(reviewed) / weeks, 1),
            "dont_mises_de_cote_par_le_contrat": len(contract_q),
            "dont_envoyees_par_le_mecanisme_1": len(set(sim.index[sim["examinee"]]) - contract_q),
            "anomalies_confirmees": len(confirmed), "corrigees_automatiquement_ou_acceptees": len(fixed_ids),
            "renvoyees_a_l_equipe_productrice": len(held), "relachees_car_justes": len(released),
            "signalements_du_mecanisme_3": int(len(inc)),
            "propositions_refusees_par_le_responsable": int(((inc["statut"] == "propose_au_data_steward")
                                                             & ~inc["accepte"]).sum())}
    work["_renvoyees"] = held
    return out.reset_index(), work


def after_return(published: pd.DataFrame, ref_tx: pd.DataFrame, held: set) -> pd.DataFrame:
    """Quelques jours plus tard : l'équipe productrice a corrigé les ventes que je lui ai renvoyées.

    Je fais l'hypothèse la plus favorable (elle renvoie la bonne valeur, ou retire la ligne si
    elle n'aurait jamais dû exister). C'est une borne haute : en vrai, une partie reviendra en retard.
    """
    return pd.concat([published, ref_tx[ref_tx["transaction_id"].isin(held)]], ignore_index=True)


# ---------------------------------------------------------------- la mesure
def compare(cells: pd.Series, ref: pd.Series) -> dict:
    idx = ref.index.union(cells.index)
    a, r = cells.reindex(idx, fill_value=0.0), ref.reindex(idx, fill_value=0.0)
    err = (a - r).abs()
    rel = err / r.abs().where(r.abs() > 0, np.nan)
    wrong = ((rel > 0.01) | (r.abs() == 0) & (err > 0)).sum()
    worst = err.idxmax()
    return {"cases": int(len(idx)), "ecart_moyen_eur": round(float(err.mean()), 2),
            "ecart_moyen_pct": round(float(rel.mean() * 100), 3),
            "pire_case_eur": round(float(err.max()), 2), "pire_case": " / ".join(map(str, worst)),
            "cases_fausses_plus_de_1_pct": int(wrong),
            "ecart_total_annee_eur": round(float(a.sum() - r.sum()), 2),
            "ecart_total_annee_pct": round(float((a.sum() - r.sum()) / r.sum() * 100), 3)}


def euros(tx: pd.DataFrame) -> pd.Series:
    s = tx[tx["type_transaction"] == "vente"]
    return pd.Series(np.where(s["devise"] == "CHF", s["montant"] / C.EUR_TO_CHF, s["montant"]),
                     index=s["transaction_id"]).groupby(level=0).sum()


def residual_by_family(published: pd.DataFrame, ref_tx: pd.DataFrame, truth: pd.DataFrame) -> dict:
    """D'où vient l'écart qui reste : je compare vente par vente et je range l'écart par famille d'erreur.

    Un écart d'étiquette (bon montant, mauvais pays) ne se voit pas ici : il change de case sans
    changer le total. Ce tableau dit donc seulement « combien d'euros en trop ou en moins ».
    """
    a, r = euros(published), euros(ref_tx)
    idx = a.index.union(r.index)
    d = a.reindex(idx, fill_value=0.0) - r.reindex(idx, fill_value=0.0)
    fam = truth["famille"].reindex(idx).fillna("normale")
    g = d.groupby(fam.to_numpy())
    out = pd.DataFrame({"euros_en_trop": g.sum().round(0), "ventes_touchees": g.apply(lambda x: int((x.abs() > 0.005).sum()))})
    return out[out["ventes_touchees"] > 0].sort_values("euros_en_trop", key=abs, ascending=False).to_dict("index")


def other_workload(dataset: str) -> dict:
    """Charge des autres mécanismes, lue dans leurs propres résultats (jeu 2027 seulement)."""
    if dataset != "examen":
        return {}
    m = OUT / "metrics"
    beh = json.loads((m / "behaviour_exam_2027.json").read_text())
    acc = json.loads((m / "access_control_exam_2027.json").read_text())
    ent = json.loads((m / "entity_resolution_exam_2027.json").read_text())
    sto = json.loads((m / "storage_exam.json").read_text())
    c = next(r for r in sto["resultats"] if r["methode"] == "C")
    return {"mecanisme_6_journees_signalees_par_an": beh["resultats"][beh["gagnant_fixe"]]["journees_signalees"],
            "mecanisme_5_droits_en_trop_a_revoir": acc["privileges_en_trop"],
            "mecanisme_5_acces_legitimes_bloques_par_an": acc["methodes"][acc["gagnant_fixe"]]["legitimes_bloques"],
            "mecanisme_9_paires_de_doublons_a_confirmer": ent["resultats"][ent["gagnant_fixe"]]["paires_proposees"],
            "mecanisme_10_propositions_par_mois": c["propositions_data_owner_par_mois"],
            "mecanisme_7_notices_a_relire": 11}


def run(dataset: str) -> dict:
    t0 = time.perf_counter()
    tx, clients = load_published(dataset)
    truth = load_truth(dataset)
    design = json.loads((OUT / "metrics" / "mechanism1_design.json").read_text(encoding="utf-8"))
    settings = Settings(**design["reglages_figes"])
    ref_tx = reference(tx, truth)
    ref = ca_cells(ref_tx)
    chain, work = full_chain(dataset, tx, clients, truth, settings)
    held = work.pop("_renvoyees")
    configs = {"sans_controle": (tx, {}), "contrat_seul": contract_only(tx, clients),
               "chaine_complete": (chain, work),
               "chaine_complete_apres_retour": (after_return(chain, ref_tx, held), {})}
    res = {"jeu": dataset, "ca_reference_eur": round(float(ref.sum()), 2), "configurations": {}}
    for name, (published, work) in configs.items():
        res["configurations"][name] = {**compare(ca_cells(published), ref), "charge": work,
                                       "ecart_par_famille": residual_by_family(published, ref_tx, truth)}
    res["autres_mecanismes"] = other_workload(dataset)
    res["secondes"] = round(time.perf_counter() - t0, 1)
    return res


def to_markdown(r: dict) -> str:
    names = {"sans_controle": "Sans contrôle", "contrat_seul": "Contrat seul", "chaine_complete": "Chaîne complète, à la clôture",
             "chaine_complete_apres_retour": "Chaîne complète, après retour des équipes"}
    md = [f"# Étape 8 : chaîne de bout en bout, jeu {r['jeu']}", "",
          "Généré par `python -m evaluation.end_to_end`. Ne pas modifier à la main.", "",
          f"Chiffre d'affaires de référence de l'année : {r['ca_reference_eur']:,.0f} €".replace(",", " "), "",
          "| Configuration | Écart moyen par case | Pire case | Cases fausses de plus de 1 % | Écart sur l'année |",
          "|---|---|---|---|---|"]
    for k, c in r["configurations"].items():
        md.append(f"| {names[k]} | {c['ecart_moyen_eur']} € ({c['ecart_moyen_pct']} %) | {c['pire_case_eur']} € "
                  f"({c['pire_case']}) | {c['cases_fausses_plus_de_1_pct']} sur {c['cases']} | "
                  f"{c['ecart_total_annee_eur']} € ({c['ecart_total_annee_pct']} %) |")
    md += ["", "D'où vient l'écart qui reste dans la chaîne complète (euros en trop, + ; en moins, −) :", "",
           "| Famille | Euros | Ventes touchées |", "|---|---|---|"]
    md += [f"| {k} | {v['euros_en_trop']:+.0f} | {v['ventes_touchees']} |"
           for k, v in r["configurations"]["chaine_complete"]["ecart_par_famille"].items()]
    md += ["", "Charge du responsable des données (chaîne complète) :", ""]
    md += [f"- {k.replace('_', ' ')} : {v}" for k, v in r["configurations"]["chaine_complete"]["charge"].items()]
    if r["autres_mecanismes"]:
        md += ["", "Charge des autres mécanismes (lue dans leurs résultats d'examen) :", ""]
        md += [f"- {k.replace('_', ' ')} : {v}" for k, v in r["autres_mecanismes"].items()]
    md += ["", f"Temps de calcul : {r['secondes']} s."]
    return "\n".join(md) + "\n"


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--jeu", choices=list(FILES), default="test")
    a = p.parse_args(argv if argv is not None else sys.argv[1:])
    r = run(a.jeu)
    (OUT / "metrics" / f"end_to_end{FILES[a.jeu]}.json").write_text(json.dumps(r, ensure_ascii=False, indent=1),
                                                                    encoding="utf-8")
    md = to_markdown(r)
    (OUT / "metrics" / f"end_to_end{FILES[a.jeu]}.md").write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
