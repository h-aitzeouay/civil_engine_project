"""
Modeles de documents commerciaux et RH d'INGENIERIE.COM (PDF, reportlab).

    python -m civil_engine.reports.modeles_commerciaux <dossier_sortie>

produit, avec des donnees d'exemple FICTIVES et le filigrane
"MODELE - A VALIDER" :
- un devis, une facture,
- une attestation de travail, une attestation de salaire.

Mise en page de l'en-tete officiel EN_TETE_INGENIERIE_2026.docx : logo en
haut a gauche (images de l'en-tete dans assets/), pied avec barre
rouge/noire, coordonnees, RC / IF / TP / ICE / CNSS et RIB.

Statut : MODELES EN ATTENTE DE VALIDATION. Une fois valides, ils servent de
reference pour les modeles PDF de Dolibarr (devis, factures, attestations).
"""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas

# ---------------------------------------------------------------- charte
ROUGE = HexColor("#CB1F35")
ROUGE_VIF = HexColor("#ED1C24")
NOIR = HexColor("#221F1F")
GRIS = HexColor("#6C6E70")
GRIS_CLAIR = HexColor("#D9DADB")
FOND = HexColor("#F4F4F5")


ASSETS = Path(__file__).resolve().parent / "assets"
# Images de l'en-tete officiel (EN_TETE_INGENIERIE_2026.docx)
LOGO_MOTIF = ASSETS / "entete_motif.png"         # vague de points rouges
LOGO_TEXTE = ASSETS / "entete_logo.png"          # INGENIERIE.COM + arabe
MOTIF_PIED = ASSETS / "entete_motif_pied.png"    # vague estompee du pied

# Coordonnees et mentions : pied de l'en-tete officiel 2026.
SOCIETE: dict[str, str] = {
    "raison_sociale": "INGENIERIE.COM",
    "forme": "SARL",
    "adresse": "N° 11 Lots Al Wifaq - Étg 1 Bur 2",
    "code_postal": "12003",
    "ville": "Témara",
    "pays": "Maroc",
    "tel": "+212 5 37 410 220",
    # l'en-tete ecrit "+212 6 662 604 154" (un chiffre de trop) ; numero confirme :
    "mobile_1": "+212 6 62 60 41 54",
    "mobile_2": "+212 6 61 83 00 32",
    "fax": "+212 5 22 720 429",
    "email": "contact@ingenieriecom.com",
    "web": "www.ingenieriecom.com",
    "rc": "141461",
    "if": "60228089",
    "tp": "26902222",
    "ice": "003438236000023",
    "cnss": "5311801",
    "banque": "Attijariwafa bank (AWB)",
    "rib": "007 780 0002279000003198 26",
    "qualite_signataire": "Gérant",
    "gerant": "M. Hamada AIT ZEOUAY",
    "capital": 100000,
}

PAGE_W, PAGE_H = A4
MARGE = 18 * mm


# ---------------------------------------------------------------- utilitaires
def montant(v: float, decimales: int = 2) -> str:
    """415250.0 -> '415 250,00'"""
    s = f"{abs(v):,.{decimales}f}".replace(",", " ").replace(".", ",")
    return ("-" if v < 0 else "") + s


_UNITES = ["zéro", "un", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf",
           "dix", "onze", "douze", "treize", "quatorze", "quinze", "seize"]
_DIZAINES = {2: "vingt", 3: "trente", 4: "quarante", 5: "cinquante", 6: "soixante"}


def _moins_de_cent(n: int) -> str:
    if n <= 16:
        return _UNITES[n]
    if n < 20:
        return "dix-" + _UNITES[n - 10]
    d, u = divmod(n, 10)
    if d in (7, 9):
        base = "soixante" if d == 7 else "quatre-vingt"
        reste = 10 + u
        if d == 7 and u == 1:
            return "soixante et onze"
        return base + "-" + _moins_de_cent(reste)
    if d == 8:
        return "quatre-vingts" if u == 0 else "quatre-vingt-" + _UNITES[u]
    mot = _DIZAINES[d]
    if u == 0:
        return mot
    if u == 1:
        return mot + " et un"
    return mot + "-" + _UNITES[u]


def _moins_de_mille(n: int) -> str:
    c, r = divmod(n, 100)
    if c == 0:
        return _moins_de_cent(r)
    tete = "cent" if c == 1 else _UNITES[c] + " cent"
    if r == 0:
        return tete + ("s" if c > 1 else "")
    return tete + " " + _moins_de_cent(r)


