.PHONY: help install test test-unit test-integration test-coverage clean run run-docker load-test stop

help:
	@echo "Available commands:"
	@echo "  make install          - Install dependencies"
	@echo "  make test             - Run all tests"
	@echo "  make test-unit        - Run unit tests only"
	@echo "  make test-integration - Run integration tests only"
	@echo "  make test-coverage    - Run tests with coverage report"
	@echo "  make run              - Run the application locally"
	@echo "  make run-docker       - Run with Docker Compose"
	@echo "  make load-test        - Run load tests"
	@echo "  make clean            - Clean up generated files"
	@echo "  make stop             - Stop Docker containers"

install:
	pip install -r requirements.txt

test:
	pytest tests/ -v

test-unit:
	pytest tests/unit/ -v

test-integration:
	pytest tests/integration/ -v

test-coverage:
	pytest --cov=src --cov-report=html --cov-report=term tests/

run:
	uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload

run-docker:
	docker-compose up -d
	@echo "Services started. API available at http://localhost:8000"
	@echo "Run 'make logs' to view logs"

logs:
	docker-compose logs -f

load-test:
	@echo "Starting load tests..."
	@cd loadtests && ./run_tests.sh

stop:
	docker-compose down

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type d -name ".pytest_cache" -exec rm -rf {} + 2>/dev/null || true
	find . -type d -name "htmlcov" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name ".coverage" -delete
	rm -rf locust-results/
