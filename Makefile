.PHONY: up down test lint dev

up:
	docker compose -f deploy/docker-compose.yml up --build -d

down:
	docker compose -f deploy/docker-compose.yml down

test:
	cd core && uv run pytest
	cd front && npm test

lint:
	cd core && uv run ruff check app tests migrations
	cd front && npm run build

dev:
	cd core && uv run alembic upgrade head && uv run uvicorn app.main:app --reload