def en_lettres(n: int) -> str:
    """Entier en toutes lettres (francais, orthographe traditionnelle)."""
    if n == 0:
        return "zéro"
    parts = []
    milliards, n = divmod(n, 1_000_000_000)
    millions, n = divmod(n, 1_000_000)
    milliers, n = divmod(n, 1000)
    if milliards:
        parts.append(_moins_de_mille(milliards) + " milliard" + ("s" if milliards > 1 else ""))
    if millions:
        parts.append(_moins_de_mille(millions) + " million" + ("s" if millions > 1 else ""))
    if milliers:
        if milliers == 1:
            m = "mille"
        else:
            m = _moins_de_mille(milliers)
            # "cents" et "quatre-vingts" perdent leur s devant "mille"
            if m.endswith("cents") or m.endswith("vingts"):
                m = m[:-1]
            m += " mille"
        parts.append(m)
    if n:
        parts.append(_moins_de_mille(n))
    return " ".join(parts)


def montant_en_lettres(v: float, devise: str = "dirhams", sous: str = "centimes") -> str:
    entier = int(round(v * 100)) // 100
    cts = int(round(v * 100)) % 100
    lettres = en_lettres(entier)
    # "un million de dirhams", mais "un million cent dirhams"
    de = " de" if lettres.endswith(("million", "millions", "milliard", "milliards")) else ""
    txt = lettres + de + " " + devise
    if cts:
        txt += " et " + en_lettres(cts) + " " + sous
    return txt[0].upper() + txt[1:]


def _wrap(text: str, font: str, size: float, width: float) -> list[str]:
    out: list[str] = []
    for para in text.split("\n"):
        cur = ""
        for w in para.split(" "):
            cand = (cur + " " + w) if cur else w
            if cur and stringWidth(cand, font, size) > width:
                out.append(cur)
                cur = w
            else:
                cur = cand
        out.append(cur)
    return out


