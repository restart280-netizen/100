# Telegram Monorepo

Python monorepo for Telegram services including bot, API, data ingestion, and background workers.

## Project Structure

```
.
├── services/
│   ├── ingest/          # Data ingestion service
│   ├── worker/          # Background task processing
│   ├── bot/             # Telegram bot service
│   └── api/             # REST API service
├── shared/              # Shared utilities and common code
│   ├── db/              # Database models and repositories
│   └── schemas/         # Shared Pydantic schemas
├── scripts/             # Utility scripts (seeding, etc.)
├── tests/               # Test suite
├── alembic/             # Database migration files
├── docker-compose.yml   # Docker Compose configuration
└── pyproject.toml       # Poetry configuration and dependencies
```

## Prerequisites

- **Python 3.11+** - Primary programming language
- **Poetry** - Dependency management and packaging
- **Docker & Docker Compose** - Containerization and local development
- **PostgreSQL 15+** - Primary database
- **Redis 7+** - Caching and message queue
- **Git** - Version control

### Installing Prerequisites

#### macOS
```bash
brew install python@3.11 poetry docker docker-compose
```

#### Ubuntu/Debian
```bash
sudo apt update
sudo apt install python3.11 python3-pip docker.io docker-compose
curl -sSL https://install.python-poetry.org | python3 -
```

## Quick Start

### 1. Clone and Setup Environment

```bash
# Clone the repository
git clone <repository-url>
cd telegram-monorepo

# Copy environment template
cp .env.example .env

# Edit .env with your actual credentials
# At minimum, configure: DATABASE_URL, REDIS_URL, BOT_TOKEN, ADMIN_IDS
```

### 2. Install Dependencies

```bash
# Install Python dependencies
make install

# Install pre-commit hooks (recommended)
poetry run pre-commit install
```

### 3. Start Services with Docker Compose

```bash
# Build Docker images
make build

# Start all services (Postgres, Redis, API, Bot, Worker, Ingest)
make up

# View logs
make logs

# Stop all services
make down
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

## Database Migrations

### Running Migrations

```bash
# Run all pending migrations
make migrate

# Or using Poetry directly
poetry run alembic upgrade head
```

### Creating New Migrations

```bash
# Create a new migration (will prompt for message)
make revision

# Or using Poetry directly with custom message
poetry run alembic revision --autogenerate -m "Add user table"

# Always review the generated migration before committing!
```

### Migration Management

```bash
# View migration history
poetry run alembic history

# Downgrade one migration
poetry run alembic downgrade -1

# Downgrade to specific revision
poetry run alembic downgrade <revision_id>

# View current revision
poetry run alembic current
```

## Seeding Data

```bash
# Seed database with initial/test data
make seed

# Or using Poetry directly
poetry run python scripts/seed_data.py
```

## Development

### Local Development Workflow

1. **Start infrastructure services** (Postgres, Redis):
   ```bash
   docker-compose up -d postgres redis
   ```

2. **Run migrations**:
   ```bash
   make migrate
   ```

3. **Run services locally** (outside Docker for faster iteration):
   ```bash
   # In separate terminals
   make run-api
   make run-bot
   make run-worker
   make run-ingest
   ```

### Code Quality Tools

```bash
# Format code with Black
make format

# Lint with Ruff (with auto-fix)
make lint

# Type check with mypy
make typecheck

# Run tests
make test

# Run all CI checks (lint, typecheck, test)
make ci

# Clean temporary files
make clean
```

Or use Poetry commands directly:

```bash
poetry run black .
poetry run ruff check . --fix
poetry run mypy services/ shared/
poetry run pytest
```

### Pre-commit Hooks

Pre-commit hooks ensure code quality before committing. They run automatically on `git commit`:

```bash
# Install hooks (one-time setup)
poetry run pre-commit install

# Run manually on all files
poetry run pre-commit run --all-files

# Skip hooks (not recommended)
git commit --no-verify
```

Hooks included:
- **Black** - Code formatting
- **Ruff** - Linting with auto-fixes
- **Mypy** - Static type checking
- **Trailing whitespace** - Remove trailing spaces
- **YAML/TOML validation** - Check config files
- **Debug statements** - Detect leftover debug code

## Environment Variables

Configuration is managed through environment variables. See `.env.example` for all available options.

### Required Variables

```env
# Database
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/dbname

# Redis
REDIS_URL=redis://localhost:6379/0

# Telegram Bot
BOT_TOKEN=your_bot_token_here
API_ID=your_api_id_here
API_HASH=your_api_hash_here

# Admin Access
ADMIN_IDS=123456789,987654321
```

### Optional Variables

See `.env.example` for optional configuration including:
- Backfill settings
- Rate limiting
- External API keys
- Feature flags
- Logging configuration
- S3/storage settings

## Testing

### Running Tests

```bash
# Run all tests
make test

