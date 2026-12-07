# Trafic routier en Ille-et-Vilaine

Cas pratique Data Ops du trafic routier en Ill-et-Vilaine

je vous partage à continuation mon travail et raisonnement.

## Résultat

Le fichier recense 1022 tronçons du département 35, pour une longuer totale de 5359 km. Les kilometres par type de route: autoroutes 49, communales 2, départamentales 5 029 et nationales 259
Le trafic moyen journalier annuel médian est de 1601 véhicules par jour, et le maximum est de 110 435 véhicules par jour (rocade de Rennes)

J'ai décider de prendre le TMJA pour mesurer la fréquentation des tronçons du département 35. Il aide à repondre à la question à laquelle cette donnée est destiné, qui, dans le cas de chargeViz, serait : Où installer les prochines bornes de recharge?

## Aperçu des données

- 1 022 tronçons, 5 359 km (94 % de routes départementales).
- Trafic médian : 1 600 véh/jour ; maximum : 110 000 sur la rocade de Rennes (N136).
- Axes les plus chargés : N136 (9 des 10 premiers tronçons) et N12 vers Saint-Brieuc.
- Poids lourds : 8 à 12 % sur ces grands axes.
- Fiabilité : 43 % des tronçons comptés depuis 2020, 56 % entre 2016 et 2019.

## Installation

```
python -m venv .venv
.venv\Scripts\activate   # Windows (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python run_pipeline.py
```

Le fichier GeoJSON est visible dans output/trafic_routier_ille_et_vilaine.geojson. Le rapport de contrôle se trouve dans data/rapport_validation.json.

## Sources

**Retenue : Trafic routier du Département de'Ille-et-Vilaine (data.ill-et-villaine.fr)**

J'ai décidé de garder le fichier du Département, car il possédait les données les plus récentes (2022, contre 2019 pour l'Etat). De plus, les deux fichier avaient 92% de tronçons nationaux en commun: les données du Département couvraient donc déjà largement le réseaux national

**ecartés**

- PGT : Aucun volume de trafic
- TMJA national 2024 : réseaux concédé, 0 tronçon dans le 35 donc aucune information utile
- TMJA national 2019 : déjà couvert à 92% par le fichier du Département

## Hypothèses

- **Définition du trafic :** j'ai décidé de prendre le trafic moyen journalier annuel (TMJA) plutôt que le trafic en temps réel, car il renseigne sur la fréquentation habituelle, le volume habituel du département. C'est aussi plus adapté à l'usage auquel cette donnée est destinée.
- **Usage visé :** le placement de bornes est une des informations que ChargeViz pourrait vendre aux opérateurs de bornes de recharge, et pour laquelle ce choix est utile.
- **Trafic à 0 → null :** un trafic de 0 véhicule par jour sur une route ouverte n'est pas réaliste ; c'est une valeur manquante déguisée. Laissée à 0, elle fausserait les calculs, et un opérateur pourrait croire que la route est vide. Le fichier actuel n'en contient pas : c'est une sécurité pour les futures versions.

## Limites connues

- **Fraîcheur des comptages :** seuls 28,4 % des tronçons ont été réellement comptés en 2022 ; pour les autres, le TMJA est estimé à partir d'un comptage plus ancien (jusqu'à 2013). Pour un opérateur de bornes, le problème serait la fraîcheur de la donnée, car celle-ci pourrait ne plus être d'actualité. Pour qu'il puisse le savoir, j'ai ajouté le champ `annee_dernier_comptage` : l'année où ce tronçon précis a vraiment été compté, différente pour chaque route.
- **URL datée :** dès qu'il y aura une nouvelle version, l'URL de téléchargement, qui est une constante dans le script de téléchargement, ne sera plus valide et le fichier ne se téléchargera plus.
- **Doublon possible :** la D137 et le C584 (même libellé « Rennes – St Malo ») risquent d'être un doublon, et donc de fausser les moyennes.

## Temps passé

100 min

- de temps car j'ai dû comprendre la data routiere

## Avec 4 heures de plus

1. **Profils temporels :** ajouter les moyennes mensuelles prévues dans la documentation du Département, mais absentes du GeoJSON, pour voir quand le trafic monte (utile pour le yield management).
2. **Complément national :** reprendre les ~26 km du fichier national 2019 absents du fichier du Département, avec un dédoublonnage géographique.
3. **Téléchargement plus robuste :** passer par l'API du portail plutôt que par l'URL datée, qui cassera à la prochaine publication.
4. **Rennes Métropole :** ajouter les données urbaines et le temps réel de l'agglomération.
