"""Petit moteur de schémas : cadres taillés sur leur texte, exportés en PNG et en draw.io.

Les deux sorties viennent de la MÊME géométrie (en pouces) : ce qu'on voit dans l'image est
ce qu'on retrouve, modifiable, dans draw.io (diagrams.net, open source, Apache 2.0).

Usage :
    d = Diagram()
    a = d.box("a", [("Titre", 10, True), ("détail", 8, False)], fill=..., edge=...)
    g = d.group("g", "Étape 1", [a, ...])            # empile ses cadres verticalement
    d.place(g, x, y) ; d.arrow(g, h, label="...")
    d.save(dossier, "nom")
Les tailles de texte sont mesurées par le moteur de rendu de matplotlib, pas estimées.
"""

from dataclasses import dataclass, field
from html import escape
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, Rectangle  # noqa: E402

PAD, LINE_GAP, GROUP_PAD, TITLE_GAP, STACK_GAP = 0.12, 0.05, 0.14, 0.08, 0.12
PX = 100                     # draw.io : 1 pouce = 100 px
_fig = plt.figure(figsize=(10, 10), dpi=100)
_renderer = _fig.canvas.get_renderer()


def text_size(text: str, size: float, bold: bool = False) -> tuple[float, float]:
    """Largeur et hauteur réelles d'un texte, en pouces."""
    t = _fig.text(0, 0, text, fontsize=size, fontweight="bold" if bold else "normal")
    bb = t.get_window_extent(_renderer)
    t.remove()
    return bb.width / _fig.dpi, bb.height / _fig.dpi


@dataclass
class Box:
    id: str
    lines: list                       # [(texte, taille, gras, couleur ou None)]
    fill: str = "#ffffff"
    edge: str = "#52514e"
    dashed: bool = False
    x: float = 0.0
    y: float = 0.0                    # coin haut-gauche, y vers le bas
    w: float = 0.0
    h: float = 0.0
    min_w: float = 0.0

    def measure(self) -> None:
        sizes = [text_size(t, s, b) for t, s, b, _ in self.lines]
        self.w = max(self.min_w, max(w for w, _ in sizes) + 2 * PAD)
        self.h = sum(h for _, h in sizes) + LINE_GAP * (len(sizes) - 1) + 2 * PAD


@dataclass
class Group:
    id: str
    title: str
    children: list
    fill: str = "#f4f3f0"
    edge: str = "#8a8984"
    title_size: float = 10.5
    x: float = 0.0
    y: float = 0.0
    w: float = 0.0
    h: float = 0.0
    horizontal: bool = False
    same_width: bool = True

    def measure(self) -> None:
        for c in self.children:
            c.measure()
        tw, th = text_size(self.title, self.title_size, True)
        self._th = th
        if self.horizontal:
            inner_w = sum(c.w for c in self.children) + STACK_GAP * (len(self.children) - 1)
            inner_h = max(c.h for c in self.children)
            if self.same_width:
                hmax = inner_h
                for c in self.children:
                    c.h = hmax
        else:
            cw = max(max(c.w for c in self.children), tw if self.same_width else 0)
            if self.same_width:
                for c in self.children:
                    c.w = cw
            inner_w = cw
            inner_h = sum(c.h for c in self.children) + STACK_GAP * (len(self.children) - 1)
        self.w = max(inner_w, tw) + 2 * GROUP_PAD
        self.h = th + TITLE_GAP + inner_h + 2 * GROUP_PAD

    def layout(self) -> None:
        cx, cy = self.x + GROUP_PAD, self.y + GROUP_PAD + self._th + TITLE_GAP
        for c in self.children:
            c.x, c.y = cx, cy
            if self.horizontal:
                cx += c.w + STACK_GAP
            else:
                cy += c.h + STACK_GAP


@dataclass
class Arrow:
    src: object
    dst: object
    label: str = ""
    dashed: bool = False
    color: str = "#52514e"
    side: str = "h"                   # h : de droite à gauche ; v : de bas en haut ou haut en bas


