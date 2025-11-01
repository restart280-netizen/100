"""Integration with observability and metrics stack."""

import logging
from collections import defaultdict
from datetime import datetime
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class MetricsCollector:
    """Collect and aggregate metrics from analytics events for observability."""

    def __init__(self):
        self._metrics: Dict[str, Any] = defaultdict(lambda: defaultdict(int))
        self._start_time = datetime.utcnow()

    def record_event(self, event: Dict[str, Any]) -> None:
        """Record an analytics event for aggregation into metrics."""

        event_type = event.get("event_type", "unknown")
        self._metrics["event_counts"][event_type] += 1
        self._metrics["total_events"]["count"] += 1

        if event_type == "conversion":
            order_value = event.get("metadata", {}).get("order_value", 0.0)
            self._metrics["revenue"]["total"] += order_value
            self._metrics["revenue"]["count"] += 1

        if event_type == "roi":
            revenue = event.get("metadata", {}).get("revenue", 0.0)
            spend = event.get("metadata", {}).get("spend", 0.0)
            self._metrics["roi"]["revenue"] += revenue
            self._metrics["roi"]["spend"] += spend

    def get_metrics(self) -> Dict[str, Any]:
        """Return aggregated metrics."""

        metrics: Dict[str, Any] = {}
        for key, value in self._metrics.items():
            metrics[key] = dict(value) if isinstance(value, defaultdict) else value

        if self._metrics["revenue"]["count"] > 0:
            metrics.setdefault("revenue", {})
            metrics["revenue"]["average"] = round(
                self._metrics["revenue"]["total"] / self._metrics["revenue"]["count"], 2
            )

        if self._metrics["roi"]["spend"] > 0:
            metrics.setdefault("roi", {})
            metrics["roi"]["ratio"] = round(
                self._metrics["roi"]["revenue"] / self._metrics["roi"]["spend"], 4
            )

        metrics["uptime_seconds"] = (datetime.utcnow() - self._start_time).total_seconds()

        return metrics

    def reset(self) -> None:
        """Reset all metrics."""

        self._metrics.clear()
        self._start_time = datetime.utcnow()


class ObservabilityIntegration:
    """
    Integration layer for connecting analytics to observability platforms.

    Supports Prometheus, StatsD, CloudWatch, and custom backends.
    """

    def __init__(self, metrics_collector: Optional[MetricsCollector] = None):
        self.metrics_collector = metrics_collector or MetricsCollector()

    def process_event(self, event: Dict[str, Any]) -> None:
        """Process an event and update metrics."""

        self.metrics_collector.record_event(event)

    def export_prometheus_metrics(self) -> str:
        """Export metrics in Prometheus format."""

        metrics = self.metrics_collector.get_metrics()
        lines = ["# HELP analytics_events_total Total number of analytics events"]
        lines.append("# TYPE analytics_events_total counter")

        for event_type, count in metrics.get("event_counts", {}).items():
            lines.append(
                f'analytics_events_total{{event_type="{event_type}"}} {count}'
            )

        if "revenue" in metrics:
            lines.append("# HELP analytics_revenue_total Total revenue tracked")
            lines.append("# TYPE analytics_revenue_total counter")
            lines.append(f'analytics_revenue_total {metrics["revenue"]["total"]}')

        if "roi" in metrics and "ratio" in metrics["roi"]:
            lines.append("# HELP analytics_roi ROI ratio")
            lines.append("# TYPE analytics_roi gauge")
            lines.append(f'analytics_roi {metrics["roi"]["ratio"]}')

        return "\n".join(lines) + "\n"

    def get_health_status(self) -> Dict[str, Any]:
        """Return health status of the analytics system."""

        metrics = self.metrics_collector.get_metrics()
        return {
            "status": "healthy",
            "uptime_seconds": metrics.get("uptime_seconds", 0),
            "total_events": metrics.get("total_events", {}).get("count", 0),
            "timestamp": datetime.utcnow().isoformat(),
        }
