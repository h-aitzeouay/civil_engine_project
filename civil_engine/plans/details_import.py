from __future__ import annotations

"""
Import de details types complementaires (poteau, semelle, coupes de poutres,
chainage, ferraillage escalier...) depuis un gabarit DXF, pour les integrer
au plan d'execution final.

Le gabarit `templates/details_standards.dxf` est insere comme bloc, mis a
l'echelle pour tenir dans une largeur cible et place dans une zone dediee.
"""

from pathlib import Path
from typing import Any

import ezdxf
from ezdxf import bbox
from ezdxf.addons import Importer


TEMPLATE = Path(__file__).resolve().parent / "templates" / "details_standards.dxf"
BLOCK_NAME = "DETAILS_IMPORTES"


def place_standard_details(
    doc: Any,
    x_left: float,
    y_top: float,
    target_width: float = 26.0,
    title: str = "D4 - DETAILS TYPES COMPLEMENTAIRES",
    title_layer: str = "DETAILS_TITRES",
) -> bool:
    """
    Importe le gabarit de details et l'insere dans le modelspace de `doc`,
    coin haut-gauche du contenu place a (x_left, y_top), largeur = target_width.
    Retourne True si insere.
    """
    if not TEMPLATE.exists():
        return False
    try:
        src = ezdxf.readfile(str(TEMPLATE))
        bb = bbox.extents(src.modelspace(), fast=True)
        if not bb.has_data:
            return False

        src_w = bb.extmax.x - bb.extmin.x
        src_h = bb.extmax.y - bb.extmin.y
        if src_w <= 0:
            return False
        scale = target_width / src_w
        sh = src_h * scale

        # Creer le bloc (une seule fois) a partir du modelspace du gabarit.
        if BLOCK_NAME not in doc.blocks:
            blk = doc.blocks.new(BLOCK_NAME)
            imp = Importer(src, doc)
            imp.import_modelspace(target_layout=blk)
            imp.finalize()

        # Placement : contenu (xmin, ymax) du gabarit -> (x_left, y_top).
        insert = (x_left - scale * bb.extmin.x, y_top - scale * bb.extmax.y)
        doc.modelspace().add_blockref(
            BLOCK_NAME, insert=insert,
            dxfattribs={"xscale": scale, "yscale": scale, "rotation": 0},
        )

        # Cadre + titre du panneau.
        msp = doc.modelspace()
        if title_layer not in doc.layers:
            doc.layers.add(title_layer, color=7)
        x0, y0, x1, y1 = x_left, y_top - sh, x_left + target_width, y_top
        msp.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1 + 0.8), (x0, y1 + 0.8)],
                           close=True, dxfattribs={"layer": title_layer})
        msp.add_text(title, dxfattribs={"layer": title_layer, "height": 0.35,
                                        "insert": (x0 + 0.3, y1 + 0.2)})
        return True
    except Exception:
        return False


# --------------------------------------------------------------------------
# Details types repartis sur plusieurs planches A3 lisibles
# --------------------------------------------------------------------------

# Zone utile d'une planche A3 a 1/50 (fenetre 402 x 235 mm, un peu de marge).
SHEET_ZONE_M = (19.6, 11.4)
ZONE_TITLE_M = 0.9          # bande de titre en haut de chaque zone
ITEM_GAP_M = 0.6            # ecart entre deux details
TARGET_TEXT_M = 0.09        # hauteur de texte visee (1.8 mm a 1/50)


def _detail_groups(msp) -> list[list[Any]]:
    """Regroupe les entites du gabarit qui se touchent (detail + son cadre)."""
    items = []
    for e in msp:
        try:
            x = bbox.extents([e], fast=True)
        except Exception:
            continue
        if x.has_data:
            items.append((e, (x.extmin.x, x.extmin.y, x.extmax.x, x.extmax.y)))
    parent = list(range(len(items)))

    def find(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(items)):
        a = items[i][1]
        for j in range(i + 1, len(items)):
            b = items[j][1]
            if a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]:
                parent[find(i)] = find(j)
    groups: dict[int, list[Any]] = {}
    for i, (e, _) in enumerate(items):
        groups.setdefault(find(i), []).append(e)
    return list(groups.values())