@dataclass
class Diagram:
    items: list = field(default_factory=list)
    arrows: list = field(default_factory=list)
    notes: list = field(default_factory=list)     # (texte, x, y, taille, couleur)
    title: str = ""

    def box(self, id, lines, **kw) -> Box:
        b = Box(id, [(t, s, bold, c) for t, s, bold, *rest in lines for c in [rest[0] if rest else None]], **kw)
        b.measure()                    # taille connue dès la création : on peut s'en servir pour placer
        return b

    def group(self, id, title, children, **kw) -> Group:
        g = Group(id, title, children, **kw)
        g.measure()
        return g

    def place(self, item, x, y) -> None:
        if isinstance(item, Box) and not item.w:
            item.measure()
        item.x, item.y = x, y
        if isinstance(item, Group):
            item.layout()
        self.items.append(item)

    def arrow(self, src, dst, label="", dashed=False, color="#52514e", side="h") -> None:
        self.arrows.append(Arrow(src, dst, label, dashed, color, side))

    def note(self, text, x, y, size=8.5, color="#52514e") -> None:
        self.notes.append((text, x, y, size, color))

    # ------------------------------------------------------------------ géométrie des flèches
    @staticmethod
    def _ends(a: Arrow):
        s, d = a.src, a.dst
        if a.side == "h":
            top = max(s.y, d.y)
            bot = min(s.y + s.h, d.y + d.h)
            y = (top + bot) / 2 if bot > top else (s.y + s.h / 2 + d.y + d.h / 2) / 2
            if s.x + s.w <= d.x:
                return (s.x + s.w, y), (d.x, y)
            return (s.x, y), (d.x + d.w, y)
        left = max(s.x, d.x)
        right = min(s.x + s.w, d.x + d.w)
        x = (left + right) / 2 if right > left else (s.x + s.w / 2 + d.x + d.w / 2) / 2
        if s.y + s.h <= d.y:
            return (x, s.y + s.h), (x, d.y)
        return (x, s.y), (x, d.y + d.h)

    def _all_boxes(self):
        for it in self.items:
            yield it
            if isinstance(it, Group):
                yield from it.children

    def extent(self):
        xs = [b.x + b.w for b in self._all_boxes()] + [x + text_size(t, s)[0] for t, x, y, s, _ in self.notes]
        ys = [b.y + b.h for b in self._all_boxes()] + [y + text_size(t, s)[1] for t, x, y, s, _ in self.notes]
        return max(xs), max(ys)

    # ------------------------------------------------------------------ PNG
    def save_png(self, path: Path, margin: float = 0.3) -> None:
        W, H = self.extent()
        top = 0.55 if self.title else 0.0
        fig = plt.figure(figsize=(W + 2 * margin, H + 2 * margin + top), dpi=150)
        ax = fig.add_axes([0, 0, 1, 1])
        ax.set_xlim(-margin, W + margin)
        ax.set_ylim(H + margin, -margin - top)
        ax.axis("off")
        fig.patch.set_facecolor("#fcfcfb")
        if self.title:
            ax.text(0, -top + 0.05, self.title, fontsize=13, fontweight="bold", va="top", color="#0b0b0b")
        for it in self.items:
            if isinstance(it, Group):
                ax.add_patch(Rectangle((it.x, it.y), it.w, it.h, facecolor=it.fill, edgecolor=it.edge, lw=1))
                ax.text(it.x + GROUP_PAD, it.y + GROUP_PAD, it.title, fontsize=it.title_size, fontweight="bold",
                        va="top", ha="left", color="#0b0b0b")
                for c in it.children:
                    self._draw_box(ax, c)
            else:
                self._draw_box(ax, it)
        for a in self.arrows:
            (x1, y1), (x2, y2) = self._ends(a)
            ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=11, lw=1.1,
                                         color=a.color, linestyle=(0, (4, 3)) if a.dashed else "-",
                                         shrinkA=0, shrinkB=0))
            if a.label:
                mx, my = (x1 + x2) / 2, (y1 + y2) / 2
                ax.text(mx, my - 0.05 if a.side == "h" else my, a.label, fontsize=7.5, color="#52514e",
                        ha="center" if a.side == "h" else "left", va="bottom" if a.side == "h" else "center",
                        backgroundcolor="#fcfcfb")
        for t, x, y, s, c in self.notes:
            ax.text(x, y, t, fontsize=s, color=c, va="top", ha="left")
        path.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(path, dpi=150, facecolor=fig.get_facecolor())
        plt.close(fig)

    @staticmethod
    def _draw_box(ax, b: Box) -> None:
        ax.add_patch(Rectangle((b.x, b.y), b.w, b.h, facecolor=b.fill, edgecolor=b.edge, lw=1.1,
                               linestyle=(0, (4, 3)) if b.dashed else "-"))
        y = b.y + PAD
        for t, s, bold, c in b.lines:
            ax.text(b.x + PAD, y, t, fontsize=s, fontweight="bold" if bold else "normal", va="top", ha="left",
                    color=c or "#0b0b0b")
            y += text_size(t, s, bold)[1] + LINE_GAP

    # ------------------------------------------------------------------ draw.io
    def save_drawio(self, path: Path) -> None:
        cells, ids = [], {}
        a = lambda s: escape(s, quote=True)
        px = lambda v: round(v * PX, 1)
        pt = lambda s: round(s * PX / 72, 1)

        def html(lines):
            parts = []
            for t, s, bold, c in lines:
                st = f"font-size:{pt(s)}px;" + ("font-weight:bold;" if bold else "") + (f"color:{c};" if c else "")
                parts.append(f'<span style="{st}">{escape(t)}</span>')
            return "<br>".join(parts)

        def vertex(cid, value, style, x, y, w, h, parent="1"):
            cells.append(f'<mxCell id="{cid}" value="{a(value)}" style="{style}" vertex="1" parent="{parent}">'
                         f'<mxGeometry x="{px(x)}" y="{px(y)}" width="{px(w)}" height="{px(h)}" as="geometry"/>'
                         f"</mxCell>")

        n = 0
        for it in self.items:
            n += 1
            if isinstance(it, Group):
                gid = f"g{n}"
                ids[id(it)] = gid
                vertex(gid, it.title, f"swimlane;horizontal=1;startSize={px(self._title_h(it))};fontStyle=1;"
                       f"fontSize={pt(it.title_size)};align=left;spacingLeft={px(GROUP_PAD) - 4};fillColor={it.fill};"
                       f"swimlaneFillColor={it.fill};strokeColor={it.edge};rounded=0;collapsible=0;html=1;",
                       it.x, it.y, it.w, it.h)
                for k, c in enumerate(it.children):
                    cid = f"{gid}b{k}"
                    ids[id(c)] = cid
                    vertex(cid, html(c.lines), self._box_style(c), c.x - it.x, c.y - it.y, c.w, c.h, parent=gid)
            else:
                bid = f"b{n}"
                ids[id(it)] = bid
                vertex(bid, html(it.lines), self._box_style(it), it.x, it.y, it.w, it.h)
        for k, ar in enumerate(self.arrows):
            st = ("endArrow=block;endFill=1;html=1;fontSize=10;strokeColor=" + ar.color + ";" +
                  ("dashed=1;" if ar.dashed else "") +
                  ("exitX=1;exitY=0.5;entryX=0;entryY=0.5;" if ar.side == "h" else ""))
            cells.append(f'<mxCell id="e{k}" value="{a(ar.label)}" style="{st}" edge="1" parent="1" '
                         f'source="{ids[id(ar.src)]}" target="{ids[id(ar.dst)]}">'
                         f'<mxGeometry relative="1" as="geometry"/></mxCell>')
        for k, (t, x, y, s, c) in enumerate(self.notes):
            w, h = text_size(t, s)
            vertex(f"n{k}", t, f"text;html=1;align=left;verticalAlign=top;fontSize={pt(s)};fontColor={c};",
                   x, y, w + 0.1, h + 0.05)
        if self.title:
            vertex("titre", self.title, "text;html=1;align=left;verticalAlign=top;fontSize=18;fontStyle=1;",
                   0, -0.55, 12, 0.4)
        xml = ('<mxfile host="datamesh-ai-governance"><diagram id="schema" name="Schéma">'
               '<mxGraphModel grid="1" gridSize="10" page="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
               + "".join(cells) + "</root></mxGraphModel></diagram></mxfile>\n")
        path.write_text(xml, encoding="utf-8")

    @staticmethod
    def _title_h(g: Group) -> float:
        return GROUP_PAD + g._th + TITLE_GAP / 2

    @staticmethod
    def _box_style(b: Box) -> str:
        return (f"rounded=0;whiteSpace=wrap;html=1;align=left;verticalAlign=top;spacingLeft={px_(PAD) - 4};"
                f"spacingTop={px_(PAD) - 6};fillColor={b.fill};strokeColor={b.edge};" + ("dashed=1;" if b.dashed else ""))

    def save(self, folder: Path, name: str) -> None:
        self.save_png(folder / f"{name}.png")
        self.save_drawio(folder / f"{name}.drawio")


def px_(v: float) -> float:
    return round(v * PX, 1)
