"""Schémas des annexes du mémoire, redessinés sobrement (PNG + draw.io modifiable).

Usage : `python -m evaluation.memoire_figures`
Écrit results/figures/memoire/fig01 … fig09 (.png et .drawio). Pas d'icônes ni de décor :
seulement des cadres taillés sur leur texte, des flèches et la source.
"""

from evaluation.data import ROOT
from evaluation.diagram import Diagram

OUT = ROOT / "results" / "figures" / "memoire"
GREY, INK = "#8a8984", "#52514e"
BLUE, GREEN, YELLOW, PURPLE, RED, ORANGE = (("#dce8f6", "#2a78d6"), ("#d6f0e5", "#1baf7a"), ("#fbefd2", "#c98a00"),
                                            ("#e6e2fa", "#6250d6"), ("#f9dcdc", "#b3261e"), ("#fbe3d7", "#eb6834"))


def box(d, id, title, lines=(), col=None, size=9.5):
    fill, edge = col or ("#ffffff", INK)
    return d.box(id, [(title, size, True)] + [(l, 8.5, False) for l in lines], fill=fill, edge=edge)


def source(d, text, y):
    d.note("Source : " + text, 0, y, size=8, color=GREY)


def fig1() -> Diagram:
    d = Diagram()
    cols = [("1. Data Warehouse", "de 1990 à 2010", BLUE, ["Schéma à l'écriture", "Inmon (descendant), Kimball (ascendant)", "",
             "Atouts : cohérence, auditabilité", "Limites : rigidité, coût d'évolution"]),
            ("2. Data Lake", "de 2010 à 2018", GREEN, ["Schéma à la lecture", "Dixon (2010), cloud et big data", "",
             "Atouts : flexibilité, volume", "Limites : marécage de données, pas de gouvernance"]),
            ("3. Architectures hybrides", "de 2018 à 2024", YELLOW, ["Lakehouse (Armbrust, 2021), Data Hub,", "Data Fabric, Modern Data Stack", "",
             "Atouts : compromis technique", "Limites : souvent monolithique, gouvernance secondaire"]),
            ("4. Data Mesh", "depuis 2019", PURPLE, ["Dehghani (2019, 2022), quatre principes :", "1. propriété par domaine", "2. la donnée comme produit",
             "3. plateforme en libre-service", "4. gouvernance fédérée computationnelle", "", "Atouts : passage à l'échelle, gouvernance dans le code"])]
    boxes = [box(d, f"c{i}", t, lines, col) for i, (t, _, col, lines) in enumerate(cols)]
    w = max(b.w for b in boxes)
    h1, h2 = max(boxes[0].h, boxes[1].h), max(boxes[2].h, boxes[3].h)
    pos = [(0, 0, h1), (w + 0.7, 0, h1), (0, h1 + 0.75, h2), (w + 0.7, h1 + 0.75, h2)]
    for i, (b, (x, y, h)) in enumerate(zip(boxes, pos)):
        b.w, b.h = w, h
        d.place(b, x, y)
        d.note(cols[i][1], x + 0.1, y + h + 0.08, size=8.5, color=INK)
    d.arrow(boxes[0], boxes[1]); d.arrow(boxes[2], boxes[3])
    y = pos[3][1] + h2 + 0.45
    d.note("Lecture de 1 à 4 : de la centralisation maximale à la décentralisation organisée", 0, y, size=8.5, color=INK)
    source(d, "élaboration personnelle d'après Inmon (2005), Kimball (2013), Dixon (2010), Armbrust et al. (2021), Dehghani (2019, 2022)", y + 0.3)
    return d


