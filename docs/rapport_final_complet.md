# Rapport final

## Integration de donnees cinematographiques

**Sources : IMDb, TMDb et Wikidata**  
**Outils : Apache NiFi, Docker et Python**  
**Annee universitaire : 2025-2026**  
**Date de redaction : 8 juin 2026**

---

## Resume

Ce projet met en oeuvre un pipeline complet d'integration de donnees applique au domaine cinematographique. Trois sources heterogenes ont ete selectionnees : les jeux de donnees IMDb, l'API REST TMDb et la base semantique Wikidata interrogee avec SPARQL. L'objectif est de produire un jeu de donnees unifie dans lequel chaque film est represente par un seul enregistrement enrichi et tracable.

Le pipeline est organise en trois phases. La premiere phase collecte, filtre, profile et traduit les sources vers un schema XML commun avec Apache NiFi. La deuxieme phase compare plusieurs methodes de resolution d'identite, puis regroupe les enregistrements correspondant au meme film. La troisieme phase fusionne les valeurs en appliquant une strategie adaptee a chaque attribut : priorite de source, vote, mediane ou union de listes.

Le jeu final contient **10 000 films**. Parmi eux, **4 195 films** sont enrichis par au moins une source externe, dont **776 films** presents simultanement dans IMDb, TMDb et Wikidata. La fusion augmente notamment la densite des dates de sortie de **41,44 points** et celle des pays de production de **41,55 points** par rapport a la source IMDb seule.

---

## 1. Introduction

### 1.1 Contexte

Les informations relatives a un meme film sont reparties entre de nombreuses plateformes. Certaines sources sont specialisees dans l'identification et la notation, d'autres dans les informations economiques, et d'autres encore dans les relations semantiques. Ces sources utilisent des formats, des schemas et des vocabulaires differents.

L'integration de ces donnees necessite donc de resoudre plusieurs problemes :

- collecter des donnees issues de formats heterogenes ;
- identifier les attributs equivalents ;
- traduire les sources vers un schema commun ;
- reconnaitre les enregistrements decrivant le meme film ;
- resoudre les conflits entre valeurs ;
- mesurer la qualite et la completude du resultat.

### 1.2 Objectif

L'objectif est de construire un jeu de donnees cinematographiques integre contenant notamment :

- les identifiants IMDb, TMDb et Wikidata ;
- les titres et titres originaux ;
- les annees et dates de sortie ;
- les durees ;
- les genres ;
- les realisateurs, scenaristes et acteurs ;
- les pays de production ;
- les notes et nombres de votes ;
- les budgets, recettes, popularites et resumes lorsque disponibles.

### 1.3 Organisation du pipeline

Le projet suit les trois phases demandees :

1. **Collecte et traduction** : selection, profilage, schema integre et conversion XML avec NiFi.
2. **Resolution d'identite** : comparaison de matchers, evaluation et construction des clusters.
3. **Fusion** : resolution des conflits, conservation de la provenance et mesure de densite.

Apache NiFi orchestre les traitements. Les transformations complexes sont implementees en Python et executees depuis NiFi avec `ExecuteStreamCommand`. L'environnement est deploye avec Docker afin de garantir la reproductibilite.

---

## 2. Architecture technique

### 2.1 Technologies

| Technologie | Role |
| --- | --- |
| Apache NiFi 2.6.0 | Orchestration des trois phases |
| Docker Compose | Deploiement reproductible de NiFi |
| Python 3.11+ | Collecte, transformation, matching, fusion et evaluation |
| API REST TMDb | Collecte JSON |
| SPARQL Wikidata | Collecte de donnees semantiques |
| CSV, JSON et XML | Formats d'entree, intermediaires et de sortie |

### 2.2 Process groups NiFi

Trois process groups ont ete crees :

```text
Phase I   - Traduction sources films vers XML
Phase II  - Resolution identite films
Phase III - Fusion donnees films
```

Les process groups sont recreables avec :

```powershell
python scripts/setup_nifi_phase1_flow.py
python scripts/setup_nifi_phases23_flow.py
```

Les trois groupes ont ete valides et executes dans NiFi. Les journaux des Phases II et III sont disponibles dans `data/nifi_runs/`.

---

