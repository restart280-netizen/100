.PHONY: help install format lint typecheck test clean run-ingest run-worker run-bot run-api

help:
	@echo "Available targets:"
	@echo "  install       - Install dependencies using Poetry"
	@echo "  format        - Format code with Black"
	@echo "  lint          - Lint code with Ruff"
	@echo "  typecheck     - Type check with mypy"
	@echo "  test          - Run tests with pytest"
	@echo "  clean         - Clean temporary files and caches"
	@echo "  run-ingest    - Run ingest service"
	@echo "  run-worker    - Run worker service"
	@echo "  run-bot       - Run bot service"
	@echo "  run-api       - Run API service"

install:
	poetry install

format:
	poetry run black .

lint:
	poetry run ruff check .

typecheck:
	poetry run mypy services/ shared/

test:
	poetry run pytest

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
