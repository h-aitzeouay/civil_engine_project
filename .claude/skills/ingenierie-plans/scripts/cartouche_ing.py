"""
Cartouches officiels INGENIERIE.COM (gabarits normalises, mm, planche A3 420 x 297).

    from cartouche_ing import planche, zone_dessin
    doc = planche("horizontal", valeurs, revisions, liv)   # ezdxf.Document
    z = zone_dessin("horizontal")                         # (xmin, ymin, xmax, ymax)

Gabarits (assets/, produits par normaliser_cartouches.py depuis les DXF du bureau) :
- "horizontal" : bandeau en bas (adresse | revisions | affaire | titre, visas, n° de plan)
- "vertical"   : colonne a droite (logo, adresse, notes, revisions, MO, titre, visas, n° de dessin)

Champs : {PLAN_TITRE} {AFFAIRE_TITRE} {MAITRE_OUVRAGE} {PROJET_DOLIBARR} {DATE}
{DESSINE_PAR} {VERIFIE_PAR} {ECHELLE} {CODE_PLAN} {FORMAT} {NOTES} {REV1_N} {REV1_OBJET} {REV1_DATE}
"""
from __future__ import annotations

import json
from pathlib import Path

import ezdxf
from ezdxf.enums import MTextEntityAlignment

ICI = Path(__file__).resolve().parent
ASSETS = ICI.parent / "assets"
LOGO_JSON = ICI.parents[1] / "ingenierie-documents-pylatex" / "assets" / "logo_officiel.json"

LARGEUR_CAR = 0.80  # largeur moyenne d'un caractere / hauteur (prudent : police Standard / txt)
LIGNES_MAX = 2      # un champ long passe sur 2 lignes avant d'etre reduit

GABARITS = {
    "horizontal": {
        "fichier": "Cartouche_ING_A3_horizontal.dxf",
        "zone_dessin": (8.8, 48.3, 411.2, 288.1),
        "logo": (13.5, 13.5, 72.0, 44.0),
        # largeur utile de chaque champ (mm)
        "largeurs": {"PLAN_TITRE": 104, "AFFAIRE_TITRE": 80, "MAITRE_OUVRAGE": 80,
                     "PROJET_DOLIBARR": 25, "DATE": 17, "DESSINE_PAR": 12, "VERIFIE_PAR": 12,
                     "ECHELLE": 13, "CODE_PLAN": 51, "REV1_N": 8, "REV1_OBJET": 49, "REV1_DATE": 15},
        # hauteur cible (mm), reduite seulement si la valeur ne tient pas dans la largeur
        "hauteurs": {"PLAN_TITRE": 3.0, "AFFAIRE_TITRE": 2.5, "MAITRE_OUVRAGE": 2.2,
                     "PROJET_DOLIBARR": 2.0, "DATE": 2.0, "DESSINE_PAR": 2.0, "VERIFIE_PAR": 2.0,
                     "ECHELLE": 2.0, "CODE_PLAN": 3.0, "REV1_N": 1.8, "REV1_OBJET": 1.8, "REV1_DATE": 1.8},
        # coin haut-gauche impose (sinon celui du gabarit)
        "positions": {"CODE_PLAN": (356.5, 28.5), "REV1_N": (137.0, 40.3), "REV1_OBJET": (146.5, 40.3),
                      "REV1_DATE": (197.6, 40.3), "PLAN_TITRE": (301.5, 43.0)},
        "champs_ajoutes": {"MAITRE_OUVRAGE": ((218.0, 44.0), 2.2)},
        "revisions": {"pas": -3.8, "max": 7},
        "bloc_index": (411.2 - 3 - 120, 48.3 + 3),
    },
    "vertical": {
        "fichier": "Cartouche_ING_A3_vertical.dxf",
        "zone_dessin": (8.8, 8.8, 361.7, 288.1),
        "logo": (365.0, 264.5, 408.0, 285.5),
        "largeurs": {"PLAN_TITRE": 42, "AFFAIRE_TITRE": 41, "MAITRE_OUVRAGE": 40, "NOTES": 34,
                     "PROJET_DOLIBARR": 15, "DATE": 14, "DESSINE_PAR": 22, "VERIFIE_PAR": 27,
                     "ECHELLE": 13, "FORMAT": 5, "CODE_PLAN": 26, "REV1_N": 5, "REV1_OBJET": 27,
                     "REV1_DATE": 10.5},
        "hauteurs": {"PLAN_TITRE": 2.4, "AFFAIRE_TITRE": 1.8, "MAITRE_OUVRAGE": 2.0, "NOTES": 1.6,
                     "PROJET_DOLIBARR": 1.7, "DATE": 1.7, "DESSINE_PAR": 1.7, "VERIFIE_PAR": 1.7,
                     "ECHELLE": 1.7, "FORMAT": 1.7, "CODE_PLAN": 1.6, "REV1_N": 1.5,
                     "REV1_OBJET": 1.5, "REV1_DATE": 1.5},
        "positions": {"REV1_N": (364.4, 136.9), "REV1_OBJET": (370.5, 136.9), "REV1_DATE": (398.6, 136.9),
                      "MAITRE_OUVRAGE": (365.0, 81.5)},
        "champs_ajoutes": {},
        "revisions": {"pas": -2.7, "max": 18},
        "qr_notes": (390.0, 145.0, 17.0),   # QR dans le cadre Notes (x, y, cote)
    },
}