# ---------------------------------------------------------------- page commune
class Page:
    """En-tete, pied de page legal et filigrane communs a tous les modeles."""

    def __init__(self, path: Path, titre_pdf: str, filigrane: str = "MODÈLE — À VALIDER"):
        self.c = Canvas(str(path), pagesize=A4)
        self.c.setTitle(titre_pdf)
        self.c.setAuthor(SOCIETE["raison_sociale"])
        self.filigrane = filigrane
        self.page = 0
        self.debut_page()

    def debut_page(self) -> None:
        c = self.c
        self.page += 1
        if self.filigrane:
            c.saveState()
            c.setFillColor(GRIS_CLAIR)
            c.setFillAlpha(0.45)
            c.setFont("Helvetica-Bold", 54)
            c.translate(PAGE_W / 2, PAGE_H / 2)
            c.rotate(35)
            c.drawCentredString(0, 0, self.filigrane)
            c.restoreState()
        # En-tete officiel : vague de points + logo, en haut a gauche
        top = PAGE_H - 4 * mm
        c.drawImage(str(LOGO_MOTIF), 7 * mm, top - 17.5 * mm, 22.2 * mm, 17.5 * mm, mask="auto")
        c.drawImage(str(LOGO_TEXTE), 26 * mm, top - 20.4 * mm, 33.3 * mm, 20.4 * mm, mask="auto")
        self.y = top - 20.4 * mm - 8 * mm
        self.pied()

    def pied(self) -> None:
        """Pied de l'en-tete officiel : barre rouge/noire, coordonnees, mentions, RIB."""
        c = self.c
        x_barre, y0, h_barre = 9.7 * mm, 10 * mm, 30.6 * mm
        c.setFillColor(ROUGE_VIF)
        c.rect(x_barre, y0 + h_barre * 0.30, 2 * mm, h_barre * 0.70, stroke=0, fill=1)
        c.setFillColor(NOIR)
        c.rect(x_barre, y0, 2 * mm, h_barre * 0.30, stroke=0, fill=1)
        S = SOCIETE
        lignes = [
            [("b", f"{S['raison_sociale']} "),
             ("", f"{S['forme']} au capital de {montant(S['capital'], 0)} DH")],
            [("", f"{S['adresse']}, {S['code_postal']} {S['ville']} {S['pays']}".upper())],
            [("b", "RIB : "), ("", f"AWB - {S['raison_sociale']} : {S['rib']}")],
            [("b", "RC : "), ("", f"{S['rc']} - "), ("b", "IF : "), ("", f"{S['if']} - "),
             ("b", "TP : "), ("", f"{S['tp']} - "), ("b", "ICE : "), ("", f"{S['ice']} - "),
             ("b", "CNSS : "), ("", S["cnss"])],
            [("b", "TEL : "), ("", f"{S['tel']}  |  {S['mobile_1']}  |  {S['mobile_2']}")],
            [("b", "FAX : "), ("", f"{S['fax']}   "), ("b", "Email : "),
             ("", f"{S['email']}  |  {S['web']}")],
        ]
        size = 7.2
        y = y0 + h_barre - 3.6 * mm
        for ligne in lignes:
            x = x_barre + 5 * mm
            for style, txt in ligne:
                font = "Helvetica-Bold" if style == "b" else "Helvetica"
                c.setFont(font, size)
                c.setFillColor(NOIR)
                c.drawString(x, y, txt)
                x += stringWidth(txt, font, size)
            y -= 5.0 * mm
        c.drawImage(str(MOTIF_PIED), 184 * mm, y0 + 8 * mm, 17 * mm, 13.4 * mm, mask="auto")
        c.setFont("Helvetica", 6.8)
        c.setFillColor(GRIS)
        c.drawRightString(PAGE_W - MARGE, 5 * mm, f"Page {self.page}")

    def saut_si(self, hauteur: float) -> None:
        if self.y - hauteur < 46 * mm:   # au-dessus du pied officiel
            self.c.showPage()
            self.debut_page()

    def texte(self, txt: str, size: float = 9.5, font: str = "Helvetica", couleur=NOIR,
              largeur: float | None = None, interligne: float = 1.35, x: float | None = None) -> None:
        c = self.c
        x = MARGE if x is None else x
        largeur = largeur or (PAGE_W - MARGE - x)
        for ligne in _wrap(txt, font, size, largeur):
            self.saut_si(size * interligne)
            c.setFont(font, size)
            c.setFillColor(couleur)
            self.y -= size * interligne
            c.drawString(x, self.y, ligne)

    def espace(self, h_mm: float) -> None:
        self.y -= h_mm * mm

    def save(self) -> None:
        self.c.save()


# ---------------------------------------------------------------- devis / facture
def _bloc_titre(pg: Page, titre: str, ref: str, infos: list[tuple[str, str]],
                client: dict[str, str]) -> None:
    c = pg.c
    # titre
    c.setFillColor(NOIR)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(MARGE, pg.y - 6 * mm, titre)
    c.setFillColor(ROUGE)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(MARGE, pg.y - 12 * mm, f"N° {ref}")
    # infos (date, echeance, affaire...)
    c.setFont("Helvetica", 8.5)
    yy = pg.y - 19 * mm
    for k, v in infos:
        c.setFillColor(GRIS)
        c.drawString(MARGE, yy, k)
        c.setFillColor(NOIR)
        c.drawString(MARGE + 30 * mm, yy, v)
        yy -= 4.4 * mm
    # cadre client
    bx, bw = PAGE_W / 2 + 4 * mm, PAGE_W / 2 - 4 * mm - MARGE
    lignes = [client["nom"]] + [l for l in client.get("adresse", "").split("\n") if l]
    if client.get("ice"):
        lignes.append(f"ICE : {client['ice']}")
    bh = (9 + 4.6 * len(lignes)) * mm
    top = pg.y - 2 * mm
    c.setFillColor(FOND)
    c.setStrokeColor(GRIS_CLAIR)
    c.roundRect(bx, top - bh, bw, bh, 2 * mm, stroke=1, fill=1)
    c.setFillColor(ROUGE)
    c.setFont("Helvetica-Bold", 7.5)
    c.drawString(bx + 4 * mm, top - 5 * mm, "CLIENT")
    c.setFillColor(NOIR)
    for i, l in enumerate(lignes):
        c.setFont("Helvetica-Bold" if i == 0 else "Helvetica", 9.5 if i == 0 else 8.8)
        c.drawString(bx + 4 * mm, top - (10 + 4.6 * i) * mm, l)
    pg.y = min(yy, top - bh) - 6 * mm


