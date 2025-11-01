#!/bin/bash

# Quick development setup script for the vacancy ingest system

set -e

echo "🚀 Setting up Vacancy Ingest System for Development..."

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker and try again."
    exit 1
fi

# Check if Poetry is installed
if ! command -v poetry &> /dev/null; then
    echo "❌ Poetry is not installed. Please install Poetry first."
    echo "Visit: https://python-poetry.org/docs/#installation"
    exit 1
fi

echo "📦 Installing dependencies..."
poetry install --with dev

echo "🗄️ Starting services with Docker Compose..."
docker-compose up -d postgres redis

echo "⏳ Waiting for services to be ready..."
sleep 10

# Wait for PostgreSQL
echo "🔍 Checking PostgreSQL connection..."
until docker-compose exec -T postgres pg_isready -U test_user -d vacancy_db > /dev/null 2>&1; do
    echo "Waiting for PostgreSQL..."
    sleep 2
done
echo "✅ PostgreSQL is ready!"

# Wait for Redis
echo "🔍 Checking Redis connection..."
until docker-compose exec -T redis redis-cli ping > /dev/null 2>&1; do
    echo "Waiting for Redis..."
    sleep 2
done
echo "✅ Redis is ready!"

echo "🗂️ Running database migrations..."
export DATABASE_URL="postgresql://test_user:test_password@localhost:5432/vacancy_db"
poetry run alembic upgrade head

echo "🧪 Running a quick test to verify setup..."
poetry run pytest tests/test_unit_integration.py::TestUnitIntegration::test_ingest_service_unit -v

echo "✅ Development setup complete!"
echo ""
echo "🎯 Next steps:"
echo "  1. Start the application: poetry run uvicorn src.main:app --reload"
echo "  2. In another terminal, start the worker: poetry run celery -A src.worker worker --loglevel=info"
echo "  3. Run tests: python run_tests.py"
echo "  4. View API docs: http://localhost:8000/docs"
echo ""
echo "🛑 To stop services: docker-compose down"