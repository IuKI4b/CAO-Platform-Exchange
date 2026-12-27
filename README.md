# CAO-Platform-Exchange

Plateforme de conversion de fichiers textile (DXF, patrons) : front client Vue/Inertia,
back-office Filament, modules de conversion Python, paiement Stripe.

## Environnement requis

Le projet se lance depuis **Debian sous WSL2**, pas depuis un terminal Windows :

1. Installer Debian sous WSL2 et Docker Desktop (ou Docker Engine dans Debian).
2. Si Docker Desktop est utilisé, activer son intégration WSL pour la distribution Debian.
3. Dans un terminal Debian, vérifier `docker --version`, `docker compose version` et `make --version`.

Les commandes et chemins ci-dessous sont à exécuter depuis la racine du dépôt dans Debian.

## Installation initiale

Le bootstrap crée le Laravel stable le plus récent, installe Vue avec Inertia via Breeze,
configure Filament pour le back-office, construit les assets puis démarre les services.
Les dépendances PHP sont résolues par Composer sans anciennes versions majeures figées.

```bash
cp -n .env.example .env
# Modifier les mots de passe de DB_PASSWORD, DB_ROOT_PASSWORD,
# ANALYTICS_DB_PASSWORD et MINIO_ROOT_PASSWORD avant tout usage partagé.
make bootstrap
```

| Service | URL |
|---|---|
| Application Vue/Inertia | http://localhost:8080 |
| Back-office Filament | http://localhost:8080/admin |
| phpMyAdmin | http://localhost:8082 |
| Mails de dev (Mailpit) | http://localhost:8025 |
| Console de stockage S3 | http://localhost:9001 |
| API Python (interne) | python-api:8000 |

Créer un compte back-office après l'installation :

```bash
docker compose exec app php artisan make:filament-user
```

Le volume MySQL est persistant. Changer les variables de `.env` ne modifie pas les
identifiants d'une base déjà initialisée.

## Développement et tests

```bash
make up
make test
make logs
make down
```

Ouvrir les fichiers du projet depuis `/home/<utilisateur>/...` dans Debian. Éviter
`/mnt/c` pour le dépôt et les volumes Docker : garder le code dans le système de fichiers
Linux de WSL2 améliore les performances et les permissions.

## Structure

```
laravel/          Laravel (front client, back-office, paiement, facturation)
python-worker/    FastAPI + Celery, modules de conversion
  app/modules/    un fichier par famille de format ; @register sur chaque Converter
docker/           Dockerfiles et config Caddy / MySQL
.github/workflows CI
```

## Architecture

Les schémas d'architecture Docker et du flux de conversion sont dans
[docs/architecture.md](docs/architecture.md). Le diagramme de flux distingue les
étapes déjà présentes dans le service Python de l'orchestration Laravel encore à
intégrer.

## Ajouter une conversion

1. Créer une classe qui hérite de `Converter` dans `python-worker/app/modules/`
   avec `input_format`, `output_format` et `convert()`.
2. La décorer avec `@register` et l'importer dans `pipeline.py` et `main.py`.
3. Ajouter un test dans `python-worker/tests/`.

La liste de formats du front vient de `GET /formats`.

## Flux de conversion (cible)

Le parcours client complet (paiement Stripe, webhook, orchestration du job et
notification/téléchargement) décrit dans le diagramme est la cible fonctionnelle.
Le dépôt contient actuellement l'API FastAPI, la mise en file Celery et le traitement
Python avec stockage S3 ; l'intégration métier de ce parcours avec Laravel reste à
réaliser.

## Sécurité

- Le service Python n'est pas exposé publiquement et exige `INTERNAL_API_TOKEN`.
- Le rôle MySQL `analytics_ro` a un accès en lecture seule au schéma `analytics`.
- Changer tous les mots de passe de `.env.example` avant tout déploiement.
- Prévoir une purge automatique des fichiers clients (RGPD).
