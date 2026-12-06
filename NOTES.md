# Notes

### Objectif

Produire un fichier GeoJSON décrivant le trafic routier en Ille-et-Vilaine (35),
à partir de données ouvertes, au moyen d'un pipeline reproductible.

### Le livrable : qu'est-ce que je dois rendre exactement ?

- Le fichier GeoJSON (à ne pas déposer sur le dépôt), en WGS 84 (EPSG:4326)
- Le lien du dépôt git
- Un README (fait à la main)

### Les critères : comment je serai évalué, et dans quel ordre de priorité ?

- Qualité du fichier GeoJSON : géométries valides, pas de doublons, valeurs de trafic contrôlées
- Reproductibilité : une seule commande reconstruit le GeoJSON depuis les sources en ligne
- Clarté de la démarche : choix justifiés, schéma documenté
- Quantité de données = km de réseau couverts, mesurés en Lambert-93 (EPSG:2154),
  la projection officielle française en mètres (en EPSG:4326 les longueurs seraient en degrés)

### Ma définition de « trafic » : qu'est-ce que je vais mesurer ?

- Usage visé : aider ChargeViz à choisir où placer de nouvelles bornes
  de recharge.

- Je préfère utiliser le volume moyen TMJA par tronçon de route, + le % de poids lourds si dispo.
  Les données sont plus stables, facilement comparables et couvrent une plus grande étendue de km.

- Pour plus tard : le yield management (prix dynamiques) demanderait
  des profils horaires / temps réel (ex. Rennes Métropole).

### Le périmètre : quelle zone géographique, et quelles routes (nationales, départementales, communales) ?

Tout le département d'Ille-et-Vilaine, je coupe ce qui déborde :

- Départementales : la base, pour les km.
- Nationales et autoroutes (État / DIR Ouest) : peu de km, mais le trafic le plus fort.
  Elles se font vite si la source a le même format TMJA.
- Rennes Métropole : avec 4 h de plus

Hors périmètre : collecte de nouvelles données, estimation du trafic sur les routes
sans comptage, choix effectif des emplacements de bornes.

### Contraintes

- Données ouvertes uniquement, avec leur source et leur date citées.
- Les données brutes (`data/raw/`) et les sorties (`output/`) ne sont pas versionnées :
  le pipeline doit pouvoir les recréer.
- Environnement : Windows, PowerShell, Python dans un environnement virtuel `.venv`.
