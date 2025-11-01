#!/usr/bin/env python3
"""
Test runner script for the vacancy ingest system.
Provides convenient ways to run different test categories.
"""

import subprocess
import sys
import os


def run_command(cmd, description):
    """Run a command and handle the result."""
    print(f"\n{'='*60}")
    print(f"Running: {description}")
    print(f"Command: {cmd}")
    print('='*60)
    
    result = subprocess.run(cmd, shell=True, capture_output=False)
    
    if result.returncode == 0:
        print(f"\n✅ {description} - PASSED")
    else:
        print(f"\n❌ {description} - FAILED")
        sys.exit(1)


def main():
    """Main test runner."""
    # Set environment variables for testing
    os.environ.update({
        'DATABASE_URL': 'postgresql://test_user:test_password@localhost:5432/vacancy_db',
        'REDIS_URL': 'redis://localhost:6379/0',
        'SECRET_KEY': 'test-secret-key-for-ci',
        'ENVIRONMENT': 'test'
    })
    
    # Parse command line arguments
    if len(sys.argv) > 1:
        test_type = sys.argv[1]
    else:
        test_type = "all"
    
    if test_type == "unit":
        run_command("poetry run pytest tests/test_unit_integration.py -v", "Unit Tests")
    
    elif test_type == "integration":
        run_command("poetry run pytest tests/test_integration.py -v", "Integration Tests")
    
    elif test_type == "admin":
        run_command("poetry run pytest tests/test_admin_endpoints.py -v", "Admin Endpoint Tests")
    
    elif test_type == "backfill":
        run_command("poetry run pytest tests/test_backfill_checkpoints.py -v", "Backfill Checkpoint Tests")
    
    elif test_type == "e2e":
        run_command("poetry run pytest tests/test_e2e_flow.py -v", "End-to-End Flow Tests")
    
    elif test_type == "fast":
        # Run tests excluding slow ones
        run_command("poetry run pytest -m 'not slow' -v", "Fast Tests (CI-friendly)")
    
    elif test_type == "performance":
        # Run performance and slow tests
        run_command("poetry run pytest -m 'slow or performance' -v", "Performance Tests")
    
    elif test_type == "coverage":
        # Run tests with coverage
        run_command("poetry run pytest --cov=src --cov-report=html --cov-report=term -v", "Tests with Coverage")
    
    elif test_type == "lint":
        # Run linting and formatting checks
        run_command("poetry run black --check src tests", "Code Formatting Check")
        run_command("poetry run isort --check-only src tests", "Import Sorting Check")
        run_command("poetry run flake8 src tests", "Linting Check")
        run_command("poetry run mypy src", "Type Checking")
    
    elif test_type == "docker":
        # Run docker-specific tests
        run_command("poetry run pytest -m docker -v", "Docker Integration Tests")
    
    elif test_type == "all":
        # Run all tests
        run_command("poetry run pytest -v", "All Tests")
    
    else:
        print("Usage: python run_tests.py [test_type]")
        print("Test types: unit, integration, admin, backfill, e2e, fast, performance, coverage, lint, docker, all")
        sys.exit(1)
    
    print(f"\n🎉 All tests completed successfully!")


if __name__ == "__main__":
    main()