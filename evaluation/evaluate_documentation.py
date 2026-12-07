"""Mécanisme 7 : préparer les consignes, puis évaluer les fiches rédigées par A, B et C.

Déroulé (protocole du 07/12/2026, journal étape 7c) :

1. `python -m evaluation.evaluate_documentation preparer --jeu conception --essai 2`
   écrit results/documentation/<jeu>/consignes.jsonl (une consigne par table) et
   fiches.json (les fiches de faits) ;
2. sur le PC de William : `python tools/appeler_mistral.py results/documentation/<jeu>/consignes.jsonl`
   écrit reponses.jsonl à côté (deux appels par consigne, pour la reproductibilité) ;
3. `python -m evaluation.evaluate_documentation evaluer --jeu conception`
   calcule les mesures automatiques et écrit la grille de relecture à l'aveugle
   (relecture_a_l_aveugle.xlsx) et sa clé (cle_relecture.json, à ne PAS ouvrir avant
   d'avoir noté).

Jeux : conception, test, examen (les produits du lignage), et online_retail (une vraie
table, Online Retail II, que personne n'a décrite).
"""

import argparse
import json
import random
import sys
from pathlib import Path

import pandas as pd

from evaluation.data import DATASETS, ROOT, load_published
from evaluation.demonstrate_lineage import PII, SOURCES, build_events
from mechanisms.publication import documentation as D
from mechanisms.publication import finance_reporting as FR

OUT = ROOT / "results" / "documentation"
ORDER = ["ventes.transactions", "service_client.clients_interne", "service_client.tickets",
         "ventes.transactions_validees", "ventes.lignes_ecartees", "ventes.journal_corrections",
         "service_client.clients_finance", "service_client.tickets_masques",
         "finance.ca_mensuel", "finance.clients_actifs", "finance.taux_remboursement"]
STEWARD = {"ventes.lignes_ecartees", "ventes.journal_corrections"}
FINANCE = {"service_client.clients_finance", "service_client.tickets_masques", *FR.REPORTING_SQL,
           "ventes.transactions_validees"}
ONLINE_RETAIL = ROOT / "data_external" / "online_retail_ii" / "online_retail_II.csv.gz"
SEED = 7                                       # tirage des colonnes relues et du mélange A/B/C


def catalogue(jeu: str) -> tuple[dict, set, set]:
    """Renvoie ({table: fiche}, noms de colonnes connus, valeurs à ne jamais recopier)."""
    if jeu == "online_retail":
        df = pd.read_csv(ONLINE_RETAIL, dtype={"Invoice": str, "StockCode": str})
        df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
        sheet = D.fact_sheet("online_retail.lignes_factures", df, personal=("Customer ID",),
                             step="Export du système de facturation d'un commerce en ligne britannique "
                                  "(cadeaux), décembre 2009 à décembre 2011.")
        secrets = {str(int(x)) for x in df["Customer ID"].dropna().unique()}
        return {sheet["table"]: sheet}, set(df.columns), secrets
    tx, clients = load_published(jeu)
    tickets = pd.read_csv(ROOT / DATASETS[jeu] / "service_client" / "tickets.csv")
    tables = FR.build(tx, clients, tickets)
    sources = {"ventes.transactions": tx, "service_client.clients_interne": clients,
               "service_client.tickets": tickets}
    frames = {**sources, **{k: v for k, v in tables.items() if k in ORDER}}
    events = build_events(tables, sources)
    origin, masked, step_of = {}, {}, {}
    steps = {s.job: s for s in FR.steps()}
    for ev in events:
        for o in ev["outputs"]:
            step_of[o["name"]] = steps[ev["job"]["name"]].description
            for col, f in o["facets"]["columnLineage"]["fields"].items():
                direct = [i for i in f["inputFields"] if i["transformations"][0]["type"] == "DIRECT"]
                origin.setdefault(o["name"], {})[col] = sorted({f"{i['name']}.{i['field']}" for i in direct
                                                               if i["field"] != "*"})
                if any(i["transformations"][0].get("masking") for i in direct):
                    masked.setdefault(o["name"], set()).add(col)
    sheets = {}
    for name in ORDER:
        readers = ("le Data Steward Ventes" if name in STEWARD else
                   "la Finance (rôle finance_analyste du contrat)" if name in FINANCE else
                   "le domaine producteur" if name in SOURCES else "")
        sheets[name] = D.fact_sheet(name, frames[name], step=step_of.get(name, ""), personal=tuple(PII.get(name, [])),
                                    origins=origin.get(name, {}), masked=tuple(masked.get(name, ())), readers=readers)
    known = {c for df in frames.values() for c in df.columns}
    secrets = set()
    for name, cols in PII.items():
        for c in cols:
            if c != "commentaire":
                secrets |= set(frames[name][c].dropna().astype(str))
    for name, col in [("ventes.transactions", "transaction_id"), ("service_client.tickets", "ticket_id")]:
        secrets |= set(frames[name][col].dropna().astype(str))
    return sheets, known, {s for s in secrets if len(s) >= 4}


