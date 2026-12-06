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

## 5. Sources évaluées

| Source                 | Producteur                      | Géométrie              | Trafic ?                  | Décision    | Raison                                                                                                                                                          |
| ---------------------- | ------------------------------- | ---------------------- | ------------------------- | ----------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| PGT réseau primaire 35 | DDTM / DIR Ouest                | lignes (110)           | non                       | écartée     | tronçons de gestion de crise, aucun volume de trafic                                                                                                            |
| TMJA RRN 2024 (RRNc)   | Ministère Transition écologique | lignes (1 100, France) | TMJA + %PL                | écartée     | réseau concédé (péage) seul : 1 091 C / 9 N, 0 tronçon dans le 35                                                                                               |
| TMJA RRN 2019          | Ministère Transition écologique | lignes                 | TMJA + %PL                | écartée     | 82 tronçons / 334 km dans le 35, mais N+A déjà couverts par le CD35 (308 km) avec des données plus récentes (2022 vs 2019) ; 20 tronçons sans TMJA ; CRS absent |
| Trafic routier CD35    | Département d'Ille-et-Vilaine   | lignes (1 022)         | TMJA + PL + %PL + estival | **retenue** | 5 359 km, EPSG:4326, 0 TMJA manquant, mise à jour juin 2025                                                                                                     |

### URLs

- Trafic routier CD35 (GeoJSON) : COLLE_TON_URL
- TMJA RRN 2019 : https://www.data.gouv.fr/api/1/datasets/r/bf95beb9-08e8-4bd1-a734-3d9a66b2caff
- TMJA RRN 2024 : https://www.data.gouv.fr/api/1/datasets/r/f53265c1-d657-42a7-b88a-11d75c088755
- PGT réseau primaire 35 : COLLE_L_URL_STABLE_DE_LA_FICHE

### Constats qualité sur la source retenue (CD35)

- km par type de route : D 5 029 / N 259 / A 49 / C 22.
- `ANNEE_N` = 2022 pour tous les tronçons, mais seuls 290 / 1 022 ont été
  réellement comptés en 2022 (`DERNANCPT`) ; les autres ont un TMJA 2022
  estimé à partir d'un comptage plus ancien (2013 à 2021).
- 1 021 tronçons en « 2 sens additionnés » (identifiant en .3), 1 en .5
  (D137 Rennes – St Malo) : à surveiller.
- Doublon interne possible : C584 « Rennes – St Malo » vs D137.
- Les nationales du CD35 couvrent ~92 % des km du fichier national 2019.
  Complément possible (~26 km) avec dédoublonnage géométrique → avec 4 h de plus.

## 6. Schéma du GeoJSON final

Conventions : EPSG:4326 (obligatoire en GeoJSON), géométries LineString /
MultiLineString, valeur inconnue = null (jamais 0), noms en snake_case.

| Champ                  | Colonne source (CD35)             | Type    | Raison                                         |
| ---------------------- | --------------------------------- | ------- | ---------------------------------------------- |
| id                     | IDENTIFIAN                        | texte   | traçabilité vers la source                     |
| route                  | AXE                               | texte   | D137, N12…                                     |
| type_route             | 1re lettre de AXE                 | texte   | filtrer D / N / A / C                          |
| libelle                | LIBELLE                           | texte   | lisible sur une carte                          |
| commune                | NOM_COM                           | texte   | chercher par ville                             |
| tmja                   | MJATVTCJN                         | entier  | trafic moyen journalier annuel, tous véhicules |
| tmja_pl                | MJAPLTCJN                         | entier  | poids lourds → bornes haute puissance          |
| pct_pl                 | MJAPPLTCJN                        | décimal | part des poids lourds                          |
| tmja_ete               | MJETVTCJN                         | entier  | saisonnalité → yield management                |
| evol_tmja              | EVOL_TMJA                         | décimal | tendance du trafic (emplacement d'avenir)      |
| vitesse_moy            | VITMOYJN                          | décimal | axe rapide → recharge rapide                   |
| annee_reference        | ANNEE_N                           | entier  | année du TMJA (2022)                           |
| annee_dernier_comptage | DERNANCPT                         | entier  | fiabilité : TMJA mesuré ou estimé              |
| type_comptage          | TYPE_CPT                          | texte   | permanent / temporaire                         |
| longueur_km            | calculée (EPSG:2154)              | décimal | critère km couverts                            |
| source                 | fixe « CD35 - trafic_routier_35 » | texte   | traçabilité                                    |
| date_maj_source        | TRModificationDate                | date    | fraîcheur de la donnée                         |

Colonnes écartées : repérage routier (PLO*, ABS*, CUMUL, X*/Y*) remplacé par
la géométrie ; ROUTE (doublon de AXE) ; CODE_DEPT (toujours 35) ;
TRCollNom/SIRET (remplacés par source) ; NB_VH01N\* (non documentés).