# Or with Poetry
poetry run pytest

# Run with coverage report
poetry run pytest --cov

# Run specific test file
poetry run pytest tests/test_example.py

# Run specific test function
poetry run pytest tests/test_example.py::test_function_name

# Run with markers
poetry run pytest -m "not integration"  # Skip integration tests
poetry run pytest -m "not slow"         # Skip slow tests

# Verbose output
poetry run pytest -v

# Stop on first failure
poetry run pytest -x
```

### Test Coverage

```bash
# Generate HTML coverage report
poetry run pytest --cov --cov-report=html

# Open coverage report in browser
open htmlcov/index.html  # macOS
xdg-open htmlcov/index.html  # Linux
```

## Makefile Targets Reference

| Target | Description |
|--------|-------------|
| `make help` | Show all available targets |
| `make install` | Install dependencies with Poetry |
| `make build` | Build Docker images |
| `make up` | Start all services with docker-compose |
| `make down` | Stop all services and remove containers |
| `make logs` | View logs from all services |
| `make restart` | Restart all services |
| `make migrate` | Run database migrations |
| `make revision` | Create a new migration revision |
| `make seed` | Seed database with initial data |
| `make format` | Format code with Black |
| `make lint` | Lint code with Ruff |
| `make typecheck` | Type check with mypy |
| `make test` | Run tests with pytest |
| `make ci` | Run all CI checks |
| `make clean` | Clean temporary files and caches |
| `make run-api` | Run API service locally |
| `make run-bot` | Run bot service locally |
| `make run-worker` | Run worker service locally |
| `make run-ingest` | Run ingest service locally |

## Troubleshooting

### Docker Issues

**Problem**: Docker containers won't start
```bash
# Check if ports are already in use
lsof -i :5432  # PostgreSQL
lsof -i :6379  # Redis
lsof -i :8000  # API

# Stop conflicting services
brew services stop postgresql  # macOS
sudo systemctl stop postgresql  # Linux

# Remove old containers and volumes
docker-compose down -v
docker system prune -a
```

**Problem**: Permission errors with Docker volumes
```bash
# On Linux, you may need to fix permissions
sudo chown -R $USER:$USER .
```

### Database Issues

**Problem**: Migration fails
```bash
# Check database connection
docker-compose exec postgres psql -U user -d appdb -c "SELECT version();"

# Reset database (WARNING: destroys all data)
docker-compose down -v
docker-compose up -d postgres redis
make migrate
```

**Problem**: Database out of sync
```bash
# Check current migration state
poetry run alembic current

# View migration history
poetry run alembic history

# Stamp database to specific revision (use with caution)
poetry run alembic stamp head
```

### Poetry/Dependency Issues

**Problem**: Dependency conflicts
```bash
# Clear Poetry cache
poetry cache clear pypi --all

# Remove lock file and reinstall
rm poetry.lock
poetry install
```

**Problem**: Poetry command not found
```bash
# Add Poetry to PATH (add to ~/.bashrc or ~/.zshrc)
export PATH="$HOME/.local/bin:$PATH"

# Or reinstall Poetry
curl -sSL https://install.python-poetry.org | python3 -
```

### Service Issues

**Problem**: Service crashes immediately
```bash
# Check service logs
docker-compose logs api
docker-compose logs bot

# Run service locally for better error messages
make run-api
```

**Problem**: Can't connect to Redis/Postgres from services
```bash
# When running locally, use localhost
# When running in Docker, use service names (postgres, redis)

# Verify services are running
docker-compose ps

# Test connections
docker-compose exec postgres pg_isready
docker-compose exec redis redis-cli ping
```

### Pre-commit Hook Issues

**Problem**: Pre-commit hooks fail
```bash
# Update hooks to latest versions
poetry run pre-commit autoupdate

# Clean and reinstall hooks
poetry run pre-commit clean
poetry run pre-commit install

# Run specific hook
poetry run pre-commit run black --all-files
```

**Problem**: Import errors in mypy hook
```bash
# Install stub packages if needed
poetry add --group dev types-redis types-requests
```

### Common Environment Issues

**Problem**: Environment variables not loading
```bash
# Verify .env file exists and is readable
cat .env

# Check for syntax errors (no spaces around =)
# ✅ CORRECT: DATABASE_URL=postgresql://...
# ❌ WRONG:   DATABASE_URL = postgresql://...

# Explicitly load .env for local runs
export $(cat .env | grep -v '^#' | xargs)
```

### Getting Help

1. **Check logs**: `make logs` or `docker-compose logs <service>`
2. **Verify environment**: Review `.env` file
3. **Check documentation**: This README and inline code comments
4. **Review migrations**: `poetry run alembic history`
5. **Clean restart**: `make down && make build && make up`

For persistent issues, check the project issue tracker or contact the team.
