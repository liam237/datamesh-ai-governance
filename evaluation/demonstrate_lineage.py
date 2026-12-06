"""Mécanisme 8 : les quatre démonstrations du lignage (niveau « démontré »).

Usage : `python -m evaluation.demonstrate_lineage` (appelé aussi par `make all`).

1. Expliquer un chiffre (CA Maison France, septembre 2025) et le recalculer.
2. Analyse d'impact d'un changement de colonne dans un contrat.
3. Preuve de minimisation : aucune colonne personnelle n'atteint la Finance sans
   masquage ; contre-épreuve avec une requête fautive qui laisse passer l'e-mail.
4. Couverture : part des colonnes du reporting reliées à une source.
Chaque événement OpenLineage produit est vérifié contre le schéma officiel.
Écrit results/lineage/*.json, results/metrics/lineage.json et .md, et la figure 16.
"""

import json
from datetime import datetime, timezone

import jsonschema
import numpy as np
import pandas as pd
from referencing import Registry, Resource

from data_generation import config as C
from evaluation.data import ROOT, load_published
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


def main() -> int:
    tx, clients = load_published("conception")
    tickets = pd.read_csv(ROOT / C.PATHS.root / "service_client" / "tickets.csv")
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
    for ev in events:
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
    d2 = {f"{ds}.{c}": sorted(f"{a}.{b}" for a, b in g.impact(ds, c) if a.startswith("finance."))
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

    res = {"evenements": len(events), "conformes_openlineage": not errors, "erreurs_de_schema": errors,
           "expliquer_un_chiffre": [d1, d1b], "analyse_d_impact": d2, "minimisation": d3, "couverture": d4}
    (OUT / "metrics" / "lineage.json").write_text(json.dumps(res, ensure_ascii=False, indent=2, default=str) + "\n",
                                                  encoding="utf-8")
    md = ["# Mécanisme 8 : démonstrations du lignage", "",
          "Généré par `python -m evaluation.demonstrate_lineage`. Ne pas modifier à la main.", "",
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
    md += [f"- Si `{k}` change : {', '.join(f'`{x}`' for x in v) or 'aucun indicateur Finance touché'}." for k, v in d2.items()]
    md += ["", "## 3. Preuve de minimisation", "",
           f"- {d3['colonnes_personnelles_verifiees']} colonnes personnelles vérifiées ; chemins sans masquage vers la "
           f"Finance : {sum(len(v) for v in d3['fuites_detectees'].values())}.",
           f"- Contre-épreuve (e-mail ajouté par erreur à la requête de minimisation) : "
           f"{'repéré : ' + '; '.join(d3['contre_epreuve_email_ajoute_par_erreur']) if d3['contre_epreuve_email_ajoute_par_erreur'] else 'NON repéré'}.",
           "", "## 4. Couverture", "",
           f"- {d4['reliees_a_une_source']} colonnes du reporting sur {d4['colonnes_reporting']} reliées à une source "
           f"({d4['couverture']:.0%})."]
    (OUT / "metrics" / "lineage.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    figure(events)
    print("\n".join(md))
    return 0


def figure(events: list[dict]):
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch
    from notebooks import viz

    viz.setup()
    pos = {"ventes.transactions": (0, 3), "service_client.clients_interne": (0, 1.6), "service_client.tickets": (0, 0.2),
           "ventes.transactions_validees": (1, 3), "service_client.clients_finance": (1, 1.6),
           "service_client.tickets_masques": (1, 0.2),
           "finance.ca_mensuel": (2, 3.4), "finance.clients_actifs": (2, 2.1), "finance.taux_remboursement": (2, 0.8)}
    color = lambda n: viz.PALETTE[0] if n in SOURCES else (viz.PALETTE[2] if n.startswith("finance.") else viz.PALETTE[1])
    fig, ax = plt.subplots(figsize=(11, 5.6))
    W, H = 0.62, 0.42
    for n, (x, y) in pos.items():
        ax.add_patch(FancyBboxPatch((x - W / 2, y - H / 2), W, H, boxstyle="round,pad=0.02,rounding_size=0.05",
                                    facecolor=color(n), alpha=0.18, edgecolor=color(n), linewidth=1.6))
        ax.text(x, y, n.replace(".", ".\n", 1), ha="center", va="center", fontsize=9, color=viz.INK)
    labels = {"ventes.validation": "quarantaine +\ncorrections (méc. 1, 3)", "service_client.minimisation": "minimisation\nRGPD",
              "service_client.masquage": "masquage\n(méc. 4)", "finance.reporting": "SQL\n(lignage déduit)"}
    for ev in events:
        # Une flèche seulement là où le lignage colonne par colonne montre une vraie dépendance.
        pairs = {(inp["name"], o["name"]) for o in ev["outputs"]
                 for f in o["facets"]["columnLineage"]["fields"].values() for inp in f["inputFields"]}
        for i_name, o_name in sorted(pairs):
                (x0, y0), (x1, y1) = pos[i_name], pos[o_name]
                ax.annotate("", xy=(x1 - W / 2, y1), xytext=(x0 + W / 2, y0),
                            arrowprops=dict(arrowstyle="-|>", color=viz.MUTED, lw=1.1, shrinkA=2, shrinkB=2))
        i0, o0 = pos[ev["inputs"][0]["name"]], pos[ev["outputs"][0]["name"]]
        if ev["job"]["name"] != "finance.reporting":
            ax.text((i0[0] + o0[0]) / 2, (i0[1] + o0[1]) / 2 + 0.2, labels[ev["job"]["name"]], ha="center",
                    fontsize=8, color=viz.INK_2)
    ax.text(1.5, 3.95, labels["finance.reporting"], ha="center", fontsize=8, color=viz.INK_2)
    for x, t in [(0, "Sources (domaines producteurs)"), (1, "Produits publiés"), (2, "Reporting Finance")]:
        ax.text(x, 4.35, t, ha="center", fontsize=10, fontweight="bold", color=viz.INK)
    ax.set_xlim(-0.5, 2.5); ax.set_ylim(-0.3, 4.6); ax.axis("off")
    ax.set_title("Lignage : le parcours des données, des sources au reporting Finance (événements OpenLineage)")
    viz.save(fig, "16_lignage", "lignage")
    plt.close(fig)


if __name__ == "__main__":
    raise SystemExit(main())
