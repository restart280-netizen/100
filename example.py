#!/usr/bin/env python3
"""Example demonstrating the business metrics analytics pipeline."""

from analytics.emitter import AnalyticsEmitter
from analytics.events import (
    CheckoutEvent,
    ConversionEvent,
    ProductViewEvent,
    RegistrationEvent,
    ROIEvent,
)
from analytics.metrics import MetricsAnalyzer
from analytics.observability import MetricsCollector, ObservabilityIntegration
from analytics.storage.local import LocalStorageBackend


def main():
    storage = LocalStorageBackend("data/example_events.jsonl")

    metrics_collector = MetricsCollector()
    observability = ObservabilityIntegration(metrics_collector)

    emitter = AnalyticsEmitter(storage_backend=storage, observers=[observability])

    print("=" * 80)
    print("BUSINESS METRICS ANALYTICS PIPELINE EXAMPLE")
    print("=" * 80)
    print()

    print("Emitting sample events...")
    emitter.emit(RegistrationEvent(user_id="user-001", channel="organic"))
    emitter.emit(ProductViewEvent(user_id="user-001", product_id="product-123"))
    emitter.emit(CheckoutEvent(user_id="user-001", cart_value=99.99))
    emitter.emit(ConversionEvent(user_id="user-001", order_value=99.99, currency="USD"))
    emitter.emit(ROIEvent(user_id="user-001", revenue=99.99, spend=25.0, campaign="summer-promo"))

    emitter.emit(RegistrationEvent(user_id="user-002", channel="paid"))
    emitter.emit(ProductViewEvent(user_id="user-002", product_id="product-456"))

    emitter.flush()

    print(f"Total events emitted: {len(emitter.get_buffered_events())}")
    print()

    events = storage.retrieve_all()
    analyzer = MetricsAnalyzer(events)
    report = analyzer.get_full_report()

    print("ANALYTICS REPORT")
    print("-" * 80)
    print(f"Total Events: {report['summary']['total_events']}")
    print(f"Unique Users: {report['summary']['unique_users']}")
    print(f"Registrations: {report['registrations']['total_registrations']}")
    print(f"Conversions: {report['conversions']['total_conversions']}")
    print(f"Conversion Rate: {report['conversions']['conversion_rate'] * 100:.2f}%")
    print(f"Total Revenue: ${report['conversions']['total_revenue']:.2f}")
    print()

    print("OBSERVABILITY METRICS")
    print("-" * 80)
    metrics = metrics_collector.get_metrics()
    print(f"Event Counts: {dict(metrics.get('event_counts', {}))}")
    print(f"ROI Ratio: {metrics.get('roi', {}).get('ratio', 'N/A')}")
    print()

    print("PROMETHEUS METRICS EXPORT")
    print("-" * 80)
    print(observability.export_prometheus_metrics())

    print("Health Status:")
    print(observability.get_health_status())


if __name__ == "__main__":
    main()