def _qr(c, data: str, x: float, y_haut: float, taille: float) -> None:
    """QR code carre de `taille`, coin haut-gauche en (x, y_haut)."""
    from reportlab.graphics import renderPDF
    from reportlab.graphics.barcode import qr as _qrmod
    from reportlab.graphics.shapes import Drawing

    w = _qrmod.QrCodeWidget(data, barLevel="M")
    x0, y0, x1, y1 = w.getBounds()
    dr = Drawing(taille, taille, transform=[taille / (x1 - x0), 0, 0, taille / (y1 - y0), 0, 0])
    dr.add(w)
    renderPDF.draw(dr, c, x, y_haut - taille)


def qr_contenu(type_doc: str, ref: str, date: str, ttc: float, client: str) -> str:
    """Texte encode dans le QR : identifie le document et son montant."""
    return "\n".join([
        f"{SOCIETE['raison_sociale']} - ICE {SOCIETE['ice']}",
        f"{type_doc} {ref} du {date}",
        f"Client : {client}",
        f"Montant TTC : {montant(ttc)} MAD",
        SOCIETE["web"],
    ])


def _tableau_lignes(pg: Page, lignes: list[dict[str, Any]], tva: float,
                    entete_blanc: bool = False,
                    qr_info: tuple[str, str, str, str] | None = None) -> tuple[float, float, float]:
    """Tableau des prestations ; retourne (HT, TVA, TTC).

    entete_blanc : bande d'en-tete sur fond blanc (texte noir, filet dessus
    et dessous) au lieu de la bande noire - choix retenu pour le devis et la facture.
    """
    c = pg.c
    cols = [("N°", 9 * mm, "c"), ("Désignation", 84 * mm, "l"), ("Unité", 14 * mm, "c"),
            ("Qté", 13 * mm, "r"), ("P.U. HT", 27 * mm, "r"), ("Montant HT", 27 * mm, "r")]
    xs = [MARGE]
    for _, w, _ in cols:
        xs.append(xs[-1] + w)

    def entete():
        if entete_blanc:
            c.setStrokeColor(NOIR)
            c.setLineWidth(0.8)
            c.line(MARGE, pg.y, xs[-1], pg.y)
            c.line(MARGE, pg.y - 7 * mm, xs[-1], pg.y - 7 * mm)
            c.setFillColor(NOIR)
        else:
            c.setFillColor(NOIR)
            c.rect(MARGE, pg.y - 7 * mm, xs[-1] - MARGE, 7 * mm, stroke=0, fill=1)
            c.setFillColor(white)
        c.setFont("Helvetica-Bold", 8.3)
        for (t, w, a), x in zip(cols, xs):
            if a == "c":
                c.drawCentredString(x + w / 2, pg.y - 4.7 * mm, t)
            elif a == "r":
                c.drawRightString(x + w - 2 * mm, pg.y - 4.7 * mm, t)
            else:
                c.drawString(x + 2 * mm, pg.y - 4.7 * mm, t)
        pg.y -= 7 * mm

    entete()
    total_ht = 0.0
    for i, li in enumerate(lignes, start=1):
        if li.get("section"):
            pg.saut_si(8 * mm)
            c.setFillColor(FOND)
            c.rect(MARGE, pg.y - 6.5 * mm, xs[-1] - MARGE, 6.5 * mm, stroke=0, fill=1)
            c.setFillColor(ROUGE)
            c.setFont("Helvetica-Bold", 8.5)
            c.drawString(MARGE + 2 * mm, pg.y - 4.5 * mm, li["section"])
            pg.y -= 6.5 * mm
            continue
        mt = li["qte"] * li["pu"]
        total_ht += mt
        des = _wrap(li["designation"], "Helvetica", 8.5, cols[1][1] - 4 * mm)
        detail = _wrap(li.get("detail", ""), "Helvetica-Oblique", 7.5, cols[1][1] - 4 * mm) if li.get("detail") else []
        h = (2.4 + 3.9 * len(des) + 3.4 * len(detail) + 1.6) * mm
        if pg.y - h < 70 * mm:
            c.showPage()
            pg.debut_page()
            entete()
        y0 = pg.y - 4.6 * mm
        c.setFillColor(NOIR)
        c.setFont("Helvetica", 8.5)
        c.drawCentredString(xs[0] + cols[0][1] / 2, y0, li.get("num", str(i)))
        for k, l in enumerate(des):
            c.drawString(xs[1] + 2 * mm, y0 - k * 3.9 * mm, l)
        c.setFillColor(GRIS)
        c.setFont("Helvetica-Oblique", 7.5)
        for k, l in enumerate(detail):
            c.drawString(xs[1] + 2 * mm, y0 - (len(des) * 3.9 + k * 3.4) * mm, l)
        c.setFillColor(NOIR)
        c.setFont("Helvetica", 8.5)
        c.drawCentredString(xs[2] + cols[2][1] / 2, y0, li.get("unite", "F"))
        q = li["qte"]
        c.drawRightString(xs[4] - 2 * mm, y0, f"{q:g}".replace(".", ","))
        c.drawRightString(xs[5] - 2 * mm, y0, montant(li["pu"]))
        c.drawRightString(xs[6] - 2 * mm, y0, montant(mt))
        pg.y -= h
        c.setStrokeColor(GRIS_CLAIR)
        c.setLineWidth(0.5)
        c.line(MARGE, pg.y, xs[-1], pg.y)

    # totaux
    t_tva = round(total_ht * tva, 2)
    ttc = round(total_ht + t_tva, 2)
    pg.saut_si(26 * mm)
    pg.y -= 3 * mm
    bx = xs[4] - 22 * mm
    if qr_info:
        # QR a gauche des totaux (place libre), avec sa legende
        # dans un cadre a bords arrondis, comme les autres blocs du document
        taille, pad = 20 * mm, 2 * mm
        cadre_h = taille + 2 * pad
        cadre_w = taille + 2 * pad + 36 * mm
        haut = pg.y + 0.5 * mm
        c.setStrokeColor(GRIS_CLAIR)
        c.setFillColor(white)
        c.setLineWidth(0.8)
        c.roundRect(MARGE, haut - cadre_h, cadre_w, cadre_h, 2 * mm, stroke=1, fill=1)
        _qr(c, qr_contenu(qr_info[0], qr_info[1], qr_info[2], ttc, qr_info[3]),
            MARGE + pad, haut - pad, taille)
        c.setFillColor(GRIS)
        c.setFont("Helvetica", 7)
        lx = MARGE + taille + 2 * pad + 1 * mm
        for k, l in enumerate(["Scannez pour vérifier", f"{qr_info[0].lower()} {qr_info[1]}",
                               "(référence, date, montant)"]):
            c.drawString(lx, haut - (9 + 3.4 * k) * mm, l)
        y_qr_bas = haut - cadre_h
    for k, (lib, val, fort) in enumerate([("Total HT", total_ht, False),
                                          (f"TVA {tva * 100:g} %", t_tva, False),
                                          ("Total TTC (DH)", ttc, True)]):
        hh = 6.5 * mm
        if fort:
            c.setFillColor(ROUGE)
            c.rect(bx, pg.y - hh, xs[-1] - bx, hh, stroke=0, fill=1)
            c.setFillColor(white)
            c.setFont("Helvetica-Bold", 9.5)
        else:
            c.setFillColor(NOIR)
            c.setFont("Helvetica", 9)
        c.drawString(bx + 3 * mm, pg.y - 4.5 * mm, lib)
        c.drawRightString(xs[-1] - 2 * mm, pg.y - 4.5 * mm, montant(val))
        pg.y -= hh
    if qr_info:
        pg.y = min(pg.y, y_qr_bas)
    return total_ht, t_tva, ttc


