# Telegram Monorepo

Python monorepo for Telegram services.

## Project Structure

```
.
├── services/
│   ├── ingest/          # Data ingestion service
│   ├── worker/          # Background task processing
│   ├── bot/             # Telegram bot service
│   └── api/             # REST API service
├── shared/              # Shared utilities and common code
└── pyproject.toml       # Poetry configuration and dependencies
```

## Requirements

- Python 3.11+
- Poetry for dependency management

## Installation

```bash
# Install dependencies
poetry install

# Install pre-commit hooks (optional)
poetry run pre-commit install
```

## Running Services

Each service can be run as a module or using the Poetry script shortcuts:

### Using Poetry scripts
```bash
poetry run ingest
poetry run worker
poetry run bot
poetry run api
```

### Using Python module syntax
```bash
poetry run python -m services.ingest.main
poetry run python -m services.worker.main
poetry run python -m services.bot.main
poetry run python -m services.api.main
```

### Command-line arguments

All services support the following arguments:
- `--env-file`: Path to environment file (default: `.env`)
- `--log-level`: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)

API service additional arguments:
- `--host`: Host to bind (default: `0.0.0.0`)
- `--port`: Port to bind (default: `8000`)

Example:
```bash
poetry run ingest --env-file .env.local --log-level DEBUG
poetry run api --host 127.0.0.1 --port 8080
```

## Development

### Code Quality Tools

```bash
# Format code with Black
poetry run black .

# Lint with Ruff
poetry run ruff check .

# Type check with mypy
poetry run mypy services/ shared/

# Run tests
poetry run pytest

# Run tests with coverage
poetry run pytest --cov
```

### Pre-commit Hooks

To ensure code quality before committing:

```bash
poetry run pre-commit install
poetry run pre-commit run --all-files
```

## Environment Variables

Create a `.env` file in the root directory with required configuration:

```env
ENVIRONMENT=development
# Add service-specific variables here
```

## Testing

```bash
# Run all tests
poetry run pytest

# Run with coverage report
poetry run pytest --cov

# Run specific test file
poetry run pytest tests/test_example.py

# Run with markers
poetry run pytest -m "not integration"  # Skip integration tests
poetry run pytest -m "not slow"         # Skip slow tests
```
