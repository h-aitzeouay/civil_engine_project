"""
Placement automatique des etiquettes d'un plan (anti-chevauchement).

Regle INGENIERIE.COM : les ecritures ne se chevauchent pas entre elles et ne
sont pas traversees par les traits de construction ; une etiquette deplacee
garde une ligne de renvoi vers son objet.

Principe, apres le trace du plan :
1. on mesure chaque texte (polices reelles) et on releve tous les traits ;
2. les textes d'une meme etiquette (lignes empilees, meme calque, meme x)
   forment un groupe, deplace d'un bloc ; une ligne de renvoi dont une
   extremite touche le groupe lui est rattachee ;
3. un groupe libre reste en place et devient un obstacle ; un groupe en
   conflit est essaye sur des positions de plus en plus eloignees (anneaux)
   jusqu'a la premiere position libre, dans l'emprise du plan ;
4. le groupe deplace est relie a son objet : la ligne de renvoi rattachee
   est prolongee jusqu'a la nouvelle position, sinon une ligne de renvoi
   est creee depuis l'ancienne position.
"""
from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Iterable

from civil_engine.plans.text_qa import Box, _segments, _text_box

CELL = 0.5            # pas de la grille d'index spatial (m)
GAP = 0.02            # degagement mini autour d'une etiquette (m) : 1 mm a 1/50


@dataclass
class Group:
    texts: list[Any]
    box: Box
    layer: str
    height: float
    leaders: list[tuple[Any, int]] = field(default_factory=list)  # (LINE, extremite collee)


class _Index:
    """Index spatial simple (grille) pour segments et rectangles."""

    def __init__(self) -> None:
        self.segs: dict[tuple[int, int], list[int]] = defaultdict(list)
        self.seg_list: list[tuple[tuple[float, float], tuple[float, float], Any]] = []
        self.boxes: dict[tuple[int, int], list[int]] = defaultdict(list)
        self.box_list: list[tuple[Box, Any]] = []

    @staticmethod
    def _cells(x0, y0, x1, y1):
        for i in range(int(math.floor(x0 / CELL)), int(math.floor(x1 / CELL)) + 1):
            for j in range(int(math.floor(y0 / CELL)), int(math.floor(y1 / CELL)) + 1):
                yield (i, j)

    def add_seg(self, a, b, owner=None) -> None:
        k = len(self.seg_list)
        self.seg_list.append((a, b, owner))
        for c in self._cells(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])):
            self.segs[c].append(k)

    def add_box(self, box: Box, owner=None) -> None:
        k = len(self.box_list)
        self.box_list.append((box, owner))
        for c in self._cells(box.x0, box.y0, box.x1, box.y1):
            self.boxes[c].append(k)

    def free(self, box: Box, ignore=()) -> bool:
        seen_s, seen_b = set(), set()
        for c in self._cells(box.x0, box.y0, box.x1, box.y1):
            for k in self.boxes.get(c, ()):
                if k in seen_b:
                    continue
                seen_b.add(k)
                b, owner = self.box_list[k]
                if owner is not None and owner in ignore:
                    continue
                if box.overlaps(b):
                    return False
            for k in self.segs.get(c, ()):
                if k in seen_s:
                    continue
                seen_s.add(k)
                a, b, owner = self.seg_list[k]
                if owner is not None and owner in ignore:
                    continue
                if box.hit_segment(a, b):
                    return False
        return True

    def seg_clear_of_boxes(self, a, b, ignore=(), skip_containing=None) -> bool:
        """Un segment (ligne de renvoi) ne doit traverser aucun texte."""
        seen = set()
        for c in self._cells(min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])):
            for k in self.boxes.get(c, ()):
                if k in seen:
                    continue
                seen.add(k)
                bx, owner = self.box_list[k]
                if owner is not None and owner in ignore:
                    continue
                if skip_containing is not None and bx.x0 <= skip_containing[0] <= bx.x1 \
                        and bx.y0 <= skip_containing[1] <= bx.y1:
                    continue
                if bx.hit_segment(a, b):
                    return False
        return True


def _union(boxes: Iterable[Box]) -> Box:
    bs = list(boxes)
    return Box(min(b.x0 for b in bs), min(b.y0 for b in bs),
               max(b.x1 for b in bs), max(b.y1 for b in bs))


def _height(e) -> float:
    return float((e.dxf.get("char_height") if e.dxftype() == "MTEXT" else e.dxf.get("height")) or 0)


