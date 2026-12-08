"""
Genere les prototypes de la charte documentaire (a valider avant usage).

    python3 prototypes.py <dossier_sortie>

Donnees d'exemple : projet Dolibarr PJ2611-0007 "R+5 CASA" ; valeurs de calcul fictives.
"""
from __future__ import annotations

import sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
sys.path.insert(0, str(ICI))
sys.path.insert(0, str(ICI.parents[1] / "ingenierie-indexation-livrables" / "scripts"))

from ingcom_index import LOTS, PHASES, TYPES, Registre, nom_fichier  # noqa: E402
from ingcom_latex import DocumentIngcom, MetaDocument  # noqa: E402

PROJET = {"id": 26, "ref": "PJ2611-0007", "titre": "R+5 CASA",
          "tiers": "Maître d'ouvrage (tiers Dolibarr à rattacher)"}


def meta_depuis(liv, **kw) -> MetaDocument:
    return MetaDocument(
        code=liv.code, titre=liv.titre, type_libelle=TYPES[liv.type],
        affaire_titre="Construction d'un immeuble R+5 — Casablanca",
        maitre_ouvrage=PROJET["tiers"],
        phase_libelle=PHASES[liv.phase], lot_libelle=LOTS[liv.lot],
        indice=liv.indice, date="08/12/2026", statut="Prototype — à valider",
        etabli_par="H. AIT ZEOUAY", verifie_par="S. BELQLIB",
        dolibarr_ref=liv.dolibarr["ref"], dolibarr_id=liv.dolibarr["id"],
        dolibarr_url=liv.dolibarr["url"], revisions=liv.historique, **kw)


def contenu_ndc(d: DocumentIngcom) -> None:
    d.section("Objet et documents de référence")
    d.paragraphe("La présente note justifie le prédimensionnement des fondations superficielles "
                 "de l'immeuble R+5. Elle s'appuie sur les plans d'architecture reçus et sur "
                 "le rapport géotechnique.")
    d.liste(["BAEL 91 révisé 99 / Eurocode 2 (NF EN 1992-1-1)", "RPS 2000 version 2011",
             "Rapport géotechnique — contrainte admissible 2,0 bars"])
    d.section("Hypothèses")
    d.tableau(["Paramètre", "Symbole", "Valeur"],
              [["Béton", "fck", "25 MPa"], ["Acier HA", "fyk", "500 MPa"],
               ["Enrobage fondations", "c", "5 cm"], ["Contrainte admissible du sol", "q adm", "200 kPa"],
               ["Charges plancher courant", "G / Q", "5,00 / 1,50 kN/m²"]],
              legende="Tableau 1 — Hypothèses de calcul")
    d.section("Dimensionnement d'une semelle isolée")
    d.paragraphe("Pour la semelle S1 sous le poteau P05 :")
    d.latex(r"""
\begin{align*}
N_{ser} &= 1\,240~\text{kN} \qquad N_u = 1\,700~\text{kN}\\
A \cdot B &\geq \frac{N_{ser}}{q_{adm}} = \frac{1\,240}{200} = 6{,}20~\text{m}^2
\;\Rightarrow\; A = B = 2{,}60~\text{m}\\
A_s &= \frac{N_u\,(A-a)}{8\,d\,f_{yd}} = 14{,}8~\text{cm}^2 \;\Rightarrow\; 10\,\text{HA}14
\end{align*}""")
    d.section("Synthèse des vérifications")
    d.tableau(["Fondation", "A × B × H (m)", "Ferraillage", "Poinçonnement", "Statut"],
              [["S1 (P05)", "2,60 × 2,60 × 0,60", "10 HA14 / 10 HA14", "0,72", "OK"],
               ["S2 (P06)", "2,40 × 2,40 × 0,55", "9 HA14 / 9 HA14", "0,84", "WARNING"],
               ["SC1 (P07-P08)", "4,80 × 2,20 × 0,70", "14 HA16 / 12 HA14", "1,06", "NOT_OK"]],
              colonnes="X c c c c", legende="Tableau 2 — Les statuts sont colorés automatiquement")
    d.reserve("Note de prédimensionnement établie avec l'aide d'outils automatiques. "
              "Elle doit être vérifiée et visée par un ingénieur structure avant toute diffusion "
              "pour exécution.")


