"""
Point d'entrée unique : exécute tout le pipeline, dans l'ordre.

    1. Téléchargement de la source CD35
    2. Normalisation vers le schéma cible
    3. Export du GeoJSON livrable
    4. Contrôle qualité

Usage (depuis la racine du projet, environnement activé) :
    python run_pipeline.py

S'arrête à la première étape en échec : un livrable n'est jamais produit
à partir d'une étape précédente incomplète.
"""

import subprocess
import sys

# Ordre d'exécution : chaque étape consomme la sortie de la précédente.
ETAPES = [
    "scripts/01_telecharger.py",
    "scripts/02_transformer.py",
    "scripts/03_exporter.py",
    "scripts/04_valider.py",
]


def main() -> None:
    """Exécute chaque étape dans un processus séparé et s'arrête au premier échec."""
    for script in ETAPES:
        print(f"\n=== {script} ===", flush=True)
        # sys.executable : garantit d'utiliser le Python de l'environnement
        # virtuel actif, avec les bonnes versions de librairies.
        resultat = subprocess.run([sys.executable, script])
        if resultat.returncode != 0:
            sys.exit(f"Échec à l'étape {script} : pipeline interrompu.")
    print("\nPipeline terminé : output/trafic_routier_ille_et_vilaine.geojson")


if __name__ == "__main__":
    main()
