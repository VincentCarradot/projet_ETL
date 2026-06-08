# Resume de Projet - Phase I

## 1. Cas d'usage

Le projet porte sur l'integration de donnees de films provenant de trois sources heterogenes :

- IMDb datasets : source principale structuree, fournie sous forme de fichiers TSV compresses.
- TMDb API : source JSON collectee via API REST a partir des identifiants IMDb.
- Wikidata SPARQL : source semantique interrogee via la propriete IMDb ID `P345`.

L'objectif est de construire un jeu de donnees integre de films contenant les titres, dates de sortie, durees, genres, realisateurs, acteurs, pays de production, notes et metadonnees economiques lorsque celles-ci sont disponibles.

Le choix des films est adapte aux exigences du projet, car les entites sont identifiables par plusieurs attributs (`title`, `year`, `runtime_minutes`, `directors`) et par un identifiant commun fort (`imdb_id`). Les sources partagent aussi plusieurs attributs, dont des attributs de type liste comme `actors`, `directors` et `genres`.

## 2. Collecte et selection des donnees

La source IMDb a ete filtree avec les criteres suivants :

- `titleType = movie`
- `isAdult = 0`
- `startYear` entre 1980 et 2025

Les fichiers IMDb utilises sont :

- `title.basics.tsv.gz`
- `title.ratings.tsv.gz`
- `title.crew.tsv.gz`
- `title.principals.tsv.gz`
- `name.basics.tsv.gz`

TMDb a ete collecte avec l'endpoint `/find/{imdb_id}` puis enrichi avec les details du film et les credits. Wikidata a ete collecte avec une requete SPARQL utilisant la propriete `wdt:P345`, qui correspond a l'identifiant IMDb.

Les fichiers sources propres produits sont :

- `data/sources/source_imdb.csv`
- `data/sources/source_tmdb.json`
- `data/sources/source_wikidata.json`

## 3. Tableau 1 - Jeux de donnees

| Jeu de donnees | Source | Format | # Entites | # Attributs | Attributs cles (*VM) |
| --- | --- | --- | ---: | ---: | --- |
| IMDb | https://datasets.imdbws.com | TSV.GZ -> CSV | 10 000 | 12 | imdb_id, title, year, runtime_minutes(*VM 6.2%), directors(*VM 0.4%), actors(*VM 5.4%) |
| TMDb | https://developer.themoviedb.org/reference/find-by-id | API JSON | 943 | 18 | imdb_id, tmdb_id, title, release_date(*VM 0.6%), budget(*VM 91.4%), revenue(*VM 90.2%) |
| Wikidata | https://query.wikidata.org/sparql | SPARQL JSON -> XML | 4 028 | 12 | imdb_id, wikidata_id, title, release_date(*VM 1.3%), directors(*VM 2.5%), actors(*VM 16.5%) |

## 4. Profil de base des sources

IMDb est la source la plus dense pour les attributs d'identification. Les champs `title`, `original_title`, `year` et `imdb_id` sont complets. Les valeurs manquantes concernent surtout les notes (`average_rating`, `num_votes`) et les listes de personnes pour une partie limitee des films.

TMDb apporte des attributs absents d'IMDb, comme `budget`, `revenue`, `popularity`, `overview`, `tmdb_id` et `production_countries`. Les champs `budget` et `revenue` sont souvent egaux a 0 dans l'API ; ils sont donc consideres comme valeurs manquantes dans le profilage.

Wikidata complete les donnees avec un identifiant semantique (`wikidata_id`), une URI RDF, des pays de production, des genres et des listes d'acteurs/realisateurs. La couverture est bonne pour les identifiants et les titres, mais plus variable pour la duree et les acteurs.

## 5. Schema integre

L'entite centrale du schema cible est `movie`.

Attributs principaux :

- Identifiants : `source_id`, `imdb_id`, `tmdb_id`, `wikidata_id`
- Titres : `title`, `original_title`
- Dates et duree : `year`, `release_date`, `runtime_minutes`
- Listes : `genres`, `directors`, `writers`, `actors`, `production_countries`
- Notes : `average_rating`, `num_votes`, `vote_average`, `vote_count`
- Donnees TMDb : `budget`, `revenue`, `popularity`, `overview`

Le schema detaille et le mapping sont documentes dans `docs/schema_integre.md`.

