from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import ezdxf
from ezdxf.addons import Importer


# Chemin du gabarit cartouche A3 (livré avec le package)
CARTOUCHE_TEMPLATE = Path(__file__).resolve().parent / "templates" / "Cartouche_A3.dxf"

# Dimensions du cartouche source (mm)
CARTOUCHE_WIDTH_MM = 420.0
CARTOUCHE_HEIGHT_MM = 297.0

# Zone de dessin utile (cadre vide au-dessus de la bande cartouche), en mm
# relatif au coin bas-gauche du cartouche.
DRAW_AREA_X_MM = (5.0, 415.0)
DRAW_AREA_Y_MM = (48.0, 291.0)

# Zone logo (bas-gauche), en mm. La case gauche du cartouche va de x 8.5 a
# 131.2 mm, mais l'adresse et les telephones du bureau y commencent vers
# x 70-78 mm : le logo reste a gauche de x 66 mm pour ne jamais les toucher.
LOGO_AREA_X_MM = (9.0, 66.0)
LOGO_AREA_Y_MM = (9.0, 41.0)

# Logo image (livre avec le package)
LOGO_IMAGE = Path(__file__).resolve().parent / "templates" / "logo_ingenierie.png"
LOGO_VECTORS = Path(__file__).resolve().parent / "templates" / "logo_vectors.json"
LOGO_PX_RATIO = 2.81  # largeur / hauteur du PNG recadre

# Largeur approximative d'un caractere MTEXT selon la hauteur de police.
# Calibre sur le gabarit reel (police large) pour eviter tout debordement.
CHAR_WIDTH_FACTOR = 0.78

# Cases (largeur disponible en mm) par texte repere, mesurees sur le gabarit.
CASE_WIDTH_MM = {
    "project_name": 85.0,
    "plan_title": 110.0,
    "project_number": 55.0,
    "plan_number": 55.0,
    "scale": 55.0,
    "date": 55.0,
    # cases noms : de x 332 a 355 mm (bord de la case Echelle / n° de plan)
    "checked_by": 22.0,
    "drawn_by": 22.0,
}


def _norm(text: str) -> str:
    """Nettoie un MTEXT de ses codes de formatage pour comparaison."""
    if text is None:
        return ""
    t = text.replace("\\P", " ").replace("\n", " ")
    t = re.sub(r"\{?\\[A-Za-z]\d*;?", "", t)   # codes \C256; \c0; etc.
    t = t.replace("{", "").replace("}", "")
    return t.strip()


def _wrap_like(original: str, new_value: str) -> str:
    """Réapplique le préfixe de couleur du MTEXT original à la nouvelle valeur."""
    m = re.match(r"^(\{(?:\\[A-Za-z]\d*;)+)", original)
    if m:
        return m.group(1) + new_value + " }"
    return new_value


def build_cartouche_values(
    project_name: str = "",
    project_number: str = "",
    plan_title: str = "",
    date_str: str = "",
    revision_index: str = "",
    scale_label: str = "1/50",
    drawn_by: str = "H.AIT ZEOUAY",
    checked_by: str = "S.BELQLIB",
    project_subtitle: str = "",
) -> dict[str, str]:
    """
    Construit le dictionnaire de valeurs du cartouche.
    Les champs vides ne remplacent pas le texte du gabarit.
    """
    return {
        "project_name": project_name,
        "project_number": project_number,
        "plan_title": plan_title,
        "date": date_str,
        "revision_index": revision_index,
        "scale": scale_label,
        "drawn_by": drawn_by,
        "checked_by": checked_by,
        "project_subtitle": project_subtitle,
    }


def template_origin(msp) -> tuple[float, float]:
    """
    Coin bas-gauche du cadre A3 dans le gabarit (min des LINE).
    Le gabarit n'est pas dessine a l'origine (environ -1825.8, 1949.1) : ce
    point sert de point de base au bloc cartouche, pour que les zones en mm
    (DRAW_AREA_*, LOGO_AREA_*) soient relatives au coin de la planche.
    """
    xs, ys = [], []
    for e in msp.query("LINE"):
        xs += [e.dxf.start.x, e.dxf.end.x]
        ys += [e.dxf.start.y, e.dxf.end.y]
    if not xs:
        return (0.0, 0.0)
    return (min(xs), min(ys))