def zone_dessin(gabarit: str) -> tuple[float, float, float, float]:
    return GABARITS[gabarit]["zone_dessin"]


# ---------------------------------------------------------------- texte
def _texte(e) -> str:
    return e.text if e.dxftype() == "MTEXT" else e.dxf.text


def _hauteur(e) -> float:
    return float(e.dxf.char_height if e.dxftype() == "MTEXT" else e.dxf.height)


def _poser(e, valeur: str, largeur: float | None, h_cible: float | None = None) -> None:
    h = h_cible or _hauteur(e)
    if largeur and e.dxftype() == "MTEXT" and "\\P" not in valeur:
        par_ligne = int(largeur / (h * LARGEUR_CAR))
        if len(valeur) > par_ligne > 0:
            import textwrap
            morceaux = textwrap.wrap(valeur, par_ligne, break_long_words=False)
            if len(morceaux) <= LIGNES_MAX:
                valeur = "\\P".join(morceaux)
    lignes = valeur.split("\\P")
    if largeur:
        plus_longue = max(len(l) for l in lignes) or 1
        h_max = largeur / (plus_longue * LARGEUR_CAR)
        if h > h_max:
            h = max(1.2, round(h_max, 2))  # plancher de lisibilite
    if e.dxftype() == "MTEXT":
        e.text = valeur
        e.dxf.char_height = h
        if largeur:
            e.dxf.width = largeur
    else:
        e.dxf.text = valeur.replace("\\P", " ")
        e.dxf.height = h


def _copier_ligne(msp, modele, valeur: str, dy: float, largeur: float | None, h_cible=None):
    c = modele.copy()
    c.translate(0, dy, 0)
    msp.add_entity(c)
    _poser(c, valeur, largeur, h_cible)


def _placer(e, xy) -> None:
    if e.dxftype() == "MTEXT":
        e.set_location(xy, attachment_point=MTextEntityAlignment.TOP_LEFT)


# ---------------------------------------------------------------- logo / QR
def logo(msp, x0: float, y0: float, x1: float, y1: float, calque: str = "CARTOUCHE_LOGO") -> None:
    """Logo officiel plein (HATCH par couleur, regle de parite pour les trous des lettres)."""
    d = json.loads(LOGO_JSON.read_text(encoding="utf-8"))
    bx0, by0, bx1, by1 = d["bbox"]
    k = min((x1 - x0) / (bx1 - bx0), (y1 - y0) / (by1 - by0))
    dx = x0 + ((x1 - x0) - (bx1 - bx0) * k) / 2
    dy = y0 + ((y1 - y0) - (by1 - by0) * k) / 2
    par_couleur: dict[tuple, list] = {}
    for p in d["paths"]:
        par_couleur.setdefault(tuple(p["rgb"]), []).append(p["pts"])
    if calque not in msp.doc.layers:
        msp.doc.layers.add(calque, color=7)
    for rgb, chemins in par_couleur.items():
        h = msp.add_hatch(dxfattribs={"layer": calque})
        h.rgb = rgb
        h.dxf.hatch_style = 0
        for pts in chemins:
            h.paths.add_polyline_path([(dx + (x - bx0) * k, dy + (y - by0) * k) for x, y in pts])


