.PHONY: help install dev-install test lint format clean docker-build docker-up docker-down

help:
	@echo "Available commands:"
	@echo "  install      Install production dependencies"
	@echo "  dev-install  Install development dependencies"
	@echo "  test         Run tests"
	@echo "  lint         Run linting"
	@echo "  format       Format code"
	@echo "  clean        Clean cache and build files"
	@echo "  docker-build Build Docker image"
	@echo "  docker-up    Start services with Docker Compose"
	@echo "  docker-down  Stop services with Docker Compose"

install:
	pip install -r requirements.txt

dev-install:
	pip install -r requirements.txt -r requirements-dev.txt

test:
	pytest tests/ -v --cov=shared --cov-report=html --cov-report=term

lint:
	flake8 shared/ tests/
	mypy shared/ tests/

format:
	black shared/ tests/

clean:
	find . -type d -name "__pycache__" -delete
	find . -type f -name "*.pyc" -delete
	rm -rf .coverage htmlcov/ .pytest_cache/ .mypy_cache/
	rm -rf build/ dist/ *.egg-info/

docker-build:
	docker build -t notification-dispatcher .

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

# Example usage commands
add-samples:
	python -m shared.notifications.cli add-samples

show-metrics:
	python -m shared.notifications.cli metrics

run-dispatch:
	python -m shared.notifications.cli dispatch --telegram-token $(TELEGRAM_BOT_TOKEN)