def _arrete(pg: Page, phrase: str, ttc: float) -> None:
    pg.espace(4)
    pg.texte(f"{phrase} {montant_en_lettres(ttc)} toutes taxes comprises.",
             size=9, font="Helvetica-Bold")


def _conditions(pg: Page, titre: str, items: list[str]) -> None:
    pg.espace(4)
    pg.saut_si(12 * mm)
    pg.texte(titre, size=9, font="Helvetica-Bold", couleur=ROUGE)
    for it in items:
        pg.texte("•  " + it, size=8.3, x=MARGE + 2 * mm)


def _visas(pg: Page, gauche: str, droite: str, hauteur_mm: float = 30) -> None:
    c = pg.c
    pg.saut_si((hauteur_mm + 10) * mm)
    pg.espace(6)
    w = (PAGE_W - 2 * MARGE - 10 * mm) / 2
    for i, t in enumerate((gauche, droite)):
        if not t:
            continue
        x = MARGE + i * (w + 10 * mm)
        c.setStrokeColor(GRIS_CLAIR)
        c.setFillColor(white)
        c.roundRect(x, pg.y - hauteur_mm * mm, w, hauteur_mm * mm, 2 * mm, stroke=1, fill=0)
        c.setFillColor(GRIS)
        c.setFont("Helvetica-Bold", 8)
        for k, l in enumerate(t.split("\n")):
            c.drawString(x + 3 * mm, pg.y - (5 + 3.8 * k) * mm, l)
    pg.y -= hauteur_mm * mm


