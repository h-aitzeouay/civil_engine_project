"""
Prototypes de planches A3 indexees (a valider avant integration dans civil_engine/plans).

    python3 prototype_plans.py <dossier_sortie>

P1 : cartouche actuel, code livrable a la place du numero de plan, ref Dolibarr
     a la place du numero de projet, tableau des revisions rempli depuis le registre.
P2 : P1 + bloc d'indexation (code decompose, statut, QR vers la fiche projet Dolibarr).

Le dessin (axes, poteaux, semelles) est un exemple fictif au 1/100, en mm papier.
"""
from __future__ import annotations

import sys
from pathlib import Path

import ezdxf
from ezdxf.enums import TextEntityAlignment

ICI = Path(__file__).resolve().parent
RACINE = ICI.parents[3]
sys.path.insert(0, str(RACINE))
sys.path.insert(0, str(ICI.parents[1] / "ingenierie-indexation-livrables" / "scripts"))

from civil_engine.plans import cartouche as C  # noqa: E402
from ingcom_index import LOTS, PHASES, STATUTS, Registre, analyser_code  # noqa: E402

PROJET = {"id": 26, "ref": "PJ2611-0007", "titre": "R+5 CASA",
          "tiers": "Maître d'ouvrage (tiers Dolibarr)"}


# ---------------------------------------------------------------- utilitaires
def origine_cartouche(msp) -> tuple[float, float]:
    xs, ys = [], []
    for e in msp.query("LINE"):
        xs += [e.dxf.start.x, e.dxf.end.x]
        ys += [e.dxf.start.y, e.dxf.end.y]
    return min(xs), min(ys)


def remplacer(msp, aiguille: str, valeur: str, hauteur: float | None = None,
              largeur: float | None = None) -> None:
    for e in msp.query("MTEXT"):
        if aiguille in C._norm(e.text):
            e.text = valeur
            if hauteur:
                e.dxf.char_height = hauteur
            if largeur:
                e.dxf.width = largeur
            return
    raise KeyError(aiguille)


def calques(doc) -> None:
    if "DASHED" not in doc.linetypes:
        doc.linetypes.add("DASHED", pattern=[6.0, 4.0, -2.0], description="Tirets __ __ __")
    doc.header["$LTSCALE"] = 1.0
    for nom, coul, lt in [("AXES", 1, "DASHED"), ("AXES_BULLES", 1, "CONTINUOUS"),
                          ("POTEAUX", 7, "CONTINUOUS"), ("SEMELLES", 4, "CONTINUOUS"),
                          ("TEXTES", 7, "CONTINUOUS"), ("COTATIONS", 3, "CONTINUOUS"),
                          ("INDEX", 7, "CONTINUOUS"), ("INDEX_QR", 7, "CONTINUOUS")]:
        if nom not in doc.layers:
            doc.layers.add(nom, color=coul, linetype=lt)


def texte(msp, x, y, s, h=2.5, calque="TEXTES", align=TextEntityAlignment.MIDDLE_CENTER, couleur=None):
    t = msp.add_text(s, height=h, dxfattribs={"layer": calque, "style": "Standard"})
    if couleur is not None:
        t.dxf.color = couleur
    t.set_placement((x, y), align=align)
    return t


