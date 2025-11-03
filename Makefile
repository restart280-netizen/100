.PHONY: help install build up down logs restart migrate revision seed format lint typecheck test clean ci run-ingest run-worker run-bot run-api

help:
	@echo "Available targets:"
	@echo "  install       - Install dependencies using Poetry"
	@echo "  build         - Build Docker images"
	@echo "  up            - Start all services with docker-compose"
	@echo "  down          - Stop all services and remove containers"
	@echo "  logs          - View logs from all services"
	@echo "  restart       - Restart all services"
	@echo "  migrate       - Run database migrations"
	@echo "  revision      - Create a new migration revision"
	@echo "  seed          - Seed database with initial data"
	@echo "  format        - Format code with Black"
	@echo "  lint          - Lint code with Ruff"
	@echo "  typecheck     - Type check with mypy"
	@echo "  test          - Run tests with pytest"
	@echo "  ci            - Run all CI checks (lint, typecheck, test)"
	@echo "  clean         - Clean temporary files and caches"
	@echo "  run-ingest    - Run ingest service locally"
	@echo "  run-worker    - Run worker service locally"
	@echo "  run-bot       - Run bot service locally"
	@echo "  run-api       - Run API service locally"

install:
	poetry install

build:
	docker-compose build

up:
	docker-compose up -d

down:
	docker-compose down

logs:
	docker-compose logs -f

restart:
	docker-compose restart

migrate:
	poetry run alembic upgrade head

revision:
	@read -p "Enter migration message: " msg; \
	poetry run alembic revision --autogenerate -m "$$msg"

seed:
	poetry run python scripts/seed_data.py

format:
	poetry run black .

lint:
	poetry run ruff check .

typecheck:
	poetry run mypy services/ shared/

test:
	poetry run pytest

ci: lint typecheck test
	@echo "All CI checks passed!"

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	find . -type f -name "*.pyo" -delete 2>/dev/null || true
	find . -type d -name "*.egg-info" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".ruff_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name ".mypy_cache" -exec rm -rf {} + 2>/dev/null || true
	rm -rf htmlcov/ .coverage coverage.xml

run-ingest:
	poetry run python -m services.ingest.main

run-worker:
	poetry run python -m services.worker.main

run-bot:
	poetry run python -m services.bot.main

run-api:
	poetry run python -m services.api.main