def devis_pdf(d: dict[str, Any], path: Path) -> Path:
    pg = Page(path, f"Devis {d['ref']}")
    _bloc_titre(pg, "DEVIS", d["ref"], [
        ("Date", d["date"]), ("Validité", d["validite"]), ("Affaire", d["affaire"]),
        ("Interlocuteur", d["interlocuteur"])], d["client"])
    pg.texte("Objet : " + d["objet"], size=9.5, font="Helvetica-Bold")
    pg.espace(3)
    ht, tva, ttc = _tableau_lignes(pg, d["lignes"], d.get("tva", 0.20), entete_blanc=True,
                                   qr_info=("Devis", d["ref"], d["date"], d["client"]["nom"]))
    _arrete(pg, "Arrêté le présent devis à la somme de :", ttc)
    _conditions(pg, "Conditions", d["conditions"])
    _visas(pg, f"Pour {SOCIETE['raison_sociale']}\nLe {SOCIETE['qualite_signataire']} : {SOCIETE['gerant']}\nCachet et signature",
           "Bon pour accord — le client\nDate, cachet et signature\n« Lu et approuvé »")
    pg.save()
    return path


def facture_pdf(d: dict[str, Any], path: Path) -> Path:
    pg = Page(path, f"Facture {d['ref']}")
    _bloc_titre(pg, "FACTURE", d["ref"], [
        ("Date", d["date"]), ("Échéance", d["echeance"]), ("Affaire", d["affaire"]),
        ("Réf. devis / BC", d["ref_devis"])], d["client"])
    pg.texte("Objet : " + d["objet"], size=9.5, font="Helvetica-Bold")
    pg.espace(3)
    ht, tva, ttc = _tableau_lignes(pg, d["lignes"], d.get("tva", 0.20), entete_blanc=True,
                                   qr_info=("Facture", d["ref"], d["date"], d["client"]["nom"]))
    _arrete(pg, "Arrêtée la présente facture à la somme de :", ttc)
    # reglement
    c = pg.c
    pg.espace(5)
    pg.saut_si(26 * mm)
    h = 22 * mm
    c.setFillColor(FOND)
    c.setStrokeColor(GRIS_CLAIR)
    c.roundRect(MARGE, pg.y - h, PAGE_W - 2 * MARGE, h, 2 * mm, stroke=1, fill=1)
    c.setFillColor(ROUGE)
    c.setFont("Helvetica-Bold", 8.5)
    c.drawString(MARGE + 4 * mm, pg.y - 5.5 * mm, "RÈGLEMENT")
    c.setFillColor(NOIR)
    c.setFont("Helvetica", 8.5)
    for k, l in enumerate([
            f"Par virement : {SOCIETE['banque']} — RIB {SOCIETE['rib']}",
            f"Par chèque à l'ordre de {SOCIETE['raison_sociale']}.",
            f"Merci de rappeler la référence {d['ref']} sur votre règlement."]):
        c.drawString(MARGE + 4 * mm, pg.y - (10.5 + 4.2 * k) * mm, l)
    pg.y -= h
    _conditions(pg, "Mentions", d["mentions"])
    _visas(pg, f"Pour {SOCIETE['raison_sociale']}\nLe {SOCIETE['qualite_signataire']} : {SOCIETE['gerant']}\nCachet et signature", "", hauteur_mm=26)
    pg.save()
    return path


