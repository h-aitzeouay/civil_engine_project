"""
Indexation des livrables INGENIERIE.COM, liee aux projets Dolibarr.

Code livrable :  ING-<AFFAIRE>-<PHASE>-<LOT>-<TYPE>-<NNN>-<INDICE>
Exemple       :  ING-PJ2611-0007-EXE-STR-NDC-001-A

- AFFAIRE : reference du projet Dolibarr, normalisee : '/', '_', '.', espaces -> '-'
            (pas de point : il serait pris pour une extension de fichier). L'affaire peut
            contenir des tirets : le code se lit grace a la liste fermee des phases.
- PHASE, LOT, TYPE : listes fermees ci-dessous
- NNN     : numero d'ordre par (affaire, phase, lot, type)
- INDICE  : A, B, C... (revision) ; 0 pour un document de travail non diffuse

Le registre (registre_livrables.json) garde le lien exact avec Dolibarr :
id et ref du projet, ref du tiers, et l'URL de la fiche projet.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

PREFIX = "ING"

PHASES = {
    "ESQ": "Esquisse",
    "APS": "Avant-projet sommaire",
    "APD": "Avant-projet détaillé",
    "PRO": "Projet",
    "DCE": "Dossier de consultation des entreprises",
    "EXE": "Exécution",
    "SUI": "Suivi des travaux",
    "REC": "Réception",
    "DOE": "Dossier des ouvrages exécutés",
}

LOTS = {
    "STR": "Structure / béton armé",
    "VRD": "Voirie et réseaux divers",
    "FLU": "Fluides / plomberie / CVC",
    "ELE": "Électricité",
    "ARC": "Architecture (pièces reçues)",
    "GEO": "Géotechnique",
    "GEN": "Général / tous lots",
}

TYPES = {
    "NDC": "Note de calcul",
    "RAP": "Rapport",
    "PLN": "Plan",
    "DET": "Planche de détails",
    "MET": "Métré / avant-métré",
    "BPU": "Bordereau des prix / estimation",
    "CPS": "Cahier des prescriptions spéciales",
    "CR": "Compte rendu",
    "PV": "Procès-verbal",
    "COU": "Courrier",
    "BOR": "Bordereau d'envoi",
    "FIC": "Fiche technique / note",
}

STATUTS = {
    "TRAV": "Document de travail",
    "VISA": "Soumis au visa interne",
    "DIFF": "Diffusé",
    "BPE": "Bon pour exécution",
    "ANN": "Annulé / remplacé",
}

CODE_RE = re.compile(
    r"^ING-(?P<affaire>[A-Z0-9]+(?:-[A-Z0-9]+)*?)-(?P<phase>" + "|".join(PHASES) + r")"
    r"-(?P<lot>" + "|".join(LOTS) + r")-(?P<type>" + "|".join(TYPES) + r")"
    r"-(?P<num>\d{3})-(?P<indice>[A-Z]|0)$"
)


def normaliser_affaire(ref_dolibarr: str) -> str:
    """'PJ2611-0007' -> 'PJ2611-0007' ; '48/INV/2025' -> '48-INV-2025'."""
    s = ref_dolibarr.strip().upper()
    s = re.sub(r"[/\-\s_.]+", "-", s)
    s = re.sub(r"[^A-Z0-9-]", "", s)
    return s.strip("-")


def url_fiche_projet(projet_id: int) -> str:
    base = os.environ.get("DOLIBARR_URL", "https://dolibarr.amraneze.com").rstrip("/")
    return f"{base}/projet/card.php?id={projet_id}"


@dataclass
class Livrable:
    code: str
    titre: str
    phase: str
    lot: str
    type: str
    numero: int
    indice: str
    statut: str
    date: str
    auteur: str
    verificateur: str
    dolibarr: dict[str, Any]
    fichiers: list[dict[str, str]] = field(default_factory=list)
    historique: list[dict[str, str]] = field(default_factory=list)

    @property
    def code_sans_indice(self) -> str:
        return self.code.rsplit("-", 1)[0]


def construire_code(affaire: str, phase: str, lot: str, type_: str,
                    numero: int, indice: str = "A") -> str:
    for val, ref, nom in ((phase, PHASES, "phase"), (lot, LOTS, "lot"), (type_, TYPES, "type")):
        if val not in ref:
            raise ValueError(f"{nom} inconnu : {val!r} (attendu : {', '.join(ref)})")
    if not (indice == "0" or re.fullmatch(r"[A-Z]", indice)):
        raise ValueError(f"indice invalide : {indice!r}")
    code = f"{PREFIX}-{normaliser_affaire(affaire)}-{phase}-{lot}-{type_}-{numero:03d}-{indice}"
    assert CODE_RE.match(code), code
    return code


def analyser_code(code: str) -> dict[str, str]:
    m = CODE_RE.match(code)
    if not m:
        raise ValueError(f"code livrable non conforme : {code!r}")
    return m.groupdict()


def nom_fichier(code: str, extension: str) -> str:
    """Le nom de fichier EST le code : ING-...-A.pdf"""
    return f"{code}.{extension.lstrip('.')}"


def sha256(path: str | Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 16), b""):
            h.update(bloc)
    return h.hexdigest()


class Registre:
    """Registre JSON des livrables d'une affaire (un fichier par affaire)."""

    def __init__(self, chemin: str | Path, projet_dolibarr: dict[str, Any]):
        """
        projet_dolibarr : {"id": 26, "ref": "PJ2611-0007", "titre": "...",
                           "tiers": "..."} -- tel que renvoye par Dolibarr.
        """
        self.chemin = Path(chemin)
        self.projet = dict(projet_dolibarr)
        self.projet.setdefault("url", url_fiche_projet(int(self.projet["id"])))
        self.affaire = normaliser_affaire(self.projet["ref"])
        self.livrables: list[Livrable] = []
        if self.chemin.exists():
            data = json.loads(self.chemin.read_text(encoding="utf-8"))
            self.livrables = [Livrable(**d) for d in data.get("livrables", [])]

    # -- numerotation ----------------------------------------------------
    def prochain_numero(self, phase: str, lot: str, type_: str) -> int:
        nums = [l.numero for l in self.livrables
                if (l.phase, l.lot, l.type) == (phase, lot, type_)]
        return max(nums, default=0) + 1

    def trouver(self, code_sans_indice: str) -> list[Livrable]:
        return [l for l in self.livrables if l.code_sans_indice == code_sans_indice]

    # -- creation / revision --------------------------------------------
    def nouveau(self, titre: str, phase: str, lot: str, type_: str,
                auteur: str, verificateur: str = "", statut: str = "TRAV",
                indice: str = "A", date_doc: str | None = None) -> Livrable:
        numero = self.prochain_numero(phase, lot, type_)
        code = construire_code(self.affaire, phase, lot, type_, numero, indice)
        liv = Livrable(
            code=code, titre=titre, phase=phase, lot=lot, type=type_,
            numero=numero, indice=indice, statut=statut,
            date=date_doc or date.today().isoformat(),
            auteur=auteur, verificateur=verificateur,
            dolibarr={k: self.projet.get(k) for k in ("id", "ref", "titre", "tiers", "url")},
            historique=[{"indice": indice, "date": date_doc or date.today().isoformat(),
                         "objet": "Première émission", "statut": statut}],
        )
        self.livrables.append(liv)
        return liv

    def reviser(self, code: str, objet: str, statut: str = "TRAV",
                date_doc: str | None = None) -> Livrable:
        """Cree l'indice suivant ; l'ancien passe au statut ANN."""
        ancien = next(l for l in self.livrables if l.code == code)
        nouvel_indice = "A" if ancien.indice == "0" else chr(ord(ancien.indice) + 1)
        ancien.statut = "ANN"
        d = date_doc or date.today().isoformat()
        liv = Livrable(**{**asdict(ancien),
                          "code": construire_code(self.affaire, ancien.phase, ancien.lot,
                                                  ancien.type, ancien.numero, nouvel_indice),
                          "indice": nouvel_indice, "statut": statut, "date": d,
                          "fichiers": [],
                          "historique": ancien.historique + [
                              {"indice": nouvel_indice, "date": d, "objet": objet, "statut": statut}]})
        self.livrables.append(liv)
        return liv

    def attacher_fichier(self, code: str, chemin: str | Path) -> None:
        liv = next(l for l in self.livrables if l.code == code)
        p = Path(chemin)
        liv.fichiers.append({"nom": p.name, "sha256": sha256(p)})

    # -- persistance ------------------------------------------------------
    def enregistrer(self) -> Path:
        self.chemin.parent.mkdir(parents=True, exist_ok=True)
        self.chemin.write_text(json.dumps(
            {"affaire": self.affaire, "projet_dolibarr": self.projet,
             "livrables": [asdict(l) for l in self.livrables]},
            ensure_ascii=False, indent=2), encoding="utf-8")
        return self.chemin

    def liste_diffusion(self) -> list[Livrable]:
        """Derniers indices en vigueur (hors annules)."""
        return [l for l in self.livrables if l.statut != "ANN"]


def charge_upload_dolibarr(projet_ref: str, chemin: str | Path) -> dict[str, Any]:
    """
    Corps de requete pour l'API REST Dolibarr  POST /api/index.php/documents/upload
    (rangement du fichier dans la GED du projet). A envoyer seulement apres
    accord explicite de l'ingenieur.
    """
    import base64
    p = Path(chemin)
    return {
        "filename": p.name,
        "modulepart": "project",
        "ref": projet_ref,
        "subdir": "",
        "filecontent": base64.b64encode(p.read_bytes()).decode(),
        "fileencoding": "base64",
        "overwriteifexists": 0,
    }


if __name__ == "__main__":
    import sys
    for c in sys.argv[1:]:
        try:
            print(c, "->", analyser_code(c))
        except ValueError as e:
            print("ERREUR", e)
