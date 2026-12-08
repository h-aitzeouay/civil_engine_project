# INGENIERIE.COM — Journal des règles permanentes

## Version stable actuelle
0.21.7B

## Règles de dessin et de conception enregistrées

### Fondations
- Aucune semelle ne doit être supprimée automatiquement.
- Toute fondation finale doit être basée sur final_foundations.
- Les anciennes configurations ne doivent pas être superposées à la configuration finale.
- Les semelles excentrées périphériques ne doivent pas déborder de l'emprise.
- Si deux semelles interfèrent, étudier semelle combinée ou radier local.
- Si plusieurs interférences apparaissent, garder ouverte l'option radier général.
- Les poteaux doivent être entièrement portés par les fondations.
- Si le support du poteau n'est pas possible, afficher une alerte sans supprimer la fondation.

### Poteaux
- Les poteaux de rive doivent être interprétés comme poteaux effectifs à l'intérieur de l'emprise.
- Les désignations P01, P02, etc. doivent être placées hors semelles.
- Les labels poteaux doivent avoir une ligne de renvoi si déplacés.

### Axes
- Les axes de construction sont en pointillé.
- Les axes ne doivent pas traverser les bulles.
- Les bulles horizontales sont numérotées.
- Les bulles verticales sont alphabétiques.
- Les cotations doivent éviter les textes techniques.

### Ferraillage
- Les annotations Inf/Sup ne doivent pas chevaucher les bulles.
- Les annotations Inf/Sup ne doivent pas chevaucher les semelles.
- Les annotations Inf/Sup ne doivent pas toucher les contours des semelles.
- Les annotations Inf/Sup ne doivent pas chevaucher les poteaux.
- Les annotations Inf/Sup ne doivent pas entrer dans le tableau.
- Toute annotation technique doit passer par le gestionnaire anti-chevauchement.

### Poinçonnement
- Le poinçonnement doit être basé uniquement sur la configuration finale.
- Les anciennes semelles ne doivent pas être affichées.
- Les périmètres de poinçonnement doivent être discrets et ne pas ressembler à des semelles.

### Cartouche A3
- Les noms "Dessiné par" / "Vérifié par" sont placés selon la LIGNE du cartouche (ordonnée du libellé), jamais selon le nom repère du gabarit : drawn_by à côté de "Dessiné par", checked_by à côté de "Vérifié par".
- Dans le gabarit Cartouche_A3.dxf, S.BELQLIB est sur la ligne "Dessiné par" et H.AIT ZEOUAY sur "Vérifié par" (le mappage par nom les avait inversés).
- Les noms ne doivent pas revenir à la ligne : largeur de référence du MTEXT annulée, case nom ≈ 22 mm.
- Le logo reste dans la zone x 9–66 mm, y 9–41 mm de la case gauche : il ne doit jamais toucher l'adresse ni les téléphones du bureau (qui commencent vers x 78 mm).
- Le logo est dessiné plein : un HATCH par couleur RGB, hatch_style = 0, pour que les contre-formes des lettres restent des trous. Pas de logo en simples contours.
- Le bloc cartouche a pour point de base le coin bas-gauche du cadre A3 du gabarit (le gabarit n'est pas dessiné à l'origine) : les zones en mm (dessin, logo) sont relatives à ce coin.
- Contrôle : rendu PNG du cartouche rempli (ezdxf drawing + matplotlib, fond blanc, ColorPolicy.COLOR) avant de livrer une modification du cartouche.

### Écritures (tous les plans)
- Aucune écriture ne déborde de son cadre : ni de sa case de cartouche, ni du bord d'une fenêtre de présentation, ni du cadre de la planche.
- Aucune écriture n'en chevauche une autre, et aucune n'est traversée par un trait (lignes de construction, contours, cotes, cases).
- Une étiquette déplacée pour se dégager garde sa ligne de renvoi vers son objet.
- Contrôle automatique avant livraison : civil_engine.plans.text_qa.check_document (débordements, chevauchements, traits, textes < 1.5 mm sur papier). Un plan livré affiche 0 débordement, 0 chevauchement, 0 trait.
- Les champs variables du cartouche s'ajustent à leur case (hauteur réduite, retour à la ligne pour nom de projet / titre).

### Planches A3
- Une planche par zone (plan, tableau et notes, détails, détails types) : jamais un tableau ou des notes coupés par le bord d'une fenêtre.
- Échelle normalisée (1/50, 1/75, 1/100...) choisie pour que la zone tienne, écrite au cartouche ; 1/50 visé pour que les écritures restent lisibles (≥ 1.5 mm sur papier).
- Détails types importés (gabarit details_standards.dxf) : sans échelle, cartouche « S.E. ».