# Lignes "Dessiné par" / "Vérifié par" : la valeur est placee selon la LIGNE
# du cartouche (meme ordonnee que le libelle), pas selon le nom repere.
# Dans le gabarit, S.BELQLIB est sur "Dessiné par" et H.AIT ZEOUAY sur
# "Vérifié par" ; se fier au nom a deja inverse les deux personnes.
_PERSON_PLACEHOLDERS = ("S.BELQLIB", "H.AIT ZEOUAY")
_PERSON_ROW_LABELS = (("Dessiné par", "drawn_by"), ("Vérifié par", "checked_by"))


def _person_row_keys(msp) -> dict[str, str]:
    """
    Associe chaque MTEXT nom (handle) a drawn_by / checked_by d'apres le
    libelle de ligne le plus proche en ordonnee.
    """
    labels: list[tuple[float, str]] = []
    names = []
    for e in msp.query("MTEXT"):
        clean = _norm(e.text)
        for label, key in _PERSON_ROW_LABELS:
            if clean == label:
                labels.append((e.dxf.insert.y, key))
        if clean in _PERSON_PLACEHOLDERS:
            names.append(e)
    out: dict[str, str] = {}
    if len(labels) < 2:
        return out
    for e in names:
        y = e.dxf.insert.y
        out[e.dxf.handle] = min(labels, key=lambda lk: abs(lk[0] - y))[1]
    return out


# Correspondances : texte repère (normalisé, dans le gabarit) -> clé de valeur.
# On repère par CONTENU plutôt que par handle, pour survivre à une réédition du gabarit.
_MATCHERS = [
    ("COMMUNE DE CHEFCHAOUEN", "project_name"),
    ("Etude et suivi des travaux", "plan_subtitle_skip"),  # sous-titre projet (project_subtitle)
    ("Plan de masse", "plan_title"),
    ("S.1-PCFC-25", "plan_number_skip"),   # numéro de plan : composé séparément
    ("PCFC-25", "project_number"),
    # Repli seulement (si les libelles de ligne sont introuvables) :
    # positions du gabarit. Normalement resolu par _person_row_keys.
    ("S.BELQLIB", "drawn_by"),
    ("H.AIT ZEOUAY", "checked_by"),
    ("As indicated", "scale"),
    ("25/11/2025", "date"),
]


# Champs autorises a passer sur plusieurs lignes dans leur case ; les autres
# restent sur une ligne et voient leur hauteur reduite pour tenir.
_WRAP_KEYS = {"project_name", "project_subtitle", "plan_title"}
MIN_TEXT_HEIGHT_MM = 1.2      # plancher de lisibilite
CELL_PAD_MM = 1.0             # marge interieure a droite / en bas de la case


def _template_segments(msp) -> tuple[list, list]:
    """Traits verticaux et horizontaux du gabarit (cases du cartouche)."""
    vert, horiz = [], []
    for e in msp.query("LINE"):
        s, t = e.dxf.start, e.dxf.end
        if abs(s.x - t.x) < 0.01:
            vert.append((s.x, min(s.y, t.y), max(s.y, t.y)))
        elif abs(s.y - t.y) < 0.01:
            horiz.append((s.y, min(s.x, t.x), max(s.x, t.x)))
    return vert, horiz


def _cell_room(e, vert, horiz, others) -> tuple[float, float] | None:
    """
    Place disponible (largeur, hauteur) pour un MTEXT cale en haut a gauche :
    jusqu'au premier trait vertical a droite, et jusqu'au premier trait
    horizontal ou au premier texte situe dessous.
    """
    if int(e.dxf.get("attachment_point", 1) or 1) != 1:
        return None
    x, y = e.dxf.insert.x, e.dxf.insert.y
    rights = [vx for vx, y0, y1 in vert if vx > x + 0.5 and y0 <= y - 0.5 <= y1]
    if not rights:
        return None
    right = min(rights)
    bottoms = [hy for hy, x0, x1 in horiz if hy < y - 0.3 and x0 <= x + 0.5 <= x1]
    bottoms += [oy for (ox0, ox1, oy) in others if oy < y - 0.3 and ox0 < right and ox1 > x]
    if not bottoms:
        return None
    bottom = max(bottoms)
    return (right - x - CELL_PAD_MM, y - bottom - CELL_PAD_MM / 2.0)


