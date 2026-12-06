"""
Étape 2 du pipeline : normalisation des données brutes vers le schéma cible.

Lit le GeoJSON brut du CD35, sélectionne et renomme les colonnes utiles
(schéma de 17 champs décrit dans NOTES.md, section 6), calcule la longueur
de chaque tronçon et remplace les valeurs impossibles par null.

Usage (depuis la racine du projet) :
    python scripts/02_transformer.py

Entrée  : data/raw/cd35_trafic/trafic_routier_35.geojson
Sortie  : data/interim/cd35_normalise.gpkg   (ignoré par git, régénérable)
"""

import logging
from pathlib import Path

import geopandas as gpd
import pandas as pd

# --- Configuration -----------------------------------------------------------

ENTREE = Path("data/raw/cd35_trafic/trafic_routier_35.geojson")
SORTIE = Path("data/interim/cd35_normalise.gpkg")

# Identifiant de la source, recopié sur chaque tronçon pour la traçabilité.
NOM_SOURCE = "CD35 - trafic_routier_35"

# Correspondance colonne source -> champ du schéma cible.
# Les noms sources sont documentés par le Département (MJA = Moyenne
# Journalière Annuelle, TV = Tous Véhicules, PL = Poids Lourds,
# TCJ = Tous Côtés Journaliers, N = année de référence).
RENOMMAGE = {
    "IDENTIFIAN": "id",
    "AXE": "route",
    "LIBELLE": "libelle",
    "NOM_COM": "commune",
    "MJATVTCJN": "tmja",
    "MJAPLTCJN": "tmja_pl",
    "MJAPPLTCJN": "pct_pl",
    "MJETVTCJN": "tmja_ete",
    "EVOL_TMJA": "evol_tmja",
    "VITMOYJN": "vitesse_moy",
    "ANNEE_N": "annee_reference",
    "DERNANCPT": "annee_dernier_comptage",
    "TYPE_CPT": "type_comptage",
    "TRModificationDate": "date_maj_source",
}

# Volumes de trafic : un comptage à 0 ou négatif n'est pas une mesure
# réelle mais une valeur manquante déguisée -> null.
COLONNES_VOLUME = ["tmja", "tmja_pl", "tmja_ete"]

# Lambert 93 : projection officielle française en mètres, nécessaire pour
# calculer des longueurs justes (impossible en degrés avec EPSG:4326).
CRS_METRIQUE = 2154

# Ordre final des champs, identique à la documentation du schéma.
ORDRE_CHAMPS = [
    "id",
    "route",
    "type_route",
    "libelle",
    "commune",
    "tmja",
    "tmja_pl",
    "pct_pl",
    "tmja_ete",
    "evol_tmja",
    "vitesse_moy",
    "annee_reference",
    "annee_dernier_comptage",
    "type_comptage",
    "longueur_km",
    "source",
    "date_maj_source",
    "geometry",
]

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
)
log = logging.getLogger(__name__)


# --- Fonctions ---------------------------------------------------------------


def normaliser(brut: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Transforme les données brutes du CD35 vers le schéma cible.

    Args:
        brut: GeoDataFrame tel que lu depuis le fichier source.

    Returns:
        GeoDataFrame en EPSG:4326, avec les 17 champs du schéma
        dans l'ordre documenté.
    """
    gdf = brut[list(RENOMMAGE) + ["geometry"]].rename(columns=RENOMMAGE)

    # Champs dérivés
    gdf["type_route"] = gdf["route"].str[0]  # D, N, A ou C
    gdf["source"] = NOM_SOURCE
    gdf["longueur_km"] = (gdf.to_crs(CRS_METRIQUE).length / 1000).round(3)

    # Nettoyage des valeurs impossibles
    for col in COLONNES_VOLUME:
        gdf[col] = gdf[col].where(gdf[col] > 0)

    # Types : entiers « nullables » (Int64) pour garder null sans passer en
    # décimal ; date au format ISO (AAAA-MM-JJ), lisible et triable.
    for col in COLONNES_VOLUME + ["annee_reference", "annee_dernier_comptage"]:
        gdf[col] = gdf[col].round().astype("Int64")
    gdf["date_maj_source"] = pd.to_datetime(
        gdf["date_maj_source"]
    ).dt.strftime("%Y-%m-%d")

    return gdf[ORDRE_CHAMPS].to_crs(4326)


def main() -> None:
    """Point d'entrée : lit la source brute, normalise, écrit l'intermédiaire."""
    log.info("Lecture de %s", ENTREE)
    brut = gpd.read_file(ENTREE)

    gdf = normaliser(brut)

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    gdf.to_file(SORTIE, driver="GPKG")
    log.info(
        "OK : %d tronçons, %.0f km -> %s",
        len(gdf),
        gdf["longueur_km"].sum(),
        SORTIE,
    )


if __name__ == "__main__":
    main()
