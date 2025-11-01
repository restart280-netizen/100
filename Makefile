.PHONY: test test-unit test-integration lint format clean install

# Default target
test: test-unit test-integration

# Run unit tests with coverage
test-unit:
	pytest tests/unit/ -v --cov=. --cov-report=term-missing --cov-report=html

# Run integration tests with coverage
test-integration:
	pytest tests/integration/ -v --cov=. --cov-report=term-missing --cov-report=html --cov-append

# Run specific test file
test-file:
	@if [ -z "$(FILE)" ]; then \
		echo "Usage: make test-file FILE=tests/test_file.py"; \
		exit 1; \
	fi
	pytest $(FILE) -v --cov=. --cov-report=term-missing

# Run tests without coverage (faster for development)
test-quick:
	pytest tests/ -v

# Install dependencies
install:
	pip install -r requirements.txt
	pip install -r requirements-dev.txt

# Code formatting
format:
	black .
	isort .

# Linting
lint:
	flake8 .
	mypy .

# Clean up generated files
clean:
	find . -type d -name "__pycache__" -delete
	find . -type f -name "*.pyc" -delete
	rm -rf .coverage htmlcov/ .pytest_cache/ .mypy_cache/

# Docker compose test
test-docker:
	docker-compose -f docker-compose.test.yml up --build --abort-on-container-exit
