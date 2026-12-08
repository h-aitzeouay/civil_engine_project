"""
Controle automatique de la mise en page des textes d'une planche (paperspace).

Regle INGENIERIE.COM : aucune ecriture ne deborde de son cadre, et les
ecritures ne se chevauchent ni entre elles ni avec les traits (lignes de
construction, cases du cartouche, contours).

Le controle travaille en coordonnees papier (mm) :
- entites de la presentation, y compris le contenu des blocs (cartouche) ;
- contenu du modelspace vu par chaque fenetre (VIEWPORT), ramene en mm.

Il releve :
- "chevauchement" : deux textes dont les rectangles se recouvrent ;
- "trait" : un trait (LINE, LWPOLYLINE, POLYLINE) qui traverse un texte ;
- "deborde" : un texte vu par une fenetre et coupe par le bord de celle-ci,
  ou un texte de la presentation qui sort du cadre interieur de la planche.

Les rectangles de texte sont mesures avec les polices (ezdxf.bbox, mode
precis), puis retrecis d'une petite marge pour tolerer un trait de renvoi
qui touche le bord d'un texte.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable

from ezdxf import bbox as ezbbox

TEXT_TYPES = {"TEXT", "MTEXT", "ATTRIB"}
MIN_PAPER_HEIGHT_MM = 1.5   # en dessous, illisible sur un tirage A3
LINE_TYPES = {"LINE", "LWPOLYLINE", "POLYLINE"}

# calques jamais controles (fenetres, logo)
SKIP_LAYERS = {"A3_FENETRE", "CARTOUCHE_LOGO"}


@dataclass
class Box:
    x0: float
    y0: float
    x1: float
    y1: float

    def shrink(self, d: float) -> "Box":
        d = min(d, (self.x1 - self.x0) / 2.5, (self.y1 - self.y0) / 2.5)
        return Box(self.x0 + d, self.y0 + d, self.x1 - d, self.y1 - d)

    def overlaps(self, o: "Box") -> bool:
        return self.x0 < o.x1 and o.x0 < self.x1 and self.y0 < o.y1 and o.y0 < self.y1

    def inside(self, o: "Box", tol: float = 0.0) -> bool:
        return (self.x0 >= o.x0 - tol and self.x1 <= o.x1 + tol
                and self.y0 >= o.y0 - tol and self.y1 <= o.y1 + tol)

    def hit_segment(self, a: tuple[float, float], b: tuple[float, float]) -> bool:
        """Le segment ab traverse-t-il le rectangle ? (Liang-Barsky)"""
        x0, y0 = a
        dx, dy = b[0] - x0, b[1] - y0
        t0, t1 = 0.0, 1.0
        for p, q in ((-dx, x0 - self.x0), (dx, self.x1 - x0),
                     (-dy, y0 - self.y0), (dy, self.y1 - y0)):
            if abs(p) < 1e-12:
                if q < 0:
                    return False
                continue
            r = q / p
            if p < 0:
                t0 = max(t0, r)
            else:
                t1 = min(t1, r)
            if t0 > t1:
                return False
        return True

    def as_tuple(self) -> tuple[float, float, float, float]:
        return (round(self.x0, 1), round(self.y0, 1), round(self.x1, 1), round(self.y1, 1))


@dataclass
class TextItem:
    text: str
    box: Box
    layer: str
    source: str          # "papier" ou "fenetre <n>"
    clip: Box | None = None   # cadre que le texte ne doit pas quitter
    height_mm: float = 0.0    # hauteur de caractere sur papier


@dataclass
class Report:
    layout: str
    n_texts: int = 0
    overlaps: list[tuple[str, str, tuple]] = field(default_factory=list)
    crossed: list[tuple[str, str, tuple]] = field(default_factory=list)
    overflow: list[tuple[str, tuple]] = field(default_factory=list)
    small: list[tuple[str, float]] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        """Sans debordement, chevauchement ni trait (les petits textes sont un avertissement)."""
        return not (self.overlaps or self.crossed or self.overflow)

    def summary(self) -> str:
        lines = [f"[{self.layout}] {self.n_texts} textes : "
                 f"{len(self.overflow)} debordement(s), {len(self.overlaps)} chevauchement(s) "
                 f"texte/texte, {len(self.crossed)} texte(s) traverse(s) par un trait, "
                 f"{len(self.small)} texte(s) < {MIN_PAPER_HEIGHT_MM} mm (avertissement)"]
        for t, b in self.overflow:
            lines.append(f"  DEBORDE   {t!r} {b}")
        for a, b, box in self.overlaps:
            lines.append(f"  CHEVAUCHE {a!r} / {b!r} {box}")
        for t, lay, box in self.crossed:
            lines.append(f"  TRAIT     {t!r} (trait calque {lay}) {box}")
        return "\n".join(lines)


def _plain(e: Any) -> str:
    try:
        if e.dxftype() == "MTEXT":
            return e.plain_text().replace("\n", " ").strip()
        return (e.dxf.text or "").strip()
    except Exception:
        return ""


_FONT_CACHE: dict[tuple[str, float], Any] = {}


def _font(e: Any, cap_height: float, width_factor: float = 1.0):
    from ezdxf.fonts import fonts
    name = "arial.ttf"
    try:
        st = e.doc.styles.get(e.dxf.get("style", "Standard"))
        if st is not None and st.dxf.get("font"):
            name = st.dxf.font
            width_factor = float(st.dxf.get("width", 1.0) or 1.0)
    except Exception:
        pass
    key = (name, round(cap_height, 4), round(width_factor, 3))
    f = _FONT_CACHE.get(key)
    if f is None:
        f = fonts.make_font(name, cap_height, width_factor)
        _FONT_CACHE[key] = f
    return f


def _wrap(lines: list[str], width: float, measure) -> list[str]:
    out: list[str] = []
    for line in lines:
        words = line.split(" ")
        cur = ""
        for w in words:
            cand = (cur + " " + w) if cur else w
            if cur and measure(cand) > width:
                out.append(cur)
                cur = w
            else:
                cur = cand
        out.append(cur)
    return out


def _mtext_box(e: Any) -> Box | None:
    """
    Rectangle reel d'un MTEXT (non tourne) : largeur mesuree ligne par ligne
    avec la police du style, retour a la ligne seulement si une largeur de
    reference est definie. La largeur de reference seule ne fait pas foi.
    """
    h = float(e.dxf.get("char_height") or 0)
    rot = float(e.dxf.get("rotation", 0) or 0)
    td = e.dxf.get("text_direction")
    if h <= 0 or abs(rot) > 0.5 or (td is not None and abs(td.y) > 1e-6):
        return None
    font = _font(e, h)
    measure = font.text_width
    lines = e.plain_text().split("\n")
    width = float(e.dxf.get("width", 0) or 0)
    if width > 0:
        lines = _wrap(lines, width, measure)
    w = max((measure(line) for line in lines), default=0.0)
    lsf = float(e.dxf.get("line_spacing_factor", 1.0) or 1.0)
    n = len(lines)
    tot_h = h + (n - 1) * h * 5.0 / 3.0 * lsf + 0.25 * h   # jambages inclus
    ap = int(e.dxf.get("attachment_point", 1) or 1)
    x, y = e.dxf.insert.x, e.dxf.insert.y
    col, row = (ap - 1) % 3, (ap - 1) // 3
    x0 = x - (0.0, w / 2.0, w)[col]
    top = y + (0.0, tot_h / 2.0, tot_h)[row]
    return Box(x0, top - tot_h, x0 + w, top)


def _text_box(e: Any) -> Box | None:
    if e.dxftype() == "MTEXT":
        try:
            b = _mtext_box(e)
            if b is not None:
                return b
        except Exception:
            pass
    return _box_of([e])


def _box_of(entities: Iterable[Any]) -> Box | None:
    try:
        ext = ezbbox.extents(entities, fast=False)
    except Exception:
        return None
    if not ext.has_data:
        return None
    return Box(ext.extmin.x, ext.extmin.y, ext.extmax.x, ext.extmax.y)


def _flatten(entities: Iterable[Any], depth: int = 0) -> Iterable[Any]:
    """Entites a plat, blocs (INSERT) eclates dans le repere de la presentation."""
    for e in entities:
        if e.dxftype() == "INSERT" and depth < 4:
            try:
                yield from _flatten(e.virtual_entities(), depth + 1)
            except Exception:
                continue
        else:
            yield e


def _segments(e: Any) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    t = e.dxftype()
    if t == "LINE":
        s, f = e.dxf.start, e.dxf.end
        return [((s.x, s.y), (f.x, f.y))]
    pts: list[tuple[float, float]] = []
    closed = False
    if t == "LWPOLYLINE":
        pts = [(p[0], p[1]) for p in e.get_points("xy")]
        closed = e.closed
    elif t == "POLYLINE":
        try:
            pts = [(v.dxf.location.x, v.dxf.location.y) for v in e.vertices]
            closed = e.is_closed
        except Exception:
            pts = []
    if closed and len(pts) > 2:
        pts.append(pts[0])
    return list(zip(pts, pts[1:]))


def _collect(entities: Iterable[Any], source: str, clip: Box | None,
             to_paper=None) -> tuple[list[TextItem], list[tuple[str, tuple, tuple]]]:
    texts: list[TextItem] = []
    segs: list[tuple[str, tuple, tuple]] = []
    for e in _flatten(entities):
        layer = e.dxf.get("layer", "0")
        if layer in SKIP_LAYERS:
            continue
        t = e.dxftype()
        if t in TEXT_TYPES:
            s = _plain(e)
            h = float((e.dxf.get("char_height") if t == "MTEXT" else e.dxf.get("height")) or 0)
            if not s or h < 0.05:
                continue
            b = _text_box(e)
            if b is None:
                continue
            hp = h
            if to_paper:
                b = to_paper(b)
                hp = h * to_paper.k
            texts.append(TextItem(s, b, layer, source, clip, hp))
        elif t in LINE_TYPES:
            for a, c in _segments(e):
                if to_paper:
                    a, c = to_paper(a), to_paper(c)
                segs.append((layer, a, c))
    return texts, segs


def check_layout(doc: Any, layout_name: str, margin_mm: float = 0.25,
                 sheet_frame: Box | None = Box(3.0, 3.0, 417.0, 294.0)) -> Report:
    """Controle une presentation (paperspace) et renvoie un rapport."""
    psp = doc.layouts.get(layout_name)
    rep = Report(layout_name)

    paper_ents = [e for e in psp if e.dxftype() != "VIEWPORT"]
    texts, segs = _collect(paper_ents, "papier", sheet_frame)

    msp = doc.modelspace()
    for i, vp in enumerate(e for e in psp if e.dxftype() == "VIEWPORT"):
        if vp.dxf.get("id", 2) == 1:
            continue  # fenetre "papier" globale
        cx, cy = vp.dxf.center.x, vp.dxf.center.y
        w, h = vp.dxf.width, vp.dxf.height
        vcx, vcy = vp.dxf.view_center_point.x, vp.dxf.view_center_point.y
        k = h / vp.dxf.view_height       # mm papier par unite modele
        win = Box(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
        mwin = Box(vcx - w / 2 / k, vcy - h / 2 / k, vcx + w / 2 / k, vcy + h / 2 / k)

        def to_paper(obj, k=k, cx=cx, cy=cy, vcx=vcx, vcy=vcy):
            if isinstance(obj, Box):
                return Box(cx + (obj.x0 - vcx) * k, cy + (obj.y0 - vcy) * k,
                           cx + (obj.x1 - vcx) * k, cy + (obj.y1 - vcy) * k)
            return (cx + (obj[0] - vcx) * k, cy + (obj[1] - vcy) * k)

        visible = []
        for e in msp:
            b = _text_box(e) if e.dxftype() in TEXT_TYPES else None
            if e.dxftype() in TEXT_TYPES:
                if b is not None and b.overlaps(mwin):
                    visible.append(e)
            else:
                try:
                    ext = ezbbox.extents([e], fast=True)
                    if ext.has_data and Box(ext.extmin.x, ext.extmin.y,
                                            ext.extmax.x, ext.extmax.y).overlaps(mwin):
                        visible.append(e)
                except Exception:
                    continue
        to_paper.k = k
        t2, s2 = _collect(visible, f"fenetre {i}", win, to_paper)
        texts += t2
        # traits du modelspace coupes au cadre de la fenetre : on garde le segment
        segs += s2

    rep.n_texts = len(texts)
    boxes = [(ti, ti.box.shrink(margin_mm)) for ti in texts]

    for ti, b in boxes:
        if 0 < ti.height_mm < MIN_PAPER_HEIGHT_MM - 1e-6:
            rep.small.append((ti.text[:40], round(ti.height_mm, 2)))
        if ti.clip is not None and not ti.box.inside(ti.clip, tol=0.2):
            rep.overflow.append((ti.text[:50], ti.box.as_tuple()))

    for i in range(len(boxes)):
        ti, bi = boxes[i]
        for j in range(i + 1, len(boxes)):
            tj, bj = boxes[j]
            if bi.overlaps(bj):
                if ti.text == tj.text and abs(bi.x0 - bj.x0) < 0.5 and abs(bi.y0 - bj.y0) < 0.5:
                    continue  # doublon exact (meme texte au meme endroit)
                rep.overlaps.append((ti.text[:40], tj.text[:40], ti.box.as_tuple()))

    for ti, b in boxes:
        for layer, a, c in segs:
            if b.hit_segment(a, c):
                rep.crossed.append((ti.text[:40], layer, ti.box.as_tuple()))
                break
    return rep


def check_document(doc: Any) -> list[Report]:
    """Controle toutes les presentations du document."""
    return [check_layout(doc, lay.name) for lay in doc.layouts if lay.name != "Model"]
