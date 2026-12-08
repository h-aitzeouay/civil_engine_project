"""
Normalise les cartouches officiels INGENIERIE.COM (fichiers DXF fournis par le bureau)
en gabarits propres, en mm, origine (0,0), planche A3 420 x 297 :

- copie des seules entites du cartouche (LINE, POLYLINE, TEXT, MTEXT) ;
- suppression des objets OLE (logo illisible hors AutoCAD), des blocs et images
  etrangers (restes d'autres projets) ;
- remplacement des valeurs d'exemple par des champs {NOM_DU_CHAMP}.

    python3 normaliser_cartouches.py <A3_horizontal.dxf> <vertical.dxf> <dossier_assets>
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import ezdxf
from ezdxf import bbox
from ezdxf.math import Matrix44

A3 = (420.0, 297.0)

# texte d'exemple (debut, apres nettoyage) -> champ
CHAMPS_HORIZONTAL = [
    ("Site pilote S05", "{PLAN_TITRE}"),
    ("Étude technique des installations", "{AFFAIRE_TITRE}"),
    ("00510097419", "{PROJET_DOLIBARR}"),
    ("A.A", "{DESSINE_PAR}"),
    ("H.A.Z", "{VERIFIE_PAR}"),
    ("1/100", "{ECHELLE}"),
    ("N°1", "{CODE_PLAN}"),
    ("INDICE A", "{REV1_OBJET}"),
]
CHAMPS_VERTICAL = [
    ("HAMADA AIT ZEOUAY", "{VERIFIE_PAR}", "exact"),
    ("ALI EL HAMDANI", "{DESSINE_PAR}", "exact"),
    ("N° AB-2025", "{PROJET_DOLIBARR}", "exact"),
    ("1/30-1/100", "{ECHELLE}", "exact"),
    ("A3", "{FORMAT}", "exact"),
    ("Mr. HAMADA AIT ZEOUAY", "{MAITRE_OUVRAGE}", "exact"),
    ("Détail de  ferraillage escalier", "{PLAN_TITRE}", "contient"),
    ("INDICE A", "{REV1_OBJET}", "exact"),
    ("01", "{REV1_N}", "exact"),
]


def nettoyer(t: str) -> str:
    t = t.replace("\\P", " ")
    t = re.sub(r"\\[A-Za-z][^;\\{}]*;", "", t)
    t = re.sub(r"\\[LlOoKk]", "", t)
    return t.replace("{", "").replace("}", "").strip()


def texte_de(e) -> str:
    return e.text if e.dxftype() == "MTEXT" else e.dxf.text


def poser(e, valeur: str) -> None:
    if e.dxftype() == "MTEXT":
        e.text = valeur
    else:
        e.dxf.text = valeur


def normaliser(src: Path, dst: Path, champs, sens: str) -> None:
    s = ezdxf.readfile(str(src))
    msp_s = s.modelspace()
    gardes = [e for e in msp_s if e.dxftype() in ("LINE", "POLYLINE", "LWPOLYLINE", "TEXT", "MTEXT")]
    gardes = [e for e in gardes if not (e.dxftype() == "MTEXT" and "PT1 GE1" in e.text)]
    cadre = bbox.extents([e for e in gardes if e.dxftype() in ("LINE", "POLYLINE", "LWPOLYLINE")])
    k = A3[0] / cadre.size.x
    m = Matrix44.translate(-cadre.extmin.x, -cadre.extmin.y, 0) @ Matrix44.scale(k, k, k)

    d = ezdxf.new("R2018", setup=True)
    d.units = ezdxf.units.MM
    d.header["$INSUNITS"] = 4
    for e in gardes:
        if e.dxf.layer not in d.layers:
            d.layers.add(e.dxf.layer, color=7)
    calque = {"0": "CARTOUCHE"}
    d.layers.add("CARTOUCHE", color=7)
    d.layers.add("CARTOUCHE_CHAMPS", color=5)
    msp = d.modelspace()
    for e in gardes:
        c = e.copy()
        c.dxf.layer = calque.get(e.dxf.layer, e.dxf.layer)
        if c.dxftype() in ("TEXT", "MTEXT"):
            c.dxf.style = "Standard"
        c.transform(m)
        msp.add_entity(c)

    # champs
    restants = list(champs)
    vus_dates = 0
    for e in sorted(msp.query("TEXT MTEXT"), key=lambda e: (-e.dxf.insert.y, e.dxf.insert.x)):
        brut = nettoyer(texte_de(e))
        for ch in list(restants):
            aig, cle = ch[0], ch[1]
            mode = ch[2] if len(ch) > 2 else "debut"
            ok = (brut == aig) if mode == "exact" else (aig in brut) if mode == "contient" else brut.startswith(aig)
            if ok:
                poser(e, cle)
                e.dxf.layer = "CARTOUCHE_CHAMPS"
                restants.remove(ch)
                break
        else:
            if re.fullmatch(r"\d\d[-/]\d\d[-/]\d{4}", brut):
                # 1re date rencontree (en haut) = date de revision, la suivante = date du plan
                poser(e, "{REV1_DATE}" if vus_dates == 0 else "{DATE}")
                e.dxf.layer = "CARTOUCHE_CHAMPS"
                vus_dates += 1
            elif sens == "horizontal" and brut == "1":
                poser(e, "{REV1_N}")
                e.dxf.layer = "CARTOUCHE_CHAMPS"
            elif "contact@" in brut:
                poser(e, "Email : contact@ingenieriecom.com" if e.dxftype() == "TEXT"
                      else texte_de(e))
            elif sens == "vertical" and "villa dar bouazza" in brut:
                # titre d'affaire (notes) et rappel en rouge
                poser(e, "{NOTES}" if e.dxf.layer != "POTEAUX" else "{AFFAIRE_TITRE}")
                e.dxf.layer = "CARTOUCHE_CHAMPS"
    if restants:
        raise SystemExit(f"{src.name} : champs non trouves {restants}")
    # Les champs TEXT (souvent en mode FIT/ALIGNED, qui comprime la valeur) deviennent des
    # MTEXT ancres en haut a gauche : hauteur maitrisee, retour a la ligne possible.
    for e in list(msp.query("TEXT[layer=='CARTOUCHE_CHAMPS']")):
        h = e.dxf.height
        x, y = e.dxf.insert.x, e.dxf.insert.y
        t = msp.add_mtext(e.dxf.text, dxfattribs={"layer": "CARTOUCHE_CHAMPS", "char_height": h,
                                                  "style": "Standard"})
        t.set_location((x, y + h), attachment_point=ezdxf.enums.MTextEntityAlignment.TOP_LEFT)
        msp.delete_entity(e)
    if sens == "vertical":
        # la ligne "Dessin N°" n'a pas de valeur dans le gabarit fourni : on cree le champ
        t = msp.add_mtext("{CODE_PLAN}", dxfattribs={"layer": "CARTOUCHE_CHAMPS", "char_height": 1.6,
                                                     "style": "Standard"})
        t.set_location((381.5, 27.9), attachment_point=ezdxf.enums.MTextEntityAlignment.TOP_LEFT)
    d.saveas(str(dst))


if __name__ == "__main__":
    h, v, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    normaliser(h, out / "Cartouche_ING_A3_horizontal.dxf", CHAMPS_HORIZONTAL, "horizontal")
    normaliser(v, out / "Cartouche_ING_A3_vertical.dxf", CHAMPS_VERTICAL, "vertical")
    print("ok")
