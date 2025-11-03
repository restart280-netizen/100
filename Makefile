.PHONY: help install test run clean docker-up docker-down demo

help:
	@echo "Available commands:"
	@echo "  make install      - Install dependencies"
	@echo "  make test         - Run tests"
	@echo "  make test-cov     - Run tests with coverage"
	@echo "  make run          - Run the application"
	@echo "  make demo         - Run the demo script"
	@echo "  make docker-up    - Start observability stack (Prometheus, Grafana, Jaeger, MinIO)"
	@echo "  make docker-down  - Stop observability stack"
	@echo "  make clean        - Clean up cache and temporary files"

install:
	pip install -r requirements.txt

test:
	pytest tests/ -v

test-cov:
	pytest tests/ --cov=app --cov-report=html --cov-report=term

run:
	python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

demo:
	python example_usage.py

docker-up:
	docker-compose up -d
	@echo "Observability stack started!"
	@echo "  - Prometheus: http://localhost:9090"
	@echo "  - Grafana: http://localhost:3000 (admin/admin)"
	@echo "  - Jaeger: http://localhost:16686"
	@echo "  - MinIO: http://localhost:9001 (minioadmin/minioadmin)"

docker-down:
	docker-compose down

clean:
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -rf .coverage
	rm -rf *.egg-info
