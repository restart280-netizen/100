# Grafana Dashboards

This directory contains Grafana dashboard configurations for the observability stack.

## Dashboards

### observability-dashboard.jsonnet

Main dashboard showing:
- **SLO Metrics**: Availability, P95/P99 latency, active requests
- **HTTP Metrics**: Request rate and duration by endpoint
- **Service Metrics**: Ingestion jobs and bot interactions

## Usage

### Using Jsonnet

1. Install jsonnet and grafonnet:
```bash
go install github.com/google/go-jsonnet/cmd/jsonnet@latest
git clone https://github.com/grafana/grafonnet-lib.git
```

2. Generate JSON dashboard:
```bash
jsonnet -J grafonnet-lib observability-dashboard.jsonnet > observability-dashboard.json
```

3. Import the generated JSON into Grafana via UI or API:
```bash
curl -X POST http://admin:admin@localhost:3000/api/dashboards/db \
  -H "Content-Type: application/json" \
  -d @observability-dashboard.json
```

### Manual Import

1. Open Grafana UI
2. Go to Dashboards → Import
3. Upload the generated JSON file
4. Select Prometheus data source
5. Click Import

## Data Source Configuration

Ensure Prometheus is configured as a data source in Grafana:
- URL: `http://localhost:9090` (or your Prometheus endpoint)
- Access: Server (default)
- Scrape interval: 15s

## Prometheus Configuration

Add the following scrape config to `prometheus.yml`:

```yaml
scrape_configs:
  - job_name: 'fastapi-observability'
    scrape_interval: 15s
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics/prometheus'
```