# ---------------------------------------------------------------- attestations
def attestation_pdf(d: dict[str, Any], path: Path) -> Path:
    """d["nature"] : "travail" ou "salaire"."""
    titres = {"travail": "ATTESTATION DE TRAVAIL", "salaire": "ATTESTATION DE SALAIRE"}
    pg = Page(path, titres[d["nature"]])
    c = pg.c
    pg.espace(4)
    c.setFont("Helvetica", 8.5)
    c.setFillColor(GRIS)
    c.drawRightString(PAGE_W - MARGE, pg.y, f"Réf. : {d['ref']}")
    pg.espace(16)
    c.setFillColor(NOIR)
    c.setFont("Helvetica-Bold", 17)
    c.drawCentredString(PAGE_W / 2, pg.y, titres[d["nature"]])
    c.setStrokeColor(ROUGE)
    c.setLineWidth(1.4)
    c.line(PAGE_W / 2 - 28 * mm, pg.y - 3 * mm, PAGE_W / 2 + 28 * mm, pg.y - 3 * mm)
    pg.espace(14)

    corps = (
        f"Nous soussignés, société {SOCIETE['raison_sociale']} {SOCIETE['forme']} au capital de "
        f"{montant(SOCIETE['capital'], 0)} DH, dont le siège est "
        f"situé {SOCIETE['adresse']}, {SOCIETE['code_postal']} {SOCIETE['ville']}, immatriculée au "
        f"registre du commerce sous le n° {SOCIETE['rc']}, identifiant fiscal {SOCIETE['if']}, "
        f"ICE {SOCIETE['ice']}, affiliée à la CNSS sous le n° {SOCIETE['cnss']}, "
        f"représentée par son {SOCIETE['qualite_signataire']}, {SOCIETE['gerant']},"
    )
    pg.texte(corps, size=10.5, interligne=1.6)
    pg.espace(5)
    pg.texte("attestons que :", size=10.5, font="Helvetica-Bold")
    pg.espace(4)

    # fiche salarie
    s = d["salarie"]
    champs = [("Nom et prénom", s["nom"]), ("CIN", s["cin"]), ("N° CNSS", s["cnss"]),
              ("Fonction", s["fonction"]), ("Date d'embauche", s["embauche"]),
              ("Type de contrat", s["contrat"])]
    if d["nature"] == "salaire":
        champs.append(("Salaire mensuel net", f"{montant(s['net'])} DH"))
    h = (6 + 6.2 * len(champs)) * mm
    c.setFillColor(FOND)
    c.setStrokeColor(GRIS_CLAIR)
    c.roundRect(MARGE + 8 * mm, pg.y - h, PAGE_W - 2 * MARGE - 16 * mm, h, 2 * mm, stroke=1, fill=1)
    yy = pg.y - 7 * mm
    for k, v in champs:
        c.setFont("Helvetica", 9.5)
        c.setFillColor(GRIS)
        c.drawString(MARGE + 14 * mm, yy, k)
        c.setFont("Helvetica-Bold", 10)
        c.setFillColor(NOIR)
        c.drawString(MARGE + 62 * mm, yy, v)
        yy -= 6.2 * mm
    pg.y -= h + 8 * mm

    if d["nature"] == "travail":
        suite = ("est employé(e) au sein de notre société depuis la date indiquée ci-dessus, "
                 "et y exerce à ce jour les fonctions mentionnées.")
    else:
        suite = (f"perçoit au sein de notre société un salaire mensuel net de {montant(s['net'])} DH "
                 f"({montant_en_lettres(s['net']).lower()}), "
                 f"soit un salaire brut mensuel de {montant(s['brut'])} DH.")
    pg.texte(suite, size=10.5, interligne=1.6)
    pg.espace(5)
    pg.texte("La présente attestation est délivrée à l'intéressé(e), sur sa demande, "
             "pour servir et valoir ce que de droit.", size=10.5, interligne=1.6)
    pg.espace(12)
    c.setFont("Helvetica", 10.5)
    c.setFillColor(NOIR)
    c.drawRightString(PAGE_W - MARGE, pg.y, f"Fait à {SOCIETE['ville']}, le {d['date']}")
    pg.espace(8)
    w = 72 * mm
    x = PAGE_W - MARGE - w
    c.setStrokeColor(GRIS_CLAIR)
    c.roundRect(x, pg.y - 34 * mm, w, 34 * mm, 2 * mm, stroke=1, fill=0)
    c.setFont("Helvetica-Bold", 8.5)
    c.setFillColor(GRIS)
    c.drawString(x + 3 * mm, pg.y - 5 * mm, f"Le {SOCIETE['qualite_signataire']} — {SOCIETE['gerant']}")
    c.setFont("Helvetica", 8)
    c.drawString(x + 3 * mm, pg.y - 9 * mm, "Cachet et signature")
    pg.save()
    return path


