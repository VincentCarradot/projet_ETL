# Presentation de soutenance

## Lancement

Depuis PowerShell :

```powershell
.\presentation\start-presentation.ps1
```

Ou directement :

```powershell
python -m http.server 8765
```

Puis ouvrir `http://127.0.0.1:8765/presentation/index.html`.

## Commandes

- Fleches gauche/droite, espace ou Page Up/Page Down : navigation.
- `F` : plein ecran.
- `N` : afficher ou masquer les notes orateur.
- `Home` / `End` : premiere ou derniere diapositive.
- Glissement horizontal : navigation sur mobile.

## Captures NiFi

La presentation contient des diagrammes NiFi recrees en HTML. Pour renforcer la preuve devant le jury, deux captures reelles peuvent etre ajoutees ensuite :

- vue racine avec les trois process groups ;
- vue interne d'un process group avec les processeurs connectes.

