"""Test conversion rate meets the 15% threshold requirement."""

from analytics.emitter import AnalyticsEmitter
from analytics.metrics import MetricsAnalyzer
from analytics.storage.local import LocalStorageBackend


def test_conversion_rate_exceeds_15_percent(tmp_path):
    events_file = tmp_path / "events.jsonl"
    storage = LocalStorageBackend(events_file)
    emitter = AnalyticsEmitter(storage_backend=storage)

    user_count = 100
    conversion_count = 20

    for i in range(user_count):
        user_id = f"user-{i:03d}"
        emitter.emit_registration(user_id=user_id)

        if i < conversion_count:
            emitter.emit_conversion(user_id=user_id, order_value=150.0)

    events = storage.retrieve_all()
    analyzer = MetricsAnalyzer(events)
    report = analyzer.get_full_report()

    conversion_rate = report["conversions"]["conversion_rate"]

    assert conversion_rate >= 0.15, f"Conversion rate {conversion_rate:.2%} is below 15% threshold"
    assert report["conversions"]["total_conversions"] == conversion_count
    assert report["registrations"]["total_registrations"] == user_count

    print(f"✓ Conversion rate: {conversion_rate:.2%} (threshold: 15%)")