def _fit_in_cell(e, room: tuple[float, float], wrap: bool) -> None:
    """Reduit la hauteur (et fixe la largeur de reference) pour tenir dans la case."""
    from civil_engine.plans.text_qa import _mtext_box

    avail_w, avail_h = room
    if avail_w <= 1 or avail_h <= 1:
        return
    e.dxf.width = avail_w if wrap else 0
    h = float(e.dxf.char_height)
    for _ in range(60):
        box = _mtext_box(e)
        if box is None:
            return
        if (box.x1 - box.x0) <= avail_w + 0.01 and (box.y1 - box.y0) <= avail_h + 0.01:
            return
        if h <= MIN_TEXT_HEIGHT_MM:
            return
        h = max(MIN_TEXT_HEIGHT_MM, round(h * 0.95, 3))
        e.dxf.char_height = h


_CONTACT_FIXES = (
    ("Tel 2:+2126626041541", "Tel 2:+212662604154"),
    ("Email :contact@ingenierie.co", "Email :contact@ingenieriecom.com"),
)


def _prepare_filled_template(values: dict[str, str], tmp_path: Path) -> Path:
    """
    Charge le gabarit cartouche, remplace les textes variables selon `values`,
    ajuste chaque texte variable a sa case (aucune ecriture hors cadre ni sur
    un trait), sauvegarde une copie temporaire et retourne son chemin.
    """
    doc = ezdxf.readfile(str(CARTOUCHE_TEMPLATE))
    msp = doc.modelspace()

    # Fantomes du gabarit : copies de l'adresse reduites a 0.01 mm et un trait
    # de 0.13 mm, poses dans la zone de dessin. Invisibles, mais ils salissent
    # la planche et faussent le controle des chevauchements.
    for e in list(msp.query("MTEXT")):
        if float(e.dxf.get("char_height", 1) or 1) < 0.1:
            msp.delete_entity(e)
    oy = template_origin(msp)[1]
    from ezdxf import bbox as _ezbbox
    for e in list(msp.query("LINE LWPOLYLINE")):
        ext = _ezbbox.extents([e], fast=True)
        if (ext.has_data and ext.extmin.y - oy > DRAW_AREA_Y_MM[0] - 3.0
                and max(ext.size.x, ext.size.y) < 1.0):
            msp.delete_entity(e)

    # Coordonnees du bureau confirmees (en-tete 2026) : le gabarit porte un
    # mobile a 13 chiffres et une adresse e-mail tronquee.
    contact_lines = []
    for e in msp.query("MTEXT"):
        for wrong, right in _CONTACT_FIXES:
            if wrong in e.text:
                e.text = e.text.replace(wrong, right)
                contact_lines.append(e)

    project_number = values.get("project_number", "")
    sheet = str(values.get("sheet_index", "") or "1")
    plan_number = f"S.{sheet}-{project_number}" if project_number else ""

    person_keys = _person_row_keys(msp)
    vert, horiz = _template_segments(msp)

    filled: list[tuple[Any, str]] = []
    for e in msp:
        if e.dxftype() != "MTEXT":
            continue
        clean = _norm(e.text)
        for needle, key in _MATCHERS:
            if needle in clean:
                key = person_keys.get(e.dxf.handle, key)
                resolved_key = key
                if key == "plan_number_skip":
                    if plan_number:
                        e.text = plan_number
                    resolved_key = "plan_number"
                elif key == "plan_subtitle_skip":
                    # Sous-titre du gabarit : il decrit le projet d'origine
                    # (Chefchaouen). Remplace s'il est fourni, efface des
                    # qu'un autre projet est nomme.
                    resolved_key = "project_subtitle"
                    sub = values.get("project_subtitle", "")
                    if sub:
                        e.text = _wrap_like(e.text, sub)
                    elif values.get("project_name"):
                        e.text = " "
                else:
                    new_val = values.get(key, "")
                    if new_val:
                        e.text = _wrap_like(e.text, new_val)
                filled.append((e, resolved_key))
                break
    filled += [(e, "contact") for e in contact_lines]

    # Ajustement a la case, avec les hauts des autres textes comme butees
    # (les textes du gabarit sont cales en haut : insert.y = haut du texte).
    from civil_engine.plans.text_qa import _mtext_box
    for e, key in filled:
        others = []
        for o in msp.query("MTEXT"):
            if o is e or not _norm(o.text).strip():
                continue
            ob = _mtext_box(o)
            if ob is not None:
                others.append((ob.x0, ob.x1, ob.y1))
        room = _cell_room(e, vert, horiz, others)
        if room is not None:
            _fit_in_cell(e, room, wrap=key in _WRAP_KEYS)
        else:
            _fit_text_to_case(e, key)

    # (Le logo est insere apres l'import, directement dans le doc cible,
    #  via _insert_logo_in_target dans insert_cartouche.)

    out = tmp_path / "cartouche_filled.dxf"
    doc.saveas(str(out))
    return out


