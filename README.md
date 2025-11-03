# FastAPI Observability Stack

A comprehensive observability stack for FastAPI applications featuring structured logging, OpenTelemetry tracing, Prometheus metrics, SLO tracking, and S3 export capabilities.

## Features

- ✅ **Structured JSON Logging**: All logs emitted in parseable JSON format
- ✅ **OpenTelemetry Tracing**: Distributed tracing with OTLP export
- ✅ **Prometheus Metrics**: Comprehensive metrics for HTTP, ingestion, and bot services
- ✅ **SLO Tracking**: Real-time Service Level Objective monitoring
- ✅ **S3 Export**: Batch export of logs and metrics to S3
- ✅ **Grafana Dashboards**: Pre-configured dashboards for visualization
- ✅ **Full Test Coverage**: Unit tests for all observability components

## Quick Start

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd <repository-name>

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Run the Application

```bash
# Basic run
python -m uvicorn app.main:app --reload

# With custom configuration
LOG_LEVEL=DEBUG OTLP_ENDPOINT=http://localhost:4317 python -m uvicorn app.main:app --reload
```

### Access the Application

- **API Documentation**: http://localhost:8000/docs
- **Prometheus Metrics**: http://localhost:8000/metrics/prometheus
- **SLO Metrics**: http://localhost:8000/metrics/slo
- **Health Check**: http://localhost:8000/health

## Architecture

```
app/
├── main.py                      # FastAPI application entry point
├── routes/                      # API route handlers
│   ├── health.py               # Health checks
│   ├── ingestion.py            # Data ingestion endpoints
│   ├── bot.py                  # Bot interaction endpoints
│   └── metrics.py              # Metrics endpoints
├── services/                    # Business logic
│   ├── ingestion.py            # Ingestion service
│   └── bot.py                  # Bot service
└── observability/              # Observability components
    ├── logging.py              # JSON logging setup
    ├── tracing.py              # OpenTelemetry tracing
    ├── metrics.py              # Prometheus metrics
    ├── slo.py                  # SLO tracking
    └── exporters/              
        └── s3_exporter.py      # S3 batch exporter
```

## Configuration

Configuration via environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `LOG_LEVEL` | Logging level (DEBUG, INFO, WARNING, ERROR) | `INFO` |
| `OTLP_ENDPOINT` | OpenTelemetry collector endpoint | None |
| `S3_EXPORT_ENABLED` | Enable S3 export | `true` |
| `S3_BUCKET` | S3 bucket name | `observability-data` |
| `S3_PREFIX` | S3 key prefix | `observability` |
| `S3_BATCH_SIZE` | Batch size for S3 export | `100` |
| `S3_FLUSH_INTERVAL` | Flush interval in seconds | `60` |
| `S3_ENDPOINT_URL` | S3 endpoint (for MinIO/LocalStack) | None |

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html

# Run specific test file
pytest tests/test_logging.py -v
```

## Observability Components

### 1. Structured Logging

All logs are emitted in JSON format with trace context:

```json
{
  "asctime": "2024-01-01 12:00:00,000",
  "level": "INFO",
  "logger": "app.routes.ingestion",
  "message": "Ingestion job completed",
  "job_id": "job-123",
  "trace_id": "abc123",
  "span_id": "def456"
}
```

### 2. OpenTelemetry Tracing

Automatic instrumentation of:
- FastAPI endpoints
- Ingestion jobs
- Bot interactions

### 3. Prometheus Metrics

Key metrics exposed:
- `http_requests_total` - Total HTTP requests
- `http_request_duration_seconds` - Request latency
- `ingestion_jobs_total` - Ingestion job count
- `bot_interactions_total` - Bot interaction count
- `slo_availability` - Current availability
- `slo_latency_p95` - P95 latency
- `slo_latency_p99` - P99 latency

### 4. SLO Tracking

Monitors:
- **Availability**: 99.9% target
- **P95 Latency**: 0.5s target
- **P99 Latency**: 1.0s target

Access at: `GET /metrics/slo`

### 5. S3 Export

Automatically exports logs and metrics to S3 in batches with:
- Configurable batch size and flush interval
- Optional gzip compression
- Date-based partitioning

## Integration Examples

### Prometheus Setup

`prometheus.yml`:
```yaml
scrape_configs:
  - job_name: 'fastapi-app'
    scrape_interval: 15s
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics/prometheus'
```

### Jaeger Setup

```bash
docker run -d --name jaeger \
  -p 4317:4317 \
  -p 16686:16686 \
  jaegertracing/all-in-one:latest
```

Then set: `export OTLP_ENDPOINT=http://localhost:4317`

### MinIO Setup (for S3)

```bash
docker run -d --name minio \
  -p 9000:9000 \
  -p 9001:9001 \
  -e MINIO_ROOT_USER=minioadmin \
  -e MINIO_ROOT_PASSWORD=minioadmin \
  minio/minio server /data --console-address ":9001"
```

Configure:
```bash
export S3_ENDPOINT_URL=http://localhost:9000
export AWS_ACCESS_KEY_ID=minioadmin
export AWS_SECRET_ACCESS_KEY=minioadmin
```

## Grafana Dashboards

Pre-configured dashboard available in `dashboards/observability-dashboard.jsonnet`

Generate and import:
```bash
jsonnet -J grafonnet-lib dashboards/observability-dashboard.jsonnet > dashboard.json
```

Then import via Grafana UI.

## Example API Calls

### Create Ingestion Job
```bash
curl -X POST http://localhost:8000/ingestion/jobs \
  -H "Content-Type: application/json" \
  -d '{
    "job_id": "job-123",
    "records": [{"id": 1, "data": "test"}]
  }'
```

### Bot Interaction
```bash
curl -X POST http://localhost:8000/bot/interact \
  -H "Content-Type: application/json" \
  -d '{
    "interaction_type": "message",
    "user_id": "user-456",
    "message": "Hello!"
  }'
```

## Documentation

- [Observability Stack Documentation](docs/OBSERVABILITY.md) - Detailed observability guide
- [Dashboard Configuration](dashboards/README.md) - Grafana setup instructions

## Acceptance Criteria ✅

- ✅ Local run emits traces and metrics
- ✅ Unit tests verify JSON log structure
- ✅ S3 mock receives exported data (tested in `test_s3_exporter.py`)
- ✅ SLO calculations are logged (available at `/metrics/slo`)

## License

MIT

## Contributing

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request
