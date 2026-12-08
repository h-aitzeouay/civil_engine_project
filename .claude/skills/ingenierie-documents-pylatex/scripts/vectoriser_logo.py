"""
Vectorise le logo officiel (image raster) en contours pleins par couleur.

    python3 vectoriser_logo.py assets/logo_officiel_source.jpg assets/

Produit : logo_officiel.json (chemins + couleur, coordonnees en px, y vers le haut),
          logo_ingenierie.pdf / .png (pour LaTeX), via un remplissage pair-impair.
Le JSON sert aussi au logo plein (HATCH) des cartouches DXF.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from skimage import measure

PALETTE = {  # couleurs de la charte relevees sur le logo
    "blanc": (255, 255, 255),
    "noir": (34, 31, 31),
    "gris": (108, 110, 112),
    "rouge": (203, 31, 53),
    "rougevif": (237, 28, 36),
}


SUR = 4  # sur-echantillonnage avant classification : contours lisses, traits fins continus


def vectoriser(src: Path) -> dict:
    img = Image.open(src).convert("RGB")
    img = img.resize((img.width * SUR, img.height * SUR), Image.BICUBIC)
    im = np.asarray(img, dtype=float)
    h, w, _ = im.shape
    noms = list(PALETTE)
    cols = np.array([PALETTE[n] for n in noms], dtype=float)
    dist = ((im[:, :, None, :] - cols[None, None, :, :]) ** 2).sum(-1)
    classe = dist.argmin(-1)
    # le trait rouge vif de l'ovale est fin : un pixel rose clair compte comme rouge vif
    r, g, b = im[:, :, 0], im[:, :, 1], im[:, :, 2]
    rose = (classe == 0) & (r > 200) & (g < 185) & (b < 185) & (r - g > 60)
    classe[rose] = noms.index("rougevif")
    chemins = []
    ys, xs = np.nonzero(classe != 0)
    bbox = [float(xs.min()) / SUR, float(h - ys.max() - 1) / SUR,
            float(xs.max() + 1) / SUR, float(h - ys.min()) / SUR]
    for i, nom in enumerate(noms):
        if nom == "blanc":
            continue
        masque = np.pad((classe == i).astype(float), 1)
        for c in measure.find_contours(masque, 0.5):
            c = measure.approximate_polygon(c, tolerance=1.2)
            if len(c) < 4:
                continue
            pts = [[float(x - 1) / SUR, float(h - (y - 1)) / SUR] for y, x in c]
            aire = 0.5 * abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1])))
            if aire < 2:  # bruit JPEG (en px de l'image source)
                continue
            chemins.append({"rgb": list(PALETTE[nom]), "pts": [[round(x, 2), round(y, 2)] for x, y in pts]})
    return {"source": src.name, "bbox": bbox, "paths": chemins}


def rendre(data: dict, dossier: Path) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path as MPath
    x0, y0, x1, y1 = data["bbox"]
    fig = plt.figure(figsize=((x1 - x0) / 100, (y1 - y0) / 100))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(x0, x1); ax.set_ylim(y0, y1); ax.axis("off"); ax.set_aspect("equal")
    par_couleur: dict[tuple, list] = {}
    for p in data["paths"]:
        par_couleur.setdefault(tuple(p["rgb"]), []).append(p["pts"])
    for rgb, polys in par_couleur.items():
        v, c = [], []
        for pts in polys:
            v += pts + [pts[0]]
            c += [MPath.MOVETO] + [MPath.LINETO] * (len(pts) - 1) + [MPath.CLOSEPOLY]
        # pair-impair : les contours interieurs (trous des lettres) se soustraient
        patch = PathPatch(MPath(v, c), facecolor=[k / 255 for k in rgb], lw=0)
        ax.add_patch(patch)
    for ext in ("pdf", "png"):
        fig.savefig(dossier / f"logo_ingenierie.{ext}", dpi=600, transparent=True)
    plt.close(fig)


if __name__ == "__main__":
    src, dossier = Path(sys.argv[1]), Path(sys.argv[2])
    data = vectoriser(src)
    (dossier / "logo_officiel.json").write_text(json.dumps(data), encoding="utf-8")
    rendre(data, dossier)
    print(len(data["paths"]), "chemins")
