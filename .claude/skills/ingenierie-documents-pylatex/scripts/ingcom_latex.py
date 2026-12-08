"""
Charte documentaire INGENIERIE.COM en PyLaTeX.

Usage minimal :

    from ingcom_latex import DocumentIngcom, MetaDocument
    meta = MetaDocument(code="ING-PJ2611-0007-EXE-STR-NDC-001-A", titre="Note de calcul",
                        ...)
    doc = DocumentIngcom(meta, variante="A")
    doc.section("Hypothèses")
    doc.paragraphe("...")
    doc.tableau(["Élément", "Valeur"], [["fck", "25 MPa"]])
    doc.reserve("Prédimensionnement à valider par un ingénieur structure.")
    doc.generer("sortie/ING-PJ2611-0007-EXE-STR-NDC-001-A")   # -> .pdf

Variantes de page de garde : "A" classique, "B" bandeau, "C" cartouche (style plan).
Toutes les variantes partagent : fiche d'identification, tableau des indices,
en-tete/pied avec le code livrable, QR code vers la fiche projet Dolibarr,
metadonnees PDF (titre = code, mots-cles = ref Dolibarr).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Sequence

from pylatex import Command, Document, NoEscape, Package
from pylatex.utils import escape_latex

ASSETS = Path(__file__).resolve().parent.parent / "assets"
LOGO = ASSETS / "logo_ingenierie.pdf"   # logo officiel vectorise (scripts/vectoriser_logo.py)

# Couleurs relevees sur le logo
COULEURS = {
    "ingrouge": "CB1F35",
    "ingrougevif": "ED1C24",
    "ingnoir": "221F1F",
    "inggris": "6C6E70",
    "ingfond": "F4F4F5",
}

SOCIETE = {
    # D'apres le papier a en-tete officiel (Papier_Entete_INGENIERIE_COM.pdf)
    "nom": "INGENIERIE.COM",
    "forme": "SARL AU",
    "nom_ar": "هندسة.كوم",
    "activites": ["Ingénierie", "Études", "Conseils", "Expertises", "Pilotage"],
    "adresse": "N° 11 Lots Al Wifaq, Étg 1, Bur 2, 12003 Témara",
    "telephones": "+212 5 37 410 220 / +212 6 662 604 154 / +212 6 66 685 879",
    "fax": "+212 5 30 570 414",
    "contact": "contact@ingenieriecom.com",
    "web": "www.ingenieriecom.com",
    "mentions": "Capital 100 000 MAD · RC 141461 · TP 26902222 · IF 60228089 · CNSS 5311801 · ICE 003438236000023",
}


@dataclass
class MetaDocument:
    code: str                       # code livrable (cf. skill indexation)
    titre: str
    sous_titre: str = ""
    type_libelle: str = "Note de calcul"
    affaire_titre: str = ""
    maitre_ouvrage: str = ""
    phase_libelle: str = ""
    lot_libelle: str = ""
    indice: str = "A"
    statut: str = "Document de travail"
    date: str = ""
    etabli_par: str = "H. AIT ZEOUAY"
    verifie_par: str = "S. BELQLIB"
    approuve_par: str = ""
    dolibarr_ref: str = ""
    dolibarr_id: int | None = None
    dolibarr_url: str = ""
    confidentialite: str = "Diffusion restreinte"
    revisions: list[dict[str, str]] = field(default_factory=list)  # indice/date/objet/statut


def _e(s: str) -> str:
    return escape_latex(s or "")


class DocumentIngcom:
    def __init__(self, meta: MetaDocument, variante: str = "A", sommaire: bool = True,
                 fiche: str = "page"):
        """fiche : "page" (fiche + visas + indices sur une page) ou "compacte"
        (cartouche d'identification en tete du contenu, pour CR, courriers, bordereaux)."""
        self.meta = meta
        self.variante = variante.upper()
        self.doc = Document(
            documentclass="article",
            document_options=["a4paper", "11pt"],
            geometry_options={"top": "28mm", "bottom": "24mm", "left": "22mm",
                              "right": "20mm", "headheight": "16mm", "headsep": "6mm"},
            fontenc="T1", inputenc="utf8", lmodern=False, textcomp=True,
            page_numbers=False,
        )
        self._preambule()
        self._page_de_garde()
        self.doc.append(NoEscape(r"\pagestyle{fancy}"))
        self._fiche_identification(compacte=(fiche == "compacte"))
        if sommaire:
            self.doc.append(NoEscape(r"\tableofcontents\clearpage"))

    # ------------------------------------------------------------------ preambule
    def _preambule(self) -> None:
        d, m = self.doc, self.meta
        for pkg, opts in [("babel", "french"), ("helvet", "scaled=0.95"), ("xcolor", "table"),
                          ("graphicx", None), ("tikz", None),
                          ("fancyhdr", None), ("lastpage", None), ("tabularx", None),
                          ("booktabs", None), ("colortbl", None), ("amsmath", None),
                          ("enumitem", None), ("titlesec", None),
                          ("tcolorbox", "most"), ("qrcode", "hyperlink"),
                          ("hyperref", None)]:
            d.packages.append(Package(pkg, options=opts))
        d.preamble.append(NoEscape(r"\renewcommand{\familydefault}{\sfdefault}"))
        d.preamble.append(NoEscape(r"\newsavebox{\ingqr}"))
        d.preamble.append(NoEscape(r"\newcommand{\codedoc}[1]{\textbf{\textcolor{ingnoir}{#1}}}"))
        # Symboles techniques usuels saisis directement en Unicode
        for code, cmd in {"2248": r"\ensuremath{\approx}", "2264": r"\ensuremath{\leq}",
                          "2265": r"\ensuremath{\geq}", "2260": r"\ensuremath{\neq}",
                          "03C6": r"\ensuremath{\phi}", "2205": r"\ensuremath{\varnothing}",
                          "0394": r"\ensuremath{\Delta}", "03C3": r"\ensuremath{\sigma}",
                          "03C1": r"\ensuremath{\rho}", "03B3": r"\ensuremath{\gamma}",
                          "2192": r"\ensuremath{\rightarrow}", "2022": r"\textbullet{}"}.items():
            d.preamble.append(NoEscape(rf"\DeclareUnicodeCharacter{{{code}}}{{{cmd}}}"))
        for nom, hexa in COULEURS.items():
            d.preamble.append(NoEscape(rf"\definecolor{{{nom}}}{{HTML}}{{{hexa}}}"))
        d.preamble.append(NoEscape(
            r"\hypersetup{colorlinks=true,linkcolor=ingnoir,urlcolor=ingrouge,"
            rf"pdftitle={{{_e(m.code)} -- {_e(m.titre)}}},"
            rf"pdfsubject={{{_e(m.type_libelle)}}},"
            r"pdfauthor={INGENIERIE.COM},"
            rf"pdfkeywords={{{_e(m.code)}, Dolibarr {_e(m.dolibarr_ref)}, indice {_e(m.indice)}}}}}"))
        # Titres
        d.preamble.append(NoEscape(r"""
\titleformat{\section}{\Large\bfseries\color{ingnoir}}{\color{ingrouge}\thesection}{0.8em}{}[{\color{ingrouge}\titlerule[0.8pt]}]
\titleformat{\subsection}{\large\bfseries\color{ingnoir}}{\color{ingrouge}\thesubsection}{0.8em}{}
\titlespacing*{\section}{0pt}{14pt}{8pt}
\setlist{itemsep=2pt,topsep=4pt}
\renewcommand{\arraystretch}{1.25}
\setlength{\parindent}{0pt}\setlength{\parskip}{5pt}
"""))
        # En-tete / pied
        logo = str(LOGO).replace("\\", "/")
        d.preamble.append(NoEscape(rf"""
\pagestyle{{fancy}}\fancyhf{{}}
\renewcommand{{\headrulewidth}}{{0pt}}
\fancyhead[L]{{\includegraphics[height=10mm]{{{logo}}}}}
\fancyhead[R]{{\footnotesize\color{{inggris}}\begin{{tabular}}[b]{{@{{}}r@{{}}}}
\textbf{{\color{{ingnoir}}{_e(m.type_libelle)}}}\\ {_e(m.affaire_titre[:70])}\\[-2pt]
\end{{tabular}}}}
\fancyfoot[L]{{\begin{{tabular}}[b]{{@{{}}l@{{}}}}\footnotesize\codedoc{{{_e(m.code)}}}\\
\scriptsize\textcolor{{inggris}}{{{_e(m.confidentialite)} -- propriété d'INGENIERIE.COM}}\end{{tabular}}}}
\fancyfoot[R]{{\footnotesize\color{{inggris}}Page \thepage/\pageref{{LastPage}}}}
\fancypagestyle{{garde}}{{\fancyhf{{}}\renewcommand{{\headrulewidth}}{{0pt}}}}
\renewcommand{{\headrule}}{{\color{{ingrouge}}\hrule height 0.6pt}}
\renewcommand{{\headrulewidth}}{{0.6pt}}
"""))

    # ------------------------------------------------------------------ garde
    def _qr(self, taille: str = "18mm") -> str:
        m = self.meta
        if not m.dolibarr_url:
            return ""
        return rf"\resizebox{{{taille}}}{{!}}{{\usebox{{\ingqr}}}}"

    def _pied_entete(self) -> str:
        """Pied de la page de garde, au modele du papier a en-tete : filet rouge, raison sociale,
        coordonnees et mentions legales."""
        S = SOCIETE
        return (r"\begin{tikzpicture}[remember picture,overlay]"
                r"\draw[ingrouge,line width=0.6pt] ([xshift=22mm,yshift=27mm]current page.south west)"
                r" -- ([xshift=-20mm,yshift=27mm]current page.south east);"
                r"\node[anchor=north west,inner sep=0,text width=170mm,align=left,font=\fontsize{6.5}{8.5}\selectfont]"
                r" at ([xshift=22mm,yshift=25mm]current page.south west) {"
                rf"{{\color{{ingrouge}}\bfseries\fontsize{{8}}{{10}}\selectfont {_e(S['nom'])}}}"
                rf"~{{\color{{inggris}}\bfseries {_e(S['forme'])}}}\\[1.5mm]"
                rf"\color{{inggris}}{_e(S['adresse'])} · Tél {_e(S['telephones'])}\\"
                rf"Fax {_e(S['fax'])} · Email {_e(S['contact'])} · Web {_e(S['web'])}\\"
                rf"{_e(S['mentions'])}}};"
                r"\end{tikzpicture}")

    def _page_de_garde(self) -> None:
        m, logo = self.meta, str(LOGO).replace("\\", "/")
        d = self.doc
        d.append(NoEscape(r"\thispagestyle{garde}"))
        d.append(NoEscape(self._pied_entete()))
        if m.dolibarr_url:
            # QR compose une seule fois (tabularx recompose ses cellules ; ':' actif en francais)
            d.append(NoEscape(r"{\shorthandoff{:;!?}\global\sbox{\ingqr}{\qrcode[height=20mm,nolink]{"
                              + m.dolibarr_url + "}}}"))
        ref_dol = rf"Réf. Dolibarr : \textbf{{{_e(m.dolibarr_ref)}}}" if m.dolibarr_ref else ""
        if self.variante == "A":
            d.append(NoEscape(rf"""
\begin{{center}}\includegraphics[width=0.55\textwidth]{{{logo}}}\end{{center}}
\vspace{{18mm}}
{{\color{{ingrouge}}\rule{{\textwidth}}{{1.2pt}}}}\\[6mm]
{{\large\color{{inggris}}\MakeUppercase{{{_e(m.affaire_titre)}}}}}\\[3mm]
{{\normalsize Maître d'ouvrage : {_e(m.maitre_ouvrage)}}}\\[14mm]
{{\fontsize{{26}}{{30}}\selectfont\bfseries\color{{ingnoir}} {_e(m.titre)}}}\\[4mm]
{{\Large\color{{inggris}} {_e(m.sous_titre)}}}\\[6mm]
{{\color{{ingrouge}}\rule{{\textwidth}}{{1.2pt}}}}
\vfill
\begin{{tabularx}}{{\textwidth}}{{@{{}}X r@{{}}}}
\begin{{tabular}}[b]{{@{{}}l@{{}}}}
{{\large\codedoc{{{_e(m.code)}}}}}\\[1mm]
Phase : {_e(m.phase_libelle)} \quad Lot : {_e(m.lot_libelle)}\\
Indice \textbf{{{_e(m.indice)}}} -- {_e(m.date)} -- {_e(m.statut)}\\
{ref_dol}
\end{{tabular}} & {self._qr()}
\end{{tabularx}}
\vspace{{10mm}}
\clearpage"""))
        elif self.variante == "B":
            d.append(NoEscape(rf"""
\begin{{tikzpicture}}[remember picture,overlay]
\fill[ingnoir] (current page.north west) rectangle ([yshift=-120mm]current page.north east);
\fill[ingrouge] ([yshift=-120mm]current page.north west) rectangle ([yshift=-124mm]current page.north east);
\node[anchor=north west,text width=165mm,inner sep=0] at ([xshift=22mm,yshift=-30mm]current page.north west)
 {{\color{{white}}{{\small\MakeUppercase{{{_e(m.type_libelle)}}}}}\\[6mm]
 {{\fontsize{{28}}{{32}}\selectfont\bfseries {_e(m.titre)}}}\\[5mm]
 {{\Large\color{{ingfond}} {_e(m.sous_titre)}}}}};
\node[anchor=south west,inner sep=0] at ([xshift=22mm,yshift=26mm]current page.south west)
 {{\includegraphics[height=22mm]{{{logo}}}}};
\end{{tikzpicture}}
\vspace*{{105mm}}
{{\large\bfseries\color{{ingnoir}} {_e(m.affaire_titre)}}}\\[2mm]
{{\color{{inggris}} Maître d'ouvrage : {_e(m.maitre_ouvrage)}}}\\[12mm]
\begin{{tabularx}}{{\textwidth}}{{@{{}}>{{\color{{inggris}}}}l X@{{}}}}
Code document & \codedoc{{{_e(m.code)}}}\\
Phase / Lot & {_e(m.phase_libelle)} / {_e(m.lot_libelle)}\\
Indice -- date & \textbf{{{_e(m.indice)}}} -- {_e(m.date)}\\
Statut & {_e(m.statut)}\\
Projet Dolibarr & {_e(m.dolibarr_ref)}\\
\end{{tabularx}}
\vfill
\hfill {self._qr("20mm")}
\vspace{{10mm}}
\clearpage"""))
        else:  # C : cartouche style plan
            d.append(NoEscape(rf"""
\begin{{tikzpicture}}[remember picture,overlay]
\draw[ingnoir,line width=1pt] ([xshift=10mm,yshift=-10mm]current page.north west) rectangle ([xshift=-10mm,yshift=10mm]current page.south east);
\end{{tikzpicture}}
\vspace*{{8mm}}
{{\color{{inggris}}\small\MakeUppercase{{{_e(m.maitre_ouvrage)}}}}}\\[2mm]
{{\Large\bfseries {_e(m.affaire_titre)}}}\\[30mm]
\begin{{center}}
{{\fontsize{{26}}{{30}}\selectfont\bfseries\color{{ingnoir}} {_e(m.titre)}}}\\[4mm]
{{\Large\color{{ingrouge}} {_e(m.sous_titre)}}}
\end{{center}}
\vfill
\noindent\begin{{tabular}}{{|p{{52mm}}|p{{38mm}}|p{{38mm}}|p{{28mm}}|}}
\hline
\multirow{{4}}{{*}}{{}} \raisebox{{-0.5\height}}{{\includegraphics[width=48mm]{{{logo}}}}} &
\multicolumn{{3}}{{l|}}{{\footnotesize\color{{inggris}} Code document}}\\
& \multicolumn{{3}}{{l|}}{{\large\codedoc{{{_e(m.code)}}}}}\\ \cline{{2-4}}
& {{\scriptsize\color{{inggris}}Phase}}\newline {_e(m.phase_libelle)} &
  {{\scriptsize\color{{inggris}}Lot}}\newline {_e(m.lot_libelle)} &
  {{\scriptsize\color{{inggris}}Indice}}\newline \textbf{{\Large {_e(m.indice)}}}\\ \cline{{2-4}}
& {{\scriptsize\color{{inggris}}Établi}}\newline {_e(m.etabli_par)} &
  {{\scriptsize\color{{inggris}}Vérifié}}\newline {_e(m.verifie_par)} &
  {{\scriptsize\color{{inggris}}Date}}\newline {_e(m.date)}\\ \hline
\multicolumn{{3}}{{|l|}}{{\footnotesize Réf. Dolibarr : {_e(m.dolibarr_ref)} \quad Statut : {_e(m.statut)}}} &
\multicolumn{{1}}{{c|}}{{\rule{{0pt}}{{17mm}}{self._qr("15mm")}}}\\ \hline
\end{{tabular}}
\vspace{{10mm}}
\clearpage"""))
            d.packages.append(Package("multirow"))

    # ------------------------------------------------------------------ fiche
    def _fiche_identification(self, compacte: bool = False) -> None:
        m = self.meta
        if compacte:
            self.doc.append(NoEscape(rf"""
\begin{{tabularx}}{{\textwidth}}{{>{{\columncolor{{ingfond}}\bfseries}}l X >{{\columncolor{{ingfond}}\bfseries}}l l}}
\toprule
Code & \codedoc{{{_e(m.code)}}} & Indice & {_e(m.indice)} -- {_e(m.date)}\\
Affaire & {_e(m.affaire_titre)} & Dolibarr & {_e(m.dolibarr_ref)}\\
Établi par & {_e(m.etabli_par)} & Vérifié par & {_e(m.verifie_par)}\\
\bottomrule
\end{{tabularx}}
\vspace{{4mm}}
"""))
            return
        revs = m.revisions or [{"indice": m.indice, "date": m.date,
                                "objet": "Première émission", "statut": m.statut}]
        lignes = "\n".join(
            rf"{_e(r['indice'])} & {_e(r['date'])} & {_e(r['objet'])} & {_e(r.get('statut', ''))}\\"
            for r in revs)
        self.doc.append(NoEscape(rf"""
\section*{{Fiche d'identification du document}}
\begin{{tabularx}}{{\textwidth}}{{>{{\columncolor{{ingfond}}\bfseries}}p{{48mm}} X}}
\toprule
Code document & \codedoc{{{_e(m.code)}}}\\
Titre & {_e(m.titre)} {('-- ' + _e(m.sous_titre)) if m.sous_titre else ''}\\
Affaire & {_e(m.affaire_titre)}\\
Maître d'ouvrage & {_e(m.maitre_ouvrage)}\\
Phase / Lot & {_e(m.phase_libelle)} / {_e(m.lot_libelle)}\\
Projet Dolibarr & {_e(m.dolibarr_ref)}{(' -- \\href{' + m.dolibarr_url + '}{fiche projet}') if m.dolibarr_url else ''}\\
Confidentialité & {_e(m.confidentialite)}\\
\bottomrule
\end{{tabularx}}

\vspace{{6mm}}
\begin{{tabularx}}{{\textwidth}}{{XXX}}
\toprule
\textbf{{Établi par}} & \textbf{{Vérifié par}} & \textbf{{Approuvé par}}\\
\midrule
{_e(m.etabli_par)} & {_e(m.verifie_par)} & {_e(m.approuve_par)}\\[12mm]
\bottomrule
\end{{tabularx}}

\subsection*{{Suivi des indices}}
\begin{{tabularx}}{{\textwidth}}{{c l X l}}
\toprule
\rowcolor{{ingnoir}}\textcolor{{white}}{{\textbf{{Ind.}}}} & \textcolor{{white}}{{\textbf{{Date}}}} & \textcolor{{white}}{{\textbf{{Objet de la révision}}}} & \textcolor{{white}}{{\textbf{{Statut}}}}\\
{lignes}
\bottomrule
\end{{tabularx}}
\clearpage"""))

    # ------------------------------------------------------------------ contenu
    def section(self, titre: str) -> None:
        self.doc.append(NoEscape(rf"\section{{{_e(titre)}}}"))

    def sous_section(self, titre: str) -> None:
        self.doc.append(NoEscape(rf"\subsection{{{_e(titre)}}}"))

    def paragraphe(self, texte: str) -> None:
        self.doc.append(NoEscape(_e(texte) + "\n\n"))

    def latex(self, brut: str) -> None:
        """Insertion LaTeX brute (equations, etc.)."""
        self.doc.append(NoEscape(brut))

    def liste(self, items: Sequence[str]) -> None:
        corps = "\n".join(rf"\item {_e(i)}" for i in items)
        self.doc.append(NoEscape(rf"\begin{{itemize}}[label={{\color{{ingrouge}}\textbullet}}]{corps}\end{{itemize}}"))

    def tableau(self, entetes: Sequence[str], lignes: Sequence[Sequence[object]],
                legende: str = "", colonnes: str | None = None) -> None:
        cols = colonnes or ("X" + "c" * (len(entetes) - 1))
        tete = " & ".join(rf"\textcolor{{white}}{{\textbf{{{_e(str(h))}}}}}" for h in entetes)
        corps = "\n".join(" & ".join(_statut(str(c)) for c in l) + r"\\" for l in lignes)
        leg = rf"\par\vspace{{-2pt}}{{\footnotesize\color{{inggris}}{_e(legende)}}}" if legende else ""
        self.doc.append(NoEscape(rf"""
\begin{{center}}\rowcolors{{2}}{{ingfond}}{{white}}
\begin{{tabularx}}{{\textwidth}}{{{cols}}}
\rowcolor{{ingnoir}}{tete}\\
{corps}
\end{{tabularx}}{leg}\end{{center}}"""))

    def encadre(self, titre: str, texte: str) -> None:
        self.doc.append(NoEscape(
            rf"\begin{{tcolorbox}}[colback=ingfond,colframe=inggris,title={{{_e(titre)}}},"
            rf"fonttitle=\bfseries,boxrule=0.5pt,arc=1mm]{_e(texte)}\end{{tcolorbox}}"))

    def reserve(self, texte: str) -> None:
        self.doc.append(NoEscape(
            r"\begin{tcolorbox}[colback=white,colframe=ingrouge,boxrule=0.8pt,arc=1mm,"
            r"title={Réserve d'ingénierie},fonttitle=\bfseries,coltitle=white]"
            + _e(texte) + r"\end{tcolorbox}"))

    def saut_page(self) -> None:
        self.doc.append(NoEscape(r"\clearpage"))

    def generer(self, chemin_sans_ext: str | Path, garder_tex: bool = True) -> Path:
        p = Path(chemin_sans_ext)
        p.parent.mkdir(parents=True, exist_ok=True)
        # latexmk : plusieurs passes (sommaire, LastPage, TikZ overlay)
        self.doc.generate_pdf(str(p), clean_tex=not garder_tex, compiler="latexmk",
                              compiler_args=["-pdf", "-interaction=nonstopmode"])
        return p.parent / (p.name + ".pdf")


def _statut(cellule: str) -> str:
    """Colore automatiquement les statuts OK / WARNING / NOT_OK."""
    couleurs = {"OK": "00873C", "WARNING": "D98200", "NOT_OK": "CB1F35",
                "CONFORME": "00873C", "NON CONFORME": "CB1F35"}
    c = couleurs.get(cellule.strip().upper())
    if c:
        return rf"\textcolor[HTML]{{{c}}}{{\textbf{{{_e(cellule)}}}}}"
    return _e(cellule)
