# NiFi avec Docker

Ce dossier contient l'image Docker locale utilisee pour lancer Apache NiFi avec Python.

Pourquoi une image locale ?

- Le flow Phase I utilise `ExecuteStreamCommand`.
- `ExecuteStreamCommand` appelle `scripts/nifi_convert_to_xml.py`.
- L'image officielle `apache/nifi` ne garantit pas la presence de Python.

L'image `projet-etl-nifi:2.6.0-python` part donc de `apache/nifi:2.6.0` et ajoute `python3`.

## Lancer NiFi

Depuis la racine du projet :

```powershell
docker compose up -d --build
```

Interface :

- URL : https://localhost:8443/nifi
- Identifiant : `admin`
- Mot de passe : `ProjetNiFi2026!`

Le navigateur affichera probablement un avertissement HTTPS, car NiFi genere un certificat local auto-signe.

## Verifier l'etat

```powershell
docker compose ps
curl.exe -k -I https://localhost:8443/nifi
```

Le test `curl` doit renvoyer `HTTP/1.1 301 Moved Permanently` ou `HTTP/1.1 200 OK`.

## Tester le script utilise par NiFi dans le conteneur

```powershell
docker exec projet-etl-nifi bash -lc "cd /opt/nifi/project && python3 scripts/nifi_convert_to_xml.py --source tmdb --input data/sources/source_tmdb.json --output /tmp/source_tmdb_test.xml"
```

## Arreter NiFi

```powershell
docker compose down
```

## Supprimer aussi les volumes NiFi

Attention, cela supprime l'etat NiFi local.

```powershell
docker compose down -v
```