def qr(msp, url: str, x: float, y: float, cote: float, calque: str = "INDEX_QR") -> None:
    import qrcode
    q = qrcode.QRCode(border=0, error_correction=qrcode.constants.ERROR_CORRECT_M)
    q.add_data(url)
    q.make()
    m = q.get_matrix()
    c = cote / len(m)
    if calque not in msp.doc.layers:
        msp.doc.layers.add(calque, color=7)
    h = msp.add_hatch(color=7, dxfattribs={"layer": calque})
    for i, rangee in enumerate(m):
        for j, plein in enumerate(rangee):
            if plein:
                px, py = x + j * c, y + cote - (i + 1) * c
                h.paths.add_polyline_path([(px, py), (px + c, py), (px + c, py + c), (px, py + c)])


# ---------------------------------------------------------------- planche
def planche(gabarit: str = "horizontal", valeurs: dict[str, str] | None = None,
            revisions: list[dict[str, str]] | None = None,
            dolibarr: dict | None = None, code: str = "") -> ezdxf.document.Drawing:
    """
    Charge le gabarit, remplit les champs, les revisions (plus ancienne en haut),
    pose le logo officiel, le QR Dolibarr (gabarit vertical) et les variables
    d'en-tete ING_CODE / ING_DOLIBARR_REF / ING_DOLIBARR_ID.
    """
    # Choix du cartouche laisse a l'utilisateur ; a defaut, tous les plans sont en H (horizontal).
    g = GABARITS[gabarit or "horizontal"]
    valeurs = valeurs or {}
    revisions = revisions or []
    doc = ezdxf.readfile(str(ASSETS / g["fichier"]))
    msp = doc.modelspace()
    larg = g["largeurs"]
    haut = g.get("hauteurs", {})
    pos = g.get("positions", {})

    for cle, ((x, y), h) in g["champs_ajoutes"].items():
        t = msp.add_mtext("{" + cle + "}", dxfattribs={"layer": "CARTOUCHE_CHAMPS", "char_height": h,
                                                     "style": "Standard"})
        t.set_location((x, y), attachment_point=MTextEntityAlignment.TOP_LEFT)

    modeles_rev = {}
    for e in list(msp.query("TEXT MTEXT")):
        t = _texte(e).strip()
        if not (t.startswith("{") and t.endswith("}") and t[1:-1].isupper()):
            continue
        cle = t[1:-1]
        if cle in pos:
            _placer(e, pos[cle])
        if cle.startswith("REV1_"):
            modeles_rev[cle[5:]] = e
            continue
        _poser(e, valeurs.get(cle, ""), larg.get(cle), haut.get(cle))

    revs = revisions[-g["revisions"]["max"]:]
    for i, r in enumerate(revs):
        for champ, src in (("N", "indice"), ("OBJET", "objet"), ("DATE", "date")):
            modele = modeles_rev.get(champ)
            if modele is None:
                continue
            if i == 0:
                _poser(modele, r.get(src, ""), larg.get(f"REV1_{champ}"), haut.get(f"REV1_{champ}"))
            else:
                _copier_ligne(msp, modele, r.get(src, ""), i * g["revisions"]["pas"],
                              larg.get(f"REV1_{champ}"), haut.get(f"REV1_{champ}"))
    if not revs:
        for e in modeles_rev.values():
            _poser(e, "", None)

    logo(msp, *g["logo"])
    if dolibarr and "qr_notes" in g:
        x, y, c = g["qr_notes"]
        qr(msp, dolibarr["url"], x, y, c)
        t = msp.add_mtext("Fiche projet Dolibarr", dxfattribs={"layer": "INDEX_QR", "char_height": 1.3})
        t.set_location((x + c / 2, y - 1.0), attachment_point=MTextEntityAlignment.TOP_CENTER)

    if code:
        doc.header.custom_vars.append("ING_CODE", code)
    if dolibarr:
        doc.header.custom_vars.append("ING_DOLIBARR_REF", str(dolibarr.get("ref", "")))
        doc.header.custom_vars.append("ING_DOLIBARR_ID", str(dolibarr.get("id", "")))
    return doc


def code_sur_deux_lignes(code: str) -> str:
    """'ING-PJ2611-0007-EXE-STR-PLN-001-A' -> 'ING-PJ2611-0007-\\PEXE-STR-PLN-001-A'
    (coupure juste avant la phase ; l'affaire peut contenir des tirets)."""
    import sys
    sys.path.insert(0, str(ICI.parents[1] / "ingenierie-indexation-livrables" / "scripts"))
    from ingcom_index import analyser_code
    p = analyser_code(code)
    return f"ING-{p['affaire']}-\\P{p['phase']}-{p['lot']}-{p['type']}-{p['num']}-{p['indice']}"
