.PHONY: up down bootstrap setup composer-install assets migrate seed test logs
up:
	docker compose up -d --build
down:
	docker compose down
bootstrap:
	bash ./scripts/bootstrap.sh
setup: bootstrap
composer-install:
	docker compose run --rm --no-deps app composer install --no-interaction --prefer-dist
assets:
	docker compose run --rm --no-deps vite sh -c "npm ci && npm run build"
migrate:
	docker compose exec -T app php artisan migrate --force
seed:
	docker compose exec -T app php artisan db:seed --force
test:
	docker compose run --rm --no-deps python-worker pytest -q
	docker compose exec -T app php artisan test
logs:
	docker compose logs -f