## 3. Phase I - Collecte et traduction

### 3.1 Selection des sources

Trois sources complementaires ont ete retenues.

#### IMDb

IMDb constitue la source principale structuree. Les fichiers suivants ont ete utilises :

- `title.basics.tsv.gz`
- `title.ratings.tsv.gz`
- `title.crew.tsv.gz`
- `title.principals.tsv.gz`
- `name.basics.tsv.gz`

Les films ont ete filtres selon les criteres :

- `titleType = movie` ;
- `isAdult = 0` ;
- `startYear` compris entre 1980 et 2025.

#### TMDb

TMDb apporte une collecte API reelle en JSON. Les films sont recherches avec `/find/{imdb_id}`, puis enrichis avec les details et les credits.

#### Wikidata

Wikidata constitue la source semantique. Les films sont recherches avec SPARQL en utilisant la propriete `P345`, correspondant a l'identifiant IMDb.

### 3.2 Description des jeux de donnees

| Source | Format propre | Entites | Attributs | Principales valeurs manquantes |
| --- | --- | ---: | ---: | --- |
| IMDb | CSV | 10 000 | 12 | duree 6,2%, acteurs 5,4%, notes 8,7% |
| TMDb | JSON | 943 | 18 | budget 91,4%, recettes 90,2%, resume 62,5% |
| Wikidata | JSON semantique | 4 028 | 12 | duree 23,3%, acteurs 16,5%, genres 9,1% |

IMDb est la source la plus dense pour l'identification. TMDb apporte des champs exclusifs tels que les budgets, recettes, resumes et popularites. Wikidata apporte des URI, identifiants semantiques et relations complementaires.

### 3.3 Schema integre

L'entite cible est `movie`. Le schema comprend 22 attributs repartis en quatre categories :

| Categorie | Attributs |
| --- | --- |
| Identite | `source_id`, `imdb_id`, `tmdb_id`, `wikidata_id`, `title`, `original_title` |
| Dates et description | `year`, `release_date`, `runtime_minutes`, `overview` |
| Listes | `genres`, `directors`, `writers`, `actors`, `production_countries` |
| Mesures | `average_rating`, `num_votes`, `vote_average`, `vote_count`, `budget`, `revenue`, `popularity` |

Sept attributs sont presents dans les trois sources : `imdb_id`, `title`, `year`, `runtime_minutes`, `genres`, `directors` et `actors`. Le schema contient plusieurs attributs de type liste, conformement aux exigences du projet.

### 3.4 Recouvrement des sources

| Intersection | Entites |
| --- | ---: |
| IMDb et TMDb | 943 |
| IMDb et Wikidata | 4 028 |
| TMDb et Wikidata | 776 |
| IMDb, TMDb et Wikidata | 776 |
| Au moins deux sources | 4 195 |

Le seuil demande de 1 000 entites presentes dans au moins deux jeux de donnees est largement depasse.

### 3.5 Traduction avec NiFi

Le process group Phase I contient trois sous-groupes :

- `IMDb CSV to XML`
- `TMDb JSON to XML`
- `Wikidata JSON to XML`

Chaque branche suit la chaine :

```text
GetFile -> UpdateAttribute -> ExecuteStreamCommand -> PutFile
```

`ExecuteStreamCommand` appelle `scripts/nifi_convert_to_xml.py`. Ce choix permet de transformer correctement les attributs listes en elements XML imbriques.

Les sorties officielles sont :

| Fichier XML | Entites |
| --- | ---: |
| `data/nifi_xml/source_imdb.xml` | 10 000 |
| `data/nifi_xml/source_tmdb.xml` | 943 |
| `data/nifi_xml/source_wikidata.xml` | 4 028 |

### 3.6 Bilan de la Phase I

La Phase I produit trois sources nettoyees, un schema integre et trois fichiers XML alignes. Les exigences de volume, de recouvrement et d'attributs communs sont satisfaites.

---

## 4. Phase II - Resolution d'identite

### 4.1 Objectif

La resolution d'identite determine quels enregistrements IMDb, TMDb et Wikidata representent le meme film. Les attributs utilises sont :

- identifiant IMDb ;
- titre et titre original ;
- annee ;
- duree ;
- realisateurs ;
- acteurs.

