# NiFi - Phase I

Ce dossier documente le flow NiFi attendu pour la Phase I : traduire les trois sources propres vers le schema XML integre.

NiFi peut etre lance avec Docker depuis la racine du projet :

```powershell
docker compose up -d --build
```

Interface :

- URL : https://localhost:8443/nifi
- Identifiant : `admin`
- Mot de passe : `ProjetNiFi2026!`

## Objectif du flow

Entrées :

- `data/sources/source_imdb.csv`
- `data/sources/source_tmdb.json`
- `data/sources/source_wikidata.json`

Sorties NiFi :

- `data/nifi_xml/source_imdb.xml`
- `data/nifi_xml/source_tmdb.xml`
- `data/nifi_xml/source_wikidata.xml`

## Process Group

Nom conseille : `Phase I - Traduction sources films vers XML`

Le process group contient trois branches, une par source :

- `IMDb CSV to XML`
- `TMDb JSON to XML`
- `Wikidata JSON to XML`

Tu peux creer automatiquement cette structure avec :

```powershell
python scripts/setup_nifi_phase1_flow.py
```

Chaque branche applique le meme motif :

```text
GetFile -> UpdateAttribute -> ExecuteStreamCommand -> PutFile
```

Le processeur `ExecuteStreamCommand` lance `scripts/nifi_convert_to_xml.py`. NiFi orchestre donc la lecture, la transformation et l'ecriture des fichiers XML.

## Pourquoi ExecuteStreamCommand ?

Les sources contiennent des champs liste (`actors`, `directors`, `genres`, `production_countries`).
Un simple `ConvertRecord` CSV/JSON vers XML produirait souvent des chaines plates, par exemple `actor1|actor2`.
Le script appele par NiFi transforme ces listes en elements XML imbriques, ce qui correspond mieux au schema integre.

## Commandes de verification hors NiFi

Ces commandes reproduisent exactement la transformation appelee par `ExecuteStreamCommand` :

```powershell
python scripts/nifi_convert_to_xml.py --source imdb --input data/sources/source_imdb.csv --output data/nifi_xml/source_imdb.xml
python scripts/nifi_convert_to_xml.py --source tmdb --input data/sources/source_tmdb.json --output data/nifi_xml/source_tmdb.xml
python scripts/nifi_convert_to_xml.py --source wikidata --input data/sources/source_wikidata.json --output data/nifi_xml/source_wikidata.xml
```

Dans NiFi, ces commandes ne sont pas lancees a la main : elles sont configurees dans `ExecuteStreamCommand`.

Dans le conteneur Docker, le chemin projet est `/opt/nifi/project`, comme indique dans `nifi/nifi_parameters.properties`.

## Artefacts

- `phase1_flow_design.md` : configuration detaillee des processeurs.
- `phase2_flow_design.md` : resolution d'identite et creation de l'echantillon manuel.
- `phase3_flow_design.md` : fusion et creation de l'echantillon d'evaluation.
- `nifi_parameters.properties` : valeurs a recopier dans un Parameter Context NiFi.

Les trois process groups peuvent etre crees automatiquement :

```powershell
python scripts/setup_nifi_phase1_flow.py
python scripts/setup_nifi_phases23_flow.py
```
