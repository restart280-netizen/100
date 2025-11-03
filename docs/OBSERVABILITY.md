# Observability Stack Documentation

This document describes the comprehensive observability stack implemented in this FastAPI application.

## Overview

The observability stack includes:
- **Structured JSON Logging**: All logs are emitted in JSON format for easy parsing
- **OpenTelemetry Tracing**: Distributed tracing for request flows
- **Prometheus Metrics**: Comprehensive metrics collection and exposure
- **SLO Tracking**: Service Level Objective monitoring for latency and availability
- **S3 Export**: Batch export of logs and metrics to S3 for long-term storage

## Components

### 1. Structured Logging

**Location**: `app/observability/logging.py`

All logs are emitted in JSON format with the following fields:
- `asctime`: Timestamp
- `level`: Log level (INFO, WARNING, ERROR, etc.)
- `logger`: Logger name
- `module`: Module name
- `function`: Function name
- `line`: Line number
- `message`: Log message
- `trace_id`: OpenTelemetry trace ID (when available)
- `span_id`: OpenTelemetry span ID (when available)

**Example**:
```json
{
  "asctime": "2024-01-01 12:00:00,000",
  "level": "INFO",
  "logger": "app.routes.ingestion",
  "module": "ingestion",
  "function": "create_ingestion_job",
  "line": 23,
  "message": "Received ingestion job request",
  "job_id": "job-123",
  "record_count": 100
}
```

### 2. OpenTelemetry Tracing

**Location**: `app/observability/tracing.py`

Distributed tracing is automatically enabled for:
- All FastAPI endpoints (via FastAPIInstrumentor)
- Ingestion jobs
- Bot interactions

Traces can be exported to any OpenTelemetry-compatible backend (Jaeger, Zipkin, etc.) via OTLP.

**Configuration**:
```bash
export OTLP_ENDPOINT=http://localhost:4317
```

### 3. Prometheus Metrics

**Location**: `app/observability/metrics.py`

**Endpoint**: `GET /metrics/prometheus`

#### Available Metrics

**HTTP Metrics**:
- `http_requests_total`: Total HTTP requests (labels: method, endpoint, status)
- `http_request_duration_seconds`: HTTP request duration histogram
- `active_requests`: Current number of active requests

**Ingestion Metrics**:
- `ingestion_jobs_total`: Total ingestion jobs (labels: status)
- `ingestion_job_duration_seconds`: Ingestion job duration histogram

**Bot Metrics**:
- `bot_interactions_total`: Total bot interactions (labels: interaction_type, status)
- `bot_response_duration_seconds`: Bot response duration histogram

**SLO Metrics**:
- `slo_availability`: Current availability percentage
- `slo_latency_p95`: Current P95 latency
- `slo_latency_p99`: Current P99 latency

### 4. SLO Tracking

**Location**: `app/observability/slo.py`

**Endpoint**: `GET /metrics/slo`

Tracks Service Level Objectives with configurable targets:
- **Availability Target**: 99.9% (default)
- **P95 Latency Target**: 0.5s (default)
- **P99 Latency Target**: 1.0s (default)

SLO metrics are calculated over a sliding window (default: 1000 requests) and logged periodically.

**Example Response**:
```json
{
  "availability": 99.95,
  "latency_p95": 0.123,
  "latency_p99": 0.456,
  "availability_target": 99.9,
  "latency_p95_target": 0.5,
  "latency_p99_target": 1.0,
  "availability_met": true,
  "latency_p95_met": true,
  "latency_p99_met": true
}
```

### 5. S3 Export

**Location**: `app/observability/exporters/s3_exporter.py`

Exports logs and metrics to S3 in batches for long-term storage and analysis.

**Configuration**:
```bash
export S3_EXPORT_ENABLED=true
export S3_BUCKET=observability-data
export S3_PREFIX=observability
export S3_BATCH_SIZE=100
export S3_FLUSH_INTERVAL=60
export S3_ENDPOINT_URL=http://localhost:9000  # For MinIO/LocalStack
```