### 4.2 Preparation

Les titres sont normalises en minuscules. La ponctuation et les espaces sont uniformises. Les listes de personnes sont comparees sous forme d'ensembles.

Trois couples de sources sont traites :

- IMDb / TMDb ;
- IMDb / Wikidata ;
- TMDb / Wikidata.

### 4.3 Verite terrain

Une verite terrain argent est construite a partir de l'identifiant IMDb commun. Deux enregistrements sont consideres comme correspondants lorsque leur `imdb_id` est identique.

| Type de paire | Nombre |
| --- | ---: |
| Positives | 5 747 |
| Negatives | 5 747 |
| Total | 11 494 |

Un echantillon manuel distinct contient 600 paires :

| Partition | Paires |
| --- | ---: |
| Entrainement | 360 |
| Validation | 120 |
| Test | 120 |

La colonne `manual_label` est prevue pour une validation humaine independante.

### 4.4 Matchers experimentes

#### Matcher 1 - Identifiant IMDb

Une paire correspond lorsque les identifiants IMDb sont identiques.

#### Matcher 2 - Titre et annee

Une paire est acceptee lorsque la similarite du titre est superieure ou egale a 0,92 et que l'annee est identique.

#### Matcher 3 - Titre, annee et duree

Une paire est acceptee lorsque :

- la similarite du titre est superieure ou egale a 0,88 ;
- l'ecart d'annee est inferieur ou egal a un an ;
- l'ecart de duree est inferieur ou egal a dix minutes.

#### Matcher 4 - Similarite riche

| Composante | Mesure | Poids |
| --- | --- | ---: |
| Titre | SequenceMatcher | 0,55 |
| Annee | Score d'ecart | 0,15 |
| Duree | Score d'ecart | 0,10 |
| Realisateurs | Jaccard | 0,10 |
| Acteurs | Jaccard | 0,10 |

Le seuil de decision est fixe a 0,82.

### 4.5 Resultats experimentaux

| Matcher | Precision | Rappel | F1 | Taux de reduction |
| --- | ---: | ---: | ---: | ---: |
| Exact IMDb | 1,0000 | 1,0000 | 1,0000 | 0,5000 |
| Titre + annee | 1,0000 | 0,5020 | 0,6684 | 0,7490 |
| Similarite riche | 1,0000 | 0,4738 | 0,6430 | 0,7631 |
| Titre + annee + duree | 1,0000 | 0,4369 | 0,6081 | 0,7815 |

Le matcher exact obtient un resultat parfait par construction, puisque l'identifiant IMDb definit egalement le silver standard. Ce score ne constitue donc pas une validation humaine independante.

Parmi les methodes sans identifiant fort, la combinaison titre + annee obtient le meilleur F1. Les rappels restent limites, principalement a cause des titres traduits, des graphies alternatives et des valeurs manquantes.

### 4.6 Strategie retenue et clustering

L'identifiant IMDb est retenu pour former les clusters finaux.

| Type de cluster | Nombre |
| --- | ---: |
| Total | 10 000 |
| Une source | 5 805 |
| Deux sources | 3 419 |
| Trois sources | 776 |
| Multi-sources | 4 195 |

### 4.7 Orchestration NiFi

Le process group Phase II suit la chaine :

```text
GenerateFlowFile
  -> resolve_identity.py
  -> create_labeling_sample.py
  -> UpdateAttribute
  -> PutFile
```

Il produit :

- `candidate_pairs.csv` ;
- `evaluation.csv` ;
- `clusters.json` ;
- `identity_report.md` ;
- `manual_label_sample.csv`.

Le flow a ete execute avec succes le 8 juin 2026.

### 4.8 Limite d'evaluation

L'annotation manuelle n'est pas encore terminee. Les resultats annonces reposent donc sur le silver standard. Le script `evaluate_manual_identity.py` permet de recalculer precision, rappel et F1 lorsque la colonne `manual_label` est completee.

---

## 5. Phase III - Fusion des donnees

### 5.1 Objectif

La fusion produit un enregistrement unique pour chaque cluster. La fonction de fusion est choisie selon la nature de l'attribut.

### 5.2 Strategies de resolution des conflits

