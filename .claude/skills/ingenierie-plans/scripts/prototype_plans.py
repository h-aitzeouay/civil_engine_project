"""
Prototypes de planches A3 sur les cartouches officiels INGENIERIE.COM
(a valider avant integration dans civil_engine/plans).

    python3 prototype_plans.py <dossier_sortie>

H : cartouche horizontal (bandeau bas) + bloc d'indexation avec QR Dolibarr
V : cartouche vertical (colonne droite), QR Dolibarr dans le cadre Notes

Les deux : code livrable en n° de plan / n° de dessin, ref Dolibarr en n° de projet,
revisions depuis le registre, logo officiel plein, variables DXF ING_*.
Le dessin (axes, poteaux, semelles) est un exemple fictif au 1/100, en mm papier.
"""
from __future__ import annotations

import sys
from pathlib import Path

from ezdxf.enums import TextEntityAlignment

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
sys.path.insert(0, str(ICI.parents[1] / "ingenierie-indexation-livrables" / "scripts"))

from cartouche_ing import code_sur_deux_lignes, planche, qr, zone_dessin  # noqa: E402
from ingcom_index import LOTS, PHASES, STATUTS, Registre, analyser_code  # noqa: E402

PROJET = {"id": 26, "ref": "PJ2611-0007", "titre": "R+5 CASA",
          "tiers": "Maître d'ouvrage (tiers Dolibarr)"}


def calques(doc) -> None:
    if "DASHED" not in doc.linetypes:
        doc.linetypes.add("DASHED", pattern=[6.0, 4.0, -2.0], description="Tirets __ __ __")
    for nom, coul, lt in [("AXES", 1, "DASHED"), ("AXES_BULLES", 1, "Continuous"),
                          ("POTEAUX", 7, "Continuous"), ("SEMELLES", 4, "Continuous"),
                          ("TEXTES", 7, "Continuous"), ("COTATIONS", 3, "Continuous"),
                          ("INDEX", 7, "Continuous")]:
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
    ech, r = 10.0, 4.0
    ax_x, ax_y = [0, 5, 10, 15], [0, 5, 10]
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
            lx, ly = cx + s + 3, cy + s + 3
            msp.add_line((cx + p, cy + p), (lx - 0.5, ly - 0.5), dxfattribs={"layer": "TEXTES", "color": 8})
            texte(msp, lx, ly, f"P{n:02d}", 2.0, align=TextEntityAlignment.BOTTOM_LEFT)
            texte(msp, cx, cy - s - 3, ("S2 2,60x2,60" if centre else "S1 1,80x1,80"), 1.6,
                  align=TextEntityAlignment.TOP_CENTER, couleur=4)
    dim = msp.add_linear_dim(base=(x0, y0 - 22), p1=(x0, y0), p2=(x0 + 15 * ech, y0),
                             dxfattribs={"layer": "COTATIONS"},
                             override={"dimtxt": 2.5, "dimasz": 2.0, "dimexe": 1.0, "dimexo": 1.0})
    dim.set_text("15,00")
    dim.render()
    texte(msp, x0 + 75, y0 + 10 * ech + 34, "PLAN DE FONDATIONS — Éch. 1/100", 4.0)


def bloc_index(msp, x: float, y: float, liv) -> None:
    """Bloc 120 x 34 mm (coin bas-gauche x, y) : code decompose + QR fiche projet Dolibarr."""
    L, H = 120.0, 34.0
    msp.add_lwpolyline([(x, y), (x + L, y), (x + L, y + H), (x, y + H)], close=True,
                       dxfattribs={"layer": "INDEX", "lineweight": 50})
    hd = msp.add_hatch(color=1, dxfattribs={"layer": "INDEX"})
    hd.paths.add_polyline_path([(x, y + H - 6), (x + L, y + H - 6), (x + L, y + H), (x, y + H)])
    texte(msp, x + 2, y + H - 3, "INDEXATION DU LIVRABLE — INGENIERIE.COM", 2.2, "INDEX",
          TextEntityAlignment.MIDDLE_LEFT, couleur=7)
    texte(msp, x + 2, y + H - 11, liv.code, 3.2, "INDEX", TextEntityAlignment.MIDDLE_LEFT)
    p = analyser_code(liv.code)
    champs = [("Affaire Dolibarr", liv.dolibarr["ref"]), ("Phase", f"{p['phase']} — {PHASES[p['phase']]}"),
              ("Lot", f"{p['lot']} — {LOTS[p['lot']]}"), ("Indice / statut", f"{liv.indice} — {STATUTS[liv.statut]}")]
    for k, (a, b) in enumerate(champs):
        yy = y + H - 17 - k * 4.4
        texte(msp, x + 2, yy, a, 1.8, "INDEX", TextEntityAlignment.MIDDLE_LEFT, couleur=8)
        texte(msp, x + 27, yy, b, 1.9, "INDEX", TextEntityAlignment.MIDDLE_LEFT)
    msp.add_line((x + L - 30, y), (x + L - 30, y + H - 6), dxfattribs={"layer": "INDEX"})
    qr(msp, liv.dolibarr["url"], x + L - 27.5, y + 4.5, 23.0)
    texte(msp, x + L - 16, y + 2.2, "Fiche projet Dolibarr", 1.4, "INDEX", couleur=8)