def fig2() -> Diagram:
    d = Diagram()
    p = [("Data Product Owner", "pilote la valeur métier du produit de données",
          ["Attentes : autonomie et rapidité, feuille de route", "du produit, mesure de la satisfaction"],
          "plateforme en libre-service et contrôles automatisés", "une gouvernance perçue comme bureaucratique"),
         ("Data Steward fédéré", "garantit la qualité et la conformité du domaine",
          ["Attentes : cohérence des définitions, documentation", "à jour, conformité RGPD et AI Act"],
          "détection d'anomalies et repérage des données personnelles", "trop de tables à surveiller à la main"),
         ("Data Consumer", "utilise les données pour décider et modéliser",
          ["Attentes : confiance dans la qualité,", "documentation lisible, accès rapide"],
          "catalogue consultable et contrats lisibles", "données mal documentées, sens ambigu")]
    bs = []
    for i, (t, role, att, need, frus) in enumerate(p):
        bs.append(d.box(f"p{i}", [(t, 10, True), (role, 8.5, False), ("", 4, False)] + [(a, 8.5, False) for a in att]
                        + [("", 4, False), ("Besoin clé : " + need, 8.5, False), ("Frustration : " + frus, 8.5, False)],
                        fill=PURPLE[0], edge=PURPLE[1]))
    w = max(b.w for b in bs); y = 0.0
    for b in bs:
        b.w = w; d.place(b, 0, y); y += b.h + 0.55
    d.arrow(bs[0], bs[1], label=" publie pour", side="v"); d.arrow(bs[1], bs[2], label=" contrôle pour", side="v")
    source(d, "élaboration personnelle d'après Dehghani (2022) et l'enquête de terrain, 2026", y - 0.3)
    return d


def fig3() -> Diagram:
    d = Diagram()
    s1 = box(d, "s1", "Sources opérationnelles", col=BLUE); s2 = box(d, "s2", "API externe", col=BLUE)
    ing = box(d, "ing", "Ingestion", ["(ETL / ELT)"], GREEN)
    tr = box(d, "tr", "Transformation", ["+ contrôles qualité par l'IA"], PURPLE)
    ex = box(d, "ex", "Exposition", ["(API, SQL, fichiers)"], YELLOW)
    cons = d.group("cons", "Consommateurs", [box(d, "c1", "Data Scientists"), box(d, "c2", "Analystes BI"),
                                             box(d, "c3", "Applications en aval")], fill=BLUE[0], edge=BLUE[1])
    d.place(s1, 0, 0.2); d.place(s2, 0, s1.h + 0.6)
    y = 0.45
    d.place(ing, s1.w + 0.6, y); d.place(tr, ing.x + ing.w + 0.5, y); d.place(ex, tr.x + tr.w + 0.5, y)
    d.place(cons, ex.x + ex.w + 0.6, 0)
    for a, b in [(s1, ing), (s2, ing), (ing, tr), (tr, ex), (ex, cons)]:
        d.arrow(a, b)
    contract = d.group("ct", "Contrat de données (domaine « Transactions »)", [
        box(d, "k1", "Schéma", ["YAML versionné dans Git", "types, formats, contraintes"]),
        box(d, "k2", "Niveaux de service", ["fraîcheur ≤ 1 h", "valeurs vides ≤ 0,5 %", "complétude ≥ 99 %"]),
        box(d, "k3", "Sémantique", ["définitions métier", "glossaire partagé", "lignage documenté"]),
        box(d, "k4", "Accès", ["rôles autorisés", "support, pénalités"])], fill=RED[0], edge=RED[1], horizontal=True)
    roles = d.group("roles", "Responsables", [box(d, "r1", "Data Product Owner"), box(d, "r2", "Data Steward")],
                    fill=YELLOW[0], edge=YELLOW[1])
    y2 = max(s2.y + s2.h, cons.y + cons.h) + 0.5
    d.place(roles, 0, y2); d.place(contract, roles.w + 0.6, y2)
    d.arrow(contract, tr, label=" encadre", side="v", dashed=True)
    source(d, "élaboration personnelle d'après Dehghani (2022) et le standard ODCS (Bitol, 2025)", y2 + max(contract.h, roles.h) + 0.25)
    return d