def _median_text_height(entities: list[Any]) -> float | None:
    hs: list[float] = []

    def walk(ents, depth=0):
        for v in ents:
            t = v.dxftype()
            if t == "INSERT" and depth < 4:
                try:
                    walk(v.virtual_entities(), depth + 1)
                except Exception:
                    pass
            elif t == "MTEXT":
                hs.append(float(v.dxf.char_height))
            elif t == "TEXT":
                hs.append(float(v.dxf.height))
    walk(entities)
    hs = sorted(h for h in hs if h > 0)
    return hs[len(hs) // 2] if hs else None


def place_standard_details_sheets(
    doc: Any,
    x_left: float,
    y_top: float,
    title: str = "D4 - DETAILS TYPES COMPLEMENTAIRES",
    title_layer: str = "DETAILS_TITRES",
    zone_gap: float = 3.0,
) -> list[dict[str, float]]:
    """
    Place les details types du gabarit, detail par detail, dans des zones de
    la taille d'une planche A3 a 1/50, empilees sous (x_left, y_top).

    Chaque detail est agrandi pour que son texte courant atteigne environ
    TARGET_TEXT_M (1.8 mm a 1/50), sans depasser la zone ; puis les details
    sont ranges par rangees (plus hauts d'abord). Les details types sont sans
    echelle (S.E.). Retourne l'emprise de chaque zone (une planche par zone).
    """
    if not TEMPLATE.exists():
        return []
    try:
        src = ezdxf.readfile(str(TEMPLATE))
        smsp = src.modelspace()
        groups = _detail_groups(smsp)
        if not groups:
            return []
        zw, zh = SHEET_ZONE_M
        usable_h = zh - ZONE_TITLE_M

        items = []
        for gi, ents in enumerate(groups):
            x = bbox.extents(ents, fast=True)
            gw, gh = x.extmax.x - x.extmin.x, x.extmax.y - x.extmin.y
            if gw <= 0 or gh <= 0:
                continue
            med = _median_text_height(ents)
            if med:
                s = TARGET_TEXT_M / med
            else:
                # cadre seul : meme echelle que le gabarit cale sur 26 m
                bb = bbox.extents(smsp, fast=True)
                s = 26.0 / (bb.extmax.x - bb.extmin.x)
            s = min(s, zw / gw, usable_h / gh)
            items.append({"ents": ents, "min": (x.extmin.x, x.extmin.y),
                          "s": s, "w": gw * s, "h": gh * s, "i": gi})
        items.sort(key=lambda it: -it["h"])

        # Rangement en rangees dans des zones successives.
        zones: list[list[dict]] = [[]]
        cx, row_top, row_h = 0.0, 0.0, 0.0   # positions relatives a la zone
        for it in items:
            if cx > 0 and cx + it["w"] > zw:
                cx, row_top, row_h = 0.0, row_top + row_h + ITEM_GAP_M, 0.0
            if row_top + it["h"] > usable_h:
                zones.append([])
                cx, row_top, row_h = 0.0, 0.0, 0.0
            it["rx"], it["ry"] = cx, row_top
            zones[-1].append(it)
            cx += it["w"] + ITEM_GAP_M
            row_h = max(row_h, it["h"])

        msp = doc.modelspace()
        if title_layer not in doc.layers:
            doc.layers.add(title_layer, color=7)
        out = []
        n = len(zones)
        for zi, zone in enumerate(zones):
            zx0 = x_left
            ztop = y_top - zi * (zh + zone_gap)
            for it in zone:
                name = f"{BLOCK_NAME}_{it['i']:02d}"
                if name not in doc.blocks:
                    blk = doc.blocks.new(name, base_point=(it["min"][0], it["min"][1]))
                    imp = Importer(src, doc)
                    imp.import_entities(it["ents"], target_layout=blk)
                    imp.finalize()
                ix = zx0 + it["rx"]
                iy = ztop - ZONE_TITLE_M - it["ry"] - it["h"]
                msp.add_blockref(name, insert=(ix, iy),
                                 dxfattribs={"xscale": it["s"], "yscale": it["s"]})
            label = title if n == 1 else f"{title} ({zi + 1}/{n})"
            msp.add_text(label, dxfattribs={"layer": title_layer, "height": 0.30,
                                            "insert": (zx0, ztop - 0.45)})
            used_h = max((it["ry"] + it["h"] for it in zone), default=0.0) + ZONE_TITLE_M
            used_w = max((it["rx"] + it["w"] for it in zone), default=0.0)
            out.append({"xmin": zx0, "xmax": zx0 + max(used_w, 8.0),
                        "ymin": ztop - used_h, "ymax": ztop})
        return out
    except Exception:
        return []
