"""Schémas d'architecture de l'étape 8 (PNG + draw.io modifiable), générés par evaluation/diagram.py.

Usage : `python -m evaluation.architecture_figures`
Écrit results/figures/architecture/18_chaine_bout_en_bout.png et .drawio.
"""

from evaluation.data import ROOT
from evaluation.diagram import Diagram

OUT = ROOT / "results" / "figures" / "architecture"
C = {"sources": ("#eeedea", "#8a8984"), "arrivee": ("#dce8f6", "#2a78d6"), "nettoyage": ("#fbe3d7", "#eb6834"),
     "publication": ("#d6f0e5", "#1baf7a"), "produits": ("#ffffff", "#0b0b0b"), "conso": ("#e6e2fa", "#6250d6"),
     "duree": ("#fbefd2", "#c98a00"), "finance": ("#eeedea", "#8a8984")}
HUMAN = "#b3261e"          # ce qui part vers un humain


def mech(d, key, title, what, human=None):
    fill, edge = C[key]
    lines = [(title, 9.5, True)] + [(w, 8.5, False) for w in what]
    if human:
        lines.append(("→ " + human, 8.5, True, HUMAN))
    return d.box(title, lines, fill="#ffffff", edge=edge)


def chain() -> Diagram:
    d = Diagram(title="Étape 8 : les dix mécanismes reliés, de l'arrivée des données au reporting Finance")
    g = {}
    fill = lambda k: dict(fill=C[k][0], edge=C[k][1])
    g["src"] = d.group("src", "Domaines producteurs", [
        d.box("ventes", [("Ventes", 9.5, True), ("transactions du jour", 8.5, False)], fill="#ffffff"),
        d.box("sc", [("Service client", 9.5, True), ("fiches clients, tickets", 8.5, False)], fill="#ffffff")],
        **fill("sources"))
    g["1"] = d.group("1", "1. À l'arrivée", [
        mech(d, "arrivee", "Méc. 1 · Anomalies des ventes",
             ["règles de l'expert + modèle appris des", "décisions du Data Steward + filet pour l'inconnu"],
             "Data Steward Ventes : quarantaine + 1 % des ventes"),
        mech(d, "arrivee", "Méc. 4 · Données personnelles",
             ["IBAN, n° de sécurité sociale, téléphone, e-mail,", "noms de l'annuaire : masqués dans les tickets"])],
        **fill("arrivee"))
    g["2"] = d.group("2", "2. Au nettoyage", [
        mech(d, "nettoyage", "Méc. 3 · Auto-correction",
             ["règles sûres (au moins 99 % justes) :", "correction provisoire, valeur d'origine gardée"],
             "Data Steward et domaine Ventes, avant décision"),
        mech(d, "nettoyage", "Méc. 9 · Doublons de clients",
             ["modèle probabiliste de Fellegi et Sunter", "sur les fiches clients"],
             "paires proposées au Data Steward Service client")],
        **fill("nettoyage"))
    g["3"] = d.group("3", "3. À la publication", [
        mech(d, "publication", "Contrat ODCS 1.1.0", ["règles de qualité : les lignes fautives", "partent en quarantaine"],
             "Data Steward Ventes"),
        mech(d, "publication", "Méc. 8 · Lignage", ["OpenLineage, colonne par colonne :", "origine d'un chiffre, impact d'un "
                                                     "changement,", "preuve de minimisation RGPD"]),
        mech(d, "publication", "Méc. 7 · Fiche de catalogue", ["Ministral 3 en local + vérificateur des faits"],
             "brouillon validé par le Data Steward")],
        **fill("publication"))
    g["prod"] = d.group("prod", "Produits publiés", [
        d.box("p1", [("ventes.transactions_validees", 8.5, True)]),
        d.box("p2", [("service_client.clients_finance", 8.5, True), ("sans nom, e-mail ni téléphone", 8, False)]),
        d.box("p3", [("service_client.tickets_masques", 8.5, True)]),
        d.box("p4", [("finance : CA mensuel, clients actifs,", 8.5, True), ("taux de remboursement", 8.5, True)])],
        fill="#ffffff", edge="#0b0b0b")
    g["4"] = d.group("4", "4. À la consommation", [
        mech(d, "conso", "Méc. 5 · Contrôle d'accès", ["droits lus dans les rôles du contrat,",
                                                       "privilèges en trop repérés"],
             "le propriétaire du produit ou le DPD décide"),
        mech(d, "conso", "Méc. 6 · Comportements d'accès", ["règles : hors heures, gros export,", "refus répétés"],
             "une journée signalée, un humain vérifie")],
        **fill("conso"))
    g["fin"] = d.group("fin", "Consommateurs", [
        d.box("finance", [("Finance", 9.5, True), ("contrôle de gestion,", 8.5, False), ("reporting mensuel", 8.5, False)],
              fill="#ffffff")], **fill("finance"))
    g["5"] = d.group("5", "5. Dans la durée (sur les produits publiés)", [
        mech(d, "duree", "Méc. 2 · Dérives", ["7 derniers jours comparés aux 28 précédents"],
             "signal précoce et alerte au Data Steward Ventes"),
        mech(d, "duree", "Méc. 10 · Stockage (FinOps)", ["chaud, tiède ou froid chaque mois,", "tarifs Scaleway réels"],
             "passages en froid validés par le Data Owner")],
        horizontal=True, **fill("duree"))

    # Disposition en « U » : ligne 1 de gauche à droite, ligne 2 de droite à gauche.
    GAP_X, GAP_Y = 0.55, 0.65
    row1 = [g["src"], g["1"], g["2"], g["3"]]
    row2 = {3: g["prod"], 2: g["4"], 1: g["fin"]}
    widths = [max(row1[c].w, row2[c].w if c in row2 else 0) for c in range(4)]
    xs = [sum(widths[:c]) + GAP_X * c for c in range(4)]
    h1 = max(it.h for it in row1)
    for c, it in enumerate(row1):
        d.place(it, xs[c], 0.0)
    y2 = h1 + GAP_Y
    for c, it in row2.items():
        d.place(it, xs[c] + (widths[c] - it.w if c == 3 else 0), y2)
    h2 = max(it.h for it in row2.values())
    d.place(g["5"], xs[3] + widths[3] - g["5"].w, y2 + h2 + GAP_Y)

    for a, b in zip(row1, row1[1:]):
        d.arrow(a, b)
    d.arrow(g["3"], g["prod"], label=" publie", side="v")
    d.arrow(g["prod"], g["4"], label="lecture")
    d.arrow(g["4"], g["fin"], label="accès accordé")
    d.arrow(g["5"], g["prod"], label=" surveille", side="v", dashed=True)
    legend = d.box("legende", [("Lecture du schéma", 9.5, True),
                               ("Flèche pleine : les données avancent.", 8.5, False),
                               ("Flèche en pointillés : surveillance.", 8.5, False),
                               ("En rouge : ce qui part vers un humain.", 8.5, True, HUMAN),
                               ("Aucun mécanisme ne supprime ni ne publie", 8.5, False),
                               ("seul une décision qui engage :", 8.5, False),
                               ("il propose, un humain décide.", 8.5, False)],
                   fill="#ffffff", edge="#8a8984", dashed=True)
    d.place(legend, 0.0, y2 + h2 + GAP_Y)
    return d


