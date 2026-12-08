---
name: dolibarr-modeles-pdf-ingenieriecom
description: Porter dans Dolibarr la présentation VALIDÉE des devis, factures et attestations d'INGENIERIE.COM (en-tête officiel 2026, tableau à en-tête blanc, QR code à bords arrondis, pied légal avec gérant et capital). À utiliser pour modifier ou contrôler les modèles PDF Dolibarr « ingdevis » (devis) et « ingfacture » (factures), ou pour créer le modèle des attestations RH.
---

# Modèles PDF Dolibarr — INGENIERIE.COM

La présentation à reproduire a été **validée par le gérant le 08/12/2026**. La
référence visuelle fait foi : `reference/MODELE_Devis.pdf`,
`reference/MODELE_Facture.pdf`, `reference/MODELE_Attestation_*.pdf`
(le filigrane « MODÈLE — À VALIDER » et les données client sont fictifs : ne
pas les reproduire). Le code qui les a produits (Python/reportlab, mesures
exactes) est dans `reference/modeles_commerciaux.py`. Toutes les cotes, couleurs
et textes sont détaillés dans `reference/specification.md`.

## Où agir dans Dolibarr

- Dolibarr 24.0.0. Constantes actives (lisibles par l'API) :
  `PROPALE_ADDON_PDF = ingdevis`, `FACTURE_ADDON_PDF = ingfacture`.
- Ce sont des modèles sur mesure (PHP/TCPDF), donc des fichiers sur le serveur,
  normalement dans un module custom :
  `htdocs/custom/<module>/core/modules/propale/doc/pdf_ingdevis.modules.php` et
  `htdocs/custom/<module>/core/modules/facture/doc/pdf_ingfacture.modules.php`
  (classes `pdf_ingdevis extends ModelePDFPropales`,
  `pdf_ingfacture extends ModelePDFFactures`). Commencer par les localiser
  (dépôt du module, ou conteneur Dolibarr), et les lire en entier avant toute
  modification.
- Ne jamais modifier les modèles standards du cœur (azur, crabe, sponge…).
- Travailler sur une branche ; garder une copie de l'ancien modèle
  (ex. `pdf_ingdevis_v1`) pour pouvoir revenir en arrière.

## Ce qu'il faut obtenir (résumé)

1. **En-tête** : images officielles `assets/entete_motif.png` (vague de points)
   et `assets/entete_logo.png` (INGENIERIE.COM + arabe), en haut à gauche, sans
   cadre. Pas d'autre bloc « émetteur » en haut : les coordonnées sont au pied.
2. **Bloc titre** : « DEVIS » / « FACTURE » 20 pt gras noir, « N° <ref> » 11 pt
   gras rouge, puis libellés gris / valeurs noires (Date, Validité ou Échéance,
   Affaire = projet, Interlocuteur ou Réf. devis / BC).
3. **Cadre CLIENT** à droite : fond #F4F4F5, bord #D9DADB, coins arrondis 2 mm,
   « CLIENT » rouge 7,5 pt, nom en gras, adresse, ICE du client.
4. **Objet** en gras.
5. **Tableau** : colonnes N° / Désignation / Unité / Qté / P.U. HT / Montant HT.
   **En-tête sur fond BLANC**, texte noir gras 8,3 pt, filet noir 0,8 pt
   au-dessus et au-dessous (PAS de bande noire). Lignes de section sur fond
   #F4F4F5 en rouge gras ; description détaillée en gris italique 7,5 pt sous
   la désignation ; filet gris clair entre lignes.
6. **Totaux** à droite : Total HT, TVA 20 %, puis **Total TTC (DH)** en blanc
   gras sur bande rouge #CB1F35.
7. **QR code** à gauche des totaux, dans un **cadre blanc à bords arrondis**
   (rayon 2 mm, bord #D9DADB) avec la légende grise « Scannez pour vérifier /
   devis|facture <ref> / (référence, date, montant) ». Contenu du QR (une
   ligne par élément) :
   ```
   INGENIERIE.COM - ICE 003438236000023
   Devis <ref> du <jj/mm/aaaa>        (ou Facture ...)
   Client : <nom du client>
   Montant TTC : <montant> MAD
   www.ingenieriecom.com
   ```
   TCPDF : `$pdf->write2DBarcode($texte, 'QRCODE,M', x, y, 20, 20, $style)`.
8. **Arrêté** en gras : « Arrêté le présent devis à la somme de : … » /
   « Arrêtée la présente facture à la somme de : … » + montant en lettres +
   « toutes taxes comprises. » (Dolibarr : `dol_convertToWord` ou la fonction
   déjà utilisée par le modèle ; vérifier « vingt-trois », « un million de
   dirhams »).
9. **Facture uniquement** : cadre RÈGLEMENT (virement AWB + RIB, chèque à
   l'ordre d'INGENIERIE.COM, rappel de la référence) et « Mentions » (loi
   69-21 sur les délais de paiement, pénalités, pas d'escompte).
10. **Devis uniquement** : « Conditions » — par défaut 30 % à la commande,
    50 % à la remise des plans d'exécution, 20 % à l'achèvement du gros œuvre ;
    délai 4 semaines (validé).
11. **Cadres de signature** à coins arrondis :
    gauche « Pour INGENIERIE.COM / Le Gérant : M. Hamada AIT ZEOUAY /
    Cachet et signature » ; devis : à droite « Bon pour accord — le client /
    Date, cachet et signature / « Lu et approuvé » ».
12. **Pied de page** (chaque page) : barre verticale à x = 9,7 mm (rouge
    #ED1C24 70 % en haut, noir 30 % en bas, 2 × 30,6 mm), 6 lignes 7,2 pt à
    droite de la barre, motif estompé `assets/entete_motif_pied.png` à droite,
    « Page n » en bas à droite. Le contenu ne descend jamais sous 46 mm du bas
    de page (saut de page avant).

## Coordonnées officielles (à jour — ne pas reprendre l'ancien en-tête Word)

INGENIERIE.COM SARL au capital de 100 000 DH — Gérant : M. Hamada AIT ZEOUAY
N° 11 Lots Al Wifaq - Étg 1 Bur 2, 12003 Témara, Maroc
Tél. +212 5 37 410 220 | +212 6 62 60 41 54 | +212 6 61 83 00 32 —
Fax +212 5 22 720 429 — contact@ingenieriecom.com — www.ingenieriecom.com
RC 141461 — IF 60228089 — **TP 26902222** — ICE 003438236000023 — CNSS 5311801
RIB : Attijariwafa bank (AWB) 007 780 0002279000003198 26

Pièges connus : l'ancien en-tête Word portait le mobile « +212 6 662 604 154 »
(faux) et la TP « 28302011 » (fausse). Le cartouche des plans portait
« contact@ingenierie.co » (tronqué).

De préférence, lire ces valeurs dans la fiche société de Dolibarr
(`$mysoc` : name, address, zip, town, phone, fax, email, url, idprof1..6,
capital) et ne coder en dur que ce qui n'y est pas ; vérifier d'abord que la
fiche société contient bien les valeurs ci-dessus et la corriger sinon
(Accueil > Configuration > Société).

## Méthode

1. Lire `reference/specification.md` et ouvrir les PDF de référence.
2. Localiser et lire les fichiers `pdf_ingdevis` / `pdf_ingfacture`.
3. Télécharger le PDF actuel d'un devis et d'une facture récents (outil MCP
   `telecharger_document`, ou l'interface) pour voir l'existant.
4. Modifier les modèles (placer les images de `assets/` dans le module, par ex.
   `custom/<module>/img/`), sans toucher à la logique des montants, des
   remises, des acomptes ni des devises.
5. Tester : régénérer un devis et une facture **brouillons** de test
   (`telecharger_document` avec `regenerer=True`), convertir en PNG
   (`pdftoppm -r 80 -png`) et comparer page à page aux références : pas de texte
   qui déborde d'un cadre, pas de chevauchement, QR lisible au téléphone.
   Tester aussi un document long (≥ 25 lignes) pour le saut de page et le pied
   répété, et une facture d'acompte.
6. Ne jamais valider ni envoyer un vrai document client pendant les tests ;
   supprimer les brouillons de test à la fin.
7. Déployer seulement après accord du gérant sur les PDF de test.

## Attestations (travail, salaire)

Même en-tête et même pied. Texte : « Nous soussignés, société INGENIERIE.COM
SARL au capital de 100 000 DH, dont le siège est situé …, immatriculée au
registre du commerce sous le n° 141461, identifiant fiscal 60228089, ICE …,
affiliée à la CNSS sous le n° 5311801, représentée par son Gérant, M. Hamada
AIT ZEOUAY, attestons que : » + fiche salarié dans un cadre gris arrondi (Nom,
CIN, N° CNSS, Fonction, Date d'embauche, Type de contrat ; + salaire net pour
l'attestation de salaire, avec montant en lettres et brut), « Fait à Témara,
le … », cadre de signature « Le Gérant — M. Hamada AIT ZEOUAY ». Voir
`reference/MODELE_Attestation_*.pdf` et l'outil `generer_attestation`.