def folder_of(jeu: str, essai: int | None) -> Path:
    """Un dossier par essai sur le jeu de conception (mise au point de la consigne), un seul à l'examen."""
    return OUT / jeu / f"essai_{essai}" if essai else OUT / jeu


def prepare(jeu: str, essai: int | None = None) -> Path:
    sheets, _, _ = catalogue(jeu)
    folder = folder_of(jeu, essai)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "fiches.json").write_text(json.dumps(sheets, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(folder / "consignes.jsonl", "w", encoding="utf-8") as f:
        for name, sheet in sheets.items():
            f.write(json.dumps(D.request(sheet, name), ensure_ascii=False) + "\n")
    print(f"{len(sheets)} consignes écrites dans {(folder / 'consignes.jsonl').relative_to(ROOT)}")
    return folder


def read_answers(folder: Path) -> dict:
    """{table: [réponse appel 1, réponse appel 2]} avec contenu, jetons et durée."""
    answers = {}
    for line in (folder / "reponses.jsonl").read_text(encoding="utf-8").splitlines():
        r = json.loads(line)
        answers.setdefault(r["id"], []).append(r)
    return answers


def evaluate(jeu: str, essai: int | None = None) -> dict:
    folder = folder_of(jeu, essai)
    _, known, secrets = catalogue(jeu)
    # On juge le texte contre la fiche RÉELLEMENT envoyée au modèle, pas contre une fiche recalculée.
    sheets = json.loads((folder / "fiches.json").read_text(encoding="utf-8"))
    answers = read_answers(folder)
    docs, rows = {}, []
    for name, sheet in sheets.items():
        calls = answers.get(name, [])
        b = D.parse(calls[0]["contenu"] if calls else "", sheet)
        docs[name] = {"A": D.template(sheet), "B": b, "C": D.review(b, sheet, known)}
        for m, doc in docs[name].items():
            rep = D.check(doc, sheet, known)
            rows.append({"table": name, "methode": m, **{k: rep[k] for k in
                         ("faits", "faits_absents", "couverture", "mots_table", "longueur_table_ok")},
                         "colonnes_trop_longues": len(rep["colonnes_trop_longues"]), "jargon": len(rep["jargon"]),
                         "fuites": len(D.leaks(doc, secrets)),
                         "a_valider": len(doc.get("a_valider_par_le_data_steward", [])),
                         "exemples_absents": " | ".join(rep["exemples_absents"][:5])})
        if len(calls) >= 2:
            rows[-2]["reproductible"] = calls[0]["contenu"] == calls[1]["contenu"]
        if calls:
            rows[-2]["secondes"] = calls[0].get("secondes")
            rows[-2]["jetons"] = (calls[0].get("jetons_entree", 0) or 0) + (calls[0].get("jetons_sortie", 0) or 0)
    res = pd.DataFrame(rows)
    by = res.groupby("methode").agg(faits=("faits", "sum"), faits_absents=("faits_absents", "sum"),
                                    couverture=("couverture", "mean"), longueur_ok=("longueur_table_ok", "mean"),
                                    colonnes_trop_longues=("colonnes_trop_longues", "sum"), jargon=("jargon", "sum"),
                                    fuites=("fuites", "sum"), a_valider=("a_valider", "sum"))
    by["taux_invention"] = by["faits_absents"] / by["faits"].clip(lower=1)
    summary = {"jeu": jeu, "essai": essai, "tables": len(sheets), "par_methode": by.round(4).reset_index().to_dict("records")}
    b_rows = res[res.methode == "B"]
    if "reproductible" in b_rows:
        summary["reproductibilite_B"] = float(b_rows["reproductible"].mean())
    if "secondes" in b_rows:
        summary["secondes_par_table_B"] = round(float(b_rows["secondes"].mean()), 2)
        summary["jetons_total_B"] = int(b_rows["jetons"].sum())
    res.to_csv(folder / "mesures_par_table.csv", index=False)
    (folder / "fiches_redigees.json").write_text(json.dumps(docs, ensure_ascii=False, indent=1), encoding="utf-8")
    (folder / "mesures.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return summary


def review_exam() -> Path:
    """Une seule grille pour l'examen : jeu 2027 + Online Retail II. La clé est écrite HORS du dépôt
    (KEY), et n'y entre qu'une fois les notes rendues, pour que l'aveugle soit réel."""
    docs, sheets = {}, {}
    for jeu in ("examen", "online_retail"):
        f = OUT / jeu
        docs |= json.loads((f / "fiches_redigees.json").read_text(encoding="utf-8"))
        sheets |= json.loads((f / "fiches.json").read_text(encoding="utf-8"))
    folder = OUT / "relecture"
    folder.mkdir(parents=True, exist_ok=True)
    blind_review(docs, sheets, folder, key_path=KEY)
    return folder / "relecture_a_l_aveugle.xlsx"


KEY = ROOT.parent / "cle_relecture_mecanisme7.json"        # hors du dépôt jusqu'à la relecture


def blind_review(docs: dict, sheets: dict, folder: Path, key_path: Path | None = None) -> None:
    """Grille Excel : pour chaque table, sa description et 3 colonnes au hasard, par A, B, C mélangés."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.worksheet.datavalidation import DataValidation

    rng = random.Random(SEED)
    wb = Workbook()
    ws = wb.active
    ws.title = "Relecture"
    head = ["N°", "Table", "Élément", "Texte", "Exactitude (1-5)", "Clarté (1-5)", "Utilité (1-5)", "Remarque"]
    ws.append(["Notez chaque texte de 1 (mauvais) à 5 (excellent) dans les cellules jaunes. "
               "Critères et exemple : onglet « Mode d'emploi ». Fiches de faits : onglet « Fiches »."])
    ws.append(head)
    key, n = {}, 0
    for name, by_method in docs.items():
        cols = list(sheets[name]["colonnes"])
        items = ["__table__"] + rng.sample(cols, min(3, len(cols)))
        for item in items:
            texts = {}                                  # texte -> méthodes qui l'ont écrit (B et C souvent identiques)
            for m, d in by_method.items():
                t = d["table"] if item == "__table__" else d["colonnes"][item]
                texts.setdefault(t, []).append(m)
            order = list(texts)
            rng.shuffle(order)
            for text in order:
                n += 1
                ws.append([n, name, "description de la table" if item == "__table__" else f"colonne {item}", text])
                key[n] = texts[text]
    yellow = PatternFill("solid", fgColor="FFF2CC")
    dv = DataValidation(type="whole", operator="between", formula1="1", formula2="5", allow_blank=True)
    ws.add_data_validation(dv)
    for row in ws.iter_rows(min_row=3, max_row=ws.max_row):
        for c in row[4:7]:
            c.fill = yellow
            dv.add(c)
        row[3].alignment = Alignment(wrap_text=True, vertical="top")
    for c in ws[2]:
        c.font = Font(bold=True)
    for col, w in zip("ABCDEFGH", [5, 30, 26, 80, 12, 12, 12, 30]):
        ws.column_dimensions[col].width = w
    ws.freeze_panes = "A3"
    guide = wb.create_sheet("Mode d'emploi", 0)
    for row in [
        ["Relecture à l'aveugle du mécanisme 7 (documentation par modèle de langage)"],
        [],
        ["Chaque ligne de l'onglet Relecture est un texte de catalogue. Vous ne savez pas qui l'a écrit : "
         "des phrases toutes faites, le modèle seul, ou le modèle vérifié. C'est voulu."],
        ["Notez chaque texte de 1 à 5 dans les trois cellules jaunes, sans revenir sur une note pour "
         "« équilibrer ». Les textes d'un même élément sont côte à côte : comparez-les."],
        [],
        ["Critère", "1", "3", "5"],
        ["Exactitude : ce qui est dit est-il vrai d'après la fiche (onglet Fiches) ?",
         "une erreur qui tromperait le lecteur", "une approximation sans conséquence", "tout est vrai"],
        ["Clarté : un contrôleur de gestion comprend-il du premier coup ?",
         "incompréhensible ou jargon", "compréhensible avec effort", "limpide"],
        ["Utilité : le texte aide-t-il à savoir à quoi sert la donnée et comment l'utiliser ?",
         "n'apprend rien", "utile mais incomplet", "exactement ce qu'il faut savoir"],
        [],
        ["Exemple : « Texte. 0,1 % de valeurs vides. » pour une colonne client_id serait noté par exemple "
         "Exactitude 5, Clarté 3, Utilité 1 : c'est vrai, mais cela ne dit pas ce qu'est la colonne."],
        [],
        ["La clé (qui a écrit quoi) n'est pas dans ce fichier. Elle sera ajoutée au dépôt une fois les notes rendues."],
    ]:
        guide.append(row)
    guide.column_dimensions["A"].width = 70
    for col in "BCD":
        guide.column_dimensions[col].width = 32
    for r in guide.iter_rows():
        for c in r:
            c.alignment = Alignment(wrap_text=True, vertical="top")
    guide["A1"].font = Font(bold=True, size=13)
    fs = wb.create_sheet("Fiches")
    fs.append(["Table", "Fiche de faits (ce que le modèle avait le droit de savoir)"])
    for name, sheet in sheets.items():
        fs.append([name, json.dumps(sheet, ensure_ascii=False, indent=1)])
        fs.cell(fs.max_row, 2).alignment = Alignment(wrap_text=True, vertical="top")
    fs.column_dimensions["A"].width = 32
    fs.column_dimensions["B"].width = 120
    for c in wb.worksheets:
        for row in c.iter_rows():
            for cell in row:
                cell.font = Font(name="Arial", bold=cell.font.bold)
    wb.save(folder / "relecture_a_l_aveugle.xlsx")
    (key_path or folder / "cle_relecture.json").write_text(json.dumps(key, indent=0), encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["preparer", "evaluer", "relecture"])
    p.add_argument("--jeu", choices=[*DATASETS, "online_retail"], default="conception")
    p.add_argument("--essai", type=int, default=None, help="numéro d'essai (jeu de conception seulement)")
    a = p.parse_args(argv if argv is not None else sys.argv[1:])
    if a.action == "relecture":
        print(review_exam())
    else:
        prepare(a.jeu, a.essai) if a.action == "preparer" else evaluate(a.jeu, a.essai)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