def main(sortie: Path) -> list[Path]:
    sortie.mkdir(parents=True, exist_ok=True)
    reg = Registre(sortie / "registre_livrables.json", PROJET)
    ndc = reg.nouveau("Note de calcul des fondations", "EXE", "STR", "NDC",
                      "H.AIT ZEOUAY", "S.BELQLIB", statut="VISA")
    reg.nouveau("Plan de fondations — ferraillage", "EXE", "STR", "PLN", "H.AIT ZEOUAY", statut="VISA")
    reg.nouveau("Plan de coffrage fondations", "EXE", "STR", "PLN", "H.AIT ZEOUAY", statut="VISA")
    reg.nouveau("Avant-métré fondations", "EXE", "STR", "MET", "H.AIT ZEOUAY", statut="VISA")
    cr = reg.nouveau("Compte rendu de visite de chantier n°1", "SUI", "STR", "CR", "H.AIT ZEOUAY")
    bor = reg.nouveau("Bordereau d'envoi — dossier fondations", "EXE", "GEN", "BOR", "H.AIT ZEOUAY")

    produits: list[Path] = []
    for v, nom in (("A", "classique"), ("B", "bandeau"), ("C", "cartouche")):
        d = DocumentIngcom(meta_depuis(ndc, sous_titre="Fondations superficielles — prédimensionnement"),
                           variante=v)
        contenu_ndc(d)
        produits.append(d.generer(sortie / f"PROTO-{v}-{nom}__{ndc.code}"))

    # Compte rendu de visite
    d = DocumentIngcom(meta_depuis(cr, sous_titre="Visite du 08/12/2026 — niveau fondations"),
                       variante="A", sommaire=False, fiche="compacte")
    d.section("Présents")
    d.tableau(["Nom", "Organisme", "Qualité"],
              [["H. AIT ZEOUAY", "INGENIERIE.COM", "BET structure"],
               ["—", "Entreprise", "Conducteur de travaux"], ["—", "Maître d'ouvrage", "Représentant"]],
              colonnes="X X X")
    d.section("Constats et prescriptions")
    d.tableau(["N°", "Constat", "Action / responsable", "Échéance"],
              [["1", "Fond de fouille S1–S4 conforme au niveau prévu", "RAS", "—"],
               ["2", "Enrobage insuffisant semelle S2 (≈ 3 cm)", "Caler à 5 cm — Entreprise", "Avant coulage"],
               ["3", "Attentes P07 non conformes au plan", "Reprendre selon détail D3 — Entreprise", "Immédiat"]],
              colonnes="c X X c")
    d.encadre("Décision", "Coulage des semelles S1, S3, S4 autorisé. Semelle S2 et P07 : "
              "coulage après levée des réserves 2 et 3 et nouvelle visite.")
    produits.append(d.generer(sortie / f"PROTO-CR__{cr.code}"))

    # Bordereau d'envoi alimente par le registre
    d = DocumentIngcom(meta_depuis(bor, sous_titre="Transmission au maître d'ouvrage"),
                       variante="A", sommaire=False, fiche="compacte")
    d.section("Documents transmis")
    d.tableau(["Code livrable", "Désignation", "Ind.", "Format"],
              [[l.code, l.titre, l.indice, "PDF + DWG" if l.type == "PLN" else "PDF"]
               for l in reg.liste_diffusion() if l.type != "BOR"],
              colonnes="l X c c")
    d.paragraphe("Merci de bien vouloir accuser réception de ces documents. Les codes ci-dessus "
                 "sont les références à rappeler dans toute correspondance.")
    produits.append(d.generer(sortie / f"PROTO-BOR__{bor.code}"))

    for p in produits:
        code = p.name[:-4].split("__", 1)[1]
        reg.attacher_fichier(code, p)
    reg.enregistrer()
    return produits


if __name__ == "__main__":
    for p in main(Path(sys.argv[1] if len(sys.argv) > 1 else "prototypes")):
        print(p)