def generer(liv, gabarit: str, sortie: Path) -> Path:
    valeurs = {
        "PLAN_TITRE": "Plan de fondations — ferraillage",
        "AFFAIRE_TITRE": "Construction d'un immeuble R+5 — Casablanca",
        "MAITRE_OUVRAGE": PROJET["tiers"],
        "PROJET_DOLIBARR": liv.dolibarr["ref"],
        "DATE": "08/12/2026",
        "DESSINE_PAR": "H.A.Z",
        "VERIFIE_PAR": "S.B",
        "ECHELLE": "1/100",
        "FORMAT": "A3",
        "CODE_PLAN": code_sur_deux_lignes(liv.code),
        "NOTES": "Béton C25/30 — Acier HA FeE500\\PEnrobage fondations : 5 cm\\P"
                 "Contrainte admissible du sol : 2,0 bars\\PCotes en m, niveaux en m NGM",
    }
    revisions = [{"indice": h["indice"], "objet": h["objet"], "date": "08/12/2026"} for h in liv.historique]
    doc = planche(gabarit, valeurs, revisions, dolibarr=liv.dolibarr, code=liv.code)
    calques(doc)
    msp = doc.modelspace()
    x0, y0, x1, y1 = zone_dessin(gabarit)
    dessin_exemple(msp, x0 + 60, y0 + 70)
    if gabarit == "horizontal":
        bloc_index(msp, x1 - 3 - 120, y0 + 3, liv)
    base = sortie / f"PROTO-{gabarit.upper()[0]}__{liv.code}"
    doc.saveas(str(base) + ".dxf")
    rendu_pdf(doc, Path(str(base) + ".pdf"))
    return Path(str(base) + ".pdf")


def rendu_pdf(doc, chemin: Path) -> None:
    """Controle visuel : PDF A3 + PNG (ezdxf + matplotlib, fond blanc)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from ezdxf.addons.drawing import Frontend, RenderContext
    from ezdxf.addons.drawing.config import BackgroundPolicy, ColorPolicy, Configuration
    from ezdxf.addons.drawing.matplotlib import MatplotlibBackend
    fig = plt.figure(figsize=(420 / 25.4, 297 / 25.4))
    ax = fig.add_axes([0, 0, 1, 1])
    cfg = Configuration(background_policy=BackgroundPolicy.WHITE,
                        color_policy=ColorPolicy.COLOR, lineweight_scaling=0.6)
    Frontend(RenderContext(doc), MatplotlibBackend(ax), config=cfg).draw_layout(doc.modelspace(), finalize=True)
    ax.set_xlim(0, 420)
    ax.set_ylim(0, 297)
    fig.savefig(chemin, dpi=200)
    fig.savefig(chemin.with_name(chemin.name[:-4] + ".png"), dpi=110)
    plt.close(fig)


def main(sortie: Path) -> list[Path]:
    sortie.mkdir(parents=True, exist_ok=True)
    reg = Registre(sortie / "registre_livrables.json", PROJET)
    liv = reg.nouveau("Plan de fondations — ferraillage", "EXE", "STR", "PLN",
                      "H.AIT ZEOUAY", "S.BELQLIB", statut="VISA", date_doc="2026-12-08")
    liv.historique[0]["objet"] = "Première émission"
    out = [generer(liv, g, sortie) for g in ("horizontal", "vertical")]
    reg.enregistrer()
    return out


if __name__ == "__main__":
    for p in main(Path(sys.argv[1] if len(sys.argv) > 1 else "prototypes_plans")):
        print(p)