def dessin_exemple(msp, x0: float, y0: float) -> None:
    """Fondations fictives : 4 axes x 3 axes, portees 5 m, au 1/100 (1 m = 10 mm)."""
    ech = 10.0
    ax_x = [0, 5, 10, 15]
    ax_y = [0, 5, 10]
    # axes en pointille, arretes avant les bulles
    r = 4.0
    for i, a in enumerate(ax_x):
        x = x0 + a * ech
        msp.add_line((x, y0 - 12), (x, y0 + 10 * ech + 12), dxfattribs={"layer": "AXES"})
        msp.add_circle((x, y0 + 10 * ech + 12 + r), r, dxfattribs={"layer": "AXES_BULLES"})
        texte(msp, x, y0 + 10 * ech + 12 + r, str(i + 1), 3.0)
    for j, b in enumerate(ax_y):
        y = y0 + b * ech
        msp.add_line((x0 - 12, y), (x0 + 15 * ech + 12, y), dxfattribs={"layer": "AXES"})
        msp.add_circle((x0 - 12 - r, y), r, dxfattribs={"layer": "AXES_BULLES"})
        texte(msp, x0 - 12 - r, y, "ABC"[j], 3.0)
    # poteaux 30x30 et semelles
    n = 0
    for b in ax_y:
        for a in ax_x:
            n += 1
            cx, cy = x0 + a * ech, y0 + b * ech
            centre = (a, b) in [(5, 5), (10, 5)]
            s = (26 if centre else 18) / 2
            msp.add_lwpolyline([(cx - s, cy - s), (cx + s, cy - s), (cx + s, cy + s), (cx - s, cy + s)],
                               close=True, dxfattribs={"layer": "SEMELLES"})
            p = 1.5
            h = msp.add_hatch(color=7, dxfattribs={"layer": "POTEAUX"})
            h.paths.add_polyline_path([(cx - p, cy - p), (cx + p, cy - p), (cx + p, cy + p), (cx - p, cy + p)])
            # libelle poteau hors semelle, avec ligne de renvoi
            lx, ly = cx + s + 3, cy + s + 3
            msp.add_line((cx + p, cy + p), (lx - 0.5, ly - 0.5), dxfattribs={"layer": "TEXTES", "color": 8})
            texte(msp, lx, ly, f"P{n:02d}", 2.0, align=TextEntityAlignment.BOTTOM_LEFT)
            texte(msp, cx, cy - s - 3, ("S2 2,60x2,60" if centre else "S1 1,80x1,80"), 1.6,
                  align=TextEntityAlignment.TOP_CENTER, couleur=4)
    # cotation globale
    dim = msp.add_linear_dim(base=(x0, y0 - 22), p1=(x0, y0), p2=(x0 + 15 * ech, y0),
                             dxfattribs={"layer": "COTATIONS"},
                             override={"dimtxt": 2.5, "dimasz": 2.0, "dimexe": 1.0, "dimexo": 1.0})
    dim.set_text("15,00")
    dim.render()
    texte(msp, x0 + 75, y0 + 10 * ech + 34, "PLAN DE FONDATIONS — Éch. 1/100", 4.0)


def logo_rempli(msp, x0: float, y0: float, x1: float, y1: float) -> None:
    """Logo plein (HATCH par couleur, trous des lettres respectes) dans le rectangle donne."""
    import json
    from collections import defaultdict
    d = json.loads(C.LOGO_VECTORS.read_text())
    bx0, by0, bx1, by1 = d["bbox"]
    k = min((x1 - x0) / (bx1 - bx0), (y1 - y0) / (by1 - by0))
    dx = x0 + ((x1 - x0) - (bx1 - bx0) * k) / 2
    dy = y0 + ((y1 - y0) - (by1 - by0) * k) / 2
    groupes = defaultdict(list)
    for pa in d["paths"]:
        if len(pa["pts"]) > 2:
            groupes[tuple(pa.get("rgb", [0, 0, 0]))].append(pa["pts"])
    for rgb, chemins in groupes.items():
        h = msp.add_hatch(dxfattribs={"layer": "CARTOUCHE_LOGO"})
        h.rgb = rgb
        h.dxf.hatch_style = 0  # parite : les contours interieurs font des trous
        for pts in chemins:
            h.paths.add_polyline_path([(dx + (px - bx0) * k, dy + (py - by0) * k) for px, py in pts])


def qr_dxf(msp, url: str, x: float, y: float, taille: float) -> None:
    import qrcode
    q = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_M)
    q.add_data(url)
    q.make()
    m = q.get_matrix()
    n = len(m)
    c = taille / n
    h = msp.add_hatch(color=7, dxfattribs={"layer": "INDEX_QR"})
    for i, rangee in enumerate(m):
        for j, plein in enumerate(rangee):
            if plein:
                px, py = x + j * c, y + taille - (i + 1) * c
                h.paths.add_polyline_path([(px, py), (px + c, py), (px + c, py + c), (px, py + c)])


def bloc_index(msp, x: float, y: float, liv, url: str) -> None:
    """Bloc 120 x 34 mm, coin bas-gauche (x, y)."""
    L, H = 120.0, 34.0
    msp.add_lwpolyline([(x, y), (x + L, y), (x + L, y + H), (x, y + H)], close=True,
                       dxfattribs={"layer": "INDEX", "lineweight": 50})
    hd = msp.add_hatch(color=1, dxfattribs={"layer": "INDEX"})
    hd.paths.add_polyline_path([(x, y + H - 6), (x + L, y + H - 6), (x + L, y + H), (x, y + H)])
    texte(msp, x + 2, y + H - 3, "INDEXATION DU LIVRABLE — INGENIERIE.COM", 2.2, "INDEX",
          TextEntityAlignment.MIDDLE_LEFT, couleur=7)
    texte(msp, x + 2, y + H - 11, liv.code, 3.2, "INDEX", TextEntityAlignment.MIDDLE_LEFT)
    parts = analyser_code(liv.code)
    champs = [("Affaire Dolibarr", liv.dolibarr["ref"]), ("Phase", f"{parts['phase']} — {PHASES[parts['phase']]}"),
              ("Lot", f"{parts['lot']} — {LOTS[parts['lot']]}"), ("Indice / statut",
              f"{liv.indice} — {STATUTS[liv.statut]}")]
    for k, (a, b) in enumerate(champs):
        yy = y + H - 17 - k * 4.4
        texte(msp, x + 2, yy, a, 1.8, "INDEX", TextEntityAlignment.MIDDLE_LEFT, couleur=8)
        texte(msp, x + 27, yy, b, 1.9, "INDEX", TextEntityAlignment.MIDDLE_LEFT)
    msp.add_line((x + L - 30, y), (x + L - 30, y + H - 6), dxfattribs={"layer": "INDEX"})
    qr_dxf(msp, url, x + L - 27.5, y + 4.5, 23.0)
    texte(msp, x + L - 16, y + 2.2, "Fiche projet Dolibarr", 1.4, "INDEX", couleur=8)


