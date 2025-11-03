.PHONY: help build up down restart logs clean migrate-up migrate-down migrate-create test

help:
	@echo "Available commands:"
	@echo "  make build         - Build all Docker images"
	@echo "  make up            - Start all services"
	@echo "  make down          - Stop all services"
	@echo "  make restart       - Restart all services"
	@echo "  make logs          - View logs from all services"
	@echo "  make clean         - Remove all containers, volumes, and images"
	@echo "  make migrate-up    - Run database migrations"
	@echo "  make migrate-down  - Rollback last migration"
	@echo "  make migrate-create NAME=<name> - Create a new migration"
	@echo "  make test          - Run tests in containers"

build:
	docker-compose build

up:
	docker-compose up -d

down:
	docker-compose down

restart:
	docker-compose restart

logs:
	docker-compose logs -f

clean:
	docker-compose down -v --rmi all

migrate-up:
	docker-compose run --rm migrations

migrate-down:
	docker-compose run --rm migrations poetry run alembic downgrade -1

migrate-create:
	@if [ -z "$(NAME)" ]; then \
		echo "Error: NAME is required. Usage: make migrate-create NAME=your_migration_name"; \
		exit 1; \
	fi
	docker-compose run --rm migrations poetry run alembic revision --autogenerate -m "$(NAME)"

test:
	docker-compose run --rm api poetry run pytest
