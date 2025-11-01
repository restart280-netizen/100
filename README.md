# Product Analytics Platform

A comprehensive business metrics and analytics system for tracking registrations, conversion funnels, and ROI metrics.

## Features

- **Event Emitter**: Capture structured product analytics events
- **Storage Backends**: Local filesystem and S3-compatible cloud storage
- **Business Metrics**: Track registrations, conversions, and ROI
- **Conversion Funnel**: Analyze user journey drop-offs
- **Observability Integration**: Export metrics for Prometheus, CloudWatch, etc.
- **Dashboards**: Automated reporting with JSON, HTML, and text formats

## Quick Start

### Installation

```bash
# Python 3.9+ required
python3 -m pip install -r requirements.txt
```

### Run Simulation

Generate sample analytics events:

```bash
python scripts/simulate_events.py
```

### Generate Dashboards

Create analytics dashboards from captured events:

```bash
python dashboards/generate_dashboards.py
```

View the HTML dashboard at `dashboards_output/dashboard.html`.

### Generate Reports

Export metrics to various formats:

```bash
python scripts/reporting.py --format all --output-dir metrics_output
```

## Testing

Run the test suite:

```bash
pytest tests/ -v
```

The tests validate:
- Event schema and metadata
- Pipeline integration
- Conversion rate threshold (≥15%)
- Observability metrics

## Architecture

```
┌─────────────┐
│   Events    │  RegistrationEvent, ConversionEvent, ROIEvent
└──────┬──────┘
       │
       ▼
┌─────────────────┐
│ AnalyticsEmitter│  Emit events to storage + notify observers
└────────┬────────┘
         │
         ├──────────────┬────────────────┐
         ▼              ▼                ▼
  ┌───────────┐  ┌──────────────┐  ┌───────────┐
  │  Storage  │  │ Observability│  │  Metrics  │
  │  Backend  │  │ Integration  │  │ Analyzer  │
  └───────────┘  └──────────────┘  └───────────┘
       │                │                  │
       │                ▼                  ▼
       │         Monitoring Stack    Dashboards
       │
       ▼
  Data Warehouse
```

## Event Types

| Event         | Description                          |
|---------------|--------------------------------------|
| registration  | User completes registration          |
| product_view  | User views a product                 |
| checkout      | User begins checkout                 |
| conversion    | User completes purchase              |
| roi           | Marketing ROI metrics                |

## Documentation

Detailed documentation is available in `docs/`:

- [Business Metrics Guide](docs/business_metrics.md) - Complete reference for metrics, observability, and monitoring

## Configuration

By default, the system stores:
- Events: `data/events.jsonl`
- Metrics: `metrics_output/business_metrics.json`
- Dashboards: `dashboards_output/`

Configure paths in `analytics/config.py` or via constructor arguments.

## Storage Backends

### Local Storage (Default)

Events stored as JSON Lines in `data/events.jsonl`.

### S3 Storage

For production use, configure S3 storage:

```python
from analytics.storage.s3 import S3StorageBackend
from analytics.emitter import AnalyticsEmitter

storage = S3StorageBackend(
    bucket="analytics-events",
    prefix="production/",
    region="us-east-1"
)

emitter = AnalyticsEmitter(storage_backend=storage)
```

## Observability

Export metrics in Prometheus format:

```python
from analytics.observability import ObservabilityIntegration

observability = ObservabilityIntegration()
metrics = observability.export_prometheus_metrics()
print(metrics)
```

Integrate with monitoring systems like Prometheus, Datadog, or CloudWatch.

## License

MIT License