def _fit_text_to_case(mtext, key: str) -> None:
    """
    Reduit la hauteur de police d'un MTEXT si le texte estime depasse
    la largeur de sa case. Empeche le debordement (ex. 'COMMUNE DE TEMARA').
    """
    case_w = CASE_WIDTH_MM.get(key)
    if not case_w:
        return
    raw = _norm(mtext.text)
    n_chars = max(1, len(raw))
    h = float(getattr(mtext.dxf, "char_height", 0) or 0)
    if h <= 0:
        return
    # largeur estimee du texte a la hauteur actuelle
    est_w = n_chars * h * CHAR_WIDTH_FACTOR
    margin = 0.92  # garde une marge dans la case
    if est_w > case_w * margin:
        new_h = (case_w * margin) / (n_chars * CHAR_WIDTH_FACTOR)
        new_h = max(1.2, round(new_h, 2))  # plancher de lisibilite
        mtext.dxf.char_height = new_h
        # limiter la largeur de reference du MTEXT a la case
        try:
            mtext.dxf.width = case_w * margin
        except Exception:
            pass


def draw_logo_filled(layout, x0: float, y0: float, x1: float, y1: float) -> None:
    """
    Logo INGENIERIE.COM en aplats dans le rectangle (x0, y0)-(x1, y1) de
    `layout` (modelspace, paperspace ou bloc), ratio conserve et centre.
    Un HATCH plein par couleur RGB, hatch_style = 0 (parite) : les contours
    interieurs (contre-formes des lettres) restent des trous.
    """
    import json
    from collections import defaultdict

    if not LOGO_VECTORS.exists():
        return
    data = json.loads(LOGO_VECTORS.read_text())
    paths = data.get("paths", [])
    box = data.get("bbox")
    if not paths or not box:
        return

    bx0, by0, bx1, by1 = box
    k = min((x1 - x0) / max(bx1 - bx0, 1e-9), (y1 - y0) / max(by1 - by0, 1e-9))
    dx = x0 + ((x1 - x0) - (bx1 - bx0) * k) / 2.0
    dy = y0 + ((y1 - y0) - (by1 - by0) * k) / 2.0

    groups: dict[tuple, list] = defaultdict(list)
    for pa in paths:
        if len(pa["pts"]) > 2:
            groups[tuple(pa.get("rgb", [0, 0, 0]))].append(pa["pts"])

    for rgb, chemins in groups.items():
        h = layout.add_hatch(dxfattribs={"layer": "CARTOUCHE_LOGO"})
        h.rgb = rgb
        h.dxf.hatch_style = 0
        for pts in chemins:
            h.paths.add_polyline_path(
                [(dx + (px - bx0) * k, dy + (py - by0) * k) for px, py in pts],
                is_closed=True,
            )


