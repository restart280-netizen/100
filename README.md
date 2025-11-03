# Microservices Architecture

A containerized microservices application with multiple services orchestrated via Docker Compose.

## Services

- **API Service** - FastAPI REST API (port 8000)
- **Bot Service** - FastAPI webhook service (port 8001)
- **Ingest Service** - Data ingestion service
- **Worker Service** - Background job processor
- **PostgreSQL** - Database (port 5432)
- **Redis** - Cache and message broker (port 6379)

## Prerequisites

- Docker
- Docker Compose
- Make (optional, for convenience commands)

## Getting Started

### Build and Start Services

```bash
# Build all images
make build

# Start all services
make up

# View logs
make logs
```

### Using Docker Compose Directly

```bash
# Build and start
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

## Database Migrations

### Run Migrations

```bash
# Run all pending migrations
make migrate-up

# Or using docker-compose directly
docker-compose run --rm migrations
```

### Create New Migration

```bash
# Create a new migration
make migrate-create NAME=add_users_table

# Or using docker-compose directly
docker-compose run --rm migrations poetry run alembic revision --autogenerate -m "add_users_table"
```

### Rollback Migration

```bash
# Rollback last migration
make migrate-down
```

## API Endpoints

### API Service (http://localhost:8000)

- `GET /` - Service info
- `GET /health` - Health check
- `POST /items` - Create item
- `GET /items` - List items

### Bot Service (http://localhost:8001)

- `GET /` - Service info
- `GET /health` - Health check
- `POST /webhook` - Webhook endpoint

## Service Architecture

```
┌─────────────┐     ┌─────────────┐
│     API     │     │     Bot     │
│  (FastAPI)  │     │  (FastAPI)  │
└──────┬──────┘     └──────┬──────┘
       │                   │
       ├───────────┬───────┤
       │           │       │
   ┌───▼───┐   ┌───▼───┐  │
   │Postgres│   │ Redis │◄─┤
   └───▲───┘   └───▲───┘  │
       │           │       │
   ┌───┴───┐   ┌───┴───┐  │
   │Ingest │   │Worker │◄─┘
   └───────┘   └───────┘
```

## Environment Variables

Services are configured via environment variables in `docker-compose.yml`:

- `DATABASE_URL` - PostgreSQL connection string
- `REDIS_URL` - Redis connection string
- `API_PORT` - API service port (default: 8000)
- `BOT_PORT` - Bot service port (default: 8001)

## Health Checks

All services include health checks:

- **PostgreSQL**: `pg_isready` command
- **Redis**: `redis-cli ping` command
- **API**: HTTP GET to `/health` endpoint
- **Bot**: HTTP GET to `/health` endpoint

## Development

### Install Dependencies Locally

```bash
poetry install
```

### Run Services Locally

```bash
# API service
poetry run python -m services.api.main

# Bot service
poetry run python -m services.bot.main

# Ingest service
poetry run python -m services.ingest.main

# Worker service
poetry run python -m services.worker.main
```

## Cleaning Up

```bash
# Stop and remove all containers, volumes, and images
make clean

# Or using docker-compose
docker-compose down -v --rmi all
```