def fig8() -> Diagram:
    d = Diagram()
    left = box(d, "l", "À qui rend-il service ?", ["aux consommateurs de données :", "Data Scientists, analystes,", "applications en aval"], BLUE)
    mid = box(d, "m", "Le contrat de données", col=("#ffffff", "#0b0b0b"), size=11)
    right = box(d, "r", "Sur quoi agit-il ?", ["sur les données brutes produites", "par les systèmes opérationnels", "des domaines métiers"], GREEN)
    goal = box(d, "g", "Dans quel but ?", ["garantir un découplage stable entre producteurs et consommateurs,",
                                         "en formalisant les engagements de schéma, de qualité, de fraîcheur et d'accès,",
                                         "tout en préservant l'autonomie des domaines et la cohérence d'ensemble"], YELLOW)
    h = max(left.h, right.h)
    left.h = right.h = h
    d.place(left, 0, 0); d.place(mid, left.w + 0.8, h / 2 - mid.h / 2); d.place(right, mid.x + mid.w + 0.8, 0)
    d.place(goal, mid.x + mid.w / 2 - goal.w / 2 if mid.x + mid.w / 2 - goal.w / 2 > 0 else 0, h + 0.6)
    d.arrow(mid, left); d.arrow(mid, right); d.arrow(mid, goal, side="v")
    source(d, "élaboration personnelle d'après la méthode de la bête à cornes, 2026", goal.y + goal.h + 0.25)
    return d


def fig5() -> Diagram:
    d = Diagram()
    b1 = box(d, "b1", "1. Arrivée des données", ["envoyées par le domaine producteur"], BLUE)
    b2 = box(d, "b2", "2. Contrôle automatique", ["contrat de données, règles d'expert,", "modèle appris des décisions passées,",
                                                   "filet pour les cas jamais vus"], PURPLE)
    b3 = box(d, "b3", "Ligne suspecte ?", col=YELLOW)
    b4 = box(d, "b4", "3a. Publication", ["dans la zone validée (PostgreSQL)"], GREEN)
    b5 = box(d, "b5", "3b. Mise en quarantaine", ["et alerte au Data Steward"], RED)
    b6 = box(d, "b6", "4. Publication des métadonnées", ["contrat (ODCS), lignage (OpenLineage),", "notice de la table"], BLUE)
    b7 = box(d, "b7", "5. Revue humaine (Data Steward)", ["confirme ou écarte l'anomalie,", "accepte ou refuse la correction proposée"], YELLOW)
    b8 = box(d, "b8", "6. Apprentissage", ["ses décisions deviennent des exemples ;", "modèle réentraîné toutes les 4 semaines"], PURPLE)
    X = 0.55
    d.place(b1, 0, 0.1); d.place(b2, b1.w + X, 0); d.place(b3, b2.x + b2.w + X, 0.2)
    d.place(b4, b3.x + b3.w + X, 0.1)
    y2 = b2.h + 0.6
    d.place(b5, b3.x + b3.w / 2 - b5.w / 2, y2); d.place(b6, b4.x, y2)
    y3 = y2 + max(b5.h, b6.h) + 0.6
    d.place(b8, b2.x + b2.w / 2 - b8.w / 2, y3); d.place(b7, max(b8.x + b8.w + 0.8, b5.x + b5.w - b7.w), y3)
    d.arrow(b1, b2); d.arrow(b2, b3); d.arrow(b3, b4, label="non"); d.arrow(b3, b5, label=" oui", side="v")
    d.arrow(b4, b6, side="v"); d.arrow(b5, b7, side="v"); d.arrow(b7, b8)
    d.arrow(b8, b2, label=" amélioration continue", side="v", dashed=True)
    source(d, "élaboration personnelle, 2026", y3 + max(b7.h, b8.h) + 0.25)
    return d


