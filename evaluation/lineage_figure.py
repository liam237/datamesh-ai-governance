"""Figure 16 du mécanisme 8 : le lignage colonne par colonne, en deux versions.

1. `16_lignage.png` : image sobre pour le mémoire, produite par matplotlib.
2. `16_lignage.drawio` : la même figure, MODIFIABLE dans draw.io (diagrams.net, open source,
   licence Apache 2.0, application de bureau hors ligne). On y déplace les cadres, on change
   les textes, on exporte en PNG, SVG ou PDF.

Les deux versions sont tirées des mêmes événements OpenLineage : le dessin ne peut pas
contredire le lignage calculé. Une modification faite à la main dans draw.io est écrasée si
l'on relance `python -m evaluation.demonstrate_lineage` : enregistrer sa version modifiée sous
un autre nom.
"""

from html import escape
from pathlib import Path

from mechanisms.publication import lineage as L

LAYOUT = {0: ["ventes.transactions", "service_client.clients_interne", "service_client.tickets"],
          1: ["ventes.transactions_validees", "ventes.lignes_ecartees", "ventes.journal_corrections",
              "service_client.clients_finance", "service_client.tickets_masques"],
          2: ["finance.ca_mensuel", "finance.clients_actifs", "finance.taux_remboursement"]}
# Sorties résumées en une ligne : elles vont au Data Steward, pas à la Finance.
SUMMARY = {"ventes.lignes_ecartees": "lignes en quarantaine, pour le Data Steward",
           "ventes.journal_corrections": "corrections, valeur d'origine gardée"}
STEP_LABEL = {"ventes.transactions_validees": "Étape 1 : validation (contrat 1.1.0, corrections sûres du méc. 3)",
              "service_client.clients_finance": "Étape 2 : minimisation RGPD",
              "service_client.tickets_masques": "Étape 3 : masquage (méc. 4)",
              "finance.ca_mensuel": "Étape 4 : indicateurs Finance (SQL)"}
COLUMN_TITLE = {0: "Sources", 1: "Produits publiés", 2: "Reporting Finance"}
# Couleurs de remplissage des en-têtes (palette du projet, éclaircie) et de leur bord
FILL = {0: ("#dce8f6", "#2a78d6"), 1: ("#fbe3d7", "#eb6834"), 2: ("#d6f0e5", "#1baf7a")}


def column_of(name: str) -> int:
    return next(c for c, names in LAYOUT.items() if name in names)


def model(events: list[dict], schemas: dict, sources: set, pii: dict) -> dict:
    """Ce qu'il faut dessiner : tables, lignes, flèches. Indépendant de l'outil de dessin."""
    g = L.ColumnGraph(events)
    personal = {(ds, c) for ds, cols in pii.items() for c in cols}
    tables = {}
    for names in LAYOUT.values():
        for n in names:
            rows = []
            if n in SUMMARY:
                rows.append({"name": SUMMARY[n], "kind": "summary"})
            else:
                for c in schemas[n]:
                    sent = n not in sources or any(ch[2] == "DIRECT" for ch in g.children.get((n, c), ()))
                    rows.append({"name": c, "kind": "normal" if sent else "blocked", "personal": (n, c) in personal})
            tables[n] = rows
    edges, seen = [], set()

    def add(src, dst, kind, label=""):
        if (src, dst) not in seen:
            seen.add((src, dst))
            edges.append({"src": src, "dst": dst, "kind": kind, "label": label})

    # Les 12 colonnes lues par les règles du contrat : une seule flèche résumée, pas 12 pointillés.
    add(("ventes.transactions", None), ("ventes.transactions_validees", None), "indirect", "contrôles du contrat")
    for ev in events:
        for o in ev["outputs"]:
            for col, f in o["facets"]["columnLineage"]["fields"].items():
                for inp in f["inputFields"]:
                    t = inp["transformations"][0]
                    direct = t["type"] == "DIRECT"
                    if o["name"] in SUMMARY:
                        if inp["name"] == "ventes.transactions" and inp["field"] == "transaction_id":
                            add((inp["name"], None), (o["name"], None), "direct")
                        continue
                    if not direct and (t.get("subtype") == "GROUP_BY" or
                                       (ev["job"]["name"] == "ventes.validation" and inp["name"] == "ventes.transactions")):
                        continue
                    src = (inp["name"], None if inp["field"] == "*" else inp["field"])
                    dst = (o["name"], col if direct else None)
                    add(src, dst, "masked" if t.get("masking") else ("direct" if direct else "indirect"))
    return {"tables": tables, "edges": edges}