| Attributs | Strategie |
| --- | --- |
| Titres | Priorite IMDb, puis TMDb, puis Wikidata |
| Resume | TMDb |
| Annee et date | Vote, puis priorite TMDb/IMDb/Wikidata |
| Duree | Mediane des valeurs non nulles |
| Genres et personnes | Union avec suppression des doublons |
| Note IMDb | IMDb |
| Note TMDb, budget, recettes, popularite | TMDb |
| Identifiants | Conservation de tous les identifiants |

La sortie JSON contient egalement la provenance retenue pour chaque attribut.

### 5.3 Jeu de donnees final

| Indicateur | Valeur |
| --- | ---: |
| Films finaux | 10 000 |
| Films mono-source | 5 805 |
| Films fusionnes depuis deux sources | 3 419 |
| Films fusionnes depuis trois sources | 776 |
| Films enrichis | 4 195 |

Le jeu final est disponible en :

- CSV : `data/fusion/fused_movies.csv` ;
- JSON avec provenance : `data/fusion/fused_movies.json` ;
- XML : `data/fusion/fused_movies.xml`.

### 5.4 Densite finale

| Attribut | Densite |
| --- | ---: |
| Titre | 100,00% |
| Annee | 100,00% |
| Realisateurs | 99,60% |
| Acteurs | 94,98% |
| Duree | 94,17% |
| Genres | 93,87% |
| Note IMDb | 91,27% |
| Pays de production | 41,55% |
| Date de sortie | 41,44% |
| Note TMDb | 9,43% |
| Resume | 3,54% |
| Recettes | 0,92% |
| Budget | 0,81% |

### 5.5 Gain de densite

IMDb est utilise comme reference, car il contient les 10 000 films de base.

| Attribut | Avant | Apres | Gain |
| --- | ---: | ---: | ---: |
| Date de sortie | 0,00% | 41,44% | +41,44 points |
| Pays de production | 0,00% | 41,55% | +41,55 points |
| Note TMDb | 0,00% | 9,43% | +9,43 points |
| Resume | 0,00% | 3,54% | +3,54 points |
| Recettes | 0,00% | 0,92% | +0,92 point |
| Budget | 0,00% | 0,81% | +0,81 point |
| Genres | 93,20% | 93,87% | +0,67 point |
| Duree | 93,75% | 94,17% | +0,42 point |
| Acteurs | 94,63% | 94,98% | +0,35 point |

Les gains les plus importants concernent les dates de sortie et les pays de production. Les informations economiques restent peu denses en raison du nombre eleve de valeurs nulles ou egales a zero dans TMDb.

### 5.6 Exemple de film fusionne

Le film *Star Wars: Episode V - The Empire Strikes Back* est present dans les trois sources. L'enregistrement final contient notamment :

- identifiant IMDb `tt0080684` ;
- identifiant TMDb `1891` ;
- identifiant Wikidata `Q181795` ;
- annee 1980 ;
- duree 124 minutes ;
- realisateur Irvin Kershner ;
- note IMDb 8,7 ;
- budget TMDb de 18 millions de dollars ;
- recettes TMDb de 538,4 millions de dollars ;
- genres et acteurs issus de l'union des sources.

Cet exemple illustre la complementarite des sources et l'interet de conserver la provenance.

### 5.7 Orchestration NiFi

Le process group Phase III suit la chaine :

```text
GenerateFlowFile
  -> fuse_movies.py
  -> create_fusion_evaluation_sample.py
  -> UpdateAttribute
  -> PutFile
```

Le flow regenere le jeu fusionne et un echantillon manuel d'evaluation. Il a ete execute avec succes le 8 juin 2026.

### 5.8 Evaluation de la fusion

Un echantillon de 20 films et 4 attributs par film a ete produit, soit 80 controles :

- titre ;
- annee ;
- duree ;
- realisateurs.

Chaque ligne contient une URL IMDb externe. Les colonnes `expected_value` et `is_correct` doivent etre completees manuellement. Le script `evaluate_manual_fusion.py` calcule ensuite la precision par attribut et la precision globale.

Aucune precision humaine n'est annoncee avant la completion de cette verification.

---

## 6. Discussion

### 6.1 Points forts

