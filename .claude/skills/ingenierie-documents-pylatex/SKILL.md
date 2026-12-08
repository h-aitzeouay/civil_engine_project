---
name: ingenierie-documents-pylatex
description: Charte et gabarits PyLaTeX de tous les documents émis par INGENIERIE.COM (notes de calcul, rapports, comptes rendus, PV, courriers, bordereaux d'envoi, métrés). À utiliser dès qu'on rédige, génère ou met en forme un document PDF au nom du bureau, ou qu'on modifie la charte documentaire.
---

# Documents INGENIERIE.COM en PyLaTeX

> Statut : **VALIDÉ le 08/12/2026** — page de garde **variante A (classique)** pour tous les
> documents ; fiche compacte validée pour les comptes rendus et les bordereaux d'envoi.

## Avant d'écrire

1. Coder le livrable avec le skill **ingenierie-indexation-livrables** (projet Dolibarr → `Registre.nouveau`). Pas de document sans code.
2. Construire `MetaDocument` depuis le livrable du registre (voir `meta_depuis()` dans `scripts/prototypes.py`).
3. Générer avec `DocumentIngcom(meta, fiche=...)` (variante A par défaut), puis `generer(dossier / code)`. Le fichier porte le nom du code.

## Charte (`scripts/ingcom_latex.py`)

- Couleurs relevées sur le logo : rouge `#CB1F35`, rouge vif `#ED1C24`, noir `#221F1F`, gris `#6C6E70`, fond `#F4F4F5`.
- Police sans empattement (Helvetica), A4, marges 22/20 mm.
- Logo : `assets/logo_ingenierie.pdf`, vectorisé depuis le logo officiel (`assets/logo_officiel_source.jpg`) par `scripts/vectoriser_logo.py`, qui produit aussi `logo_officiel.json` pour les cartouches DXF. Si le bureau fournit un jour un SVG ou un PDF vectoriel natif, le substituer.
- Coordonnées et mentions légales : `SOCIETE`, d'après le **papier à en-tête officiel** (adresse, téléphones, fax, e-mail, site, capital, RC, TP, IF, CNSS, ICE). Le pied de la page de garde reprend le pied du papier à en-tête.
- En-tête : logo + type de document + affaire. Pied de page : code livrable, mention de confidentialité, page X/Y.
- Page de garde : **variante A (classique)**, c'est la charte validée : logo centré, filets rouges, affaire, titre, puis en bas le code livrable, la phase, le lot, l'indice, la réf. Dolibarr et le QR. Coordonnées du bureau en pied de garde. Les variantes B (bandeau) et C (cartouche) restent dans le code mais ne s'utilisent pas sans demande explicite.
- Fiche d'identification : `fiche="page"` (code, affaire, MO, phase/lot, Dolibarr, visas établi/vérifié/approuvé, suivi des indices) pour NDC, RAP, CPS, MET ; `fiche="compacte"` pour CR, PV, COU, BOR, FIC.
- QR code vers la fiche projet Dolibarr ; métadonnées PDF : titre = code, mots-clés = réf. Dolibarr + indice.

## API de contenu

`section`, `sous_section`, `paragraphe`, `liste`, `tableau(entetes, lignes, legende, colonnes)` (les cellules OK / WARNING / NOT_OK sont colorées automatiquement), `encadre`, `reserve` (encadré rouge « Réserve d'ingénierie »), `latex` (équations brutes), `saut_page`.

## Règles du bureau

- Les réserves d'ingénierie sont **techniques uniquement** (données manquantes, hypothèses à confirmer). Aucune mention qui trahit une production automatique (outils, méthode, logiciel) et pas de mention « document soumis à la validation et à la signature de l'ingénieur en chef » (remarques bagen n° 41 et 42).
- Normes citées : BAEL 91 mod. 99 / EC2, RPS 2000 (2011) ; unités SI, virgule décimale, espace fine pour les milliers.
- Texte saisi en Unicode ; les symboles ≈ ≤ ≥ ≠ φ Δ σ ρ γ → sont pris en charge. Les équations passent par `latex()`.
- Compilation : `latexmk -pdf` (plusieurs passes pour le sommaire, LastPage et la page de garde TikZ). Paquets requis : TeX Live latex-extra, fonts-recommended, lang-french ; Python : `pylatex`.
- Ne jamais diffuser un document au statut `TRAV` ; un indice diffusé ne se régénère pas, on révise.

## Prototypes

`python3 scripts/prototypes.py <dossier>` produit la note de calcul dans les trois variantes, un compte rendu de visite et un bordereau d'envoi alimenté par le registre (données d'exemple : projet Dolibarr PJ2611-0007 « R+5 CASA », valeurs fictives).

## Reste à faire après validation

- Remplacer `civil_engine/reports/*` (python-docx / reportlab) par cette charte pour les exports PDF.
