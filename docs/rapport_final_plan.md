# Plan de rapport final

## 1. Introduction

- Cas d'usage : integration de donnees de films.
- Objectif : obtenir un jeu unique de films enrichi a partir de IMDb, TMDb et Wikidata.
- Sources : tabulaire compresse, API JSON, SPARQL semantique.

## 2. Phase I - Collecte et traduction

- Decrire les filtres IMDb : `movie`, `isAdult = 0`, `startYear` 1980-2025.
- Presenter le schema integre dans `docs/schema_integre.md`.
- Presenter les trois fichiers sources propres.
- Presenter les XML alignes produits dans `data/xml/`.

## 3. Phase II - Resolution d'identite

- Expliquer que l'identifiant IMDb est present dans les trois sources.
- Definir la verite terrain argent : deux enregistrements sont des matches si leur `imdb_id` est identique.
- Comparer `exact_imdb`, `title_year`, `title_year_runtime` et `rich_similarity`.
- Utiliser les resultats de `data/identity/identity_report.md`.
- Si une annotation manuelle est demandee, utiliser `data/identity/manual_label_sample.csv`.
- Presenter 10 000 clusters au total, dont 4 195 clusters multi-sources.

## 4. Phase III - Fusion

- Decrire les strategies :
- priorite de source pour les textes ;
- vote pour annee/date ;
- mediane pour duree ;
- union pour listes ;
- TMDb pour budget/revenue/popularite.
- Utiliser `data/fusion/fusion_report.md` pour les chiffres de densite.
- Presenter 10 000 entites finales, dont 4 195 enrichies.
- Completer `data/fusion/manual_fusion_evaluation.csv` avant d'annoncer la precision manuelle.

## 5. Conclusion

- Nombre d'entites fusionnees.
- Nombre d'entites ajoutees par rapport a chaque source.
- Gain de densite sur les attributs enrichis.
- Limites : valeurs TMDb manquantes pour budget/revenue, verite terrain principalement fondee sur IMDb ID.
