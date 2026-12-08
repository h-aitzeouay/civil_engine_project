---
name: ingenierie-plans
description: Règles de mise en page, de dessin et d'indexation des plans DXF d'INGENIERIE.COM (fondations, coffrage, ferraillage, poteaux, détails), avec le cartouche A3 du bureau et le lien Dolibarr. À utiliser dès qu'on génère, modifie ou contrôle un plan ou une planche de détails dans civil_engine/plans, ou qu'on touche au cartouche.
---

# Plans INGENIERIE.COM

> Statut : **CANEVAS EN ATTENTE DE VALIDATION** : prototypes P1 (cartouche intégré)
> et P2 (cartouche + bloc d'indexation avec QR Dolibarr).

## Sources qui font foi

- Règles de dessin : `REGLES_PERMANENTES_INGENIERIE_COM.md` (racine du dépôt). Les relire avant toute modification de plan, et y ajouter chaque nouvelle règle formulée par l'ingénieur.
- Cartouche : `civil_engine/plans/cartouche.py` + `civil_engine/plans/templates/Cartouche_A3.dxf`.
- Codification : skill **ingenierie-indexation-livrables**.

## Règles de dessin (rappel du journal)

- Axes en pointillé (`DASHED`) ; ils ne traversent pas les bulles ; bulles horizontales numérotées, verticales alphabétiques.
- Labels poteaux P01, P02… hors semelles, avec ligne de renvoi s'ils sont déplacés.
- Annotations Inf/Sup et textes techniques : jamais sur bulles, semelles, poteaux, cotations ou tableau ; tout passe par le gestionnaire anti-chevauchement.
- Fondations : uniquement `final_foundations` ; pas de superposition d'anciennes configurations ; aucune semelle supprimée automatiquement.
- Cartouche lisible, cadré, sans chevauchement ; les détails ne sont jamais compressés au point de perdre la lisibilité.

## Indexation sur le plan

1. Numéro de plan = **code livrable** (`ING-<affaire>-` sur la 1re ligne, `<phase>-<lot>-PLN-<nnn>-<indice>` sur la 2e) à la place de l'ancien `S.1-<n° projet>`.
2. Case « Numéro de projet » → **Projet Dolibarr** (réf. exacte, ex. `PJ2611-0007`).
3. Tableau des révisions (N° / Description / Date) rempli depuis l'historique du registre.
4. Variante P2 : bloc d'indexation 120 × 34 mm au-dessus du cartouche, à droite (code, affaire Dolibarr, phase, lot, indice/statut, QR vers la fiche projet).
5. Dans le DXF : variables d'en-tête personnalisées `ING_CODE`, `ING_DOLIBARR_REF`, `ING_DOLIBARR_ID` ; `$INSUNITS` renseigné.
6. Fichiers : `<code>.dxf` et `<code>.pdf` (même code), consignés dans le registre avec leur SHA-256.

## Calques

`AXES` (rouge, DASHED), `AXES_BULLES`, `POTEAUX` (hachuré), `SEMELLES`, `TEXTES`, `COTATIONS`, `INDEX`, `INDEX_QR`, `CARTOUCHE_LOGO`. Ajouter un calque plutôt que de mélanger les familles d'objets.

## Contrôle visuel

Toujours rendre le plan en PDF/PNG et le regarder avant de le présenter (`rendu_pdf()` de `scripts/prototype_plans.py`, ezdxf + matplotlib, politique `ColorPolicy.COLOR` sur fond blanc). Vérifier : textes qui débordent des cases, chevauchements, axes bien en pointillé.

## Points relevés sur le gabarit actuel (à corriger après validation)

- Le logo vectoriel inséré par `_insert_logo_in_target` est tracé en contours et sa zone (6–128 mm) recouvre l'adresse du bureau. Le prototype utilise un logo plein (HATCH) limité à 9–66 mm.
- Dans `Cartouche_A3.dxf`, « Dessiné par » porte S.BELQLIB et « Vérifié par » H.AIT ZEOUAY, alors que `build_cartouche_values` prévoit `drawn_by=H.AIT ZEOUAY`, `checked_by=S.BELQLIB` : les correspondances de `_MATCHERS` intervertissent les deux noms.
- Le numéro de plan complet ne tient pas sur une ligne dans la case de 55 mm : le scinder sur deux lignes.

## Prototypes

`python3 scripts/prototype_plans.py <dossier>` produit P1 et P2 (DXF + PDF + PNG) sur un plan de fondations fictif au 1/100.
