"""Outil d'exploration : affiche la structure d'un fichier géographique.
Usage : python scripts/explorer_source.py <chemin_du_fichier>
"""

import sys

import geopandas as gpd

chemin = sys.argv[1]
gdf = gpd.read_file(chemin)
print(len(gdf), "entités |", gdf.geom_type.unique().tolist(), "|", gdf.crs)
print(gdf.columns.tolist())
print(gdf.head(3))
if gdf.crs is not None:
    km = gdf.to_crs(2154).length.sum() / 1000
    print(f"Longueur totale : {km:.0f} km")
