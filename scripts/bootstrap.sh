#!/usr/bin/env bash
# Installe Laravel, le front Vue/Inertia et le back-office Filament.
set -euo pipefail
cd "$(dirname "$0")/.."

[ -f .env ] || cp .env.example .env

docker compose build app
if [ ! -f laravel/artisan ]; then
  if [ -n "$(find laravel -mindepth 1 -maxdepth 1 -print -quit)" ]; then
    echo "Le dossier laravel n'est pas vide mais ne contient pas artisan. Sauvegardez son contenu puis videz-le avant l'installation." >&2
    exit 1
  fi
  docker compose run --rm --no-deps -v "$PWD:/work" -w /work app \
    composer create-project laravel/laravel laravel --prefer-dist --no-interaction
fi
docker compose run --rm --no-deps -w /var/www/html app sh -c '
  composer require laravel/horizon laravel/reverb laravel/cashier \
    filament/filament spatie/laravel-permission \
    webklex/laravel-imap predis/predis \
    league/flysystem-aws-s3-v3 --no-interaction &&
  composer require --dev laravel/breeze larastan/larastan laravel/pint --no-interaction &&
  if [ ! -f resources/js/Pages/Dashboard.vue ]; then
    php artisan breeze:install vue --no-interaction
  fi &&
  if [ ! -f app/Providers/Filament/AdminPanelProvider.php ]; then
    php artisan filament:install --panels --no-interaction
  fi &&
  if ! grep -q "^APP_KEY=base64:" .env; then
    php artisan key:generate
  fi
'

docker compose run --rm --no-deps vite sh -c 'npm install && npm run build'
docker compose up -d
docker compose exec -T mysql sh -ec '
  attempt=1
  while [ "$attempt" -le 30 ]; do
    if mysqladmin ping -h 127.0.0.1 -uroot -p"$MYSQL_ROOT_PASSWORD" --silent; then
      exit 0
    fi
    sleep 2
    attempt=$((attempt + 1))
  done
  echo "MySQL ne répond pas après 60 secondes." >&2
  exit 1
'
docker compose exec -T app php artisan migrate --force
docker compose exec -T app php artisan db:seed --force
echo "OK : http://localhost:8080 (app), /admin (back-office), :8082 (phpMyAdmin), :8025 (mails), :9001 (stockage S3)"