def _place(m: dict, width_of, row_h: float, head_h: float, gap: float, col_gap: list) -> dict:
    """Position de chaque table ; les produits sont alignés sur leur source quand c'est possible."""
    width = {n: width_of(n, rows) for n, rows in m["tables"].items()}
    col_w = {c: max(width[n] for n in names) for c, names in LAYOUT.items()}
    x = {0: 0.0, 1: col_w[0] + col_gap[0]}
    x[2] = x[1] + col_w[1] + col_gap[1]
    align = {"service_client.clients_finance": "service_client.clients_interne",
             "service_client.tickets_masques": "service_client.tickets"}
    box, top = {}, {}
    for c, names in LAYOUT.items():
        y = 0.0
        for n in names:
            if n in align and align[n] in top:
                y = max(y, top[align[n]])
            h = head_h + row_h * len(m["tables"][n])
            box[n] = (x[c], y, width[n], h)
            top[n] = y
            y += h + gap
    return box


def save_png(m: dict, path: Path) -> None:
    import matplotlib.pyplot as plt
    from matplotlib.lines import Line2D
    from matplotlib.patches import Rectangle
    from notebooks import viz

    viz.setup()
    ROW, HEAD, PAD = 0.28, 0.36, 0.15
    fig, ax = plt.subplots(figsize=(13.5, 12))
    ax.set_xlim(-0.2, 13.3)
    renderer = fig.canvas.get_renderer()

    def tw(t, size, bold=False):
        h = ax.text(0, 0, t, fontsize=size, fontweight="bold" if bold else "normal")
        w = h.get_window_extent(renderer).transformed(ax.transData.inverted()).width
        h.remove()
        return w

    def width_of(n, rows):
        ws = [tw(n, 9, True)]
        for r in rows:
            ws.append(tw(r["name"], 8) + (tw("non transmise", 7.5) + 0.25 if r["kind"] == "blocked" else 0))
        return max(ws) + 2 * PAD

    box = _place(m, width_of, ROW, HEAD, 0.55, [1.2, 1.4])
    # y vers le bas dans _place ; on inverse pour matplotlib
    Y = lambda y: -y
    row_y = {}
    for n, (x, y, w, h) in box.items():
        c = column_of(n)
        fill, edge = FILL[c]
        ax.add_patch(Rectangle((x, Y(y + h)), w, h, facecolor="white", edgecolor=edge, linewidth=1))
        ax.add_patch(Rectangle((x, Y(y + HEAD)), w, HEAD, facecolor=fill, edgecolor=edge, linewidth=1))
        ax.text(x + PAD, Y(y + HEAD / 2), n, ha="left", va="center", fontsize=9, fontweight="bold", color=viz.INK)
        for k, r in enumerate(m["tables"][n]):
            yy = Y(y + HEAD + ROW * (k + 0.5))
            row_y[(n, r["name"])] = yy
            blocked = r["kind"] != "normal"
            ax.text(x + PAD, yy, r["name"], ha="left", va="center", fontsize=8,
                    color=viz.INK_2 if blocked else viz.INK, style="italic" if r["kind"] == "summary" else "normal")
            if r["kind"] == "blocked":
                ax.text(x + w - PAD, yy, "non transmise", ha="right", va="center", fontsize=7.5, color=viz.MUTED)
        if n in STEP_LABEL:
            ax.text(x, Y(y) + 0.08, STEP_LABEL[n], ha="left", va="bottom", fontsize=8, color=viz.INK_2)
    for c, t in COLUMN_TITLE.items():
        x = min(box[n][0] for n in LAYOUT[c])
        ax.text(x, 0.62, t, ha="left", va="bottom", fontsize=10, fontweight="bold", color=viz.INK)

    def anchor(n, col, side):
        x, y, w, h = box[n]
        yy = row_y.get((n, col), Y(y + HEAD / 2))
        return (x + w if side == "right" else x), yy

    for e in m["edges"]:
        style = {"direct": dict(color=viz.MUTED, lw=0.8, ls="-"),
                 "indirect": dict(color=viz.MUTED, lw=0.8, ls=(0, (3, 2))),
                 "masked": dict(color=viz.PALETTE[7], lw=1.5, ls="-")}[e["kind"]]
        ax.annotate("", xy=anchor(*e["dst"], "left"), xytext=anchor(*e["src"], "right"),
                    arrowprops=dict(arrowstyle="-|>", shrinkA=1, shrinkB=1, mutation_scale=9,
                                    color=style["color"], lw=style["lw"], linestyle=style["ls"]))
    bottom = min(Y(y + h) for _, y, _, h in box.values())
    handles = [Line2D([], [], color=viz.MUTED, lw=1, label="dépendance directe (la valeur vient de là)"),
               Line2D([], [], color=viz.MUTED, lw=1, ls=(0, (3, 2)),
                      label="dépendance indirecte (filtre, jointure, contrôle)"),
               Line2D([], [], color=viz.PALETTE[7], lw=1.5, label="passage avec masquage")]
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.0, 0.0), ncol=3, frameon=False, fontsize=8)
    ax.set_ylim(bottom - 0.3, 1.0)
    ax.axis("off")
    ax.set_title("Lignage colonne par colonne, des sources au reporting Finance")
    viz.save(fig, path.stem, path.parent.name)
    plt.close(fig)


