# Flow NiFi Phase III - Fusion des donnees

## Process group

Nom :

```text
Phase III - Fusion donnees films
```

## Chaine de processeurs

```text
Trigger Phase III
  -> Fuse movie records
  -> Create fusion evaluation sample
  -> Set Phase III log filename
  -> Write Phase III execution log
```

## Configuration

### Trigger Phase III

- Type : `GenerateFlowFile`
- Run Schedule : `1 day`
- Custom Text : `Phase III execution started`

Utiliser `Run Once` dans NiFi pour une execution manuelle.

### Fuse movie records

- Type : `ExecuteStreamCommand`
- Command Path : `python3`
- Working Directory : `/opt/nifi/project`
- Command Arguments : `scripts/fuse_movies.py`
- Ignore STDIN : `true`

### Create fusion evaluation sample

- Type : `ExecuteStreamCommand`
- Command Path : `python3`
- Working Directory : `/opt/nifi/project`
- Command Arguments : `scripts/create_fusion_evaluation_sample.py`
- Ignore STDIN : `true`

### Set Phase III log filename

- Type : `UpdateAttribute`
- `filename` : `phase3_execution.log`

### Write Phase III execution log

- Type : `PutFile`
- Directory : `/opt/nifi/project/data/nifi_runs`
- Conflict Resolution Strategy : `replace`

## Creation automatique

```powershell
python scripts/setup_nifi_phases23_flow.py
```

