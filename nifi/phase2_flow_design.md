# Flow NiFi Phase II - Resolution d'identite

## Process group

Nom :

```text
Phase II - Resolution identite films
```

## Chaine de processeurs

```text
Trigger Phase II
  -> Resolve movie identities
  -> Create identity labeling sample
  -> Set Phase II log filename
  -> Write Phase II execution log
```

## Configuration

### Trigger Phase II

- Type : `GenerateFlowFile`
- Run Schedule : `1 day`
- Custom Text : `Phase II execution started`

Utiliser `Run Once` dans NiFi pour une execution manuelle.

### Resolve movie identities

- Type : `ExecuteStreamCommand`
- Command Path : `python3`
- Working Directory : `/opt/nifi/project`
- Command Arguments : `scripts/resolve_identity.py`
- Ignore STDIN : `true`

### Create identity labeling sample

- Type : `ExecuteStreamCommand`
- Command Path : `python3`
- Working Directory : `/opt/nifi/project`
- Command Arguments : `scripts/create_labeling_sample.py`
- Ignore STDIN : `true`

### Set Phase II log filename

- Type : `UpdateAttribute`
- `filename` : `phase2_execution.log`

### Write Phase II execution log

- Type : `PutFile`
- Directory : `/opt/nifi/project/data/nifi_runs`
- Conflict Resolution Strategy : `replace`

## Creation automatique

```powershell
python scripts/setup_nifi_phases23_flow.py
```

