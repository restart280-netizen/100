# Observability Healthchecks Project

A comprehensive observability framework for microservices with structured logging, metrics collection, and health monitoring.

## Features

- **Structured Logging**: JSON-formatted logs using `structlog` with configurable output
- **Metrics Collection**: Prometheus metrics for throughput, latency, and error rates
- **Health Checks**: Service-level health endpoints with Redis-based heartbeat tracking
- **Multi-Service Support**: API, Bot, and Worker service implementations
- **Docker Compose**: Complete containerized setup with monitoring stack
- **Grafana Dashboards**: Pre-configured visualization for metrics

## Architecture

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│   API       │    │    Bot      │    │   Worker    │
│  Service    │    │  Service    │    │  Service    │
└─────┬───────┘    └─────┬───────┘    └─────┬───────┘
      │                  │                  │
      └──────────────────┼──────────────────┘
                         │
                ┌────────▼────────┐
                │     Redis       │
                │ (Heartbeats)    │
                └────────┬────────┘
                         │
      ┌──────────────────┼──────────────────┐
      │                  │                  │
┌─────▼───────┐   ┌─────▼───────┐   ┌─────▼───────┐
│ Prometheus  │   │   Grafana   │   │   Health    │
│ (Metrics)   │   │ (Dashboard) │   │  Checks     │
└─────────────┘   └─────────────┘   └─────────────┘
```

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Make (optional, for convenience commands)

### 1. Start All Services

```bash
make quick-start
```

Or manually:

```bash
docker-compose build
docker-compose up -d
```

### 2. Verify Services

```bash
make health
```

### 3. Access Services

- **API Service**: http://localhost:8000
- **API Health**: http://localhost:8000/health
- **Bot Health**: http://localhost:8002/health
- **Worker Health**: http://localhost:8004/health
- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3000 (admin/admin)

## Services

### API Service

FastAPI-based web service with comprehensive observability:

- **Port**: 8000 (HTTP), 8001 (Metrics)
- **Health Endpoint**: `/health`
- **Services Health**: `/health/services`
- **Test Endpoint**: `/api/test`

### Bot Service

Background processing service with health monitoring:

- **Port**: 8002 (Health), 8003 (Metrics)
- **Health Endpoint**: `/health`
- **Stats Endpoint**: `/stats`
- **Simulates**: Message processing with occasional errors

### Worker Service

Queue-based task processing service:

- **Port**: 8004 (Health), 8005 (Metrics)
- **Health Endpoint**: `/health`
- **Stats Endpoint**: `/stats`
- **Simulates**: Background task processing

## Observability Features

### Structured Logging

All services use structured logging with the following configuration:

```bash
# Log level
LOG_LEVEL=INFO  # DEBUG, INFO, WARNING, ERROR, CRITICAL

# Output format
LOG_JSON=true   # true for JSON, false for pretty printing

# Service identification
SERVICE_NAME=api
SERVICE_VERSION=1.0.0
```

**Example Log Output (JSON):**
```json
{
  "service": "api",
  "level": "info",
  "message": "HTTP request completed",
  "method": "GET",
  "path": "/health",
  "status_code": "200",
  "duration_ms": 12.34,
  "timestamp": "2024-01-01T12:00:00Z"
}
```

### Metrics Collection

Prometheus metrics are automatically collected for:

- **HTTP Requests**: Count, duration, status codes
- **Message Processing**: Count, duration, success/failure rates
- **Error Tracking**: Count by error type
- **Resource Usage**: Active connections, queue sizes
- **Service Heartbeats**: Last seen timestamps

**Key Metrics:**
- `http_requests_total` - HTTP request count
- `processing_duration_seconds` - Message processing time
- `errors_total` - Error count by type
- `active_connections` - Current active connections
- `queue_size` - Current queue sizes
- `service_heartbeat` - Service heartbeat timestamp

**Access Metrics:**
- API: http://localhost:8001/metrics
- Bot: http://localhost:8003/metrics
- Worker: http://localhost:8005/metrics

### Health Checks

Each service provides comprehensive health checks:

```json
{
  "service": "api",
  "status": "healthy",
  "timestamp": 1704067200,
  "checks": {
    "redis": {
      "status": "healthy",
      "message": "Redis connection successful",
      "details": {
        "response_time_ms": 2.1
      }
    }
  }
}
```

**Health Status Levels:**
- `healthy` - All checks passing
- `degraded` - Some checks failing but service functional
- `unhealthy` - Critical failures

### Heartbeat Tracking

Services update heartbeats in Redis every 30 seconds:

```bash
# Check all service heartbeats
curl http://localhost:8000/health/services

