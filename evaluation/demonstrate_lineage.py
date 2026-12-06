"""Mécanisme 8 : les quatre démonstrations du lignage (niveau « démontré »).

Usage : `python -m evaluation.demonstrate_lineage [--jeu conception|test|examen]`
(le jeu de conception est appelé par `make all`). Le lignage n'a aucun réglage :
le lancer sur les jeux 2026 et 2027 ne peut rien « apprendre » d'eux, il vérifie
seulement que les quatre démonstrations tiennent sur d'autres données.

1. Expliquer un chiffre (CA Maison France, septembre 2025) et le recalculer.
2. Analyse d'impact d'un changement de colonne dans un contrat.
3. Preuve de minimisation : aucune colonne personnelle n'atteint la Finance sans
   masquage ; contre-épreuve avec une requête fautive qui laisse passer l'e-mail.
4. Couverture : part des colonnes du reporting reliées à une source.
Chaque événement OpenLineage produit est vérifié contre le schéma officiel.
Écrit results/lineage/*.json, results/metrics/lineage.json et .md, et la figure 16
(jeu de conception) ; results/metrics/lineage_test.json et lineage_exam.json sinon.
"""

import argparse
import json
from datetime import datetime, timezone

import jsonschema
import numpy as np
import pandas as pd
from referencing import Registry, Resource

from data_generation import config as C
from evaluation.data import DATASETS, ROOT, SUMMARIES, load_published
from mechanisms.publication import finance_reporting as FR
from mechanisms.publication import lineage as L

SCHEMAS = ROOT / "docs" / "schemas" / "openlineage"
OUT = ROOT / "results"
PII = {"service_client.clients_interne": ["prenom", "nom", "email", "telephone"],
       "service_client.tickets": ["commentaire"]}
FINANCE_VISIBLE = {"service_client.clients_finance", "service_client.tickets_masques", *FR.REPORTING_SQL}
SOURCES = {"ventes.transactions", "service_client.clients_interne", "service_client.tickets"}


def validator_for(file: str, pointer: str = ""):
    resources = {}
    for f in SCHEMAS.glob("*.json"):
        s = json.loads(f.read_text(encoding="utf-8"))
        resources[s["$id"]] = Resource.from_contents(s)
    registry = Registry().with_resources(resources.items())
    root = json.loads((SCHEMAS / file).read_text(encoding="utf-8"))
    schema = {"$ref": root["$id"] + pointer} if pointer else root
    return jsonschema.Draft202012Validator(schema, registry=registry)


def build_events(tables: dict, sources: dict) -> list[dict]:
    schemas = {name: list(df.columns) for name, df in {**sources, **tables}.items() if isinstance(df, pd.DataFrame)}
    sql_schema = {FR.table_name(n): {c: "VARCHAR" for c in cols} for n, cols in schemas.items()}
    when = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return [L.event(s, L.column_lineage(s, sql_schema), schemas, when) for s in FR.steps()]


