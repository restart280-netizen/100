# Business Metrics & Observability

## Overview

This document describes the business metrics instrumentation implemented for the product analytics pipeline. It introduces the event taxonomy, storage backends, observability integration, and dashboarding/reporting workflows.

## Event Taxonomy

The system captures the following primary events:

| Event Type     | Description                                                | Key Metadata                         |
| -------------- | ---------------------------------------------------------- | ------------------------------------ |
| `registration` | Fired when a new user completes registration               | `channel` (acquisition channel)      |
| `product_view` | User views a product detail page                           | `product_id`                         |
| `checkout`     | User enters the checkout flow                              | `cart_value`                         |
| `conversion`   | User successfully converts (e.g. completes a purchase)     | `order_value`, `currency`            |
| `roi`          | Marketing ROI snapshot linked to a user or campaign        | `revenue`, `spend`, `campaign`, `roi`|

Each event is stored as structured JSON (NDJSON/JSONL) with the following schema:

```json
{
  "event_id": "uuid-4",
  "event_type": "registration",
  "user_id": "user-0001",
  "timestamp": "2024-11-01T21:25:11.123456",
  "metadata": {
    "channel": "organic"
  }
}
```

## Storage & Data Flow

1. **Emitters** (`analytics.emitter.AnalyticsEmitter`) publish events.
2. **Storage backends** persist events. The default backend writes JSON Lines to `data/events.jsonl`. An S3-compatible backend (`analytics.storage.s3.S3StorageBackend`) is available for cloud deployments.
3. **Observers** (e.g. `analytics.observability.ObservabilityIntegration`) subscribe to the emitter and update aggregate metrics for monitoring.
4. **Metrics analyzers** (`analytics.metrics.MetricsAnalyzer`) read historical events and compute funnel, revenue, and ROI metrics.
5. **Dashboards & Reporting** scripts transform metrics into human-readable summaries.

```
User Journey → AnalyticsEmitter → Storage Backend ─┬─> Data Lake / Warehouse
                                                  └─> Observability Integration → Monitoring Stack
```

## Observability

The observability layer maintains aggregate counters and gauges that can be exposed to systems such as Prometheus, Datadog, or CloudWatch.

Key metrics tracked:

- `analytics_events_total{event_type="..."}`: Count of events by type.
- `analytics_revenue_total`: Total revenue from conversion events.
- `analytics_roi`: ROI ratio derived from ROI events.
- `uptime_seconds`: Time since the collector started (health indicator).

`ObservabilityIntegration.export_prometheus_metrics()` renders these metrics in a Prometheus-compatible text format, enabling easy scraping by monitoring agents. The health endpoint (`ObservabilityIntegration.get_health_status()`) surfaces status and event volumes for dashboards.

## Business Metrics

Core KPIs derived from the event stream:

- **Registrations**
  - Total registrations
  - Registrations by acquisition channel
- **Conversion Funnel**
  - Conversion rate (conversions / registrations)
  - Stage counts and drop-off between stages: registration → product view → checkout → conversion
- **Revenue**
  - Total revenue
  - Average order value
- **ROI**
  - Total revenue vs. spend
  - ROI ratio (revenue ÷ spend)
  - ROI by campaign

Acceptance criteria include verifying a simulated conversion rate ≥ 15%, which our automated tests cover.

## Dashboards & Reporting

- `dashboards/generate_dashboards.py`: Generates JSON, text, and HTML dashboards summarizing KPIs.
- `scripts/reporting.py`: CLI for exporting metrics to JSON, CSV, and human-readable summary formats.
- Output targets default to the `dashboards_output/` and `metrics_output/` directories.

Example usage:

```bash
python scripts/simulate_events.py          # Generate synthetic events
python dashboards/generate_dashboards.py   # Build dashboards from stored events
python scripts/reporting.py --format all   # Export JSON, CSV, and summary reports
```

## Testing

Pytest test suites under `tests/` validate:

- Event schema and metadata (`tests/test_events.py`)
- Pipeline integration, observability, and ROI calculations (`tests/test_pipeline.py`)
- Conversion rate threshold compliance (`tests/test_conversion_threshold.py`)

These tests ensure the pipeline stores events successfully, maintains ≥15% conversion benchmark in simulations, and exports observability metrics.

## Monitoring & Runbooks

1. **Event storage health**
   - Monitor for gaps in `analytics_events_total` growth.
   - Alert on zero events over expected intervals.

2. **Conversion rate tracking**
   - Establish alerts if conversion rate drops below 15%.
   - Investigate funnel drop-offs by stage to diagnose UX issues.

3. **ROI monitoring**
   - Track ROI ratios by campaign; alert if ROI < 1.0 for sustained periods.
   - Compare spend vs. revenue to optimize marketing spend allocation.

4. **Data export health**
   - Validate dashboards and reports generation cron results.
   - Ensure S3 uploads (if enabled) succeed; retry failed batches.

5. **Playbook**
   - **Low registrations**: Verify acquisition channels; inspect marketing campaigns.
   - **Low conversion rate**: Review product-view → checkout drop-offs, run UX tests.
   - **Negative ROI**: Rebalance campaign budgets, pause underperforming campaigns.

## Extending the System

- **Additional events**: Add new dataclasses under `analytics.events` and update dispatch logic.
- **Custom storage**: Implement new backends inheriting from `StorageBackend`.
- **Observability adapters**: Extend `ObservabilityIntegration` to push metrics to the desired platform.
- **Real-time analytics**: Integrate with event streaming platforms (e.g., Kafka) by emitting events downstream.

## Data Governance

- Store PII (e.g., email) outside event payloads or encrypt fields before emission.
- Enforce retention policies on the storage backend (S3 lifecycle rules).
- Audit logs for event ingestion should be maintained for compliance.

## Quick Start

1. Run simulation: `python scripts/simulate_events.py`
2. Generate dashboards: `python dashboards/generate_dashboards.py`
3. Inspect metrics: `cat metrics_output/business_metrics.json`
4. Export Prometheus metrics: `python -c "from analytics.observability import ObservabilityIntegration; print(ObservabilityIntegration().export_prometheus_metrics())"`

This provides a complete end-to-end setup for tracking business KPIs, observing system health, and generating insights dashboards.