- Trois sources reellement heterogenes ont ete integrees.
- Le volume et le recouvrement depassent les seuils demandes.
- Les transformations sont orchestrees et visibles dans NiFi.
- Le projet est reproductible avec Docker Compose.
- Plusieurs methodes de matching ont ete comparees.
- Les fonctions de fusion sont adaptees au type d'attribut.
- La provenance est conservee dans la sortie JSON.
- Les sorties sont fournies en CSV, JSON et XML.

### 6.2 Limites

#### Couverture TMDb

La collecte TMDb porte sur un premier lot de 1 000 identifiants IMDb, dont 943 films ont ete retrouves. Une collecte plus large augmenterait la densite des dates, pays, notes et resumes.

#### Donnees economiques

Les budgets et recettes sont tres souvent non renseignes. Une valeur TMDb egale a zero est consideree comme manquante.

#### Taxonomies

Les genres issus des sources ne suivent pas la meme taxonomie. L'union conserve donc parfois des termes proches ou traduits.

#### Noms de personnes

L'union des listes peut conserver plusieurs graphies de la meme personne. Une resolution d'identite specifique aux acteurs et realisateurs ameliorerait le resultat.

#### Evaluation humaine

Les echantillons sont prets, mais l'annotation manuelle doit etre achevee pour disposer d'une evaluation independante complete.

### 6.3 Ameliorations possibles

- etendre la collecte TMDb aux 10 000 films ;
- normaliser les genres dans une taxonomie commune ;
- normaliser les noms de personnes avec des identifiants IMDb/Wikidata ;
- ajouter un blocking phonétique ou par n-grammes pour les cas sans identifiant ;
- tester plusieurs seuils du matcher riche sur validation manuelle ;
- comparer plusieurs fonctions de fusion pour la duree et les listes ;
- ajouter une interface de consultation du jeu fusionne.

---

## 7. Conclusion generale

Le projet aboutit a un pipeline complet d'integration de donnees cinematographiques. Les trois sources ont ete collectees, profilees et traduites vers un schema commun. La resolution d'identite a permis de construire 10 000 clusters, dont 4 195 clusters multi-sources. La fusion conserve les 10 000 films de la source principale et enrichit 4 195 d'entre eux avec TMDb et/ou Wikidata.

Le principal gain mesure concerne les attributs absents d'IMDb : la densite atteint 41,44% pour les dates de sortie et 41,55% pour les pays de production. Le jeu final conserve egalement les identifiants de provenance et est disponible en CSV, JSON et XML.

L'utilisation conjointe de NiFi, Python et Docker rend le pipeline explicite, automatisable et reproductible. Les limites identifiees concernent principalement la couverture TMDb, la normalisation des taxonomies et l'evaluation humaine encore a finaliser.

---

## 8. Reproductibilite

### 8.1 Demarrer NiFi

```powershell
docker compose up -d
```

Interface :

```text
https://localhost:8443/nifi
```

### 8.2 Recreer les process groups

```powershell
python scripts/setup_nifi_phase1_flow.py
python scripts/setup_nifi_phases23_flow.py
```

### 8.3 Regenerer les resultats

```powershell
python scripts/resolve_identity.py
python scripts/create_labeling_sample.py
python scripts/fuse_movies.py
python scripts/create_fusion_evaluation_sample.py
```

### 8.4 Lancer la presentation

```powershell
.\presentation\start-presentation.ps1
```

---

## 9. Arborescence des livrables

```text
data/
  sources/       sources propres
  nifi_xml/      sorties XML de la Phase I
  identity/      paires, metriques et clusters
  fusion/        jeu fusionne et evaluation
  nifi_runs/     journaux NiFi

docs/
  resume_phase1_final.md
  resume_phase2_final.md
  resume_phase3_final.md
  rapport_final_complet.md

nifi/
  phase1_flow_design.md
  phase2_flow_design.md
  phase3_flow_design.md

presentation/
  index.html
```

---

## 10. References techniques

- IMDb Non-Commercial Datasets : https://datasets.imdbws.com/
- TMDb API : https://developer.themoviedb.org/
- Wikidata Query Service : https://query.wikidata.org/
- Apache NiFi : https://nifi.apache.org/
- Docker : https://www.docker.com/
