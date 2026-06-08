# Schema integre propose - Films

Entite centrale : `movie`

## Attributs cibles

| Attribut | Type | Description | Sources |
| --- | --- | --- | --- |
| `source_id` | string | Identifiant local de l'enregistrement source | IMDb, TMDb, Wikidata |
| `imdb_id` | string | Identifiant IMDb, cle de recouvrement principale | IMDb, TMDb, Wikidata |
| `tmdb_id` | string | Identifiant TMDb | TMDb |
| `wikidata_id` | string | Identifiant Wikidata | Wikidata |
| `title` | string | Titre principal | IMDb, TMDb, Wikidata |
| `original_title` | string | Titre original | IMDb, TMDb |
| `year` | integer | Annee de sortie | IMDb, TMDb, Wikidata |
| `release_date` | date | Date de sortie complete | TMDb, Wikidata |
| `runtime_minutes` | integer | Duree en minutes | IMDb, TMDb, Wikidata |
| `genres` | list[string] | Genres du film | IMDb, TMDb, Wikidata |
| `directors` | list[string] | Realisateurs | IMDb, TMDb, Wikidata |
| `writers` | list[string] | Scenaristes | IMDb |
| `actors` | list[string] | Acteurs principaux | IMDb, TMDb, Wikidata |
| `production_countries` | list[string] | Pays de production | TMDb, Wikidata |
| `average_rating` | float | Note IMDb | IMDb |
| `num_votes` | integer | Nombre de votes IMDb | IMDb |
| `vote_average` | float | Note TMDb | TMDb |
| `vote_count` | integer | Nombre de votes TMDb | TMDb |
| `budget` | integer | Budget | TMDb |
| `revenue` | integer | Recettes | TMDb |
| `popularity` | float | Popularite TMDb | TMDb |
| `overview` | string | Resume | TMDb |

## Attributs utiles pour la resolution d'identite

- Identifiant fort : `imdb_id`.
- Identifiants secondaires : `tmdb_id`, `wikidata_id`.
- Attributs de verification : `title`, `original_title`, `year`, `release_date`, `runtime_minutes`, `directors`, `actors`.

## Attributs communs a au moins deux sources

- `imdb_id` : IMDb, TMDb, Wikidata.
- `title` : IMDb, TMDb, Wikidata.
- `year` : IMDb, TMDb, Wikidata.
- `runtime_minutes` : IMDb, TMDb, Wikidata.
- `genres` : IMDb, TMDb, Wikidata.
- `directors` : IMDb, TMDb, Wikidata.
- `actors` : IMDb, TMDb, Wikidata.
- `release_date` : TMDb, Wikidata.
- `production_countries` : TMDb, Wikidata.

## Strategie de fusion initiale

- `title` : preferer IMDb pour le titre normalise, garder TMDb/Wikidata comme alternatives si IMDb est manquant.
- `release_date` : preferer TMDb, puis Wikidata.
- `year` : vote majoritaire entre les sources, ou valeur derivee de `release_date`.
- `runtime_minutes` : vote si accord, sinon mediane ou priorite IMDb/TMDb.
- `genres`, `actors`, `directors`, `production_countries` : union avec conservation de la provenance.
- `budget`, `revenue`, `overview`, `popularity` : TMDb uniquement.