def fig9() -> Diagram:
    d = Diagram()
    met = d.group("met", "Vision métier : processus et flux de données entre domaines", [
        box(d, "m1", "Domaine Ventes"), box(d, "m2", "Domaine Service client"), box(d, "m3", "Domaine Finance"),
        box(d, "m4", "Produits de données", ["et contrats"])], fill=BLUE[0], edge=BLUE[1], horizontal=True)
    app = d.group("app", "Vision applicative : la plateforme en libre-service", [
        box(d, "a1", "Programme principal", ["(Python)"]), box(d, "a2", "Modèles d'IA", ["(scikit-learn)"]),
        box(d, "a3", "Modèle de langage local", ["(Ministral, llama.cpp)"]), box(d, "a4", "Base de données", ["(PostgreSQL)"]),
        box(d, "a5", "Fichiers", ["(Garage, S3)"])], fill=GREEN[0], edge=GREEN[1], horizontal=True)
    inf = d.group("inf", "Vision infrastructure : conteneurs isolés", [
        box(d, "i1", "Docker Compose"), box(d, "i2", "Volumes persistants"), box(d, "i3", "Réseau interne"),
        box(d, "i4", "Secrets chiffrés", ["(SOPS, clé age)"]), box(d, "i5", "Sauvegardes")], fill=PURPLE[0], edge=PURPLE[1], horizontal=True)
    W = max(met.w, app.w, inf.w)
    d.place(met, 0, 0); d.place(app, 0, met.h + 0.45); d.place(inf, 0, app.y + app.h + 0.45)
    d.arrow(met, app, side="v"); d.arrow(app, inf, side="v")
    stakes = d.group("st", "Les quatre enjeux (ANSSI)", [
        box(d, "e1", "Maîtrise", ["piloter les évolutions, vision commune"]),
        box(d, "e2", "Protection", ["systèmes critiques, chemins d'attaque"]),
        box(d, "e3", "Défense", ["réaction aux incidents, impact"]),
        box(d, "e4", "Résilience", ["continuité, gestion de crise"])], fill="#f4f3f0", edge=GREY)
    d.place(stakes, W + 0.6, 0)
    appl = box(d, "ap", "Application au Data Mesh", ["Métier : chaque domaine possède ses produits", "de données et ses contrats.",
               "Applicatif : la plateforme masque la complexité.", "Infrastructure : les conteneurs garantissent",
               "l'isolement et la reproductibilité.", "L'IA intervient sur les trois couches."])
    d.place(appl, W + 0.6, stakes.h + 0.3)
    source(d, "d'après le guide ANSSI « Cartographie du système d'information » (2018), élaboration personnelle, 2026",
           max(inf.y + inf.h, appl.y + appl.h) + 0.25)
    return d


def main(argv=None) -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    for name, f in [("fig01_evolution_architectures", fig1), ("fig02_personas", fig2), ("fig03_data_product", fig3),
                    ("fig05_workflow_gouvernance", fig5), ("fig08_bete_a_cornes", fig8), ("fig09_cartographie_anssi", fig9)]:
        f().save(OUT, name)
    return 0