## 6. Tableau 2 - Intersection avec le schema integre

| Attribut | Type | Jeux de donnees contenant cet attribut |
| --- | --- | --- |
| `source_id` | string | IMDb, TMDb, Wikidata |
| `imdb_id` | string | IMDb, TMDb, Wikidata |
| `tmdb_id` | string | TMDb |
| `wikidata_id` | string | Wikidata |
| `title` | string | IMDb, TMDb, Wikidata |
| `original_title` | string | IMDb, TMDb |
| `year` | integer | IMDb, TMDb, Wikidata |
| `release_date` | date | TMDb, Wikidata |
| `runtime_minutes` | integer | IMDb, TMDb, Wikidata |
| `genres` | list[string] | IMDb, TMDb, Wikidata |
| `directors` | list[string] | IMDb, TMDb, Wikidata |
| `writers` | list[string] | IMDb |
| `actors` | list[string] | IMDb, TMDb, Wikidata |
| `production_countries` | list[string] | TMDb, Wikidata |
| `average_rating` | float | IMDb |
| `num_votes` | integer | IMDb |
| `vote_average` | float | TMDb |
| `vote_count` | integer | TMDb |
| `budget` | integer | TMDb |
| `revenue` | integer | TMDb |
| `popularity` | float | TMDb |
| `overview` | string | TMDb |

Ce schema respecte les contraintes du projet :

- Plus de 8 attributs dans le schema integre.
- Plus de 5 attributs communs a au moins deux jeux de donnees.
- Plusieurs attributs presents dans les trois sources : `imdb_id`, `title`, `year`, `runtime_minutes`, `genres`, `directors`, `actors`.
- Plusieurs attributs de type liste : `genres`, `directors`, `writers`, `actors`, `production_countries`.

## 7. Traduction des donnees avec NiFi

La traduction Phase I est realisee avec Apache NiFi dans un process group nomme :

```text
Phase I - Traduction sources films vers XML
```

Ce process group contient trois sous-groupes :

- `IMDb CSV to XML`
- `TMDb JSON to XML`
- `Wikidata JSON to XML`

Chaque sous-groupe suit la chaine de processeurs :

```text
GetFile -> UpdateAttribute -> ExecuteStreamCommand -> PutFile
```

Role des processeurs :

- `GetFile` lit le fichier source propre depuis `data/sources/`.
- `UpdateAttribute` ajoute les attributs de provenance et le nom du fichier XML cible.
- `ExecuteStreamCommand` appelle `scripts/nifi_convert_to_xml.py` pour transformer le contenu en XML conforme au schema integre.
- `PutFile` ecrit le resultat dans `data/nifi_xml/`.

Les sorties NiFi produites sont :

- `data/nifi_xml/source_imdb.xml` : 10 000 films
- `data/nifi_xml/source_tmdb.xml` : 943 films
- `data/nifi_xml/source_wikidata.xml` : 4 028 films

Le flow NiFi est documente dans `nifi/phase1_flow_design.md` et peut etre recree automatiquement avec :

```powershell
python scripts/setup_nifi_phase1_flow.py
```

## 8. Justification du recouvrement

Les trois sources exposent l'identifiant IMDb :

- IMDb le fournit comme cle native `tconst`.
- TMDb permet de rechercher un film avec `/find/{imdb_id}`.
- Wikidata expose cet identifiant via la propriete `P345`.

Le recouvrement mesure sur les sources collectees est le suivant :

| Intersection | Nombre d'entites |
| --- | ---: |
| IMDb et TMDb | 943 |
| IMDb et Wikidata | 4 028 |
| TMDb et Wikidata | 776 |
| IMDb, TMDb et Wikidata | 776 |
| Presentes dans au moins deux sources | 4 195 |

La contrainte du projet demandant au moins 1 000 entites presentes dans au moins deux jeux de donnees est donc satisfaite, avec 4 195 entites multi-sources.

## 9. Conclusion Phase I

La Phase I produit trois jeux de donnees propres, un schema integre commun et trois fichiers XML generes par NiFi. Les donnees satisfont les contraintes principales du projet : volume suffisant, recouvrement important entre sources, attributs communs, attributs de type liste et identifiants utilisables pour la resolution d'identite.

Les fichiers XML alignes constituent l'entree de la Phase II, consacree a la resolution d'identite entre les enregistrements de films.