def _insert_logo_in_target(target_doc, insert_xy: tuple[float, float], scale: float) -> None:
    """
    Dessine le logo plein (voir draw_logo_filled) dans la zone logo du
    cartouche insere a insert_xy avec le facteur `scale`, dans le
    modelspace cible. Autonome : aucune image externe.
    """
    ix, iy = insert_xy
    lx0, lx1 = LOGO_AREA_X_MM
    ly0, ly1 = LOGO_AREA_Y_MM
    draw_logo_filled(
        target_doc.modelspace(),
        ix + lx0 * scale, iy + ly0 * scale,
        ix + lx1 * scale, iy + ly1 * scale,
    )


def insert_cartouche(
    target_doc,
    insert_xy: tuple[float, float],
    values: dict[str, str],
    target_units: str = "m",
    drawing_scale: float = 50.0,
    block_name: str = "CARTOUCHE_A3",
) -> None:
    """
    Insère le cartouche A3 (textes remplis) dans target_doc à insert_xy.

    target_units : 'm' (plans à l'échelle réelle) ou 'mm'.
    drawing_scale : facteur d'agrandissement pour rendre le cartouche lisible
                    face à un plan tracé en vraies dimensions. Pour un plan en
                    mètres à l'échelle 1/50, drawing_scale=50 donne un cartouche
                    de 21.0 x 14.85 m (cohérent avec la planche A3 à 1/50).
    """
    import tempfile

    base = 0.001 if target_units == "m" else 1.0
    scale = base * drawing_scale

    with tempfile.TemporaryDirectory() as td:
        filled = _prepare_filled_template(values, Path(td))
        src = ezdxf.readfile(str(filled))

        # Créer (une seule fois) un block contenant le cartouche
        if block_name not in target_doc.blocks:
            blk = target_doc.blocks.new(
                block_name, base_point=template_origin(src.modelspace())
            )
            importer = Importer(src, target_doc)
            importer.import_modelspace(target_layout=blk)
            importer.finalize()

    target_doc.modelspace().add_blockref(
        block_name,
        insert=insert_xy,
        dxfattribs={"xscale": scale, "yscale": scale, "rotation": 0},
    )

    # Logo : insere directement dans le modelspace cible (l'Importer ne
    # transfere pas fiablement les entites IMAGE dans un block).
    try:
        _insert_logo_in_target(target_doc, insert_xy, scale)
    except Exception:
        pass  # cartouche utilisable sans logo


def cartouche_size(target_units: str = "m", drawing_scale: float = 50.0) -> tuple[float, float]:
    """Dimensions du cartouche dans les unités cibles (largeur, hauteur)."""
    base = 0.001 if target_units == "m" else 1.0
    scale = base * drawing_scale
    return (CARTOUCHE_WIDTH_MM * scale, CARTOUCHE_HEIGHT_MM * scale)


def draw_area(
    insert_xy: tuple[float, float],
    target_units: str = "m",
    drawing_scale: float = 50.0,
) -> dict[str, float]:
    """
    Rectangle de la zone de dessin (cadre vide) en coordonnees cibles,
    une fois le cartouche insere a insert_xy. Le plan doit etre mis a
    l'echelle pour tenir dans ce rectangle.
    """
    base = 0.001 if target_units == "m" else 1.0
    scale = base * drawing_scale
    ix, iy = insert_xy
    return {
        "xmin": ix + DRAW_AREA_X_MM[0] * scale,
        "xmax": ix + DRAW_AREA_X_MM[1] * scale,
        "ymin": iy + DRAW_AREA_Y_MM[0] * scale,
        "ymax": iy + DRAW_AREA_Y_MM[1] * scale,
        "width": (DRAW_AREA_X_MM[1] - DRAW_AREA_X_MM[0]) * scale,
        "height": (DRAW_AREA_Y_MM[1] - DRAW_AREA_Y_MM[0]) * scale,
    }