def save_drawio(m: dict, path: Path) -> None:
    """Écrit un fichier draw.io (format mxGraph, texte XML) : chaque colonne est une cellule,
    les flèches partent de la colonne et y restent attachées quand on déplace un cadre."""
    ROW, HEAD, CHAR, PAD = 22, 28, 7.0, 12

    def width_of(n, rows):
        ws = [len(n) * (CHAR + 0.6)] + [len(r["name"]) * CHAR + (95 if r["kind"] == "blocked" else 0) for r in rows]
        return round(max(ws) + 2 * PAD)

    box = _place(m, width_of, ROW, HEAD, 44, [120, 170])
    OX, OY = 40, 80
    cells, ids = [], {}
    a = lambda s: escape(s, quote=True)

    def vertex(cid, value, style, x, y, w, h, parent="1"):
        cells.append(f'<mxCell id="{cid}" value="{a(value)}" style="{style}" vertex="1" parent="{parent}">'
                     f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')

    for c, t in COLUMN_TITLE.items():
        x = min(box[n][0] for n in LAYOUT[c])
        vertex(f"titre{c}", t, "text;fontStyle=1;fontSize=14;align=left;verticalAlign=middle;", OX + x, 20, 200, 24)
    for k, (n, (x, y, w, h)) in enumerate(box.items()):
        c = column_of(n)
        fill, edge = FILL[c]
        tid = f"t{k}"
        ids[(n, None)] = tid
        vertex(tid, n, f"swimlane;fontStyle=1;fontSize=12;startSize={HEAD};align=left;spacingLeft={PAD - 4};"
               f"fillColor={fill};strokeColor={edge};swimlaneFillColor=#ffffff;rounded=0;collapsible=0;",
               OX + x, OY + y, w, h)
        if n in STEP_LABEL:
            vertex(f"{tid}e", STEP_LABEL[n], "text;fontSize=11;fontColor=#52514e;align=left;verticalAlign=bottom;",
                   OX + x, OY + y - 22, 420, 20)
        for j, r in enumerate(m["tables"][n]):
            rid = f"{tid}r{j}"
            ids[(n, r["name"])] = rid
            color = "#8a8984" if r["kind"] == "blocked" else "#0b0b0b"
            italic = ";fontStyle=2" if r["kind"] == "summary" else ""
            label = r["name"] + ("  (non transmise)" if r["kind"] == "blocked" else "")
            vertex(rid, label, f"text;fontSize=11;align=left;verticalAlign=middle;spacingLeft={PAD - 4};"
                               f"fontColor={color}{italic};", 0, HEAD + j * ROW, w, ROW, parent=tid)
    style = {"direct": "strokeColor=#8a8984;",
             "indirect": "strokeColor=#8a8984;dashed=1;",
             "masked": "strokeColor=#e34948;strokeWidth=2;"}
    for k, e in enumerate(m["edges"]):
        src, dst = ids[e["src"]], ids[e["dst"]]
        cells.append(f'<mxCell id="e{k}" value="{a(e["label"])}" style="endArrow=block;endFill=1;html=1;'
                     f'exitX=1;exitY=0.5;entryX=0;entryY=0.5;fontSize=10;{style[e["kind"]]}" edge="1" parent="1" '
                     f'source="{src}" target="{dst}"><mxGeometry relative="1" as="geometry"/></mxCell>')
    bottom = max(y + h for _, y, _, h in box.values())
    legend = [("dépendance directe (la valeur vient de là)", style["direct"]),
              ("dépendance indirecte (filtre, jointure, contrôle)", style["indirect"]),
              ("passage avec masquage", style["masked"])]
    for k, (txt, st) in enumerate(legend):
        y = OY + bottom + 40 + 24 * k
        cells.append(f'<mxCell id="l{k}" value="" style="endArrow=block;endFill=1;html=1;{st}" edge="1" parent="1">'
                     f'<mxGeometry relative="1" as="geometry"><mxPoint x="{OX}" y="{y}" as="sourcePoint"/>'
                     f'<mxPoint x="{OX + 50}" y="{y}" as="targetPoint"/></mxGeometry></mxCell>')
        vertex(f"l{k}t", txt, "text;fontSize=11;align=left;verticalAlign=middle;", OX + 60, y - 10, 360, 20)
    xml = ('<mxfile host="datamesh-ai-governance"><diagram id="lignage" name="Lignage">'
           '<mxGraphModel grid="1" gridSize="10" page="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
           + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>\n")
    path.write_text(xml, encoding="utf-8")


def draw(events: list[dict], schemas: dict, sources: set, pii: dict, folder: Path) -> None:
    m = model(events, schemas, sources, pii)
    folder.mkdir(parents=True, exist_ok=True)
    save_png(m, folder / "16_lignage.png")
    save_drawio(m, folder / "16_lignage.drawio")
