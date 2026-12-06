"""
Étape 1 du pipeline : téléchargement des données brutes.

Télécharge le jeu « Trafic routier » publié par le Département
d'Ille-et-Vilaine (CD35) et enregistre une trace (date, taille, empreinte
SHA-256) pour garantir la reproductibilité : on sait exactement quelle
version de la source a produit le GeoJSON final.

Usage (depuis la racine du projet) :
    python scripts/01_telecharger.py

Entrée  : URL publique de la source (constante URL_CD35).
Sorties : data/raw/cd35_trafic/trafic_routier_35.geojson  (ignoré par git)
          data/telechargement.json                         (versionné)
"""

import hashlib
import json
import logging
from datetime import UTC, datetime
from pathlib import Path

import requests

# --- Configuration -----------------------------------------------------------

# URL stable de la ressource GeoJSON sur le portail open data du CD35.
URL_CD35 = "https://data.ille-et-vilaine.fr/dataset/6105d2e7-84dd-495b-b5de-7d33a4d374eb/resource/5a1acddd-4a72-4caf-9dcc-e70a04dfba56/download/trafic_routier_35_01-06-2025.geojson"

# Les données brutes ne sont pas versionnées (trop lourdes, re-téléchargeables).
DESTINATION = Path("data/raw/cd35_trafic/trafic_routier_35.geojson")

# La trace, elle, est versionnée : elle prouve quelle version a été utilisée.
FICHIER_TRACE = Path("data/telechargement.json")

# Au-delà de ce délai (secondes), on considère que le serveur ne répond pas.
TIMEOUT_S = 120

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
)
log = logging.getLogger(__name__)


# --- Fonctions ---------------------------------------------------------------


def telecharger(url: str) -> bytes:
    """Télécharge une ressource HTTP et renvoie son contenu brut.

    Args:
        url: adresse de la ressource à télécharger.

    Returns:
        Le contenu du fichier, en octets.

    Raises:
        requests.HTTPError: si le serveur renvoie une erreur (404, 500…).
        requests.Timeout: si le serveur ne répond pas dans TIMEOUT_S.
    """
    reponse = requests.get(url, timeout=TIMEOUT_S)
    # Échouer tôt et explicitement plutôt que d'écrire une page d'erreur
    # HTML dans un fichier .geojson.
    reponse.raise_for_status()
    return reponse.content


def ecrire_trace(url: str, chemin: Path, contenu: bytes) -> dict:
    """Enregistre les métadonnées du téléchargement dans FICHIER_TRACE.

    L'empreinte SHA-256 permet de vérifier plus tard que le fichier
    n'a pas changé (même empreinte = même contenu, octet pour octet).

    Args:
        url: URL d'origine.
        chemin: emplacement local du fichier téléchargé.
        contenu: contenu téléchargé, utilisé pour calculer l'empreinte.

    Returns:
        Le dictionnaire de trace écrit sur disque.
    """
    trace = {
        "url": url,
        "fichier": chemin.as_posix(),
        "telecharge_le": datetime.now(UTC).isoformat(),
        "sha256": hashlib.sha256(contenu).hexdigest(),
        "taille_octets": len(contenu),
    }
    FICHIER_TRACE.write_text(
        json.dumps(trace, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return trace


def main() -> None:
    """Point d'entrée : télécharge la source CD35 et écrit sa trace."""
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)

    log.info("Téléchargement de %s", URL_CD35)
    contenu = telecharger(URL_CD35)
    DESTINATION.write_bytes(contenu)

    trace = ecrire_trace(URL_CD35, DESTINATION, contenu)
    log.info(
        "OK : %d octets, sha256 %s…",
        trace["taille_octets"],
        trace["sha256"][:12],
    )


if __name__ == "__main__":
    main()
