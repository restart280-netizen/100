# FastAPI Service

Async FastAPI core service with orchestration capabilities.

## Features

- **Async FastAPI** with uvicorn/uvloop for high performance
- **Health Endpoints**: `/health`, `/health/ready`, `/health/live`
- **Structured Logging** with loguru
- **Configuration Management** with Pydantic Settings
- **Docker Support** with Docker Compose
- **Placeholder Routers** for chat, RAG, ingestion, and metrics

## Prerequisites

- Python 3.11+
- Poetry for dependency management
- Docker and Docker Compose (optional)

## Installation

### Using Poetry

```bash
# Install dependencies
poetry install

# Activate virtual environment
poetry shell
```

## Running the Application

### Local Development

```bash
# Using poetry
poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# Or with uvloop
poetry run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 --loop uvloop
```

### Using Docker Compose

```bash
# Build and start the service
docker-compose up --build

# Run in detached mode
docker-compose up -d

# Stop the service
docker-compose down
```

## Configuration

Configuration is managed through environment variables. Copy `.env.example` to `.env` and adjust as needed:

```bash
cp .env.example .env
```

### Available Settings

- `APP_NAME`: Application name (default: "FastAPI Service")
- `APP_VERSION`: Application version (default: "0.1.0")
- `ENVIRONMENT`: Environment (development/staging/production)
- `HOST`: Server host (default: "0.0.0.0")
- `PORT`: Server port (default: 8000)
- `DEBUG`: Debug mode (default: false)
- `LOG_LEVEL`: Logging level (default: "INFO")
- `CORS_ORIGINS`: Allowed CORS origins (default: "*")
- `API_V1_PREFIX`: API v1 prefix (default: "/api/v1")

## API Endpoints

### Health Endpoints

- `GET /health` - General health check
- `GET /health/ready` - Readiness probe (Kubernetes)
- `GET /health/live` - Liveness probe (Kubernetes)

### API v1 Endpoints (Placeholders)

- `POST /api/v1/chat` - Chat orchestration
- `POST /api/v1/rag/query` - RAG query
- `POST /api/v1/ingestion` - Data ingestion
- `GET /api/v1/metrics` - Metrics

## Testing

```bash
# Run all tests
poetry run pytest

# Run with coverage
poetry run pytest --cov=src/app --cov-report=html

# Run specific test file
poetry run pytest tests/test_health.py
```

## Development

### Project Structure

```
.
├── src/
│   └── app/
│       ├── __init__.py
│       ├── main.py              # FastAPI app initialization
│       ├── config.py            # Settings management
│       ├── logging_config.py    # Logging setup
│       └── routers/
│           ├── health.py        # Health endpoints
│           ├── chat.py          # Chat orchestration (placeholder)
│           ├── rag.py           # RAG endpoints (placeholder)
│           ├── ingestion.py     # Ingestion endpoints (placeholder)
│           └── metrics.py       # Metrics endpoints (placeholder)
├── tests/
│   ├── test_health.py
│   └── test_settings.py
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
└── README.md
```

## License

MIT
