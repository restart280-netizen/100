.PHONY: help build up down logs clean test lint format health metrics admin-api admin-test

# Default target
help:
    @echo "Available commands:"
    @echo "  build     - Build Docker images"
    @echo "  up        - Start all services"
    @echo "  down      - Stop all services"
    @echo "  logs      - Show logs for all services"
    @echo "  logs-api  - Show API service logs"
    @echo "  logs-bot  - Show bot service logs"
    @echo "  logs-worker - Show worker service logs"
    @echo "  clean     - Clean up Docker resources"
    @echo "  test      - Run tests"
    @echo "  lint      - Run linting"
    @echo "  format    - Format code"
    @echo "  health    - Check health of all services"
    @echo "  metrics   - Show metrics endpoints"
    @echo "  install   - Install dependencies locally"
    @echo "  admin-api - Run Admin API service locally"
    @echo "  admin-test - Test Admin API endpoints"
    @echo "  dev-api   - Run API service locally"
    @echo "  dev-bot   - Run bot service locally"
    @echo "  dev-worker - Run worker service locally"

# Docker commands
build:
    docker-compose build

up:
    docker-compose up -d
    @echo "Services started. Check health with 'make health'"
    @echo "API: http://localhost:8000"
    @echo "Bot Health: http://localhost:8002/health"
    @echo "Worker Health: http://localhost:8004/health"
    @echo "Prometheus: http://localhost:9090"
    @echo "Grafana: http://localhost:3000 (admin/admin)"

down:
    docker-compose down

logs:
    docker-compose logs -f

logs-api:
    docker-compose logs -f api

logs-bot:
    docker-compose logs -f bot

logs-worker:
    docker-compose logs -f worker

clean:
    docker-compose down -v
    docker system prune -f

# Health and metrics
health:
    @echo "=== API Health ==="
    @curl -s http://localhost:8000/health | jq . || echo "API not responding"
    @echo ""
    @echo "=== Bot Health ==="
    @curl -s http://localhost:8002/health | jq . || echo "Bot not responding"
    @echo ""
    @echo "=== Worker Health ==="
    @curl -s http://localhost:8004/health | jq . || echo "Worker not responding"

metrics:
    @echo "=== API Metrics ==="
    @curl -s http://localhost:8001/metrics | head -20
    @echo ""
    @echo "=== Bot Metrics ==="
    @curl -s http://localhost:8003/metrics | head -20
    @echo ""
    @echo "=== Worker Metrics ==="
    @curl -s http://localhost:8005/metrics | head -20

# Development commands
install:
    pip install -r requirements.txt

dev-api:
    SERVICE_NAME=api LOG_LEVEL=INFO LOG_JSON=false METRICS_PORT=8001 API_PORT=8000 REDIS_URL=redis://localhost:6379 python -m services.api

dev-bot:
    SERVICE_NAME=telegram-bot LOG_LEVEL=INFO LOG_JSON=false METRICS_PORT=8003 REDIS_URL=redis://localhost:6379 python run_bot.py

dev-worker:
    SERVICE_NAME=worker LOG_LEVEL=INFO LOG_JSON=false METRICS_PORT=8005 REDIS_URL=redis://localhost:6379 python -m services.worker

# Admin API commands
admin-api:
    ADMIN_TOKEN=dev-admin-token-12345 SERVICE_NAME=admin-api LOG_LEVEL=INFO LOG_JSON=false METRICS_PORT=8001 API_PORT=8000 DATABASE_URL=sqlite:///./admin.db REDIS_URL=redis://localhost:6379 python run_admin_api.py

admin-test:
    ADMIN_TOKEN=dev-admin-token-12345 python test_admin_api.py

# Testing and quality
test:
    python -m pytest tests/ -v

lint:
    python -m flake8 shared/ services/ tests/
    python -m mypy shared/ services/

format:
    python -m black shared/ services/ tests/
    python -m isort shared/ services/ tests/

# Advanced observability commands
prometheus-targets:
    @echo "=== Prometheus Targets ==="
    @curl -s http://localhost:9090/api/v1/targets | jq '.data.activeTargets[] | {job: .labels.job, health: .health, lastError: .lastError}'

service-heartbeats:
    @echo "=== Service Heartbeats ==="
    @curl -s http://localhost:8000/health/services | jq . || echo "API service not available"

grafana-setup:
    @echo "Setting up Grafana dashboards..."
    @echo "Access Grafana at http://localhost:3000"
    @echo "Login: admin/admin"
    @echo "Add Prometheus data source: http://prometheus:9090"

# Quick start
quick-start: build up
    @echo "Waiting for services to start..."
    @sleep 30
    @make health
    @echo ""
    @echo "Services are ready!"
    @echo "API: http://localhost:8000"
    @echo "Prometheus: http://localhost:9090"
    @echo "Grafana: http://localhost:3000"
