---
name: ingenierie-plans
description: Règles de mise en page, de dessin et d'indexation des plans DXF d'INGENIERIE.COM (fondations, coffrage, ferraillage, poteaux, détails), avec les cartouches officiels du bureau (horizontal et vertical) et le lien Dolibarr. À utiliser dès qu'on génère, modifie ou contrôle un plan ou une planche de détails dans civil_engine/plans, ou qu'on touche au cartouche.
---

# Plans INGENIERIE.COM

> Statut : **VALIDÉ le 08/12/2026** — les deux cartouches sont en service :
> **H** (bandeau horizontal + bloc d'indexation avec QR Dolibarr) et
> **V** (colonne verticale, QR dans le cadre Notes). **Le choix H ou V revient à l'utilisateur ;
> s'il ne précise rien, tous les plans sont en H** (`planche()` prend `"horizontal"` par défaut).

## Sources qui font foi

- Règles de dessin : `REGLES_PERMANENTES_INGENIERIE_COM.md` (racine du dépôt). Les relire avant toute modification de plan, et y ajouter chaque nouvelle règle formulée par l'ingénieur.
- Cartouches officiels : `assets/Cartouche_ING_A3_horizontal.dxf` et `assets/Cartouche_ING_A3_vertical.dxf`, produits par `scripts/normaliser_cartouches.py` à partir des fichiers `CARTOUCHE_ING.COM-A3.dxf` (bandeau) et `CARTOUCHE_ING.COM-A0.dxf` (colonne) fournis par le bureau.
- Logo : `../ingenierie-documents-pylatex/assets/logo_officiel.json` (logo officiel vectorisé, posé en HATCH plein).
- Codification : skill **ingenierie-indexation-livrables**.

## Utilisation (`scripts/cartouche_ing.py`)

```python
from cartouche_ing import planche, zone_dessin, code_sur_deux_lignes
doc = planche("horizontal", valeurs, revisions, dolibarr=liv.dolibarr, code=liv.code)
x0, y0, x1, y1 = zone_dessin("horizontal")   # dessiner dans ce rectangle (mm papier)
```

- Gabarits en mm, origine (0,0), planche A3 420 × 297. Zone de dessin : horizontal 8,8–411,2 × 48,3–288,1 ; vertical 8,8–361,7 × 8,8–288,1.
- Champs : `PLAN_TITRE`, `AFFAIRE_TITRE`, `MAITRE_OUVRAGE`, `PROJET_DOLIBARR`, `DATE`, `DESSINE_PAR`, `VERIFIE_PAR`, `ECHELLE`, `CODE_PLAN`, `FORMAT` et `NOTES` (vertical), plus les révisions (liste de `{indice, objet, date}`, la plus ancienne en haut ; 7 lignes en horizontal, 18 en vertical).
- Chaque champ a une hauteur cible ; un texte long passe sur 2 lignes, puis la hauteur est réduite (plancher 1,2 mm). Ne jamais laisser un texte déborder de sa case.
- Le logo officiel est posé automatiquement (cadre gauche en horizontal, haut de colonne en vertical). Les objets OLE des fichiers d'origine ne sont pas repris : illisibles hors AutoCAD.

## Indexation sur le plan

1. N° de plan / « Dessin N° » = **code livrable** sur deux lignes (`code_sur_deux_lignes`).
2. « Numéro de projet » = **référence exacte du projet Dolibarr** (ex. `PJ2611-0007`).
3. Tableau des révisions rempli depuis l'historique du registre.
4. QR code vers la fiche projet Dolibarr : dans le cadre Notes (vertical), ou dans un bloc d'indexation de 120 × 34 mm en bas à droite de la zone de dessin (horizontal).
5. Dans le DXF : variables d'en-tête `ING_CODE`, `ING_DOLIBARR_REF`, `ING_DOLIBARR_ID` ; `$INSUNITS` = mm.
6. Fichiers : `<code>.dxf` et `<code>.pdf` (même code), consignés dans le registre avec leur SHA-256.

## Règles de dessin (rappel du journal)

- Axes en pointillé (`DASHED`) ; ils ne traversent pas les bulles ; bulles horizontales numérotées, verticales alphabétiques.
- Labels poteaux P01, P02… hors semelles, avec ligne de renvoi s'ils sont déplacés.
- Annotations Inf/Sup et textes techniques : jamais sur les bulles, semelles, poteaux, cotations ou le tableau ; tout passe par le gestionnaire anti-chevauchement.
- Fondations : uniquement `final_foundations` ; pas de superposition d'anciennes configurations ; aucune semelle supprimée automatiquement.
- Cartouche lisible, cadré, sans chevauchement ; les détails ne sont jamais compressés au point de perdre la lisibilité.

## Calques

`AXES` (rouge, DASHED), `AXES_BULLES`, `POTEAUX` (hachuré), `SEMELLES`, `TEXTES`, `COTATIONS`, `INDEX`, `INDEX_QR`, `CARTOUCHE`, `CARTOUCHE_CHAMPS`, `CARTOUCHE_LOGO`. Créer un calque plutôt que de mélanger les familles d'objets.

## Contrôle visuel

Toujours rendre la planche en PDF/PNG et la regarder avant de la présenter (`rendu_pdf()` de `scripts/prototype_plans.py` : ezdxf + matplotlib, `ColorPolicy.COLOR` sur fond blanc). Vérifier : textes qui débordent des cases, chevauchements, axes bien en pointillé.

## Points relevés

- Ancien gabarit de production (`civil_engine/plans/templates/Cartouche_A3.dxf` + `cartouche.py`) : « Dessiné par » et « Vérifié par » sont intervertis, et le logo en contours recouvre l'adresse. À remplacer par `cartouche_ing.py` après validation.
- Coordonnées du bureau dans les cartouches : reprises du **papier à en-tête officiel** (adresse, trois téléphones, e-mail), qui prime sur les fichiers DXF d'origine (ceux-ci portaient un téléphone erroné et un ancien numéro). Le gabarit vertical, nommé A0, porte « Format A3 » et a les proportions ISO. Il est normalisé en A3 ; pour un autre format, mettre à l'échelle par √2 à chaque format.

## Prototypes

`python3 scripts/prototype_plans.py <dossier>` produit H et V (DXF + PDF + PNG) sur un plan de fondations fictif au 1/100, projet Dolibarr `PJ2611-0007`.
