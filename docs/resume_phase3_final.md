# Resume de Projet - Phase III

## 1. Objectif

La Phase III fusionne les enregistrements regroupes lors de la resolution d'identite. Chaque film doit etre represente par un seul enregistrement, avec des valeurs coherentes et une provenance identifiable.

L'entree principale est `data/identity/clusters.json`. Les valeurs originales sont relues dans les trois sources afin d'appliquer une strategie adaptee a chaque attribut.

## 2. Strategies de resolution des conflits

| Attributs | Strategie |
| --- | --- |
| `title`, `original_title` | Priorite IMDb, puis TMDb, puis Wikidata |
| `overview` | TMDb |
| `year`, `release_date` | Vote majoritaire, puis priorite TMDb/IMDb/Wikidata |
| `runtime_minutes` | Mediane des valeurs non nulles |
| `genres`, `directors`, `writers`, `actors`, `production_countries` | Union des listes avec suppression des doublons |
| `average_rating`, `num_votes` | IMDb |
| `vote_average`, `vote_count`, `budget`, `revenue`, `popularity` | TMDb |
| Identifiants | Conservation de `imdb_id`, `tmdb_id` et `wikidata_id` |

Chaque attribut fusionne conserve aussi sa provenance dans la sortie JSON.

## 3. Resultat de la fusion

| Indicateur | Valeur |
| --- | ---: |
| Entites finales | 10 000 |
| Entites issues d'une seule source | 5 805 |
| Entites fusionnees depuis deux sources | 3 419 |
| Entites fusionnees depuis trois sources | 776 |
| Entites enrichies par au moins une source externe | 4 195 |

Les sorties sont :

- `data/fusion/fused_movies.csv`
- `data/fusion/fused_movies.json`
- `data/fusion/fused_movies.xml`
- `data/fusion/fusion_report.md`

## 4. Densite du jeu final

| Attribut | Densite finale |
| --- | ---: |
| Titre | 100,00% |
| Annee | 100,00% |
| Date de sortie | 41,44% |
| Duree | 94,17% |
| Genres | 93,87% |
| Realisateurs | 99,60% |
| Acteurs | 94,98% |
| Pays de production | 41,55% |
| Note IMDb | 91,27% |
| Note TMDb | 9,43% |
| Budget | 0,81% |
| Recettes | 0,92% |
| Resume | 3,54% |

## 5. Gain de densite par rapport a IMDb

IMDb est utilise comme jeu de reference, car il contient les 10 000 films de base.

| Attribut | IMDb | Apres fusion | Gain |
| --- | ---: | ---: | ---: |
| Date de sortie | 0,00% | 41,44% | +41,44 points |
| Duree | 93,75% | 94,17% | +0,42 point |
| Genres | 93,20% | 93,87% | +0,67 point |
| Realisateurs | 99,59% | 99,60% | +0,01 point |
| Acteurs | 94,63% | 94,98% | +0,35 point |
| Pays de production | 0,00% | 41,55% | +41,55 points |
| Note TMDb | 0,00% | 9,43% | +9,43 points |
| Budget | 0,00% | 0,81% | +0,81 point |
| Recettes | 0,00% | 0,92% | +0,92 point |
| Resume | 0,00% | 3,54% | +3,54 points |

Les gains les plus importants concernent les dates de sortie et les pays de production. Les budgets et recettes restent peu denses, car TMDb ne renseigne ces valeurs que pour une minorite des films collectes.

## 6. Orchestration avec NiFi

Le process group NiFi est nomme :

```text
Phase III - Fusion donnees films
```

Il contient la chaine :

```text
GenerateFlowFile
  -> ExecuteStreamCommand: fuse_movies.py
  -> ExecuteStreamCommand: create_fusion_evaluation_sample.py
  -> UpdateAttribute
  -> PutFile
```

NiFi regenere les trois formats du jeu fusionne et l'echantillon d'evaluation. Le journal est ecrit dans `data/nifi_runs/phase3_execution.log`.

Le flow a ete execute avec succes le 8 juin 2026. Tous les processeurs sont valides.

## 7. Evaluation de la qualite

Le fichier `data/fusion/manual_fusion_evaluation.csv` contient :

- 20 entites, soit plus que le minimum de 15 ;
- 4 attributs par entite : titre, annee, duree et realisateurs ;
- 80 controles au total ;
- une URL IMDb externe pour chaque film.

Pour terminer l'evaluation :

1. Verifier chaque valeur fusionnee avec la source externe.
2. Completer `expected_value` et `is_correct`.
3. Lancer :

```powershell
python scripts/evaluate_manual_fusion.py
```

Le script calcule la precision par attribut et la precision globale. Tant que les colonnes manuelles ne sont pas completees, aucune precision humaine ne doit etre annoncee.

## 8. Limites

- Le recouvrement TMDb est limite au premier lot de 1 000 identifiants IMDb.
- Les valeurs de budget et de recettes sont tres souvent absentes ou egales a zero.
- L'union des listes peut conserver des variantes de noms, par exemple deux graphies d'un meme realisateur.
- Les genres proviennent de taxonomies differentes et ne sont pas encore regroupes dans une taxonomie unique.

## 9. Conclusion

La fusion conserve les 10 000 films IMDb et enrichit 4 195 entites avec TMDb et/ou Wikidata. Elle augmente fortement la densite des dates de sortie et des pays de production, tout en ajoutant des identifiants, notes, resumes et informations economiques. Le jeu final est disponible en CSV, JSON et XML avec provenance.