def explain(tables: dict, month: str = "2025-09", country: str = "FR", category: str = "Maison") -> dict:
    """Démonstration 1 : d'où vient le CA Maison France de septembre, et le recalcul."""
    ca = tables["finance.ca_mensuel"]
    row = ca[(ca["mois"].dt.strftime("%Y-%m") == month) & (ca["pays"] == country) & (ca["categorie"] == category)].iloc[0]
    v = tables["ventes.transactions_validees"]
    d = pd.to_datetime(v["date_transaction"])
    sel = v[(d.dt.strftime("%Y-%m") == month) & (v["pays"] == country) & (v["categorie"] == category)
            & (v["type_transaction"] == "vente")]
    recomputed = float(np.where(sel["devise"] == "CHF", sel["montant"] / C.EUR_TO_CHF, sel["montant"]).sum())
    ex = tables["ecartees"]
    de = pd.to_datetime(ex["date_transaction"])
    excluded = ex[(de.dt.strftime("%Y-%m") == month) & (ex["pays"] == country) & (ex["categorie"] == category)]
    inc = tables["corrections"]
    corr = inc[inc["transaction_id"].isin(sel["transaction_id"]) & (inc["statut"] == "corrige_provisoire")]
    return {"indicateur": f"CA {category} {country} {month}", "valeur_publiee": round(float(row["ca_eur"]), 2),
            "valeur_recalculee": round(recomputed, 2), "identiques": bool(abs(recomputed - row["ca_eur"]) < 0.01),
            "ventes_retenues": int(len(sel)), "lignes_ecartees": int(len(excluded)),
            "motifs_d_ecart": excluded["motifs"].value_counts().to_dict(),
            "corrections_appliquees": corr.groupby("regle").size().to_dict()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--jeu", choices=list(DATASETS), default="conception")
    jeu = parser.parse_args(argv if argv is not None else __import__("sys").argv[1:]).jeu
    suffix = SUMMARIES[jeu]
    tx, clients = load_published(jeu)
    tickets = pd.read_csv(ROOT / DATASETS[jeu] / "service_client" / "tickets.csv")
    tables = FR.build(tx, clients, tickets)
    sources = {"ventes.transactions": tx, "service_client.clients_interne": clients, "service_client.tickets": tickets}
    events = build_events(tables, sources)

    # Conformité à la norme OpenLineage
    ev_val = validator_for("OpenLineage.json", "#/$defs/RunEvent")
    col_val = validator_for("ColumnLineageDatasetFacet.json", "#/$defs/ColumnLineageDatasetFacet")
    errors = [str(e.message) for ev in events for e in ev_val.iter_errors(ev)]
    errors += [str(e.message) for ev in events for o in ev["outputs"]
               for e in col_val.iter_errors(o["facets"]["columnLineage"])]
    (OUT / "lineage").mkdir(parents=True, exist_ok=True)
    for ev in (events if jeu == "conception" else []):
        (OUT / "lineage" / f"{ev['job']['name']}.json").write_text(json.dumps(ev, ensure_ascii=False, indent=2) + "\n",
                                                                   encoding="utf-8")
    g = L.ColumnGraph(events)

    # 1. Expliquer un chiffre : septembre Maison France (le mois du bug de prix), puis
    #    l'indicateur qui a le plus de lignes écartées, pour montrer la quarantaine à l'œuvre.
    d1 = explain(tables)
    ex = tables["ecartees"]
    ex = ex[ex["categorie"].isin([c.name for c in C.CATEGORIES]) & ex["pays"].isin(list(C.COUNTRIES))]
    top = ex.assign(m=pd.to_datetime(ex["date_transaction"]).dt.strftime("%Y-%m")).groupby(
        ["m", "pays", "categorie"]).size().idxmax()
    d1b = explain(tables, *top)
    # 2. Analyse d'impact
    fin = lambda nodes: sorted(f"{a}.{b}" for a, b in nodes if a.startswith("finance."))
    d2 = {f"{ds}.{c}": {"valeur_recalculee": fin(g.impact(ds, c, direct_only=True)),
                        "lignes_retenues_seulement": sorted({a for a, _ in g.impact(ds, c) if a.startswith("finance.")}
                                                            - {a for a, _ in g.impact(ds, c, direct_only=True)})}
          for ds, c in [("ventes.transactions", "montant"), ("ventes.transactions", "devise"),
                        ("ventes.transactions", "canal"), ("service_client.clients_interne", "segment"),
                        ("service_client.clients_interne", "email")]}
    # 3. Minimisation, puis contre-épreuve avec une requête fautive
    leaks = {f"{ds}.{c}": g.unmasked_paths(ds, c, FINANCE_VISIBLE) for ds, cols in PII.items() for c in cols}
    bad_steps = FR.steps()
    bad_steps[1].sql = {"service_client.clients_finance": FR.MINIMISATION_SQL.replace("ville,", "ville, email,")}
    schemas = {n: list(df.columns) for n, df in {**sources, **tables}.items() if isinstance(df, pd.DataFrame)}
    sql_schema = {FR.table_name(n): {c: "VARCHAR" for c in cols} for n, cols in schemas.items()}
    bad_graph = L.ColumnGraph([L.event(s, L.column_lineage(s, sql_schema), schemas) for s in bad_steps])
    caught = bad_graph.unmasked_paths("service_client.clients_interne", "email", FINANCE_VISIBLE)
    d3 = {"fuites_detectees": {k: [" → ".join(f"{a}.{b}" for a, b in p) for p in v] for k, v in leaks.items() if v},
          "colonnes_personnelles_verifiees": len(leaks),
          "contre_epreuve_email_ajoute_par_erreur": [" → ".join(f"{a}.{b}" for a, b in p) for p in caught]}
    # 4. Couverture
    finance_cols = [(o["name"], c) for ev in events for o in ev["outputs"] if o["name"] in FR.REPORTING_SQL
                    for c in o["facets"]["columnLineage"]["fields"]]
    covered = {f"{ds}.{c}": sorted(f"{a}.{b}" for a, b in g.sources(ds, c)) for ds, c in finance_cols}
    full = [k for k, v in covered.items() if v and all(s.split(".")[0] + "." + s.split(".")[1] in SOURCES for s in v)]
    d4 = {"colonnes_reporting": len(covered), "reliees_a_une_source": len(full),
          "couverture": round(len(full) / len(covered), 4), "origines": covered}

    res = {"jeu": jeu, "evenements": len(events), "conformes_openlineage": not errors, "erreurs_de_schema": errors,
           "expliquer_un_chiffre": [d1, d1b], "analyse_d_impact": d2, "minimisation": d3, "couverture": d4}
    (OUT / "metrics" / f"lineage{suffix}.json").write_text(json.dumps(res, ensure_ascii=False, indent=2, default=str) + "\n",
                                                  encoding="utf-8")
    md = [f"# Mécanisme 8 : démonstrations du lignage (jeu {jeu})", "",
          f"Généré par `python -m evaluation.demonstrate_lineage --jeu {jeu}`. Ne pas modifier à la main.", "",
          f"- Événements OpenLineage produits : {len(events)} ; conformes au schéma officiel 2-0-2 : "
          f"{'oui' if not errors else 'non (' + str(len(errors)) + ' erreurs)'}.", "",
          "## 1. Expliquer un chiffre", ""]
    for d in (d1, d1b):
        md += [f"**{d['indicateur']}**", "",
               f"- Valeur publiée : {d['valeur_publiee']:,.2f} € ; recalculée depuis le lignage : "
               f"{d['valeur_recalculee']:,.2f} € ({'identiques' if d['identiques'] else 'DIFFÉRENTES'}).".replace(",", " "),
               f"- {d['ventes_retenues']} ventes retenues ; {d['lignes_ecartees']} lignes écartées en quarantaine "
               f"({', '.join(f'{k} : {v}' for k, v in d['motifs_d_ecart'].items()) or 'aucune'}) ; corrections appliquées : "
               f"{', '.join(f'{k} : {v}' for k, v in d['corrections_appliquees'].items()) or 'aucune'}.", ""]
    md += ["## 2. Analyse d'impact", ""]
    md += ["Deux niveaux : la valeur d'un indicateur est recalculée à partir de la colonne (dépendance directe), ou "
           "seules les lignes retenues peuvent changer (une valeur fautive envoie la ligne en quarantaine, ou elle "
           "sert de filtre ou de jointure).", ""]
    for k, v in d2.items():
        direct = ", ".join(f"`{x}`" for x in v["valeur_recalculee"]) or "aucune"
        rows = ", ".join(f"`{x}`" for x in v["lignes_retenues_seulement"]) or "aucun autre"
        md.append(f"- Si `{k}` change : valeurs recalculées : {direct} ; lignes retenues seulement : {rows}.")
    md += ["", "## 3. Preuve de minimisation", "",
           f"- {d3['colonnes_personnelles_verifiees']} colonnes personnelles vérifiées ; chemins sans masquage vers la "
           f"Finance : {sum(len(v) for v in d3['fuites_detectees'].values())}.",
           f"- Contre-épreuve (e-mail ajouté par erreur à la requête de minimisation) : "
           f"{'repéré : ' + '; '.join(d3['contre_epreuve_email_ajoute_par_erreur']) if d3['contre_epreuve_email_ajoute_par_erreur'] else 'NON repéré'}.",
           "", "## 4. Couverture", "",
           f"- {d4['reliees_a_une_source']} colonnes du reporting sur {d4['colonnes_reporting']} reliées à une source "
           f"({d4['couverture']:.0%})."]
    (OUT / "metrics" / f"lineage{suffix}.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    if jeu == "conception":
        figure(events, schemas)
    print("\n".join(md))
    return 0


def figure(events: list[dict], schemas: dict):
    """Figure 16 : le lignage colonne par colonne, tel que le décrivent les événements OpenLineage.

    Trait plein : dépendance DIRECTE (la valeur vient de là). Pointillé : dépendance
    INDIRECTE (jointure, filtre, condition). Les colonnes lues par les règles du contrat
    (filtre de la validation) sont marquées ◆ au lieu de 12 pointillés illisibles.
    """
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import FancyBboxPatch
    from notebooks import viz

    viz.setup()
    ROW, HEAD, GAP, PAD = 0.3, 0.42, 0.62, 0.18
    XLIM = (-0.3, 12.7)                     # fixé avant de mesurer : 1 unité ≈ 1 pouce
    layout = {0: ["ventes.transactions", "service_client.clients_interne", "service_client.tickets"],
              1: ["ventes.transactions_validees", "ventes.lignes_ecartees", "ventes.journal_corrections",
                  "service_client.clients_finance", "service_client.tickets_masques"],
              2: ["finance.ca_mensuel", "finance.clients_actifs", "finance.taux_remboursement"]}
    compact = {"ventes.lignes_ecartees": "lignes en quarantaine + motifs\n→ Data Steward Ventes",
               "ventes.journal_corrections": "corrections (valeur d'origine gardée)\n→ Data Steward Ventes"}
    g = L.ColumnGraph(events)
    checked = {(ds, c) for ds, c in FR.contract_checked_columns()}
    pii = {(ds, c) for ds, cols in PII.items() for c in cols}
    color = lambda n: viz.PALETTE[0] if n in SOURCES else (viz.PALETTE[2] if n.startswith("finance.") else viz.PALETTE[1])

    fig, ax = plt.subplots(figsize=(13, 13.5))
    ax.set_xlim(*XLIM)
    renderer = fig.canvas.get_renderer()

    def text_w(t: str, size: float, bold: bool = False) -> float:
        """Largeur réelle d'un texte, en unités du graphique (mesurée, pas estimée)."""
        h = ax.text(0, 0, t, fontsize=size, fontweight="bold" if bold else "normal")
        bb = h.get_window_extent(renderer).transformed(ax.transData.inverted())
        h.remove()
        return bb.width

    def row_label(n, c):
        return ("◆ " if (n, c) in checked else "") + c

    def is_sent(n, c):
        return n not in SOURCES or any(ch[2] == "DIRECT" for ch in g.children.get((n, c), ()))

    # Largeur de chaque cadre = son texte le plus long (titre, colonne + mention « non transmise ») + marges
    width = {}
    for names in layout.values():
        for n in names:
            parts = [text_w(n, 9, True) + 2 * PAD]
            if n in compact:
                parts.append(text_w(compact[n], 7.5) + 2 * PAD)
            else:
                for c in schemas[n]:
                    extra = text_w("non transmise", 7) + 0.25 if not is_sent(n, c) else 0
                    parts.append(0.28 + text_w(row_label(n, c), 8) + extra + PAD)
            width[n] = max(parts)
    col_w = {col: max(width[n] for n in names) for col, names in layout.items()}
    X = {0: 0.0}
    X[1] = X[0] + col_w[0] + 1.3
    X[2] = X[1] + col_w[1] + 1.9            # place pour la note à droite de tickets_masques

    row_y, box_top, box = {}, {}, {}
    anchors = {1: {"service_client.clients_finance": "service_client.clients_interne",
                   "service_client.tickets_masques": "service_client.tickets"}}
    for col, names in layout.items():
        y = 0.0
        for n in names:
            anchor = anchors.get(col, {}).get(n)
            if anchor and anchor in box_top:
                y = min(y, box_top[anchor])
            rows = [] if n in compact else schemas[n]
            h = HEAD + (0.62 if n in compact else ROW * len(rows))
            box[n] = (X[col], y - h, width[n], h)
            box_top[n] = y
            for k, c in enumerate(rows):
                row_y[(n, c)] = y - HEAD - ROW * (k + 0.5)
            y -= h + GAP

    for n, (x, y0, w, h) in box.items():
        ax.add_patch(FancyBboxPatch((x, y0), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                    facecolor=color(n), alpha=0.10, edgecolor=color(n), linewidth=1.4))
        ax.text(x + PAD, y0 + h - HEAD / 2, n, ha="left", va="center", fontsize=9, fontweight="bold", color=viz.INK)
        if n in compact:
            ax.text(x + PAD, y0 + 0.31, compact[n], ha="left", va="center", fontsize=7.5, color=viz.INK_2)
    for (n, c), y in row_y.items():
        transmitted = is_sent(n, c)
        bx, _, bw, _ = box[n]
        ax.text(bx + 0.28, y, row_label(n, c), ha="left",
                va="center", fontsize=8, color=viz.INK if transmitted else viz.MUTED)
        if (n, c) in pii:
            ax.plot(bx + 0.14, y, "o", ms=5, color=viz.PALETTE[7])
        if not transmitted:
            ax.text(bx + bw - PAD, y, "non transmise", ha="right", va="center", fontsize=7, color=viz.MUTED,
                    style="italic")

    def right(n, c):
        x, y0, w, h = box[n]
        return x + w, row_y.get((n, c), y0 + h - HEAD / 2)

    def left(n, c):
        x, y0, w, h = box[n]
        return x, row_y.get((n, c), y0 + h - HEAD / 2)

    drawn = set()
    for ev in events:
        for o in ev["outputs"]:
            for col, f in o["facets"]["columnLineage"]["fields"].items():
                for inp in f["inputFields"]:
                    t = inp["transformations"][0]
                    direct = t["type"] == "DIRECT"
                    src, dst = (inp["name"], inp["field"]), (o["name"], col if direct else None)
                    if o["name"] in compact:
                        dst = (o["name"], None)
                        if inp["name"] != "ventes.transactions" or inp["field"] != "transaction_id":
                            continue
                        src = (inp["name"], None)
                    elif not direct and (ev["job"]["name"] == "ventes.validation"
                                         and inp["name"] == "ventes.transactions" or t.get("subtype") == "GROUP_BY"):
                        continue
                    if src[1] == "*":                       # COUNT(*) : compte les lignes de la table
                        src = (src[0], None)
                    if (src, dst) in drawn:
                        continue
                    drawn.add((src, dst))
                    masked = bool(t.get("masking"))
                    ax.annotate("", xy=left(*dst), xytext=right(*src),
                                arrowprops=dict(arrowstyle="-|>", lw=1.5 if masked else 0.8, shrinkA=1, shrinkB=1,
                                                linestyle="-" if direct or src[1] is None else (0, (3, 2)),
                                                color=viz.PALETTE[7] if masked else viz.MUTED,
                                                alpha=0.9 if direct or masked else 0.7,
                                                connectionstyle="arc3,rad=0.0"))
    # Étiquette de chaque étape, au-dessus du produit qu'elle fabrique
    steps_txt = {"ventes.transactions_validees": "① validation : règles du contrat 1.1.0 (◆)\n    + corrections sûres (méc. 3)",
                 "service_client.clients_finance": "② minimisation RGPD (requête SQL)",
                 "service_client.tickets_masques": "③ masquage (méc. 4, s'appuie sur l'annuaire des clients)",
                 "finance.ca_mensuel": "④ reporting Finance : SQL DuckDB,\n    lignage déduit par sqlglot",
                 "service_client.clients_interne": "", "ventes.transactions": "Sources (domaines producteurs)"}
    for n, t in steps_txt.items():
        x, y0, w, h = box[n]
        ax.text(x, y0 + h + 0.12, t, ha="left", va="bottom", fontsize=8, color=viz.INK_2,
                fontweight="bold" if n in SOURCES else "normal")
    # Le produit tickets_masques n'alimente aucun indicateur : on le dit plutôt que de laisser une impasse muette.
    x, y0, w, h = box["service_client.tickets_masques"]
    ax.text(x + w + 0.15, y0 + h / 2, "lu par la Finance\n(rôle finance_analyste\ndu contrat),\naucun indicateur calculé",
            ha="left", va="center", fontsize=7.5, color=viz.INK_2, style="italic")
    handles = [Line2D([], [], color=viz.MUTED, lw=1, label="dépendance directe : la valeur vient de là"),
               Line2D([], [], color=viz.MUTED, lw=1, ls=(0, (3, 2)), label="dépendance indirecte : jointure, filtre, condition"),
               Line2D([], [], color=viz.PALETTE[7], lw=1.6, label="passage avec masquage (méc. 4)"),
               Line2D([], [], color=viz.PALETTE[7], marker="o", lw=0, label="donnée personnelle"),
               Line2D([], [], color="none", marker="$◆$", markeredgecolor=viz.INK, markerfacecolor=viz.INK, lw=0,
                      label="colonne lue par les règles du contrat (une valeur fautive écarte la ligne)")]
    bottom = min(y0 for _, y0, _, _ in box.values())
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.0, 0.0), ncol=2, frameon=False, fontsize=8)
    ax.text(X[0], bottom - 0.25, "Pas encore dans cette chaîne (prévu à l'étape 8) : boucle IA des anomalies (méc. 1), "
            "dérives (méc. 2), contrôle d'accès et comportements (méc. 5, 6), doublons clients (méc. 9).",
            ha="left", va="top", fontsize=8, color=viz.INK_2)
    ax.set_xlim(*XLIM); ax.set_ylim(bottom - 0.6, 0.95); ax.axis("off")
    ax.set_title("Lignage colonne par colonne, des sources au reporting Finance (4 événements OpenLineage)")
    viz.save(fig, "16_lignage", "lignage")
    plt.close(fig)

if __name__ == "__main__":
    raise SystemExit(main())
