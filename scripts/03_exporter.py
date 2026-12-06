"""
Étape 3 du pipeline : export du livrable GeoJSON.

Convertit le fichier intermédiaire normalisé en GeoJSON conforme à la
RFC 7946 (coordonnées WGS84 / EPSG:4326, valeurs absentes = null) et
ajoute un bloc de métadonnées décrivant la source et la génération.

Usage (depuis la racine du projet) :
    python scripts/03_exporter.py

Entrée  : data/interim/cd35_normalise.gpkg
Sortie  : output/trafic_routier_ille_et_vilaine.geojson  (non versionné :
          livré à part, trop lourd pour le dépôt)
"""

import json
import logging
from datetime import UTC, datetime
from pathlib import Path

import geopandas as gpd
import numpy as np
import shapely
from shapely.geometry import mapping

# --- Configuration -----------------------------------------------------------

ENTREE = Path("data/interim/cd35_normalise.gpkg")
SORTIE = Path("output/trafic_routier_ille_et_vilaine.geojson")
TRACE_TELECHARGEMENT = Path("data/telechargement.json")

# 6 décimales en degrés ~ 10 cm au sol : suffisant pour un tracé routier,
# et réduit nettement la taille du fichier par rapport à 15 décimales.
DECIMALES_COORDONNEES = 6

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
)
log = logging.getLogger(__name__)


# --- Fonctions ---------------------------------------------------------------


def arrondir_coordonnees(
    geometries: gpd.GeoSeries, decimales: int
) -> np.ndarray:
    """Arrondit toutes les coordonnées des géométries au nombre de décimales voulu.

    Args:
        geometries: géométries en EPSG:4326 (degrés).
        decimales: nombre de décimales à conserver.

    Returns:
        Tableau de géométries shapely aux coordonnées arrondies.
    """
    return shapely.transform(
        geometries.values, lambda coords: np.round(coords, decimales)
    )


def vers_feature_collection(gdf: gpd.GeoDataFrame, metadonnees: dict) -> dict:
    """Construit un dictionnaire GeoJSON (FeatureCollection) à partir du GeoDataFrame.

    Les valeurs manquantes (NaN, pd.NA) sont converties en None, qui
    devient `null` en JSON : NaN n'est pas du JSON valide.

    Args:
        gdf: données normalisées, en EPSG:4326.
        metadonnees: informations ajoutées en tête du fichier.

    Returns:
        Un dictionnaire prêt à être sérialisé avec json.dump.
    """
    attributs = gdf.drop(columns="geometry")
    attributs = attributs.astype(object).where(attributs.notna(), None)
    geometries = arrondir_coordonnees(gdf.geometry, DECIMALES_COORDONNEES)

    features = [
        {"type": "Feature", "properties": props, "geometry": mapping(geom)}
        for props, geom in zip(attributs.to_dict("records"), geometries)
    ]
    return {
        "type": "FeatureCollection",
        "metadata": metadonnees,
        "features": features,
    }


def main() -> None:
    """Point d'entrée : lit l'intermédiaire et écrit le GeoJSON livrable."""
    log.info("Lecture de %s", ENTREE)
    gdf = gpd.read_file(ENTREE).to_crs(4326)

    # Les métadonnées reprennent la trace du téléchargement pour relier le
    # livrable à la version exacte de la source.
    trace = json.loads(TRACE_TELECHARGEMENT.read_text(encoding="utf-8"))
    metadonnees = {
        "titre": "Trafic routier en Ille-et-Vilaine (TMJA par tronçon)",
        "source": trace["url"],
        "source_sha256": trace["sha256"],
        "source_telechargee_le": trace["telecharge_le"],
        "genere_le": datetime.now(UTC).isoformat(),
        "licence_source": "Licence Ouverte / Etalab",
        "nb_troncons": len(gdf),
        "longueur_totale_km": round(float(gdf["longueur_km"].sum()), 1),
    }

    collection = vers_feature_collection(gdf, metadonnees)

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    with SORTIE.open("w", encoding="utf-8") as f:
        json.dump(collection, f, ensure_ascii=False)

    taille_mo = SORTIE.stat().st_size / 1_000_000
    log.info("OK : %d tronçons -> %s (%.1f Mo)", len(gdf), SORTIE, taille_mo)


if __name__ == "__main__":
    main()