**Features**:
- Automatic batching (default: 100 entries)
- Periodic flushing (default: 60 seconds)
- Optional gzip compression
- Organized by date: `s3://{bucket}/{prefix}/logs/YYYY/MM/DD/logs_timestamp.json.gz`

## Usage

### Running Locally

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Run the application:
```bash
python -m uvicorn app.main:app --reload
```

3. Access the API:
- API docs: http://localhost:8000/docs
- Prometheus metrics: http://localhost:8000/metrics/prometheus
- SLO metrics: http://localhost:8000/metrics/slo

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `LOG_LEVEL` | Logging level | `INFO` |
| `OTLP_ENDPOINT` | OpenTelemetry collector endpoint | None |
| `S3_EXPORT_ENABLED` | Enable S3 export | `true` |
| `S3_BUCKET` | S3 bucket name | `observability-data` |
| `S3_PREFIX` | S3 key prefix | `observability` |
| `S3_BATCH_SIZE` | Batch size for S3 export | `100` |
| `S3_FLUSH_INTERVAL` | Flush interval in seconds | `60` |
| `S3_ENDPOINT_URL` | S3 endpoint URL (for MinIO/LocalStack) | None |

### Testing

Run the test suite:
```bash
pytest tests/ -v
```

Run with coverage:
```bash
pytest tests/ --cov=app --cov-report=html
```

### Integration with Observability Tools

#### Prometheus

Add to `prometheus.yml`:
```yaml
scrape_configs:
  - job_name: 'fastapi-app'
    scrape_interval: 15s
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics/prometheus'
```

#### Jaeger (OpenTelemetry)

Run Jaeger:
```bash
docker run -d --name jaeger \
  -p 4317:4317 \
  -p 16686:16686 \
  jaegertracing/all-in-one:latest
```

Set environment variable:
```bash
export OTLP_ENDPOINT=http://localhost:4317
```

#### Grafana

1. Import the dashboard from `dashboards/observability-dashboard.jsonnet`
2. Configure Prometheus data source
3. View real-time metrics and SLOs

#### MinIO (for S3)

Run MinIO locally:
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

## API Endpoints

### Health & Status
- `GET /health` - Health check
- `GET /ready` - Readiness check

### Metrics
- `GET /metrics/prometheus` - Prometheus metrics
- `GET /metrics/slo` - SLO metrics and status

### Ingestion
- `POST /ingestion/jobs` - Create ingestion job
- `GET /ingestion/jobs/{job_id}` - Get job status

### Bot
- `POST /bot/interact` - Bot interaction

## Example Requests

### Create Ingestion Job
```bash
curl -X POST http://localhost:8000/ingestion/jobs \
  -H "Content-Type: application/json" \
  -d '{
    "job_id": "job-123",
    "records": [
      {"id": 1, "data": "test1"},
      {"id": 2, "data": "test2"}
    ]
  }'
```

### Bot Interaction
```bash
curl -X POST http://localhost:8000/bot/interact \
  -H "Content-Type: application/json" \
  -d '{
    "interaction_type": "message",
    "user_id": "user-456",
    "message": "Hello, bot!"
  }'
```

### Get SLO Metrics
```bash
curl http://localhost:8000/metrics/slo
```

## Troubleshooting

### Logs not appearing in JSON format
- Ensure `setup_logging()` is called before any logging
- Check LOG_LEVEL environment variable

### Traces not appearing in Jaeger
- Verify OTLP_ENDPOINT is set correctly
- Ensure Jaeger is running and accepting OTLP on port 4317

### S3 export failures
- Check S3_BUCKET exists or can be created
- Verify AWS credentials are configured
- Check S3_ENDPOINT_URL for local testing

### Metrics not updating
- Access the endpoint to generate traffic
- Check `/metrics/prometheus` endpoint
- Verify middleware is properly configured
