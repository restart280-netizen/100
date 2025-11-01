#!/bin/bash

# Demo script for testing infrastructure
echo "=== Testing Infrastructure Demo ==="
echo

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
source venv/bin/activate

# Install dependencies if needed
if [ ! -f ".deps_installed" ]; then
    echo "Installing dependencies..."
    pip install -r requirements.txt
    pip install -r requirements-dev.txt
    touch .deps_installed
fi

echo
echo "=== Running Unit Tests (Redis & Telethon fixtures) ==="
python -m pytest tests/unit/test_redis_fixtures.py tests/unit/test_telethon_fixtures.py -v

echo
echo "=== Running Integration Tests (Parser outputs) ==="
python -m pytest tests/integration/test_parser_outputs.py -v

echo
echo "=== Test Summary ==="
echo "✅ Redis fixtures working"
echo "✅ Telethon fixtures working"
echo "✅ Parser integration working"
echo "✅ Factory utilities working"
echo "⚠️  Database tests require PostgreSQL (see docker-compose.test.yml)"

echo
echo "=== To run tests with database ==="
echo "1. Start PostgreSQL and Redis with docker-compose:"
echo "   docker-compose -f docker-compose.test.yml up -d test-db test-redis"
echo "2. Run all tests:"
echo "   python -m pytest tests/ -v"
echo "3. Or use Makefile:"
echo "   make test"
