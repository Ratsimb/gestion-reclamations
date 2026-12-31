# Application web de gestion des réclamations {style="color: magenta;"}

Application permettant aux utilisateurs de déposer des réclamations, de suivre leur traitement et de consulter les réponses des agents. Version 2 du cahier des charges : Python, Flask, SQLAlchemy, MySQL, Jinja2, Bootstrap.

## Prérequis {style="color: teal;"}

- Python 3.12 ou version compatible
- MySQL (8.4 dans le support de TP)
- Git
- Docker et Docker Compose (exécution en conteneurs)

## Installation (Windows PowerShell) {style="color: teal;"}

Depuis le dossier `gestion-reclamations` :

``` powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

macOS/Linux : `source .venv/bin/activate` pour activer l'environnement.

## Base de données {style="color: teal;"}

Dans un client MySQL connecté en administrateur, en remplaçant le mot de passe :

``` sql
CREATE DATABASE reclamations CHARACTER SET utf8mb4;
CREATE USER 'reclamations_user'@'localhost' IDENTIFIED BY 'VOTRE_MOT_DE_PASSE';
GRANT ALL PRIVILEGES ON reclamations.* TO 'reclamations_user'@'localhost';
```

## Configuration {style="color: teal;"}

``` powershell
Copy-Item .env.example .env
python -c "import secrets; print(secrets.token_hex(32))"
```

Dans `.env`, coller la clé générée dans `SECRET_KEY` et mettre le mot de passe MySQL dans `DATABASE_URL`. Utiliser des lettres et des chiffres pour les mots de passe. Le fichier `.env` n'est jamais versionné.

## Initialisation et démarrage {style="color: teal;"}

``` powershell
flask --app run.py db upgrade
flask --app run.py init-categories
flask --app run.py create-admin
flask --app run.py run --debug --port 5001
```

Ouvrir <http://127.0.0.1:5001> et se connecter avec le compte administrateur créé. Les autres comptes se créent dans le menu « Utilisateurs ». `--debug` est réservé au développement.

## Exécution avec Docker Compose {style="color: teal;"}

Compléter les variables `DB_…`, `MYSQL_ROOT_PASSWORD` et `SECRET_KEY` dans `.env`, puis :

``` powershell
docker compose up -d --build --wait
docker compose exec app flask --app run.py db upgrade
docker compose exec app flask --app run.py init-categories
docker compose exec app flask --app run.py create-admin
```

L'application est sur <http://127.0.0.1:5001> et son état sur `/health`. `docker compose down` conserve les données ; `docker compose down -v` les supprime.

## CI/CD {style="color: teal;"}

- `ci.yml` : tests à chaque push sur `main` et chaque Pull Request.
- `docker-publish.yml` : tests, publication de l'image sur Docker Hub (`latest` et identifiant du commit), puis déploiement sur Ubuntu si la variable de dépôt `DEPLOY_ENABLED` vaut `true`.

Secrets GitHub : `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`, `SERVER_HOST`, `SERVER_USER`, `SERVER_SSH_KEY`, `SERVER_FINGERPRINT` et, si besoin, `SERVER_PORT`.

Sur le serveur, `/opt/reclamations` contient `compose.yaml` (copie de `compose.prod.yaml`) et `.env.production` (modèle : `.env.production.example`).

## Tests {style="color: teal;"}

``` powershell
python -m pytest -v
```

Les tests utilisent SQLite en mémoire. Pour les exécuter sur MySQL, utiliser une base **dédiée**, car ses tables sont supprimées à la fin :

``` powershell
$env:TEST_DATABASE_URL = "mysql+pymysql://UTILISATEUR:MOT_DE_PASSE@127.0.0.1:3306/reclamations_test"
python -m pytest -v
```

## Droits par profil {style="color: teal;"}

| Action | Utilisateur | Agent | Administrateur |
|----------------------------|---------------|---------------|---------------|
| Déposer une réclamation | Oui | Non | Non |
| Consulter | Les siennes | Celles qui lui sont affectées | Toutes |
| Modifier / supprimer | Les siennes, si « En attente » | Non | Toutes |
| Changer le statut, répondre, commenter | Non | Celles qui lui sont affectées | Non |
| Affecter à un agent | Non | Non | Oui |
| Utilisateurs, catégories, tableau de bord | Non | Non | Oui |

## Conception {style="color: teal;"}

Les diagrammes sont dans `docs/` : cas d'utilisation, classes et modèle relationnel.