# Redis keys
heartbeat:api
heartbeat:bot
heartbeat:worker
```

## Configuration

### Environment Variables

```bash
# Service Configuration
SERVICE_NAME=api              # Service identifier
SERVICE_VERSION=1.0.0         # Service version

# Logging Configuration
LOG_LEVEL=INFO                # Log level
LOG_JSON=true                 # JSON vs pretty output

# Metrics Configuration
METRICS_ENABLED=true          # Enable metrics collection
METRICS_PORT=8001             # Metrics server port

# Redis Configuration
REDIS_URL=redis://localhost:6379  # Redis connection string

# API Configuration
API_PORT=8000                 # API server port
```

### Docker Compose

The `docker-compose.yml` includes:

- **Redis**: For heartbeat storage
- **Prometheus**: Metrics collection (port 9090)
- **Grafana**: Metrics visualization (port 3000)
- **Services**: API, Bot, Worker with health checks

## Development

### Local Development

Install dependencies:

```bash
make install
```

Run individual services:

```bash
# API service
make dev-api

# Bot service  
make dev-bot

# Worker service
make dev-worker
```

### Code Quality

```bash
# Lint code
make lint

# Format code
make format

# Run tests
make test
```

### Adding New Services

1. Create service file in `services/`
2. Import shared observability modules:

```python
from shared.logging import configure_logging, get_logger
from shared.metrics import get_metrics_collector, initialize_metrics
from shared.health import get_health_manager, initialize_health
```

3. Initialize observability:

```python
configure_logging()
initialize_metrics("service_name", start_server=True)
initialize_health("service_name", enable_heartbeat=True)
```

4. Add health endpoint:

```python
@app.get("/health")
async def health_check():
    health_status = await get_health_manager().check_health()
    return health_status
```

## Monitoring

### Prometheus

Access at http://localhost:9090

**Key Queries:**
- Service health: `up{job="api"}`
- Request rate: `rate(http_requests_total[5m])`
- Error rate: `rate(errors_total[5m])`
- Response time: `histogram_quantile(0.95, http_request_duration_seconds)`

### Grafana

Access at http://localhost:3000 (admin/admin)

**Setup:**
1. Add Prometheus data source: `http://prometheus:9090`
2. Import dashboards or create custom ones

**Recommended Dashboards:**
- Service Overview
- Request Metrics
- Error Tracking
- Resource Usage

## Troubleshooting

### Common Issues

**Services not starting:**
```bash
# Check logs
make logs

# Check Docker status
docker-compose ps
```

**Health checks failing:**
```bash
# Check Redis connection
docker-compose exec redis redis-cli ping

# Check service logs
make logs-api
```

**Metrics not available:**
```bash
# Check Prometheus targets
curl http://localhost:9090/api/v1/targets

# Verify metrics endpoints
curl http://localhost:8001/metrics
```

### Debug Commands

```bash
# Service health
make health

# Metrics endpoints
make metrics

# Prometheus targets
make prometheus-targets

# Service heartbeats
make service-heartbeats
```

## Production Considerations

### Security

- Use environment variables for sensitive configuration
- Enable authentication for monitoring endpoints
- Secure Redis with password and TLS
- Network isolation between services

### Scaling

- Horizontal scaling with load balancers
- Metrics aggregation across instances
- Distributed tracing for request correlation
- Log aggregation with ELK stack

### Performance

- Metrics sampling for high-throughput services
- Async health checks to prevent blocking
- Connection pooling for Redis
- Optimized log levels for production

## Contributing

1. Follow existing code patterns
2. Add tests for new features
3. Update documentation
4. Ensure observability features are included

## License

This project is licensed under the MIT License.
