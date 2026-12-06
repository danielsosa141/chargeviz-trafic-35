"""
Étape 4 du pipeline : contrôle qualité du livrable GeoJSON.

Vérifie le fichier final (structure, géométries, emprise, champs
obligatoires, cohérence des valeurs) et produit un rapport chiffré.
Le script s'arrête avec un code d'erreur si un contrôle bloquant échoue,
ce qui permet de l'enchaîner dans un pipeline automatisé.

Usage (depuis la racine du projet) :
    python scripts/04_valider.py

Entrée  : output/trafic_routier_ille_et_vilaine.geojson
Sortie  : data/rapport_validation.json  (versionné : chiffres du README)
"""

import json
import logging
import sys
from pathlib import Path

import geopandas as gpd

# --- Configuration -----------------------------------------------------------

LIVRABLE = Path("output/trafic_routier_ille_et_vilaine.geojson")
RAPPORT = Path("data/rapport_validation.json")

# Emprise approximative de l'Ille-et-Vilaine (en degrés), avec une marge :
# un tronçon hors de ce rectangle signale une erreur de projection.
EMPRISE_35 = {
    "lon_min": -2.4,
    "lon_max": -0.9,
    "lat_min": 47.5,
    "lat_max": 48.8,
}

CHAMPS_OBLIGATOIRES = ["id", "route", "type_route", "longueur_km", "source"]

# Au-delà, une valeur de TMJA est physiquement implausible pour le 35
# (le maximum observé est ~110 000 véh/j sur la rocade de Rennes).
TMJA_MAX_PLAUSIBLE = 200_000

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
)
log = logging.getLogger(__name__)


# --- Contrôles ---------------------------------------------------------------


def controler(
    gdf: gpd.GeoDataFrame, texte_brut: str
) -> tuple[list[str], list[str]]:
    """Exécute les contrôles qualité sur le livrable.

    Args:
        gdf: le livrable chargé en GeoDataFrame.
        texte_brut: le contenu texte du fichier, pour les contrôles de format.

    Returns:
        Un tuple (erreurs, avertissements). Une erreur rend le livrable
        non conforme ; un avertissement est une limite connue à documenter.
    """
    erreurs, avertissements = [], []

    # Format : NaN n'est pas du JSON valide (doit être null).
    if "NaN" in texte_brut:
        erreurs.append("Le fichier contient des NaN (JSON invalide)")

    # Géométries
    if gdf.geometry.is_empty.any() or gdf.geometry.isna().any():
        erreurs.append("Géométries vides ou absentes")
    if not gdf.geometry.is_valid.all():
        erreurs.append(
            f"{(~gdf.geometry.is_valid).sum()} géométries invalides"
        )
    types = set(gdf.geom_type)
    if not types <= {"LineString", "MultiLineString"}:
        erreurs.append(f"Types de géométrie inattendus : {types}")

    # Emprise : tout doit tomber dans l'Ille-et-Vilaine.
    lon_min, lat_min, lon_max, lat_max = gdf.total_bounds
    e = EMPRISE_35
    if (
        lon_min < e["lon_min"]
        or lon_max > e["lon_max"]
        or lat_min < e["lat_min"]
        or lat_max > e["lat_max"]
    ):
        erreurs.append(
            f"Emprise hors Ille-et-Vilaine : {gdf.total_bounds.round(3).tolist()}"
        )

    # Champs obligatoires
    for champ in CHAMPS_OBLIGATOIRES:
        nb_vides = gdf[champ].isna().sum()
        if nb_vides:
            erreurs.append(
                f"Champ obligatoire '{champ}' vide sur {nb_vides} tronçons"
            )

    # Cohérence des valeurs
    if (gdf["tmja"] > TMJA_MAX_PLAUSIBLE).any():
        erreurs.append("TMJA implausible (> 200 000 véh/j)")
    if ((gdf["pct_pl"] < 0) | (gdf["pct_pl"] > 100)).any():
        erreurs.append("Pourcentage de poids lourds hors [0, 100]")

    # Limites connues : signalées mais non bloquantes.
    if gdf["id"].duplicated().any():
        avertissements.append(
            f"{gdf['id'].duplicated().sum()} identifiants en double"
        )
    nb_sans_tmja = gdf["tmja"].isna().sum()
    if nb_sans_tmja:
        avertissements.append(f"{nb_sans_tmja} tronçons sans TMJA (null)")
    if (gdf["annee_dernier_comptage"] > gdf["annee_reference"]).any():
        avertissements.append(
            "Année de comptage postérieure à l'année de référence"
        )

    return erreurs, avertissements


def resumer(gdf: gpd.GeoDataFrame) -> dict:
    """Calcule les indicateurs clés du livrable (repris dans le README).

    Args:
        gdf: le livrable chargé en GeoDataFrame.

    Returns:
        Un dictionnaire d'indicateurs sérialisable en JSON.
    """
    mesure_annee_ref = gdf["annee_dernier_comptage"] == gdf["annee_reference"]
    return {
        "nb_troncons": len(gdf),
        "longueur_totale_km": round(float(gdf["longueur_km"].sum()), 1),
        "km_par_type_route": gdf.groupby("type_route")["longueur_km"]
        .sum()
        .round(1)
        .to_dict(),
        "tmja_median": float(gdf["tmja"].median()),
        "tmja_max": int(gdf["tmja"].max()),
        "pct_troncons_comptes_annee_reference": round(
            100 * float(mesure_annee_ref.mean()), 1
        ),
        "annees_dernier_comptage": {
            str(k): int(v)
            for k, v in gdf["annee_dernier_comptage"]
            .value_counts()
            .sort_index()
            .items()
        },
    }


def main() -> None:
    """Point d'entrée : valide le livrable, écrit le rapport, renvoie le statut."""
    log.info("Validation de %s", LIVRABLE)
    texte = LIVRABLE.read_text(encoding="utf-8")
    gdf = gpd.read_file(LIVRABLE)

    erreurs, avertissements = controler(gdf, texte)
    resume = resumer(gdf)

    rapport = {
        "conforme": not erreurs,
        "erreurs": erreurs,
        "avertissements": avertissements,
        "resume": resume,
    }
    RAPPORT.write_text(
        json.dumps(rapport, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    for a in avertissements:
        log.warning(a)
    for err in erreurs:
        log.error(err)
    log.info("Résumé : %s", json.dumps(resume, ensure_ascii=False))

    if erreurs:
        log.error("Livrable NON CONFORME (%d erreurs)", len(erreurs))
        sys.exit(1)  # code de sortie != 0 : un pipeline automatisé s'arrête
    log.info("Livrable CONFORME")


if __name__ == "__main__":
    main()