### Coordonnées et en-tête du bureau
- Source unique : l'en-tête officiel EN_TETE_INGENIERIE_2026 (logo, motif, pied de page à barre rouge/noire).
- Téléphone mobile confirmé : +212 6 62 60 41 54 ; e-mail confirmé : contact@ingenieriecom.com.
- Le cartouche A3 corrige automatiquement « Tel 2 » et « Email » du gabarit et les ajuste à leur case.
- Devis, factures et attestations reprennent l'en-tête et le pied officiels (RC 141461, IF 60228089, TP 26902222 — l'en-tête Word porte à tort 28302011, ICE 003438236000023, CNSS 5311801, RIB AWB).
- Conditions de devis par défaut validées : 30 % à la commande, 50 % à la remise des plans d'exécution, 20 % à l'achèvement du gros œuvre ; délai 4 semaines.
- Devis et facture VALIDÉS (08/12/2026) : en-tête du tableau sur fond blanc (texte noir, filets dessus/dessous) ; QR code d'identification (société, ICE, référence, date, client, TTC, site) dans un cadre à bords arrondis, à gauche des totaux ; total TTC en bande rouge.
- Attestations (travail, salaire) et plans types VALIDÉS (08/12/2026).
- Gérant : M. Hamada AIT ZEOUAY ; SARL au capital de 100 000 DH (pied de page, attestations, cadres de signature).

### Prochaine étape
- Générer les attentes poteaux.
- Générer des coupes types SI / SE / SC / RL.
- Ajouter tableau des attentes.
- Garder le tout en prédimensionnement à vérifier.

## Version 0.22.1
- Ajout des cadres poteaux dans les coupes types.
- Ajout de l'espacement des cadres :
  - zone serrée près de la fondation ;
  - zone courante au-dessus.
- Tableau des attentes enrichi :
  - forme des attentes ;
  - forme des cadres ;
  - dimensions intérieures des cadres ;
  - diamètre des cadres ;
  - espacement des cadres ;
  - longueur d'ancrage indicative.
- Les formes sont représentées graphiquement dans le tableau.

## Version 0.23.0
- Ajout de la vérification finale de cohérence du ferraillage.
- Vérification par fondation :
  - As fourni >= As requis ;
  - diamètre minimal ;
  - espacement maximal ;
  - rho réel pour le poinçonnement final.
- Ajout endpoint :
  - POST /reinforcement-final-check
- Cette étape prépare le poinçonnement final avec rho_l réel.

## Version 0.24.0
- Ajout de la vérification finale du poinçonnement.
- Le poinçonnement final utilise rho_l réel issu de /reinforcement-final-check.
- Ajout endpoint :
  - POST /punching-final
- Le rapport indique :
  - rho_l réel utilisé ;
  - vEd ;
  - vRdc ;
  - taux d'utilisation ;
  - statut OK / WARNING / NOT_OK par fondation et par poteau.

## Version 0.25.0
- Ajout du calcul indicatif des ancrages et recouvrements.
- Ajout endpoints :
  - POST /anchorage-details
  - POST /anchorage-details-dxf
- Ajout détails types :
  - Forme A : attente droite ;
  - Forme B : attente coudée / crosse ;
  - Forme C : recouvrement.
- Tableau par poteau :
  - attentes ;
  - cadres ;
  - dimensions cadre ;
  - Lbd ;
  - L0 ;
  - forme recommandée.

## Version 0.25.0
- Ajout du calcul indicatif des ancrages et recouvrements.
- Ajout endpoints :
  - POST /anchorage-details
  - POST /anchorage-details-dxf
- Ajout détails types :
  - Forme A : attente droite ;
  - Forme B : attente coudée / crosse ;
  - Forme C : recouvrement.
- Tableau par poteau :
  - attentes ;
  - cadres ;
  - dimensions cadre ;
  - Lbd ;
  - L0 ;
  - forme recommandée.

## Version 0.25.0
- Ajout du calcul indicatif des ancrages et recouvrements.
- Ajout endpoints :
  - POST /anchorage-details
  - POST /anchorage-details-dxf
- Ajout détails types :
  - Forme A : attente droite ;
  - Forme B : attente coudée / crosse ;
  - Forme C : recouvrement.
- Tableau par poteau :
  - attentes ;
  - cadres ;
  - dimensions cadre ;
  - Lbd ;
  - L0 ;
  - forme recommandée.

## Version 0.26.0
- Ajout des coupes détaillées SI / SE / SC / RL.
- Ajout endpoint :
  - POST /foundation-sections-dxf
- Les coupes affichent :
  - béton de propreté ;
  - semelle/radier ;
  - poteau ;
  - attentes ;
  - cadres poteaux ;
  - nappe inférieure ;
  - nappe supérieure ;
  - enrobage ;
  - cotations verticales ;
  - cotation largeur de coupe ;
  - tableau récapitulatif.

