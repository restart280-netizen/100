#!/usr/bin/env python3
"""Simulate product analytics events for testing the business metrics pipeline."""

import random
from datetime import datetime
from pathlib import Path
from typing import List

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from analytics.config import default_config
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


def simulate_user_journey(emitter: AnalyticsEmitter, user_id: str, conversion_probability: float) -> None:
    channel = random.choice(["organic", "paid", "referral"])
    emitter.emit(RegistrationEvent(user_id=user_id, channel=channel))

    product_ids = ["prod-100", "prod-200", "prod-300"]
    for product_id in random.sample(product_ids, k=random.randint(1, len(product_ids))):
        emitter.emit(ProductViewEvent(user_id=user_id, product_id=product_id))

    if random.random() < 0.7:  # User proceeds to checkout
        cart_value = round(random.uniform(50, 200), 2)
        emitter.emit(CheckoutEvent(user_id=user_id, cart_value=cart_value))

    if random.random() < conversion_probability:
        order_value = round(random.uniform(50, 500), 2)
        emitter.emit(ConversionEvent(user_id=user_id, order_value=order_value))

        # ROI events tied to marketing campaigns
        campaign = f"campaign-{random.choice(['A', 'B', 'C'])}"
        spend = round(order_value * random.uniform(0.2, 0.5), 2)
        emitter.emit(ROIEvent(user_id=user_id, revenue=order_value, spend=spend, campaign=campaign))


def run_simulation(user_count: int = 200, conversion_probability: float = 0.25) -> None:
    config = default_config()
    storage = LocalStorageBackend(config.event_log_path)

    metrics_collector = MetricsCollector()
    observability = ObservabilityIntegration(metrics_collector)

    emitter = AnalyticsEmitter(storage_backend=storage, observers=[observability])

    random.seed(42)
    user_ids: List[str] = [f"user-{i:04d}" for i in range(user_count)]

    for user_id in user_ids:
        simulate_user_journey(emitter, user_id, conversion_probability)

    emitter.flush()

    events = storage.retrieve_all()
    analyzer = MetricsAnalyzer(events)
    report = analyzer.get_full_report()

    metrics_dir = config.metrics_export_path.parent
    metrics_dir.mkdir(parents=True, exist_ok=True)

    report_path = config.metrics_export_path
    with report_path.open("w") as f:
        import json

        json.dump(report, f, indent=2)
    print(f"Metrics report saved to: {report_path}")

    observability_path = config.observability_metrics_path
    observability_path.write_text(str(observability.metrics_collector.get_metrics()))
    print(f"Observability metrics saved to: {observability_path}")

    print("Simulation complete.")
    print(f"Total events generated: {len(events)}")
    print(
        "Conversion rate:",
        f"{report['conversions']['conversion_rate'] * 100:.2f}%",
    )


if __name__ == "__main__":
    run_simulation()
