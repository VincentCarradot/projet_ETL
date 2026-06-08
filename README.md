# Movie Data Integration Pipeline

> Projet ETL d'integration de donnees cinematographiques issues d'IMDb, TMDb et Wikidata, orchestre avec Apache NiFi.

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Apache NiFi](https://img.shields.io/badge/Apache%20NiFi-2.6.0-728E9B)](https://nifi.apache.org/)
[![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![Data](https://img.shields.io/badge/films-10%20000-D9A441)](#resultats)

Ce projet construit un pipeline complet de collecte, traduction, resolution
d'identite et fusion de donnees sur les films. Il combine trois sources
heterogenes :

- **IMDb Datasets** : donnees structurees de reference au format TSV compresse.
- **TMDb API** : metadonnees collectees en JSON via une API REST.
- **Wikidata SPARQL** : donnees semantiques interrogees par identifiant IMDb.

Le resultat final est un jeu unifie de **10 000 films**, disponible en CSV,
JSON et XML, avec conservation de la provenance des valeurs.

## Architecture

```mermaid
flowchart LR
    A[IMDb TSV.GZ] --> D[Phase I<br/>Collecte et traduction]
    B[TMDb REST API] --> D
    C[Wikidata SPARQL] --> D
    D --> E[Sources alignees<br/>XML]
    E --> F[Phase II<br/>Resolution d'identite]
    F --> G[10 000 clusters]
    G --> H[Phase III<br/>Fusion et provenance]
    H --> I[CSV]
    H --> J[JSON]
    H --> K[XML]

    N[Apache NiFi + Docker] -. orchestre .-> D
    N -. orchestre .-> F
    N -. orchestre .-> H
```

### Les trois phases

| Phase | Objectif | Sorties principales |
| --- | --- | --- |
| I - Traduction | Collecter, filtrer, profiler et aligner les trois sources | XML conformes au schema integre |
| II - Identite | Detecter les enregistrements qui representent le meme film | Paires candidates, metriques et clusters |
| III - Fusion | Resoudre les conflits et enrichir chaque entite | Jeu final CSV, JSON et XML avec provenance |

## Resultats

| Indicateur | Valeur |
| --- | ---: |
| Films IMDb conserves | 10 000 |
| Films TMDb collectes | 943 |
| Films Wikidata collectes | 4 028 |
| Entites presentes dans au moins deux sources | 4 195 |
| Entites presentes dans les trois sources | 776 |
| Clusters d'identite produits | 10 000 |
| Entites finales apres fusion | 10 000 |

La fusion apporte notamment :

- **41,44 %** de couverture pour les dates de sortie, contre 0 % dans la
  source IMDb preparee ;
- **41,55 %** de couverture pour les pays de production ;
- **94,17 %** de couverture pour la duree ;
- **94,98 %** de couverture pour les acteurs ;
- **93,87 %** de couverture pour les genres.

Pour la resolution d'identite, l'identifiant IMDb commun sert de cle forte.
Parmi les methodes sans identifiant, le matcher `titre + annee` obtient le
meilleur F1 automatique avec **0,6684**.

## Technologies

- Python 3.11+ et bibliotheque standard
- Apache NiFi 2.6.0
- Docker et Docker Compose
- API REST TMDb
- SPARQL et Wikidata Query Service
- CSV, JSON et XML
- HTML, CSS et JavaScript pour la presentation

## Demarrage rapide

### Prerequis

- [Python 3.11+](https://www.python.org/downloads/)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/)
- une [cle API TMDb](https://www.themoviedb.org/settings/api)

Le projet ne necessite aucune dependance Python externe.

### 1. Configurer TMDb

Creer un fichier `.env` a partir de l'exemple :

```powershell
Copy-Item .env.example .env
```

Puis remplacer la valeur d'exemple par votre cle. Les scripts lisent la
variable d'environnement, il faut donc la charger avant la collecte :

```powershell
$env:TMDB_API_KEY="votre_cle_tmdb"
```

Sous Bash :

```bash
export TMDB_API_KEY="votre_cle_tmdb"
```

Ne jamais publier le fichier `.env` ni une cle API reelle.

### 2. Telecharger et preparer IMDb

```powershell
python scripts/download_imdb.py
python scripts/build_imdb_source.py --start-year 1980 --end-year 2025 --limit 10000
```

Filtre applique :

- `titleType = movie`
- `isAdult = 0`
- `startYear` compris entre 1980 et 2025

Le telechargement IMDb represente environ **1,3 Go**. Les donnees brutes et
les sorties generees sont ignorees par Git.

### 3. Collecter TMDb et Wikidata

```powershell
python scripts/fetch_tmdb_source.py --limit 10000 --sleep 0.25
python scripts/fetch_wikidata_source.py --limit 10000 --batch-size 100
python scripts/profile_sources.py
```

Les fichiers propres sont generes dans `data/sources/`.

### 4. Lancer Apache NiFi

```powershell
docker compose up -d --build
```

Ouvrir [https://localhost:8443/nifi](https://localhost:8443/nifi).

| Parametre local | Valeur |
| --- | --- |
| Utilisateur | `admin` |
| Mot de passe | `ProjetNiFi2026!` |

Le certificat HTTPS est auto-signe : un avertissement du navigateur est
normal en environnement local. Ces identifiants sont uniquement prevus pour
la demonstration et doivent etre modifies pour tout autre deploiement.

Creer automatiquement les trois process groups :

```powershell
python scripts/setup_nifi_phase1_flow.py
python scripts/setup_nifi_phases23_flow.py
```

Les groupes crees sont :

```text
Phase I   - Traduction sources films vers XML
Phase II  - Resolution identite films
Phase III - Fusion donnees films
```

Pour arreter NiFi :

```powershell
docker compose down
```

### 5. Executer le pipeline hors NiFi

Les transformations peuvent aussi etre reproduites directement en Python.

Phase I :

```powershell
python scripts/nifi_convert_to_xml.py --source imdb --input data/sources/source_imdb.csv --output data/nifi_xml/source_imdb.xml
python scripts/nifi_convert_to_xml.py --source tmdb --input data/sources/source_tmdb.json --output data/nifi_xml/source_tmdb.xml
python scripts/nifi_convert_to_xml.py --source wikidata --input data/sources/source_wikidata.json --output data/nifi_xml/source_wikidata.xml
```

Phase II :

```powershell
python scripts/resolve_identity.py
python scripts/create_labeling_sample.py
```

Phase III :

```powershell
python scripts/fuse_movies.py
python scripts/create_fusion_evaluation_sample.py
```

## Strategies d'integration

### Resolution d'identite

Quatre matchers sont compares :

| Methode | Principe | F1 automatique |
| --- | --- | ---: |
| Exact IMDb | Egalite de l'identifiant commun | 1,0000 |
| Titre + annee | Similarite du titre et annee identique | 0,6684 |
| Similarite riche | Titre, annee, duree, realisateurs et acteurs | 0,6430 |
| Titre + annee + duree | Regles combinees | 0,6081 |

Le score parfait de la methode `Exact IMDb` est attendu : le meme identifiant
sert a construire le *silver standard*. Il ne constitue pas une validation
humaine independante.

### Fusion des attributs

| Attributs | Strategie |
| --- | --- |
| Titres | Priorite IMDb, puis TMDb, puis Wikidata |
| Annee et date | Vote majoritaire puis priorite de source |
| Duree | Mediane des valeurs disponibles |
| Genres, personnes et pays | Union avec suppression des doublons |
| Notes IMDb | Conservation de la valeur IMDb |
| Budget, recettes, popularite et resume | Conservation de la valeur TMDb |
| Identifiants | Conservation des identifiants des trois sources |

La sortie JSON associe chaque attribut fusionne a sa provenance.

## Structure du depot

```text
.
|-- docker/                 # Image NiFi avec Python
|-- docs/                   # Rapport, resumes et schema integre
|-- nifi/                   # Documentation des process groups
|-- presentation/           # Soutenance HTML interactive
|-- scripts/                # Collecte, matching, fusion et evaluation
|-- docker-compose.yml
|-- requirements.txt
`-- README.md
```

Le dossier `data/` est cree et alimente lors de l'execution. Il n'est pas
versionne afin d'eviter de publier les datasets IMDb et les artefacts lourds.

## Documentation

- [Rapport final complet](docs/rapport_final_complet.md)
- [Schema integre et mapping](docs/schema_integre.md)
- [Resume de la Phase I](docs/resume_phase1_final.md)
- [Resume de la Phase II](docs/resume_phase2_final.md)
- [Resume de la Phase III](docs/resume_phase3_final.md)
- [Conception du flow NiFi Phase I](nifi/phase1_flow_design.md)
- [Conception du flow NiFi Phase II](nifi/phase2_flow_design.md)
- [Conception du flow NiFi Phase III](nifi/phase3_flow_design.md)

## Presentation de soutenance

Une presentation HTML de 11 diapositives est incluse :

```powershell
.\presentation\start-presentation.ps1
```

Elle propose une navigation clavier, un mode plein ecran, des notes orateur
et une mise en page responsive. Voir le
[guide de la presentation](presentation/README.md).

## Evaluation manuelle

Deux echantillons sont fournis par les scripts pour completer l'evaluation :

```powershell
python scripts/evaluate_manual_identity.py
python scripts/evaluate_manual_fusion.py
```

- `manual_label_sample.csv` contient 600 paires pour valider le matching.
- `manual_fusion_evaluation.csv` contient 80 controles de valeurs fusionnees.

Les precisions humaines ne sont volontairement pas annoncees tant que ces
echantillons ne sont pas annotes.

## Sources

- [IMDb Non-Commercial Datasets](https://datasets.imdbws.com/)
- [TMDb API Documentation](https://developer.themoviedb.org/)
- [Wikidata Query Service](https://query.wikidata.org/)
- [Apache NiFi](https://nifi.apache.org/)

Les donnees restent soumises aux conditions d'utilisation de leurs
fournisseurs respectifs. Ce projet est realise dans un cadre pedagogique.
