.PHONY: help install lint format type-check test test-cov clean build docker-build docker-up docker-down

help:
	@echo "Available targets:"
	@echo "  install      - Install dependencies using Poetry"
	@echo "  lint         - Run Ruff linter"
	@echo "  format       - Format code with Ruff"
	@echo "  type-check   - Run MyPy type checker"
	@echo "  test         - Run pytest"
	@echo "  test-cov     - Run pytest with coverage report"
	@echo "  clean        - Remove build artifacts and cache files"
	@echo "  build        - Build the project with Poetry"
	@echo "  docker-build - Build Docker image"
	@echo "  docker-up    - Start Docker Compose services"
	@echo "  docker-down  - Stop Docker Compose services"

install:
	poetry install

lint:
	poetry run ruff check src tests

format:
	poetry run ruff format src tests

type-check:
	poetry run mypy src tests

test:
	poetry run pytest

test-cov:
	poetry run pytest --cov=src/ai_legal_assistant --cov-report=term-missing --cov-report=html

clean:
	rm -rf dist .pytest_cache .mypy_cache .ruff_cache htmlcov .coverage
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete

build:
	poetry build

docker-build:
	docker build -t ai-legal-assistant:latest .

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down