def _group_texts(items: list[tuple[Any, Box]]) -> list[Group]:
    """Lignes d'une meme etiquette : meme calque, meme x, empilees serrees."""
    items = sorted(items, key=lambda it: (it[0].dxf.layer, round(it[1].x0, 2), -it[1].y1))
    groups: list[Group] = []
    for e, b in items:
        h = _height(e)
        g = groups[-1] if groups else None
        if (g is not None and g.layer == e.dxf.layer and abs(g.box.x0 - b.x0) < 0.02
                and 0 <= g.box.y0 - b.y1 < 1.2 * h and abs(g.height - h) < 0.03):
            g.texts.append(e)
            g.box = _union([g.box, b])
        else:
            groups.append(Group([e], b, e.dxf.layer, h))
    return groups


def _nearest_on_box(box: Box, p: tuple[float, float]) -> tuple[float, float]:
    """Point du contour du rectangle le plus proche de p (p hors du rectangle)."""
    x = min(max(p[0], box.x0), box.x1)
    y = min(max(p[1], box.y0), box.y1)
    if box.x0 < x < box.x1 and box.y0 < y < box.y1:
        # p a l'interieur : on sort par le bord le plus proche
        d = [(x - box.x0, (box.x0, y)), (box.x1 - x, (box.x1, y)),
             (y - box.y0, (x, box.y0)), (box.y1 - y, (x, box.y1))]
        return min(d)[1]
    return (x, y)


def _exit_point(idx: "_Index", p, tip, own) -> tuple[float, float]:
    """
    Si p est dans le rectangle d'un autre texte, depart de la ligne de renvoi
    au bord de ce rectangle (sur le segment p -> tip), pour ne pas le barrer.
    """
    dx, dy = tip[0] - p[0], tip[1] - p[1]
    best = 0.0
    for bx, owner in idx.box_list:
        if owner is own or not (bx.x0 < p[0] < bx.x1 and bx.y0 < p[1] < bx.y1):
            continue
        ts = []
        if dx > 1e-12:
            ts.append((bx.x1 - p[0]) / dx)
        elif dx < -1e-12:
            ts.append((bx.x0 - p[0]) / dx)
        if dy > 1e-12:
            ts.append((bx.y1 - p[1]) / dy)
        elif dy < -1e-12:
            ts.append((bx.y0 - p[1]) / dy)
        if ts:
            best = max(best, min(ts))
    t = min(1.0, best * 1.02 + (0.0 if best == 0 else 0.01))
    return (p[0] + dx * t, p[1] + dy * t)


def _candidates(step: float, radius: float):
    """Decalages (dx, dy) par anneaux croissants ; verticaux/horizontaux d'abord."""
    yield (0.0, 0.0)
    r = step
    while r <= radius + 1e-9:
        n = max(8, int(2 * math.pi * r / step))
        ring = [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n)) for k in range(n)]
        ring.sort(key=lambda d: min(abs(d[0]), abs(d[1])))
        yield from ring
        r += step