# ---------------------------------------------------------------- tableaux (figures 4, 7 et 10)
TABLES = {
 "fig04_matrice_architectures": (
  ["Architecture", "Centralisation", "Schémas", "Gouvernance intégrée", "Passage à l'échelle", "Cas d'usage principal"],
  [["Data Warehouse", "Forte", "À l'écriture", "Non", "Moyen", "Reporting structuré"],
   ["Data Lake", "Forte", "À la lecture", "Non", "Élevé", "Stockage brut massif"],
   ["Data Lakehouse", "Forte", "Hybride", "Partielle", "Élevé", "Analyse et apprentissage unifiés"],
   ["Data Hub", "Forte", "Variable", "Partielle", "Moyen", "Données de référence"],
   ["Data Virtualization", "Moyenne", "Aucun (vues)", "Non", "Faible", "Accès unifié sans copie"],
   ["Data Fabric", "Moyenne", "Variable", "Partielle (automatique)", "Élevé", "Connexion des sources"],
   ["Data Marts", "Faible (silos)", "À l'écriture", "Non", "Faible", "Besoins métiers isolés"],
   ["Modern Data Stack", "Forte", "Variable", "Non", "Élevé", "Start-ups, PME tech"],
   ["Lambda / Kappa", "Forte", "Technique", "Non", "Élevé", "Flux en temps réel"],
   ["Data Mesh", "Fédérée", "Contractuelle", "Oui (computationnelle)", "Très élevé", "Organisations complexes"]],
  "élaboration personnelle, 2026"),
 "fig07_matrice_raci": (
  ["Processus", "Data Product Owner", "Data Steward", "Data Consumer", "Governance Council"],
  [["Création d'un produit de données", "R, A", "C", "C", "I"],
   ["Modification du schéma ou du contrat", "R", "C", "I", "A"],
   ["Classification des données sensibles", "C", "R", "I", "A"],
   ["Déclenchement d'une alerte qualité", "I", "R, A", "I", "I"],
   ["Archivage ou suppression d'une source", "R", "C", "I", "A"],
   ["Incident de conformité RGPD", "C", "R", "I", "A"]],
  "élaboration personnelle, 2026 (R : réalise, A : approuve, C : consulté, I : informé)"),
 "fig10_dix_mecanismes": (
  ["Dimension", "Mécanisme", "Technique principale", "Outils open source"],
  [["Observabilité", "Détection d'anomalies", "Isolation Forest, apprentissage supervisé", "scikit-learn"],
   ["Observabilité", "Détection de dérives", "PSI, divergence de Kullback-Leibler", "Evidently AI, SciPy"],
   ["Observabilité", "Auto-correction et imputation", "Règles sûres, KNN, régression", "scikit-learn"],
   ["Sécurité", "Classification des données personnelles", "Reconnaissance d'entités nommées", "spaCy, BERT"],
   ["Sécurité", "Contrôle d'accès dynamique", "Analyse contextuelle, ABAC", "Open Policy Agent"],
   ["Sécurité", "Détection d'exfiltration", "Profilage comportemental", "Apache Metron"],
   ["Métadonnées", "Documentation générative", "Modèles de langage", "Mistral, llama.cpp"],
   ["Métadonnées", "Inférence du lignage", "Analyse du SQL, analyse statique", "OpenLineage, sqlglot"],
   ["Métadonnées", "Réconciliation sémantique", "Résolution d'entités, plongements", "recordlinkage, Sentence-BERT"],
   ["Optimisation", "Prédiction des coûts", "Prévision, classification", "Prophet, Kubecost"]],
  "élaboration personnelle, 2026"),
}


def table_png(name, head, rows, src):
    import matplotlib.pyplot as plt
    from evaluation.diagram import text_size
    cols = list(zip(head, *rows))
    widths = [max(text_size(str(v), 9.5, i == 0)[0] for i, v in enumerate(c)) + 0.3 for c in cols]
    rh = 0.34
    W, H = sum(widths), rh * (len(rows) + 1)
    fig = plt.figure(figsize=(W + 0.4, H + 0.7), dpi=200)
    ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(-0.2, W + 0.2); ax.set_ylim(H + 0.5, -0.2); ax.axis("off")
    for r, row in enumerate([head] + rows):
        x = 0.0
        for c, v in enumerate(row):
            ax.add_patch(plt.Rectangle((x, r * rh), widths[c], rh, facecolor="#eeedea" if r == 0 else "white",
                                       edgecolor="#8a8984", lw=0.6))
            ax.text(x + 0.15, r * rh + rh / 2, v, va="center", fontsize=9.5, fontweight="bold" if r == 0 else "normal",
                    color="#0b0b0b")
            x += widths[c]
    ax.text(0, H + 0.3, "Source : " + src, fontsize=8, color=GREY, va="center")
    fig.savefig(OUT / f"{name}.png", facecolor="white"); plt.close(fig)


def tables() -> None:
    for name, (head, rows, src) in TABLES.items():
        table_png(name, head, rows, src)


_main = main


def main(argv=None) -> int:  # noqa: F811
    _main(argv)
    tables()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
