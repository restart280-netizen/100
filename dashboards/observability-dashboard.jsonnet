local grafana = import 'grafonnet/grafana.libsonnet';
local dashboard = grafana.dashboard;
local row = grafana.row;
local prometheus = grafana.prometheus;
local graphPanel = grafana.graphPanel;
local singlestat = grafana.singlestat;

dashboard.new(
  'Observability Stack Dashboard',
  schemaVersion=16,
  refresh='30s',
  time_from='now-1h',
  tags=['observability', 'slo', 'fastapi'],
)
.addPanel(
  row.new(title='SLO Metrics'),
  gridPos={ x: 0, y: 0, w: 24, h: 1 }
)
.addPanel(
  singlestat.new(
    'Availability',
    datasource='Prometheus',
    format='percent',
    valueName='current',
    sparklineShow=true,
  )
  .addTarget(
    prometheus.target(
      'slo_availability',
      legendFormat='Availability',
    )
  )
  .addThreshold('99.9')
  .addThreshold('99.0'),
  gridPos={ x: 0, y: 1, w: 6, h: 4 }
)
.addPanel(
  singlestat.new(
    'P95 Latency',
    datasource='Prometheus',
    format='s',
    valueName='current',
    sparklineShow=true,
  )
  .addTarget(
    prometheus.target(
      'slo_latency_p95',
      legendFormat='P95 Latency',
    )
  )
  .addThreshold('0.5')
  .addThreshold('1.0'),
  gridPos={ x: 6, y: 1, w: 6, h: 4 }
)
.addPanel(
  singlestat.new(
    'P99 Latency',
    datasource='Prometheus',
    format='s',
    valueName='current',
    sparklineShow=true,
  )
  .addTarget(
    prometheus.target(
      'slo_latency_p99',
      legendFormat='P99 Latency',
    )
  )
  .addThreshold('1.0')
  .addThreshold('2.0'),
  gridPos={ x: 12, y: 1, w: 6, h: 4 }
)
.addPanel(
  singlestat.new(
    'Active Requests',
    datasource='Prometheus',
    format='none',
    valueName='current',
    sparklineShow=true,
  )
  .addTarget(
    prometheus.target(
      'active_requests',
      legendFormat='Active',
    )
  ),
  gridPos={ x: 18, y: 1, w: 6, h: 4 }
)
.addPanel(
  row.new(title='HTTP Metrics'),
  gridPos={ x: 0, y: 5, w: 24, h: 1 }
)
.addPanel(
  graphPanel.new(
    'Request Rate',
    datasource='Prometheus',
    format='reqps',
  )
  .addTarget(
    prometheus.target(
      'rate(http_requests_total[5m])',
      legendFormat='{{method}} {{endpoint}}',
    )
  ),
  gridPos={ x: 0, y: 6, w: 12, h: 8 }
)
.addPanel(
  graphPanel.new(
    'Request Duration',
    datasource='Prometheus',
    format='s',
  )
  .addTarget(
    prometheus.target(
      'histogram_quantile(0.95, rate(http_request_duration_seconds_bucket[5m]))',
      legendFormat='P95 {{method}} {{endpoint}}',
    )
  )
  .addTarget(
    prometheus.target(
      'histogram_quantile(0.99, rate(http_request_duration_seconds_bucket[5m]))',
      legendFormat='P99 {{method}} {{endpoint}}',
    )
  ),
  gridPos={ x: 12, y: 6, w: 12, h: 8 }
)
.addPanel(
  row.new(title='Service Metrics'),
  gridPos={ x: 0, y: 14, w: 24, h: 1 }
)
.addPanel(
  graphPanel.new(
    'Ingestion Jobs',
    datasource='Prometheus',
    format='ops',
  )
  .addTarget(
    prometheus.target(
      'rate(ingestion_jobs_total[5m])',
      legendFormat='{{status}}',
    )
  ),
  gridPos={ x: 0, y: 15, w: 8, h: 6 }
)
.addPanel(
  graphPanel.new(
    'Bot Interactions',
    datasource='Prometheus',
    format='ops',
  )
  .addTarget(
    prometheus.target(
      'rate(bot_interactions_total[5m])',
      legendFormat='{{interaction_type}} {{status}}',
    )
  ),
  gridPos={ x: 8, y: 15, w: 8, h: 6 }
)
.addPanel(
  graphPanel.new(
    'Service Durations',
    datasource='Prometheus',
    format='s',
  )
  .addTarget(
    prometheus.target(
      'histogram_quantile(0.95, rate(ingestion_job_duration_seconds_bucket[5m]))',
      legendFormat='Ingestion P95',
    )
  )
  .addTarget(
    prometheus.target(
      'histogram_quantile(0.95, rate(bot_response_duration_seconds_bucket[5m]))',
      legendFormat='Bot P95',
    )
  ),
  gridPos={ x: 16, y: 15, w: 8, h: 6 }
)
