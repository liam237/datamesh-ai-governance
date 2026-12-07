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
    d = Diagram(title="Comment mes dix mécanismes protègent les chiffres de la Finance, de l'arrivée des données à leur lecture")
    g = {}
    fill = lambda k: dict(fill=C[k][0], edge=C[k][1])
    g["src"] = d.group("src", "Les équipes qui produisent les données", [
        d.box("ventes", [("Les Ventes", 9.5, True), ("envoient les ventes de la journée", 8.5, False)], fill="#ffffff"),
        d.box("sc", [("Le Service client", 9.5, True), ("envoie la liste des clients", 8.5, False),
                     ("et leurs messages", 8.5, False)], fill="#ffffff")],
        **fill("sources"))
    g["1"] = d.group("1", "1. Quand les données arrivent", [
        mech(d, "arrivee", "Mécanisme 1 · Repérer les ventes bizarres",
             ["des règles + un programme qui apprend", "des décisions passées du responsable des données"],
             "le responsable des Ventes vérifie les cas douteux"),
        mech(d, "arrivee", "Mécanisme 4 · Cacher les informations personnelles",
             ["comptes bancaires, n° de sécurité sociale, téléphones,", "e-mails, noms : masqués dans les messages des clients"])],
        **fill("arrivee"))
    g["2"] = d.group("2", "2. Quand on les nettoie", [
        mech(d, "nettoyage", "Mécanisme 3 · Corriger les erreurs sûres",
             ["seulement les corrections justes au moins 99 fois sur 100 ;", "l'ancienne valeur est toujours gardée"],
             "le responsable des Ventes est prévenu avant de décider"),
        mech(d, "nettoyage", "Mécanisme 9 · Repérer les clients en double",
             ["une même personne enregistrée deux fois", "(faute de frappe, prénom abrégé…)"],
             "le responsable du Service client confirme")],
        **fill("nettoyage"))
    g["3"] = d.group("3", "3. Avant de les publier", [
        mech(d, "publication", "Le contrat entre les équipes", ["les règles que les données doivent respecter ;",
                                                                  "les lignes fautives sont mises de côté"],
             "le responsable des Ventes"),
        mech(d, "publication", "Mécanisme 8 · Garder la trace de chaque chiffre",
             ["d'où vient chaque nombre, ce qui change si une donnée", "change, et la preuve qu'aucune information",
              "personnelle n'arrive à la Finance"]),
        mech(d, "publication", "Mécanisme 7 · Écrire la notice de chaque tableau",
             ["une petite IA française, sur mon ordinateur,", "+ un vérificateur qui chasse les inventions"],
             "le responsable relit avant publication")],
        **fill("publication"))
    g["prod"] = d.group("prod", "Les données publiées (prêtes à l'emploi)", [
        d.box("p1", [("les ventes vérifiées", 8.5, True)]),
        d.box("p2", [("les clients, sans nom, e-mail ni téléphone", 8.5, True)]),
        d.box("p3", [("les messages clients, informations personnelles cachées", 8.5, True)]),
        d.box("p4", [("les chiffres de la Finance : ventes du mois,", 8.5, True),
                     ("clients actifs, remboursements", 8.5, True)])],
        fill="#ffffff", edge="#0b0b0b")
    g["4"] = d.group("4", "4. Quand quelqu'un les lit", [
        mech(d, "conso", "Mécanisme 5 · Vérifier qui a le droit de lire",
             ["les droits viennent du contrat ;", "repère les personnes qui ont trop de droits"],
             "le propriétaire de la donnée ou le délégué RGPD décide"),
        mech(d, "conso", "Mécanisme 6 · Repérer les comportements inhabituels",
             ["lecture en pleine nuit, très gros téléchargement,", "accès refusés à répétition"],
             "une personne vérifie la journée signalée")],
        **fill("conso"))
    g["fin"] = d.group("fin", "Ceux qui utilisent les données", [
        d.box("finance", [("La Finance", 9.5, True), ("suit les chiffres", 8.5, False), ("de l'entreprise chaque mois", 8.5, False)],
              fill="#ffffff")], **fill("finance"))
    g["5"] = d.group("5", "5. Dans le temps (surveillance des données publiées)", [
        mech(d, "duree", "Mécanisme 2 · Repérer les changements anormaux",
             ["compare la dernière semaine", "aux quatre semaines d'avant"],
             "le responsable des Ventes est alerté tôt"),
        mech(d, "duree", "Mécanisme 10 · Ranger les données pour payer moins",
             ["souvent lues : rangement rapide mais cher ;", "rarement lues : rangement lent mais pas cher"],
             "le propriétaire valide avant tout rangement « lent »")],
        horizontal=True, **fill("duree"))

    # Disposition en « U » : ligne 1 de gauche à droite, ligne 2 de droite à gauche.
    GAP_X, GAP_Y = 1.0, 0.65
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
    d.arrow(g["3"], g["prod"], label=" publication", side="v")
    d.arrow(g["prod"], g["4"], label="lecture")
    d.arrow(g["4"], g["fin"], label="accès accordé")
    d.arrow(g["5"], g["prod"], label=" surveillance", side="v", dashed=True)
    legend = d.box("legende", [("Comment lire ce schéma", 9.5, True),
                               ("Flèche pleine : les données avancent.", 8.5, False),
                               ("Flèche en pointillés : on surveille.", 8.5, False),
                               ("En rouge : la personne qui décide.", 8.5, True, HUMAN),
                               ("La machine ne supprime rien et ne prend", 8.5, False),
                               ("aucune décision importante toute seule :", 8.5, False),
                               ("elle propose, une personne décide.", 8.5, False)],
                   fill="#ffffff", edge="#8a8984", dashed=True)
    d.place(legend, 0.0, y2 + h2 + GAP_Y)
    return d


