# Spécification de mise en page (A4 portrait 210 × 297 mm)

Cotes en mm. « depuis le haut » = distance au bord supérieur (repère TCPDF) ;
« depuis le bas » = distance au bord inférieur. Polices : Helvetica (TCPDF :
`helvetica`), tailles en points. Valeurs extraites de `modeles_commerciaux.py`
(qui utilise une origine en bas à gauche, comme reportlab).

## Couleurs

| Nom        | Hex     | Usage                                              |
|------------|---------|----------------------------------------------------|
| ROUGE      | #CB1F35 | N° du document, « CLIENT », sections, bande TTC     |
| ROUGE_VIF  | #ED1C24 | partie haute de la barre du pied                    |
| NOIR       | #221F1F | textes, filets de l'en-tête du tableau, bas de barre|
| GRIS       | #6C6E70 | libellés, descriptions, légendes                    |
| GRIS_CLAIR | #D9DADB | bords des cadres, filets entre lignes               |
| FOND       | #F4F4F5 | fond cadre client, lignes de section, RÈGLEMENT     |

## Marges

Marge gauche / droite : 18. Largeur utile : 174 (x = 18 → 192).

## En-tête (chaque page)

- `entete_motif.png` : x = 7, 4 depuis le haut, 22,2 × 17,5.
- `entete_logo.png` : x = 26, 4 depuis le haut, 33,3 × 20,4.
- Le contenu commence à 32,4 depuis le haut.

## Bloc titre (page 1)

- Titre « DEVIS » / « FACTURE » : 20 pt gras NOIR, x = 18, ligne de base à
  38,4 depuis le haut.
- « N° <ref> » : 11 pt gras ROUGE, ligne de base 44,4.
- Infos : 8,5 pt ; libellé GRIS à x = 18, valeur NOIR à x = 48 ; première
  ligne à 51,4, pas de 4,4.
  - Devis : Date, Validité, Affaire, Interlocuteur.
  - Facture : Date, Échéance, Affaire, Réf. devis / BC.
- Cadre client : x = 109, largeur 83, haut à 34,4 depuis le haut, hauteur
  9 + 4,6 × nb_lignes ; fond FOND, bord GRIS_CLAIR, rayon 2.
  « CLIENT » 7,5 pt gras ROUGE à +4 / 5 sous le haut ; lignes à +4, première
  à 10 sous le haut puis pas 4,6 ; nom 9,5 pt gras, autres lignes 8,8 pt.
- Après le bloc : 6 d'espace sous le plus bas des deux (infos ou cadre).
- « Objet : … » 9,5 pt gras, puis 3 d'espace.

## Tableau des prestations

Colonnes (largeur, alignement) : N° 9 centré ; Désignation 84 gauche ;
Unité 14 centré ; Qté 13 droite ; P.U. HT 27 droite ; Montant HT 27 droite.
Retrait du texte : 2 à gauche (colonnes gauches), 2 à droite (colonnes droites).

- **En-tête** : hauteur 7, **fond blanc**, filet NOIR 0,8 pt en haut et en
  bas, intitulés 8,3 pt gras NOIR, ligne de base à 4,7 sous le haut. Répété en
  haut de chaque nouvelle page.
- **Ligne de section** (ex. « 1. ÉTUDES DE STRUCTURE ») : hauteur 6,5, fond
  FOND, texte 8,5 pt gras ROUGE à x = 20.
- **Ligne de prestation** : 8,5 pt NOIR ; désignation coupée à la largeur de
  la colonne, interligne 3,9 ; description (détail) 7,5 pt italique GRIS,
  interligne 3,4, sous la désignation ; filet GRIS_CLAIR 0,5 pt sous chaque
  ligne. Numéros hiérarchiques (1.1, 1.2, 2.1…).
- Montants : séparateur de milliers espace, virgule décimale, 2 décimales
  (« 38 000,00 »).

## Totaux et QR code

- Totaux : 3 d'espace sous le tableau ; bloc de x = 116 à 192, lignes de 6,5 ;
  libellé à x = 119, montant aligné à droite à x = 190.
  Total HT / TVA 20 % : 9 pt NOIR. Total TTC (DH) : bande ROUGE, texte blanc
  9,5 pt gras.
- QR code (même hauteur de départ que les totaux, 0,5 au-dessus) :
  cadre blanc x = 18, largeur 60, hauteur 24, rayon 2, bord GRIS_CLAIR
  0,8 pt ; QR 20 × 20 à 2 du bord haut et du bord gauche ; légende 7 pt GRIS
  à x = 43, lignes à 9 / 12,4 / 15,8 sous le haut du cadre. Correction
  d'erreur niveau M.
- La suite reprend sous le plus bas des deux (totaux ou cadre QR).

## Après le tableau

- Arrêté : 4 d'espace, 9 pt gras, sur toute la largeur.
- Facture — cadre RÈGLEMENT : 5 d'espace, hauteur 22, fond FOND, bord
  GRIS_CLAIR, rayon 2 ; « RÈGLEMENT » 8,5 pt gras ROUGE à +4 / 5,5 ; trois
  lignes 8,5 pt à 10,5 / 14,7 / 18,9 sous le haut.
- Conditions / Mentions : 4 d'espace, titre 9 pt gras ROUGE, puces « • »
  8,3 pt à x = 20.
- Cadres de signature : 6 d'espace ; deux cadres de largeur 82 (écart 10),
  hauteur 30 (devis) ou 26 (facture, un seul cadre à gauche), rayon 2, bord
  GRIS_CLAIR, sans fond ; texte 8 pt gras GRIS à +3, lignes 5 / 8,8 / 12,6
  sous le haut.

## Pied de page (chaque page)

- Barre : x = 9,7, largeur 2, de 10 à 40,6 depuis le bas ; 30 % bas NOIR
  (10 → 19,18), 70 % haut ROUGE_VIF.
- Six lignes 7,2 pt NOIR à x = 14,7 ; première ligne de base à 37 depuis le
  bas, pas de 5 ; les libellés en gras :
  1. **INGENIERIE.COM** SARL au capital de 100 000 DH
  2. N° 11 LOTS AL WIFAQ - ÉTG 1 BUR 2, 12003 TÉMARA MAROC (majuscules)
  3. **RIB :** AWB - INGENIERIE.COM : 007 780 0002279000003198 26
  4. **RC :** 141461 - **IF :** 60228089 - **TP :** 26902222 - **ICE :** 003438236000023 - **CNSS :** 5311801
  5. **TEL :** +212 5 37 410 220  |  +212 6 62 60 41 54  |  +212 6 61 83 00 32
  6. **FAX :** +212 5 22 720 429   **Email :** contact@ingenieriecom.com  |  www.ingenieriecom.com
- `entete_motif_pied.png` : x = 184, 18 depuis le bas, 17 × 13,4.
- « Page n » 6,8 pt GRIS, aligné à droite à x = 192, 5 depuis le bas.
- Zone réservée : aucun contenu sous 46 depuis le bas (saut de page avant).
