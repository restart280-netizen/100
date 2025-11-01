# FastAPI Service

Secure async FastAPI service with comprehensive security features and orchestration capabilities.

## 🔐 Security Features

- **Authentication & Authorization**: JWT-based auth with RBAC
- **Input Validation**: XSS, SQL injection, and path traversal prevention
- **Rate Limiting**: Redis-based rate limiting with DDoS protection
- **Antivirus Scanning**: ClamAV integration for file uploads
- **Audit Logging**: Comprehensive security event logging
- **Secrets Management**: AWS Secrets Manager integration
- **Security Headers**: OWASP-recommended HTTP headers

## 🚀 Core Features

- **Async FastAPI** with uvicorn/uvloop for high performance
- **Health Endpoints**: `/health`, `/health/ready`, `/health/live`
- **Structured Logging** with loguru
- **Configuration Management** with Pydantic Settings
- **Docker Support** with Docker Compose
- **API Routers** for chat, RAG, ingestion, and metrics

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

### Authentication

- `POST /api/v1/auth/login` - User authentication
- `POST /api/v1/auth/verify-token` - JWT token verification
- `POST /api/v1/auth/api-key/validate` - API key validation

### API v1 Endpoints (Secure)

- `POST /api/v1/chat` - Secure chat orchestration (requires auth)
- `POST /api/v1/rag/query` - RAG query (requires auth)
- `POST /api/v1/ingestion/text` - Text data ingestion (requires auth)
- `POST /api/v1/ingestion/file` - File upload with antivirus scan (requires auth)
- `GET /api/v1/metrics` - Metrics (requires auth)

### Admin Endpoints

- `GET /admin/status` - System status (admin only)
- `GET /admin/audit-logs` - Audit logs (admin only)
- `POST /admin/action` - Admin actions (admin only)

## Testing

```bash
# Run all tests
poetry run pytest

# Run with coverage
poetry run pytest --cov=src/app --cov-report=html

# Run security tests
python scripts/security_test.py

# Run specific test file
poetry run pytest tests/test_health.py
```

## 🔒 Security Documentation

For detailed security information, see:
- **[Security README](SECURITY_README.md)** - Comprehensive security guide
- **[Threat Model](THREAT_MODEL.md)** - Security threat assessment
- **[Security Tests](tests/test_security.py)** - Security test suite

## 🛡️ Quick Security Setup

1. **Copy environment configuration**
   ```bash
   cp .env.example .env
   ```

2. **Start with security services**
   ```bash
   docker-compose up -d
   ```

3. **Run security validation**
   ```bash
   python scripts/security_test.py
   ```

4. **Test authentication**
   ```bash
   # Get JWT token
   curl -X POST "http://localhost:8000/api/v1/auth/login" \
        -d "username=admin&password=admin"
   
   # Use token for protected endpoint
   curl -X POST "http://localhost:8000/api/v1/chat/" \
        -H "Authorization: Bearer <token>" \
        -H "Content-Type: application/json" \
        -d '{"message": "Hello, secure world!"}'
   ```

## Development

### Project Structure

```
.
├── src/
│   └── app/
│       ├── __init__.py
│       ├── main.py              # FastAPI app initialization with security
│       ├── config.py            # Settings management with security config
│       ├── logging_config.py    # Logging setup
│       ├── security/            # 🔐 Security modules
│       │   ├── __init__.py
│       │   ├── auth.py          # Authentication & authorization
│       │   ├── validation.py    # Input validation & sanitization
│       │   ├── rate_limiting.py # Rate limiting & DDoS protection
│       │   ├── antivirus.py     # ClamAV integration
│       │   ├── audit.py         # Audit logging
│       │   └── secrets.py       # Secrets management
│       └── routers/
│           ├── health.py        # Health endpoints
│           ├── auth.py          # Authentication endpoints
│           ├── admin.py         # Admin endpoints
│           ├── chat.py          # Secure chat orchestration
│           ├── rag.py           # RAG endpoints (placeholder)
│           ├── ingestion.py     # Secure ingestion endpoints
│           └── metrics.py       # Metrics endpoints (placeholder)
├── tests/
│   ├── test_health.py
│   ├── test_settings.py
│   └── test_security.py        # 🛡️ Security test suite
├── scripts/
│   └── security_test.py        # 🔒 Security validation script
├── SECURITY_README.md           # 📚 Security documentation
├── THREAT_MODEL.md              # 🎯 Threat assessment
├── Dockerfile
├── docker-compose.yml
├── pyproject.toml
└── README.md
```

## License

MIT