def declutter_labels(
    msp: Any,
    entities: list[Any],
    fixed_layers: set[str],
    leader_layer: str = "RENVOIS_FERRAILLAGE",
    max_label_height: float = 0.15,
    search_radius: float = 3.0,
    bounds: Box | None = None,
) -> dict[str, int]:
    """
    Deplace les etiquettes en conflit parmi `entities` (entites du plan).

    fixed_layers : calques dont les textes ne bougent jamais (axes, cotes).
    Les textes plus hauts que max_label_height (titres) ne bougent pas.
    bounds : zone que les etiquettes ne doivent pas quitter (defaut : emprise
    des entites, agrandie de 1 m).
    Retourne {"labels", "moved", "unresolved"}.
    """
    idx = _Index()
    movable: list[tuple[Any, Box]] = []
    leaders: list[Any] = []
    all_boxes: list[Box] = []

    for e in entities:
        t = e.dxftype()
        if t in ("TEXT", "MTEXT"):
            b = _text_box(e)
            if b is None:
                continue
            all_boxes.append(b)
            if e.dxf.layer not in fixed_layers and _height(e) <= max_label_height \
                    and abs(float(e.dxf.get("rotation", 0) or 0)) < 0.5:
                movable.append((e, b))
            else:
                idx.add_box(b, None)
        elif t in ("LINE", "LWPOLYLINE", "POLYLINE"):
            if t == "LINE" and e.dxf.layer == leader_layer:
                leaders.append(e)
                continue
            for a, c in _segments(e):
                idx.add_seg(a, c, None)
        elif t == "CIRCLE":
            cx, cy, r = e.dxf.center.x, e.dxf.center.y, e.dxf.radius
            pts = [(cx + r * math.cos(k * math.pi / 6), cy + r * math.sin(k * math.pi / 6)) for k in range(13)]
            for a, c in zip(pts, pts[1:]):
                idx.add_seg(a, c, None)

    if not movable:
        return {"labels": 0, "moved": 0, "unresolved": 0}
    if bounds is None:
        bounds = _union(all_boxes + [b for _, b in movable])
        bounds = Box(bounds.x0 - 1.0, bounds.y0 - 1.0, bounds.x1 + 1.0, bounds.y1 + 1.0)

    groups = _group_texts(movable)

    # Lignes de renvoi rattachees a un groupe (une extremite au contact)
    attached: set[int] = set()
    for li, ln in enumerate(leaders):
        ends = [(ln.dxf.start.x, ln.dxf.start.y), (ln.dxf.end.x, ln.dxf.end.y)]
        for g in groups:
            grow = Box(g.box.x0 - 0.15, g.box.y0 - 0.15, g.box.x1 + 0.15, g.box.y1 + 0.15)
            hit = [k for k, p in enumerate(ends) if grow.x0 <= p[0] <= grow.x1 and grow.y0 <= p[1] <= grow.y1]
            if len(hit) == 1:
                g.leaders.append((ln, hit[0]))
                attached.add(li)
                break
    for li, ln in enumerate(leaders):
        owner = None
        for g in groups:
            if any(l is ln for l, _ in g.leaders):
                owner = g
        idx.add_seg((ln.dxf.start.x, ln.dxf.start.y), (ln.dxf.end.x, ln.dxf.end.y), owner)

    # 1er passage : les groupes libres restent et deviennent des obstacles.
    def is_free(g: Group, box: Box) -> bool:
        return idx.free(box.shrink(-GAP), ignore=(g,))

    # obstacles provisoires : tous les groupes, pour juger chacun contre les autres
    for g in groups:
        idx.add_box(g.box, g)
    conflicted = [g for g in groups if not is_free(g, g.box)]
    # on retire les groupes en conflit de l'index (ils seront replaces)
    keep = {id(g) for g in conflicted}
    idx.box_list = [(b, o) if not (o is not None and id(o) in keep) else (Box(0, 0, 0, 0), None)
                    for b, o in idx.box_list]

    moved = unresolved = 0
    conflicted.sort(key=lambda g: -(g.box.x1 - g.box.x0) * (g.box.y1 - g.box.y0))
    for g in conflicted:
        step = max(0.05, g.height * 0.8)
        cx0, cy0 = (g.box.x0 + g.box.x1) / 2.0, (g.box.y0 + g.box.y1) / 2.0
        if g.leaders:
            ln, k = g.leaders[0]
            far = ln.dxf.end if k == 0 else ln.dxf.start
            anchor = (far.x, far.y)
        else:
            anchor = (cx0, cy0)
        chosen = None
        for dx, dy in _candidates(step, search_radius):
            nb = Box(g.box.x0 + dx, g.box.y0 + dy, g.box.x1 + dx, g.box.y1 + dy)
            if not nb.inside(bounds):
                continue
            if not is_free(g, nb):
                continue
            if dx or dy:
                tip = _nearest_on_box(nb, anchor)
                # la ligne de renvoi peut partir de l'interieur d'un texte
                # qui recouvre son point d'ancrage (c'est ce texte qu'on fuit)
                if not idx.seg_clear_of_boxes(anchor, tip, ignore=(g,), skip_containing=anchor):
                    continue
            chosen = (dx, dy, nb)
            break
        if chosen is None:
            idx.add_box(g.box, g)
            unresolved += 1
            continue
        dx, dy, nb = chosen
        if dx or dy:
            for e in g.texts:
                e.translate(dx, dy, 0)
            tip = _nearest_on_box(nb, anchor)
            if g.leaders:
                for ln, k in g.leaders:
                    if k == 0:
                        ln.dxf.start = (tip[0], tip[1], 0)
                    else:
                        ln.dxf.end = (tip[0], tip[1], 0)
            elif math.hypot(dx, dy) > 1.5 * g.height:
                start = _exit_point(idx, anchor, tip, g)
                msp.add_line(start, tip, dxfattribs={"layer": leader_layer})
            idx.add_seg(anchor, tip, g)
            moved += 1
        g.box = nb
        idx.add_box(nb, g)
    return {"labels": len(groups), "moved": moved, "unresolved": unresolved}