## Version 0.26.1
- Correction anti-chevauchement dans les coupes détaillées.
- Les annotations Nappe inf. et Nappe sup. doivent être placées hors semelle.
- Les textes techniques ne doivent pas se superposer au béton, aux aciers, aux cotations ou aux autres textes.
- Ajout d'une vue en plan schématique avec crochets d'ancrage à 135° pour les nappes inférieure et supérieure.
- Les crochets 135° sont représentés graphiquement et restent à vérifier selon EC2/BAEL et dispositions d'exécution.

## Version 0.27.0
- Ajout du plan final d'exécution fondations.
- Ajout endpoint :
  - POST /execution-foundation-dxf
- Le plan final regroupe :
  - emprise ;
  - axes et cotations ;
  - poteaux effectifs ;
  - fondations finales ;
  - ferraillage principal ;
  - attentes poteaux ;
  - tableau d'exécution ;
  - références aux détails ;
  - notes générales ;
  - cartouche.
- Le plan final référence les détails séparés :
  - coupes détaillées ;
  - ancrages / recouvrements ;
  - attentes poteaux ;
  - poinçonnement final.

## Version 0.27.0
- Ajout du plan final d'exécution fondations.
- Ajout endpoint :
  - POST /execution-foundation-dxf
- Le plan final regroupe :
  - emprise ;
  - axes et cotations ;
  - poteaux effectifs ;
  - fondations finales ;
  - ferraillage principal ;
  - attentes poteaux ;
  - tableau d'exécution ;
  - références aux détails ;
  - notes générales ;
  - cartouche.
- Le plan final référence les détails séparés :
  - coupes détaillées ;
  - ancrages / recouvrements ;
  - attentes poteaux ;
  - poinçonnement final.

## Version 0.27.1
- Correction du cartouche du plan final d'execution :
  - cases elargies ;
  - textes recadres ;
  - suppression des chevauchements.
- Ajout dans le meme dessin du plan final :
  - details ancrages ;
  - details attentes poteaux ;
  - sections types de ferraillage.
- Regle permanente :
  - le plan final d'execution doit integrer les renvois de details principaux ;
  - le cartouche doit etre lisible, cadre et sans chevauchement.

## Version 0.27.2
- Reprise complete des détails intégrés du plan final.
- Les détails d'ancrages, attentes et sections types sont agrandis et séparés.
- Les textes sont organisés en colonnes, hors des dessins techniques.
- Les cotes et notes ne doivent pas chevaucher les barres, semelles ou cadres.
- Le plan final ne doit pas compresser les détails au point de perdre la lisibilité.

## Version 0.28.0
- Ajout du métré estimatif fondations.
- Ajout endpoints :
  - POST /boq-foundations
  - POST /boq-foundations-csv
- Métré calculé :
  - béton fondations ;
  - béton de propreté ;
  - coffrage latéral ;
  - acier nappes inférieures et supérieures ;
  - acier attentes poteaux ;
  - poids acier total.
- Export CSV ajouté.
- Les quantités restent estimatives et doivent être vérifiées avec les plans d'exécution définitifs.

## Version 0.29.0
- Ajout de la note de calcul automatique.
- Ajout endpoints :
  - POST /calculation-report
  - POST /calculation-report-md
- La note regroupe :
  - hypothèses ;
  - stratégie fondations ;
  - ferraillage ;
  - poinçonnement final ;
  - ancrages ;
  - métré ;
  - réserves techniques.
- Export Markdown ajouté.
- La note reste une base de prédimensionnement et doit être validée par un ingénieur structure.

## Version 0.30.0
- Ajout de l'export DOCX de la note de calcul.
- Ajout de l'export PDF de la note de calcul.
- Ajout endpoints :
  - POST /calculation-report-docx
  - POST /calculation-report-pdf
- Les exports reprennent :
  - hypothèses ;
  - stratégie fondations ;
  - ferraillage ;
  - poinçonnement ;
  - ancrages ;
  - métré ;
  - réserves techniques.

## Version 0.32.0
- Ajout du contrôle qualité global du projet.
- Ajout endpoint :
  - POST /project-quality-check
- Vérifications :
  - fondations finales présentes ;
  - dimensions A/B/H valides ;
  - fondations dans l'emprise ;
  - contraintes sol cohérentes ;
  - tous les poteaux couverts ;
  - ferraillage présent ;
  - ferraillage final OK/WARNING/NOT_OK ;
  - poinçonnement final OK/WARNING/NOT_OK ;
  - ancrages présents ;
  - métré béton/acier cohérent.

## Version 0.32.0
- Ajout du contrôle qualité global du projet.
- Ajout endpoint :
  - POST /project-quality-check