# ---------------------------------------------------------------- exemples
CLIENT_EXEMPLE = {
    "nom": "SOCIÉTÉ EXEMPLE IMMOBILIER SARL",
    "adresse": "12, rue de l'Exemple — Quartier Hay Riad\n10100 Rabat — Maroc",
    "ice": "000000000000000",
}

LIGNES_EXEMPLE = [
    {"section": "1. ÉTUDES DE STRUCTURE"},
    {"num": "1.1", "designation": "Étude du gros œuvre en béton armé — immeuble R+3",
     "detail": "Descente de charges, prédimensionnement, note de calcul (BAEL 91 / RPS 2000 version 2011)",
     "unite": "F", "qte": 1, "pu": 38000},
    {"num": "1.2", "designation": "Plans d'exécution : fondations, coffrage, ferraillage",
     "detail": "Planches A3 au cartouche du bureau, indice A",
     "unite": "Plan", "qte": 12, "pu": 1500},
    {"section": "2. SUIVI DE CHANTIER"},
    {"num": "2.1", "designation": "Visites de chantier et comptes rendus",
     "detail": "Réception des fonds de fouille et des ferraillages avant coulage",
     "unite": "Visite", "qte": 8, "pu": 1200},
]


def generer_exemples(sortie: Path) -> list[Path]:
    sortie.mkdir(parents=True, exist_ok=True)
    out = [
        devis_pdf({
            "ref": "PR2612-XXXX", "date": "08/12/2026", "validite": "30 jours",
            "affaire": "PJ2612-XXXX — Immeuble R+3 (exemple)", "interlocuteur": "H. AIT ZEOUAY",
            "client": CLIENT_EXEMPLE,
            "objet": "Études techniques et suivi des travaux d'un immeuble R+3 à usage d'habitation",
            "lignes": LIGNES_EXEMPLE,
            "conditions": [
                "Règlement : 30 % à la commande, 50 % à la remise des plans d'exécution, "
                "20 % à l'achèvement du gros œuvre.",
                "Délai : 4 semaines à compter de la réception des plans d'architecture validés "
                "et du rapport géotechnique.",
                "Ne sont pas compris : étude géotechnique, plans d'architecture, lots techniques (CVC, plomberie, électricité).",
                "Toute prestation supplémentaire fera l'objet d'un avenant.",
            ],
        }, sortie / "MODELE_Devis.pdf"),
        facture_pdf({
            "ref": "IN2612-XXXX", "date": "08/12/2026", "echeance": "07/01/2027 (30 jours)",
            "affaire": "PJ2612-XXXX — Immeuble R+3 (exemple)", "ref_devis": "PR2612-XXXX",
            "client": CLIENT_EXEMPLE,
            "objet": "Acompte n° 1 — 30 % à la commande (devis PR2612-XXXX)",
            "lignes": [
                {"num": "1", "designation": "Acompte de 30 % sur le devis PR2612-XXXX",
                 "detail": "Études techniques et suivi des travaux — immeuble R+3",
                 "unite": "F", "qte": 1, "pu": 19680},
            ],
            "mentions": [
                "Paiement à 30 jours date de facture (loi n° 69-21 sur les délais de paiement).",
                "Tout retard de paiement entraîne des pénalités au taux légal en vigueur.",
                "Pas d'escompte pour paiement anticipé.",
            ],
        }, sortie / "MODELE_Facture.pdf"),
    ]
    salarie = {"nom": "M. Prénom NOM (exemple)", "cin": "XX000000", "cnss": "000000000",
               "fonction": "Ingénieur structure", "embauche": "01/03/2024",
               "contrat": "CDI", "net": 12500.0, "brut": 15400.0}
    for nature in ("travail", "salaire"):
        out.append(attestation_pdf({"nature": nature, "ref": f"ATT-{nature[:3].upper()}-2026-XXX",
                                    "date": "08/12/2026", "salarie": salarie},
                                   sortie / f"MODELE_Attestation_{nature}.pdf"))
    return out


if __name__ == "__main__":
    for p in generer_exemples(Path(sys.argv[1] if len(sys.argv) > 1 else "modeles")):
        print(p)
