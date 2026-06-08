# Resume de Projet - Phase II

## 1. Objectif

La Phase II vise a identifier les enregistrements IMDb, TMDb et Wikidata qui decrivent le meme film. Les entrees sont les sources nettoyees et alignees lors de la Phase I.

Les trois sources exposent un identifiant IMDb. Cet identifiant constitue une cle forte pour construire une verite terrain argent (`silver standard`) et pour verifier les resultats des methodes de similarite.

## 2. Preparation des donnees

Les attributs utilises pour la resolution d'identite sont :

- `imdb_id`
- `title`
- `original_title`
- `year`
- `runtime_minutes`
- `directors`
- `actors`

Les textes sont normalises en minuscules, les espaces et signes de ponctuation sont uniformises, puis les listes de personnes sont comparees sous forme d'ensembles.

Les paires de sources comparees sont :

- IMDb / TMDb
- IMDb / Wikidata
- TMDb / Wikidata

## 3. Verite terrain et echantillons

Une paire est consideree comme correspondante dans le silver standard lorsque les deux enregistrements possedent le meme `imdb_id`.

Le jeu automatique contient :

| Type de paire | Nombre |
| --- | ---: |
| Paires positives | 5 747 |
| Paires negatives | 5 747 |
| Total | 11 494 |

Un echantillon manuel distinct de 600 paires a egalement ete genere dans `data/identity/manual_label_sample.csv`.

| Partition | Nombre de paires |
| --- | ---: |
| Entrainement | 360 |
| Validation | 120 |
| Test | 120 |

Cet echantillon contient 20% de correspondances selon le silver standard et 80% de non-correspondances, dont des cas difficiles selectionnes selon les scores de similarite. La colonne `manual_label` est reservee a l'annotation humaine.

## 4. Methodes experimentees

### Exact IMDb

Deux enregistrements correspondent lorsque leur `imdb_id` est identique.

### Titre et annee

Une paire est acceptee lorsque la similarite maximale entre les titres est superieure ou egale a 0,92 et que l'annee est identique.

### Titre, annee et duree

Une paire est acceptee lorsque :

- similarite du titre >= 0,88 ;
- difference d'annee <= 1 ;
- difference de duree <= 10 minutes.

### Similarite riche

Le score combine plusieurs mesures :

| Attribut | Mesure | Poids |
| --- | --- | ---: |
| Titres | SequenceMatcher | 0,55 |
| Annee | Ecart temporel | 0,15 |
| Duree | Ecart en minutes | 0,10 |
| Realisateurs | Jaccard | 0,10 |
| Acteurs | Jaccard | 0,10 |

Le seuil de decision utilise est 0,82.

## 5. Resultats

| Matcher | Precision | Rappel | F1 | Taux de reduction |
| --- | ---: | ---: | ---: | ---: |
| Exact IMDb | 1,0000 | 1,0000 | 1,0000 | 0,5000 |
| Titre + annee | 1,0000 | 0,5020 | 0,6684 | 0,7490 |
| Titre + annee + duree | 1,0000 | 0,4369 | 0,6081 | 0,7815 |
| Similarite riche | 1,0000 | 0,4738 | 0,6430 | 0,7631 |

Ces mesures sont calculees sur le jeu de paires equilibre construit automatiquement. Le score parfait de `exact_imdb` est attendu, car le meme identifiant sert a definir le silver standard. Il ne doit donc pas etre presente comme une validation humaine independante.

La methode titre + annee obtient le meilleur F1 parmi les methodes sans identifiant fort. Sa precision elevee limite les faux positifs, mais son rappel montre que les variations de titres entre langues restent une difficulte importante.

## 6. Clustering retenu

La strategie finale utilise `imdb_id` pour former les clusters transitifs :

| Type de cluster | Nombre |
| --- | ---: |
| Clusters au total | 10 000 |
| Clusters avec une seule source | 5 805 |
| Clusters avec deux sources | 3 419 |
| Clusters avec trois sources | 776 |
| Clusters multi-sources | 4 195 |

Les clusters sont enregistres dans `data/identity/clusters.json`.

## 7. Orchestration avec NiFi

Le process group NiFi est nomme :

```text
Phase II - Resolution identite films
```

Il contient la chaine suivante :

```text
GenerateFlowFile
  -> ExecuteStreamCommand: resolve_identity.py
  -> ExecuteStreamCommand: create_labeling_sample.py
  -> UpdateAttribute
  -> PutFile
```

NiFi regenere les paires candidates, les metriques, les clusters et l'echantillon manuel. Le journal d'execution est ecrit dans `data/nifi_runs/phase2_execution.log`.

Le flow a ete execute avec succes le 8 juin 2026. Tous les processeurs sont valides.

## 8. Evaluation manuelle

Pour completer la validation independante :

1. Ouvrir `data/identity/manual_label_sample.csv`.
2. Remplir `manual_label` avec `true` ou `false`.
3. Lancer :

```powershell
python scripts/evaluate_manual_identity.py
```

Le script calcule la precision, le rappel et le F1 du matcher riche sur les annotations humaines.

## 9. Conclusion

La Phase II produit 10 000 clusters d'identite, dont 4 195 relient au moins deux sources. La cle IMDb est retenue pour la fusion finale en raison de sa disponibilite dans les trois jeux de donnees. Les methodes sans identifiant fort constituent des alternatives experimentales et mettent en evidence l'impact des titres multilingues et des valeurs manquantes.

