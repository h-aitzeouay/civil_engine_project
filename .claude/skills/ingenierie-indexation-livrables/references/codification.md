# Codification des livrables — tables de référence

Source unique : les dictionnaires `PHASES`, `LOTS`, `TYPES`, `STATUTS` de
`scripts/ingcom_index.py`. Toute modification se fait là, puis ici.

## Phases
| Code | Libellé |
|---|---|
| ESQ | Esquisse |
| APS | Avant-projet sommaire |
| APD | Avant-projet détaillé |
| PRO | Projet |
| DCE | Dossier de consultation des entreprises |
| EXE | Exécution |
| SUI | Suivi des travaux |
| REC | Réception |
| DOE | Dossier des ouvrages exécutés |

## Lots
| Code | Libellé |
|---|---|
| STR | Structure / béton armé |
| VRD | Voirie et réseaux divers |
| FLU | Fluides / plomberie / CVC |
| ELE | Électricité |
| ARC | Architecture (pièces reçues) |
| GEO | Géotechnique |
| GEN | Général / tous lots |

## Types de documents
| Code | Libellé | Gabarit |
|---|---|---|
| NDC | Note de calcul | PyLaTeX, fiche pleine page + sommaire |
| RAP | Rapport | PyLaTeX, fiche pleine page + sommaire |
| PLN | Plan | DXF A3 + cartouche indexé |
| DET | Planche de détails | DXF A3 + cartouche indexé |
| MET | Métré / avant-métré | PyLaTeX (+ CSV/XLSX) |
| BPU | Bordereau des prix / estimation | PyLaTeX (+ XLSX) |
| CPS | Cahier des prescriptions spéciales | PyLaTeX |
| CR | Compte rendu | PyLaTeX, fiche compacte |
| PV | Procès-verbal | PyLaTeX, fiche compacte |
| COU | Courrier | PyLaTeX, fiche compacte |
| BOR | Bordereau d'envoi | PyLaTeX, fiche compacte, alimenté par le registre |
| FIC | Fiche technique / note | PyLaTeX, fiche compacte |

## Statuts
| Code | Libellé |
|---|---|
| TRAV | Document de travail |
| VISA | Soumis au visa interne |
| DIFF | Diffusé |
| BPE | Bon pour exécution |
| ANN | Annulé / remplacé |

## Correspondance avec l'ancienne numérotation des plans
L'ancien cartouche composait `S.1-<n° projet>` (ex. `S.1-PCFC-25`). Le nouveau
code `ING-…-PLN-001-A` le remplace ; l'ancien numéro peut être conservé dans
la désignation si le maître d'ouvrage y fait référence.
