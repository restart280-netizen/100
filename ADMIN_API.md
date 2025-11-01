# Admin API

Admin API service for managing channels and filter templates with full CRUD operations, authentication, and observability features.

## Features

- **Channels CRUD**: Create, read, update, delete communication channels
- **Filter Templates CRUD**: Manage predefined filters for different roles (directors, IT, HR, etc.)
- **Authentication**: Token-based authentication with admin token and user ID allowlist
- **Ingest Signaling**: Automatic signaling to ingest service when channels are modified
- **Observability**: Structured logging, metrics, and health checks
- **CORS Support**: Configured for future web UI consumers
- **OpenAPI Documentation**: Auto-generated API docs with descriptions

## Quick Start

### Prerequisites

- Python 3.8+
- Redis server running
- Environment variables configured

### Installation

```bash
# Install dependencies
make install

# Start Redis (if not already running)
redis-server

# Run Admin API
make admin-api
```

### Environment Configuration

Copy `.env.example` to `.env` and configure:

```bash
# Authentication (required)
ADMIN_TOKEN=your-secret-admin-token-here
ALLOWED_USER_IDS=user1,user2,user3

# Database
DATABASE_URL=sqlite:///./admin.db

# Redis
REDIS_URL=redis://localhost:6379

# API Configuration
API_HOST=0.0.0.0
API_PORT=8000
API_PREFIX=/api/v1
```

## API Endpoints

### Health & Info

- `GET /health` - Health check
- `GET /health/services` - All services health
- `GET /` - Root endpoint
- `GET /api/v1/info` - API information

### Channels (`/api/v1/channels`)

- `GET /api/v1/channels/` - List channels (with pagination/filtering)
- `POST /api/v1/channels/` - Create channel
- `GET /api/v1/channels/{id}` - Get specific channel
- `PUT /api/v1/channels/{id}` - Update channel
- `DELETE /api/v1/channels/{id}` - Delete channel

### Filter Templates (`/api/v1/filters/templates`)

- `GET /api/v1/filters/templates/` - List templates (with pagination/filtering)
- `POST /api/v1/filters/templates/` - Create template
- `GET /api/v1/filters/templates/{id}` - Get specific template
- `GET /api/v1/filters/templates/role/{role}` - Get templates by role
- `GET /api/v1/filters/templates/roles` - List all roles
- `PUT /api/v1/filters/templates/{id}` - Update template
- `DELETE /api/v1/filters/templates/{id}` - Delete template

## Authentication

All API endpoints (except health checks) require authentication:

```bash
# Set admin token in Authorization header
Authorization: Bearer your-admin-token
```

## Testing

```bash
# Run API tests
make admin-test

# Or run manually
python test_admin_api.py
```

## API Documentation

When running in debug mode, OpenAPI documentation is available:

- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

## Channel Schema

```json
{
  "name": "slack-alerts",
  "description": "Alert notifications channel",
  "platform": "slack",
  "config": {
    "webhook_url": "https://hooks.slack.com/...",
    "channel": "#alerts"
  },
  "is_active": true
}
```

## Filter Template Schema

```json
{
  "name": "director-filters",
  "description": "Filters for director role",
  "role": "director",
  "filter_schema": {
    "keywords": ["urgent", "critical"],
    "channels": ["#alerts", "#management"],
    "priority": "high",
    "time_constraints": {
      "business_hours_only": true
    }
  },
  "is_active": true
}
```

## Observability

### Health Checks

```bash
curl http://localhost:8000/health
```

### Metrics

Prometheus metrics are available on the configured metrics port (default: 8001):

```bash
curl http://localhost:8001/metrics
```

### Logging

Structured logs include:
- Request/response details
- Error tracking
- Performance metrics
- Business events (channel modifications, etc.)

## Development

### Project Structure

```
services/api/
├── main.py              # FastAPI application
├── core/
│   ├── config.py         # Configuration settings
│   ├── auth.py          # Authentication dependencies
│   └── redis.py         # Redis client and signaling
├── models/
│   └── database.py       # SQLAlchemy models
├── schemas/
│   ├── channels.py       # Channel Pydantic schemas
│   └── filters.py       # Filter template Pydantic schemas
└── routers/
    ├── channels.py       # Channels CRUD router
    ├── filters.py        # Filter templates CRUD router
    └── health.py        # Health check router
```

### Running in Development

```bash
# Start with auto-reload
DEBUG=true make admin-api

# Or with custom settings
ADMIN_TOKEN=dev-token DATABASE_URL=sqlite:///dev.db python run_admin_api.py
```

## Production Considerations

1. **Security**: Use strong admin tokens and limit CORS origins
2. **Database**: Use PostgreSQL for production (update DATABASE_URL)
3. **Redis**: Configure Redis clustering for high availability
4. **Monitoring**: Set up Prometheus and Grafana dashboards
5. **Logging**: Enable JSON logging for log aggregation
6. **Rate Limiting**: Consider adding rate limiting middleware

## Troubleshooting

### Common Issues

1. **Database connection errors**: Check DATABASE_URL and ensure database is accessible
2. **Redis connection errors**: Verify Redis is running and REDIS_URL is correct
3. **Authentication failures**: Check ADMIN_TOKEN is properly set
4. **CORS issues**: Verify CORS_ORIGINS includes your frontend domain

### Debug Mode

Enable debug mode for detailed error messages and auto-reload:

```bash
DEBUG=true make admin-api
```

## Integration

### Ingest Service Signaling

When channels are created/updated/deleted, the Admin API automatically signals the ingest service via Redis:

```python
# Signal sent to "ingest:reload" channel
{
  "type": "channel_reload",
  "channel_id": 123,
  "timestamp": 1634567890.123
}
```

### Bot Integration

Filter templates are designed to be consumed by the bot service for role-based message filtering.

## License

This service follows the same license as the main project.