def deployment() -> Diagram:
    d = Diagram(title="Étape 8 : ce qui tourne où (déploiement du POC)")
    w = lambda t, *more, **kw: d.box(t, [(t, 9.5, True)] + [(m, 8.5, False) for m in more], fill="#ffffff", **kw)
    domains = d.group("dom", "Domaines producteurs", [
        w("Ventes", "dépose les transactions du jour"),
        w("Service client", "dépose clients et tickets")], fill=C["sources"][0], edge=C["sources"][1])
    pipe = w("Lanceur Python (pipeline/run_all.py)", "les dix mécanismes, étape par étape,",
             "une commande lance tout", edge="#2a78d6")
    pg = w("PostgreSQL", "décisions des Data Stewards, files d'attente,", "journal des corrections, résultats",
           edge="#6250d6")
    garage = w("Garage (stockage objet compatible S3)", "données brutes, produits publiés,",
               "événements OpenLineage ; classes chaud / froid", edge="#1baf7a")
    stack = d.group("compose", "Docker Compose (un PC ou un serveur)", [pipe, pg, garage],
                    fill="#f4f3f0", edge="#52514e")
    llm = w("llama.cpp + Ministral 3 8B", "sur le PC de l'auteur pendant le POC ;",
            "un conteneur de plus en production", "(méc. 7 : fiches de catalogue)", edge="#c98a00")
    humans = d.box("humains", [("Data Stewards, Data Owners, DPD", 9.5, True),
                               ("reçoivent les propositions, décident", 8.5, False),
                               ("(fichiers et tableaux de bord)", 8.5, False)], fill="#ffffff", edge=HUMAN)
    finance = d.group("fin", "Consommateurs", [w("Finance", "lit les produits publiés")],
                      fill=C["finance"][0], edge=C["finance"][1])
    alt = d.group("alt", "Alternatives et options (non déployées)", [
        w("Apache Airflow 3", "bon choix pour la production : chaque étape", "du lanceur deviendrait une tâche d'un DAG ;",
          "écarté pour le POC : lourd, trop de technologies", dashed=True, edge="#8a8984"),
        w("OpenMetadata (catalogue)", "optionnel : lignage et fiches déjà aux formats", "standard (OpenLineage, ODCS)",
          dashed=True, edge="#8a8984"),
        w("MinIO (prévu au départ)", "remplacé par Garage : version libre abandonnée,", "dépôt archivé le 25 avril 2026",
          dashed=True, edge="#8a8984")], fill="#ffffff", edge="#8a8984", horizontal=True)
    code = w("GitHub (liam237/datamesh-ai-governance)", "code, contrats ODCS, résultats et figures versionnés ;",
             "les tests tournent à chaque envoi", edge="#52514e")

    GX, GY = 1.35, 0.7
    d.place(domains, 0, 0.3)
    d.place(stack, domains.w + GX, 0)
    x3 = stack.x + stack.w + GX
    d.place(finance, x3, 0.3)
    d.place(humans, x3, finance.y + finance.h + GY)
    y2 = stack.y + stack.h + GY
    d.place(llm, stack.x + stack.w - llm.w, y2)
    code.measure()
    d.place(code, max(0.0, stack.x - code.w + 1.0), y2)          # la flèche « déploie » part de GitHub
    d.place(alt, 0, max(llm.y + llm.h, code.y + code.h) + GY)
    d.arrow(domains, stack, label="dépôt quotidien")
    d.arrow(stack, finance, label="produits publiés")
    d.arrow(stack, llm, label=" consignes du méc. 7 (HTTP local)", side="v", dashed=True)
    d.arrow(stack, humans, label="propositions")
    d.arrow(code, stack, label=" déploie", side="v", dashed=True)
    return d


def main() -> int:
    chain().save(OUT, "18_chaine_bout_en_bout")
    deployment().save(OUT, "19_deploiement")
    print(f"Schéma écrit dans {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
