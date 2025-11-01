"""Integration tests for the analytics pipeline."""

import json
from pathlib import Path

import pytest

from analytics.emitter import AnalyticsEmitter
from analytics.metrics import MetricsAnalyzer
from analytics.observability import MetricsCollector, ObservabilityIntegration
from analytics.storage.local import LocalStorageBackend


@pytest.fixture
def temp_storage(tmp_path):
    events_file = tmp_path / "events.jsonl"
    storage = LocalStorageBackend(events_file)
    return storage


def simulate_flow(emitter: AnalyticsEmitter, user_count: int, conversions: int) -> None:
    for i in range(user_count):
        user_id = f"user-{i}"
        emitter.emit_registration(user_id=user_id)

        if i < conversions:
            emitter.emit_conversion(user_id=user_id, order_value=100.0)
            emitter.emit_roi(user_id=user_id, revenue=100.0, spend=20.0, campaign="test")


def test_events_stored_and_metrics_calculated(tmp_path, temp_storage):
    metrics_collector = MetricsCollector()
    observability = ObservabilityIntegration(metrics_collector)

    emitter = AnalyticsEmitter(storage_backend=temp_storage, observers=[observability])

    user_count = 20
    conversions = 5
    simulate_flow(emitter, user_count, conversions)
    emitter.flush()

    events = temp_storage.retrieve_all()

    assert len(events) == user_count + conversions * 2  # registrations + conversion + roi

    analyzer = MetricsAnalyzer(events)
    report = analyzer.get_full_report()

    conversion_rate = report["conversions"]["conversion_rate"]
    assert conversion_rate >= 0.15

    assert report["conversions"]["total_conversions"] == conversions
    assert report["registrations"]["total_registrations"] == user_count

    metrics = metrics_collector.get_metrics()

    assert metrics["event_counts"]["registration"] == user_count
    assert metrics["event_counts"]["conversion"] == conversions
    assert metrics["roi"]["ratio"] >= 4.0

    output_path = tmp_path / "observability_metrics.json"
    output_path.write_text(json.dumps(metrics))
    assert output_path.exists()
    assert json.loads(output_path.read_text())["event_counts"]["conversion"] == conversions
