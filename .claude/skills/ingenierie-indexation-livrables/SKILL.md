---
name: ingenierie-indexation-livrables
description: Codification, numérotation, révisions et registre des livrables INGENIERIE.COM (notes de calcul, rapports, plans, métrés, CR, courriers, bordereaux), liés au projet Dolibarr de l'affaire. À utiliser dès qu'un livrable est créé, révisé, nommé, diffusé ou rangé, ou quand on demande un code document, un bordereau d'envoi ou la liste des livrables d'une affaire.
---

# Indexation des livrables INGENIERIE.COM

> Statut : **CODIFICATION VALIDÉE le 08/12/2026** (séparateur : tiret `-` partout).

## Code livrable

```
ING-<AFFAIRE>-<PHASE>-<LOT>-<TYPE>-<NNN>-<INDICE>
ING-PJ2611-0007-EXE-STR-NDC-001-A
```

| Champ | Règle |
|---|---|
| AFFAIRE | Réf. du **projet Dolibarr**, normalisée : `/ _ .` et espaces → `-` (`48/INV/2025` → `48-INV-2025`, `PJ2611-0007` inchangé). Jamais de point (pris pour une extension). L'affaire peut contenir des tirets : le code se relit sans ambiguïté grâce aux listes fermées de phases, lots et types. |
| PHASE | ESQ, APS, APD, PRO, DCE, EXE, SUI, REC, DOE |
| LOT | STR, VRD, FLU, ELE, ARC, GEO, GEN |
| TYPE | NDC, RAP, PLN, DET, MET, BPU, CPS, CR, PV, COU, BOR, FIC |
| NNN | Numéro d'ordre par (affaire, phase, lot, type), attribué par le registre |
| INDICE | `A`, `B`, `C`… ; `0` = document de travail jamais diffusé |

Détail et libellés : `references/codification.md`. Code de référence : `scripts/ingcom_index.py`.

## Règles

1. **Le nom de fichier est le code** : `ING-…-A.pdf`, `ING-…-A.dxf`. Un fichier par indice ; on ne réécrit jamais un indice diffusé.
2. **Toute affaire part d'un projet Dolibarr.** Avant de coder un livrable, retrouver le projet (`mcp__Dolibarr__lister_projets` / `fiche_projet`). Pas de projet → demander à l'ingénieur ; ne pas inventer de référence.
3. **Le registre fait foi** : `registre_livrables.json` dans le dossier de l'affaire (classe `Registre`). Il porte l'id, la réf., le titre, le tiers et l'URL de la fiche projet Dolibarr, l'historique des indices et l'empreinte SHA-256 de chaque fichier émis.
4. Révision : `Registre.reviser(code, objet)` crée l'indice suivant et passe l'ancien au statut `ANN`. L'objet de la révision est obligatoire.
5. Statuts : `TRAV` → `VISA` → `DIFF` / `BPE` ; `ANN` pour un indice remplacé. Rien n'est `DIFF` sans visa du vérificateur.
6. Remarque bagen n° 52 (« noms sans tiret ») : la codification validée le 08/12/2026 utilise le tiret ; c'est elle qui s'applique au code livrable et aux noms de fichiers des livrables.
7. Le code apparaît **partout** : page de garde, pied de page et métadonnées PDF (skill `ingenierie-documents-pylatex`), cartouche et variables d'en-tête DXF `ING_CODE`, `ING_DOLIBARR_REF`, `ING_DOLIBARR_ID` (skill `ingenierie-plans`).
8. Chaque livrable porte un **QR code vers la fiche projet Dolibarr** (`DOLIBARR_URL/projet/card.php?id=<id>`). Adresse du Dolibarr du bureau : `https://dolibarr.amraneze.com` (valeur par défaut ; la variable d'environnement `DOLIBARR_URL` la remplace si besoin).

## Lien avec Dolibarr

- Lecture (sans validation) : projet, tiers et devis/factures de l'affaire via les outils `mcp__Dolibarr__*`.
- Dépôt du fichier dans la GED du projet : `charge_upload_dolibarr(ref_projet, fichier)` prépare le corps de `POST /api/index.php/documents/upload` (`modulepart=project`). Le connecteur Dolibarr actuel n'a pas d'outil de dépôt sur un projet : l'envoi se fait par l'API REST, et **uniquement après accord explicite** de l'ingénieur.
- Un bordereau d'envoi (`TYPE=BOR`) se construit depuis `Registre.liste_diffusion()`.

## Exemple

```python
from ingcom_index import Registre
reg = Registre("affaires/PJ2611-0007/registre_livrables.json",
               {"id": 26, "ref": "PJ2611-0007", "titre": "R+5 CASA", "tiers": "..."})
ndc = reg.nouveau("Note de calcul des fondations", "EXE", "STR", "NDC",
                  auteur="H.AIT ZEOUAY", verificateur="S.BELQLIB", statut="VISA")
# ... générer ndc.code + ".pdf" ...
reg.attacher_fichier(ndc.code, f"{ndc.code}.pdf")
reg.enregistrer()
```
