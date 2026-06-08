# Flow NiFi Phase I - Detail des processeurs

## Parameter Context

Creer un Parameter Context nomme `movie-etl-phase1` avec les valeurs de `nifi/nifi_parameters.properties`.

## Branche 1 - IMDb CSV to XML

### GetFile

- Processor name : `Get source_imdb.csv`
- Input Directory : `#{project.dir}/data/sources`
- File Filter : `source_imdb.csv`
- Keep Source File : `true`

### UpdateAttribute

- Processor name : `Set IMDb attributes`
- `source.name` : `imdb`
- `output.filename` : `source_imdb.xml`

### ExecuteStreamCommand

- Processor name : `Convert IMDb to integrated XML`
- Command Path : `#{python.command}`
- Command Arguments : `#{converter.script};--source;imdb`
- Working Directory : `#{project.dir}`
- Ignore STDIN : `false`
- Output Destination Attribute : laisser vide pour que stdout devienne le FlowFile de sortie

### PutFile

- Processor name : `Write source_imdb.xml`
- Directory : `#{project.dir}/data/nifi_xml`
- Conflict Resolution Strategy : `replace`
- Filename : `${output.filename}`

## Branche 2 - TMDb JSON to XML

### GetFile

- Processor name : `Get source_tmdb.json`
- Input Directory : `#{project.dir}/data/sources`
- File Filter : `source_tmdb.json`
- Keep Source File : `true`

### UpdateAttribute

- Processor name : `Set TMDb attributes`
- `source.name` : `tmdb`
- `output.filename` : `source_tmdb.xml`

### ExecuteStreamCommand

- Processor name : `Convert TMDb to integrated XML`
- Command Path : `#{python.command}`
- Command Arguments : `#{converter.script};--source;tmdb`
- Working Directory : `#{project.dir}`
- Ignore STDIN : `false`

### PutFile

- Processor name : `Write source_tmdb.xml`
- Directory : `#{project.dir}/data/nifi_xml`
- Conflict Resolution Strategy : `replace`
- Filename : `${output.filename}`

## Branche 3 - Wikidata JSON to XML

### GetFile

- Processor name : `Get source_wikidata.json`
- Input Directory : `#{project.dir}/data/sources`
- File Filter : `source_wikidata.json`
- Keep Source File : `true`

### UpdateAttribute

- Processor name : `Set Wikidata attributes`
- `source.name` : `wikidata`
- `output.filename` : `source_wikidata.xml`

### ExecuteStreamCommand

- Processor name : `Convert Wikidata to integrated XML`
- Command Path : `#{python.command}`
- Command Arguments : `#{converter.script};--source;wikidata`
- Working Directory : `#{project.dir}`
- Ignore STDIN : `false`

### PutFile

- Processor name : `Write source_wikidata.xml`
- Directory : `#{project.dir}/data/nifi_xml`
- Conflict Resolution Strategy : `replace`
- Filename : `${output.filename}`

## Connexions et relations

- `GetFile/success` vers `UpdateAttribute`.
- `UpdateAttribute/success` vers `ExecuteStreamCommand`.
- `ExecuteStreamCommand/output stream` ou `success` vers `PutFile`.
- Les relations `failure` doivent etre connectees vers un funnel `errors` ou terminees explicitement selon la version NiFi.

## Verification attendue

Apres execution du flow, le dossier `data/nifi_xml` doit contenir :

- `source_imdb.xml`
- `source_tmdb.xml`
- `source_wikidata.xml`

Ces fichiers representent la sortie officielle de la Phase I.

