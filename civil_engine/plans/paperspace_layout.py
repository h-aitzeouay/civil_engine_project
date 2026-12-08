from __future__ import annotations

"""
Planche A3 en presentation (paperspace).

Construit une vraie planche imprimable A3 (420 x 297 mm) dans le Layout1 :
- cadre A3 + cadre interieur ;
- cartouche au gabarit reel INGENIERIE.COM insere en 1:1 (le gabarit fait
  deja 420 x 297 mm) dans la bande basse ;
- fenetre (VIEWPORT) cadree sur le plan du modelspace, a une echelle definie.

Le modelspace n'est pas modifie : la planche reference son contenu via la
fenetre. Approche additive, sans regression sur le dessin en espace objet.
"""

import tempfile
from pathlib import Path
from typing import Any

import ezdxf
from ezdxf import bbox
from ezdxf.addons import Importer

from civil_engine.plans import cartouche as C


FRAME_LAYER = "A3_CADRE"
VIEWPORT_LAYER = "A3_FENETRE"


def _ensure_sheet_layers(doc: Any) -> None:
    if FRAME_LAYER not in doc.layers:
        doc.layers.add(FRAME_LAYER, color=7)
    if VIEWPORT_LAYER not in doc.layers:
        # calque de la fenetre : non trace
        vp = doc.layers.add(VIEWPORT_LAYER, color=8)
        try:
            vp.plot = False
        except Exception:
            pass


def _insert_logo_paperspace(psp: Any, doc: Any) -> None:
    """Logo plein dans la zone logo du cartouche, en paperspace (mm)."""
    lx0, lx1 = C.LOGO_AREA_X_MM
    ly0, ly1 = C.LOGO_AREA_Y_MM
    C.draw_logo_filled(psp, lx0, ly0, lx1, ly1)


# Echelles normalisees proposees, de la plus grande a la plus petite.
STD_SCALES = (20.0, 25.0, 50.0, 75.0, 100.0, 125.0, 150.0, 200.0, 250.0, 500.0)
WINDOW_PAD_MM = 4.0      # marge papier autour du contenu cadre


def pick_scale(width_m: float, height_m: float, min_scale: float = 50.0) -> float:
    """
    Plus grande echelle normalisee (>= 1/min_scale) a laquelle un contenu de
    width_m x height_m metres tient dans la zone de dessin A3 avec sa marge.
    """
    dx0, dx1 = C.DRAW_AREA_X_MM
    dy0, dy1 = C.DRAW_AREA_Y_MM
    aw, ah = (dx1 - dx0) - 2 * WINDOW_PAD_MM, (dy1 - dy0) - 2 * WINDOW_PAD_MM
    for sc in STD_SCALES:
        if sc < min_scale:
            continue
        if width_m * 1000.0 / sc <= aw and height_m * 1000.0 / sc <= ah:
            return sc
    # rien ne tient : echelle juste suffisante, arrondie a la dizaine
    sc = max(width_m * 1000.0 / aw, height_m * 1000.0 / ah)
    return float(int(sc / 10.0 + 0.999) * 10)


def _sheet_frame_and_cartouche(doc: Any, psp: Any, values: dict[str, str],
                               block_name: str) -> None:
    """Cadre A3 + cartouche rempli (bloc) + logo, sur la presentation psp."""
    psp.page_setup(size=(420, 297), margins=(0, 0, 0, 0), units="mm")
    psp.add_lwpolyline([(0, 0), (420, 0), (420, 297), (0, 297)],
                       close=True, dxfattribs={"layer": FRAME_LAYER})
    psp.add_lwpolyline([(5, 5), (415, 5), (415, 292), (5, 292)],
                       close=True, dxfattribs={"layer": FRAME_LAYER})
    with tempfile.TemporaryDirectory() as td:
        filled = C._prepare_filled_template(values, Path(td))
        src = ezdxf.readfile(str(filled))
        if block_name not in doc.blocks:
            blk = doc.blocks.new(block_name,
                                 base_point=C.template_origin(src.modelspace()))
            importer = Importer(src, doc)
            importer.import_modelspace(target_layout=blk)
            importer.finalize()
    psp.add_blockref(block_name, insert=(0, 0),
                     dxfattribs={"xscale": 1.0, "yscale": 1.0, "rotation": 0})
    try:
        _insert_logo_paperspace(psp, doc)
    except Exception:
        pass