def planche(liv, variante: str, sortie: Path) -> Path:
    doc = ezdxf.readfile(str(C.CARTOUCHE_TEMPLATE))
    msp = doc.modelspace()
    calques(doc)
    ox, oy = origine_cartouche(msp)
    # textes du cartouche
    remplacer(msp, "COMMUNE DE CHEFCHAOUEN", "R+5 CASABLANCA", hauteur=4.0)
    remplacer(msp, "Etude et suivi des travaux", "Construction d'un immeuble R+5 — Casablanca\\P"
              "Maître d'ouvrage : (tiers Dolibarr)", hauteur=2.0)
    remplacer(msp, "Plan de masse", "Plan de fondations — ferraillage", hauteur=3.6)
    aff, reste = liv.code.split("-", 2)[1], liv.code.split("-", 2)[2]
    remplacer(msp, "S.1-PCFC-25", f"ING-{aff}-\\P{reste}", hauteur=2.6, largeur=50)
    remplacer(msp, "PCFC-25", liv.dolibarr["ref"])
    remplacer(msp, "25/11/2025", "08/12/2026")
    remplacer(msp, "As indicated", "1/100")
    remplacer(msp, "Numéro de projet", "Projet Dolibarr")
    # tableau des revisions depuis le registre
    hist = liv.historique
    for e in msp.query("MTEXT"):
        t = C._norm(e.text)
        if t == "01":
            e.text = hist[0]["indice"]
        elif t == "1 er édition":
            e.text = hist[0]["objet"]
        elif t == "25/11/2025":
            e.text = "08/12/2026"
    logo_rempli(msp, ox + 9, oy + 9, ox + 66, oy + 41)
    dessin_exemple(msp, ox + 70, oy + 95)
    if variante == "P2":
        bloc_index(msp, ox + 415 - 2 - 120 - 3, oy + 48 + 3, liv, liv.dolibarr["url"])
    doc.header["$INSUNITS"] = 4  # mm
    # metadonnees de liaison dans le DXF lui-meme
    doc.header.custom_vars.append("ING_CODE", liv.code)
    doc.header.custom_vars.append("ING_DOLIBARR_REF", liv.dolibarr["ref"])
    doc.header.custom_vars.append("ING_DOLIBARR_ID", str(liv.dolibarr["id"]))
    base = sortie / f"PROTO-{variante}__{liv.code}"
    doc.saveas(str(base) + ".dxf")
    rendu_pdf(doc, Path(str(base) + ".pdf"))
    return Path(str(base) + ".pdf")


def rendu_pdf(doc, chemin: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import Frontend, RenderContext
    from ezdxf.addons.drawing.config import BackgroundPolicy, ColorPolicy, Configuration
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    msp = doc.modelspace()
    ox, oy = origine_cartouche(msp)
    fig = plt.figure(figsize=(420 / 25.4, 297 / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    cfg = Configuration(background_policy=BackgroundPolicy.WHITE,
                        color_policy=ColorPolicy.COLOR, lineweight_scaling=0.6)
    Frontend(RenderContext(doc), MatplotlibBackend(ax), config=cfg).draw_layout(msp, finalize=True)
    ax.set_xlim(ox - 2, ox + 422)
    ax.set_ylim(oy - 2, oy + 299)
    fig.savefig(chemin, dpi=200)
    fig.savefig(chemin.with_name(chemin.name[:-4] + ".png"), dpi=110)
    plt.close(fig)


def main(sortie: Path) -> list[Path]:
    sortie.mkdir(parents=True, exist_ok=True)
    reg = Registre(sortie / "registre_livrables.json", PROJET)
    liv = reg.nouveau("Plan de fondations — ferraillage", "EXE", "STR", "PLN",
                      "H.AIT ZEOUAY", "S.BELQLIB", statut="VISA", date_doc="2026-12-08")
    out = [planche(liv, v, sortie) for v in ("P1", "P2")]
    reg.enregistrer()
    return out


if __name__ == "__main__":
    for p in main(Path(sys.argv[1] if len(sys.argv) > 1 else "prototypes_plans")):
        print(p)