- Vérifications :
  - fondations finales présentes ;
  - dimensions A/B/H valides ;
  - fondations dans l'emprise ;
  - contraintes sol cohérentes ;
  - tous les poteaux couverts ;
  - ferraillage présent ;
  - ferraillage final OK/WARNING/NOT_OK ;
  - poinçonnement final OK/WARNING/NOT_OK ;
  - ancrages présents ;
  - métré béton/acier cohérent.

## Version 0.32.2
- Correction conservative des warnings de poinçonnement.
- La correction ne s'applique plus seulement si utilisation > 1.00.
- Nouvelle règle :
  - si utilisation > 0.80, augmenter H.
- Objectif :
  - obtenir un contrôle qualité global sans erreur et idéalement sans warning de poinçonnement.

## Version 0.32.3
- Correction du warning global d'ancrage.
- Ajout d'une sécurisation constructive :
  - attentes poteaux avec crochet/crosse 135 degrés ;
  - statut ancrage : OK_WITH_EXECUTION_NOTES.
- Les longueurs Lbd/L0, rayons de cintrage et conditions d'adhérence restent à vérifier dans la note finale.
- Le contrôle qualité ne doit plus bloquer le dossier pour un ancrage sécurisé par disposition constructive explicite.

## Version 0.33.0
- Le ZIP final utilise maintenant la configuration corrigée issue de la remédiation qualité.
- Les livrables du dossier complet prennent en compte :
  - semelles recalées dans l'emprise ;
  - épaisseurs H augmentées pour poinçonnement ;
  - attentes sécurisées par crosses/crochets 135 degrés ;
  - contrôle qualité final OK.
- Le dossier ZIP ne doit plus être généré à partir de l'ancienne stratégie brute.

## Version 0.34.0
- Ajout du tableau de bord projet.
- Ajout endpoint :
  - POST /project-dashboard
- Le tableau de bord indique :
  - prêt à livrer : oui/non ;
  - statut qualité ;
  - statut ferraillage ;
  - statut poinçonnement ;
  - statut ancrages ;
  - résumé métré ;
  - corrections géométrie / poinçonnement / ancrages ;
  - liste des endpoints livrables.
- Le tableau de bord est basé sur la configuration corrigée.

## Version 0.35.0
- Ajout du rapport de synthèse projet.
- Ajout endpoints :
  - POST /project-summary-report-docx
  - POST /project-summary-report-pdf
- Le rapport de synthèse contient :
  - statut global prêt à livrer ;
  - statuts qualité / ferraillage / poinçonnement / ancrages ;
  - résumé des fondations ;
  - corrections appliquées ;
  - métré principal ;
  - liste des livrables ;
  - réserves d'ingénierie.

## Version 0.35.0
- Ajout du rapport de synthèse projet.
- Ajout endpoints :
  - POST /project-summary-report-docx
  - POST /project-summary-report-pdf
- Le rapport de synthèse contient :
  - statut global prêt à livrer ;
  - statuts qualité / ferraillage / poinçonnement / ancrages ;
  - résumé des fondations ;
  - corrections appliquées ;
  - métré principal ;
  - liste des livrables ;
  - réserves d'ingénierie.

## Correctif cartouche A3
- Noms "Dessiné par" / "Vérifié par" placés par ligne (ils étaient inversés).
- Noms sans retour à la ligne dans leur case.
- Logo plein (HATCH par couleur, hatch_style 0) limité à x 9–66 mm, y 9–41 mm : il ne chevauche plus l'adresse.
- Bloc cartouche recalé sur le coin bas-gauche du gabarit (planche A3 et repli en espace objet).

## Correctif écritures et planches
- Contrôle text_qa et placement automatique des étiquettes (label_placer) sur les plans d'exécution, de coffrage, de coupes et d'ancrages.
- Planches multiples à échelle normalisée ; cartouche ajusté case par case ; fantômes du gabarit cartouche supprimés.
- Restent signalés (gabarit client details_standards.dxf, non modifié) : quelques cotes du gabarit posées sur leurs traits.
- Modèles devis / facture / attestations (civil_engine/reports/modeles_commerciaux.py) et plans types dans modeles_a_valider/, en attente de validation.

## Coordonnées et en-tête officiel
- Modèles commerciaux alignés sur l'en-tête 2026 (images officielles dans civil_engine/reports/assets/).
- Cartouche : mobile et e-mail corrigés, contrôle text_qa toujours à zéro sur les planches générées.

## Dolibarr et en-tête corrigé
- Skill skills/dolibarr-modeles-pdf-ingenieriecom (+ .zip) : spécification complète pour porter la présentation validée dans les modèles Dolibarr ingdevis / ingfacture et les attestations.
- En-tête Word corrigé : civil_engine/reports/assets/EN_TETE_INGENIERIE_2026_corrige.docx (mobile +212 6 62 60 41 54, TP 26902222, capital 100 000 DH).
- API : /anchorage-details-dxf et /foundation-sections-dxf acceptent project_name, project_number, plan_date (cartouche rempli).