def setup_a3_sheets(
    doc: Any,
    sheets: list[dict[str, Any]],
    values: dict[str, str],
    min_scale: float = 50.0,
) -> list[dict[str, Any]]:
    """
    Une planche A3 par zone du modelspace, pour qu'aucune ecriture ne soit
    coupee par le bord d'une fenetre.

    sheets : [{"bbox": {xmin, ymin, xmax, ymax} en metres, "title": str,
               "scale": denominateur impose (option),
               "scale_label": texte d'echelle du cartouche (option, ex. "S.E.")}, ...]
    Chaque planche : cadre + cartouche (titre, echelle et n° S.<i>-... propres)
    + fenetre taillee sur la zone (marge WINDOW_PAD_MM), a la plus grande
    echelle normalisee qui tient. La 1re planche est Layout1, les suivantes
    Layout2, Layout3...
    Retourne [{"layout", "scale", "title"}] ; [] en cas d'echec.
    """
    out: list[dict[str, Any]] = []
    try:
        _ensure_sheet_layers(doc)
        dx0, dx1 = C.DRAW_AREA_X_MM
        dy0, dy1 = C.DRAW_AREA_Y_MM
        acx, acy = (dx0 + dx1) / 2.0, (dy0 + dy1) / 2.0
        for i, sh in enumerate(sheets, start=1):
            bb = sh["bbox"]
            w_m = float(bb["xmax"]) - float(bb["xmin"])
            h_m = float(bb["ymax"]) - float(bb["ymin"])
            sc = float(sh.get("scale") or pick_scale(w_m, h_m, min_scale))
            name = f"Layout{i}"
            psp = doc.layouts.get(name) if name in doc.layouts else doc.layouts.new(name)
            v = dict(values)
            v["scale"] = sh.get("scale_label") or f"1/{int(sc)}"
            v["sheet_index"] = str(i)
            if sh.get("title"):
                v["plan_title"] = sh["title"]
            _sheet_frame_and_cartouche(doc, psp, v, f"CARTOUCHE_A3_PSP_{i}")
            k = 1000.0 / sc       # mm papier par metre
            vw = min(w_m * k + 2 * WINDOW_PAD_MM, dx1 - dx0)
            vh = min(h_m * k + 2 * WINDOW_PAD_MM, dy1 - dy0)
            psp.add_viewport(
                center=(acx, acy),
                size=(vw, vh),
                view_center_point=((float(bb["xmin"]) + float(bb["xmax"])) / 2.0,
                                   (float(bb["ymin"]) + float(bb["ymax"])) / 2.0),
                view_height=vh / k,
                dxfattribs={"layer": VIEWPORT_LAYER},
            )
            out.append({"layout": name, "scale": sc, "title": v.get("plan_title", "")})
        return out
    except Exception:
        return []


def setup_a3_plan_sheet(
    doc: Any,
    foundation_bbox: dict[str, float] | None,
    values: dict[str, str],
    scale_denominator: float = 50.0,
    layout_name: str = "Layout1",
) -> bool:
    """
    Configure la planche A3 (paperspace) avec cadre, cartouche et fenetre.

    foundation_bbox : bbox du plan en metres (xmin/ymin/xmax/ymax) pour cadrer
                      la fenetre. Si None, la fenetre cadre tout le modelspace.
    scale_denominator : echelle de trace (1/50 par defaut). Le plan en metres
                      apparait a 1000/scale mm par metre dans la fenetre.
    Retourne True si la planche a ete construite, False sinon.
    """
    try:
        _ensure_sheet_layers(doc)

        psp = doc.layouts.get(layout_name)
        _sheet_frame_and_cartouche(doc, psp, values, "CARTOUCHE_A3_PSP")

        # --- Fenetre (viewport) sur la zone de dessin du cartouche ---
        dx0, dx1 = C.DRAW_AREA_X_MM
        dy0, dy1 = C.DRAW_AREA_Y_MM
        vp_center = ((dx0 + dx1) / 2.0, (dy0 + dy1) / 2.0)
        vp_w, vp_h = (dx1 - dx0), (dy1 - dy0)

        # Centre de vue (modelspace) et hauteur de vue selon l'echelle.
        if foundation_bbox is not None:
            mcx = (float(foundation_bbox["xmin"]) + float(foundation_bbox["xmax"])) / 2.0
            mcy = (float(foundation_bbox["ymin"]) + float(foundation_bbox["ymax"])) / 2.0
        else:
            mcx, mcy = 0.0, 0.0

        # 1 mm papier = scale_denominator/1000 m modele.
        m_per_mm = scale_denominator / 1000.0
        view_height_model = vp_h * m_per_mm  # hauteur cadree en metres

        # Si le plan deborde a cette echelle, on elargit la vue pour tout cadrer.
        if foundation_bbox is not None:
            bw = float(foundation_bbox["xmax"]) - float(foundation_bbox["xmin"])
            bh = float(foundation_bbox["ymax"]) - float(foundation_bbox["ymin"])
            needed_h = max(bh, bw * (vp_h / vp_w)) * 1.10
            view_height_model = max(view_height_model, needed_h)

        psp.add_viewport(
            center=vp_center,
            size=(vp_w, vp_h),
            view_center_point=(mcx, mcy),
            view_height=view_height_model,
            dxfattribs={"layer": VIEWPORT_LAYER},
        )
        return True
    except Exception:
        return False


def setup_a3_sheet_fit_modelspace(
    doc: Any,
    values: dict[str, str],
    layout_name: str = "Layout1",
) -> bool:
    """
    Variante pour les planches de details (coupes, ancrages) sans plan unique :
    une fenetre cadre tout le contenu du modelspace, a la plus grande echelle
    normalisee qui tient dans la zone de dessin A3 (echelle ecrite au
    cartouche). Rien n'est coupe par le bord de la fenetre.
    """
    msp = doc.modelspace()
    try:
        ext = bbox.extents(msp, fast=False)
    except Exception:
        ext = None
    if ext is None or not ext.has_data:
        return setup_a3_plan_sheet(doc, None, values, scale_denominator=50.0,
                                   layout_name=layout_name)
    bb = {"xmin": ext.extmin.x, "ymin": ext.extmin.y,
          "xmax": ext.extmax.x, "ymax": ext.extmax.y}
    return bool(setup_a3_sheets(doc, [{"bbox": bb, "title": values.get("plan_title", "")}],
                                values, min_scale=50.0))