def deployment() -> Diagram:
    d = Diagram(title="Ce qui tourne où : les outils de mon prototype")
    w = lambda t, *more, **kw: d.box(t, [(t, 9.5, True)] + [(m, 8.5, False) for m in more], fill="#ffffff", **kw)
    domains = d.group("dom", "Les équipes qui produisent les données", [
        w("Les Ventes", "déposent les ventes de la journée"),
        w("Le Service client", "dépose la liste des clients et leurs messages")],
        fill=C["sources"][0], edge=C["sources"][1])
    pipe = w("Mon programme principal (en Python)", "lance les dix mécanismes dans l'ordre :",
             "une seule commande suffit", edge="#2a78d6")
    pg = w("La base de données (PostgreSQL)", "garde les décisions des responsables,",
           "les cas à vérifier et l'historique des corrections", edge="#6250d6")
    garage = w("L'entrepôt de fichiers (Garage)", "garde les données reçues, les données publiées",
               "et leurs traces ; rangement rapide ou lent", edge="#1baf7a")
    stack = d.group("compose", "Une boîte qui démarre tout d'un coup (Docker Compose)", [pipe, pg, garage],
                    fill="#f4f3f0", edge="#52514e")
    llm = w("La petite IA qui écrit les notices", "(Ministral 3, lancée par llama.cpp)",
            "sur mon ordinateur pendant le prototype ;", "dans la boîte en entreprise", edge="#c98a00")
    humans = d.box("humains", [("Les responsables des données", 9.5, True),
                               ("reçoivent les propositions", 8.5, False),
                               ("et décident", 8.5, False)], fill="#ffffff", edge=HUMAN)
    finance = d.group("fin", "Ceux qui utilisent les données", [w("La Finance", "lit les données publiées")],
                      fill=C["finance"][0], edge=C["finance"][1])
    alt = d.group("alt", "D'autres outils possibles (pas utilisés dans mon prototype)", [
        w("Un chef d'orchestre plus complet (Apache Airflow)", "très utilisé en entreprise, un bon choix pour",
          "la suite ; trop lourd pour mon prototype :", "j'ai préféré garder peu d'outils", dashed=True, edge="#8a8984"),
        w("Un catalogue en ligne des données (OpenMetadata)", "pas indispensable : mes notices",
          "et mes traces existent déjà", dashed=True, edge="#8a8984"),
        w("L'entrepôt prévu au départ (MinIO)", "abandonné par ses créateurs en 2026,",
          "remplacé par Garage", dashed=True, edge="#8a8984")], fill="#ffffff", edge="#8a8984", horizontal=True)
    code = w("Mon dépôt en ligne (GitHub)", "tout mon travail y est rangé et daté ;",
             "les vérifications se relancent à chaque envoi", edge="#52514e")

    GX, GY = 1.35, 0.7
    d.place(domains, 0, 0.3)
    d.place(stack, domains.w + GX, 0)
    x3 = stack.x + stack.w + GX
    d.place(finance, x3, 0.3)
    d.place(humans, x3, finance.y + finance.h + GY)
    y2 = stack.y + stack.h + GY
    d.place(llm, stack.x + stack.w - llm.w, y2)
    d.place(code, max(0.0, stack.x - code.w + 1.0), y2)          # la flèche « déploie » part de GitHub
    d.place(alt, 0, max(llm.y + llm.h, code.y + code.h) + GY)
    d.arrow(domains, stack, label="chaque jour")
    d.arrow(stack, finance, label="données publiées")
    d.arrow(stack, llm, label=" demandes de notices", side="v", dashed=True)
    d.arrow(stack, humans, label="propositions")
    d.arrow(code, stack, label=" installe", side="v", dashed=True)
    return d


def main() -> int:
    chain().save(OUT, "18_chaine_bout_en_bout")
    deployment().save(OUT, "19_deploiement")
    print(f"Schéma écrit dans {OUT.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
