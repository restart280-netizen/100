"""Configuration helpers for the analytics package."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass
class AnalyticsConfig:
    """Configuration for analytics storage locations."""

    event_log_path: Path
    metrics_export_path: Path
    observability_metrics_path: Path

    def ensure_directories(self) -> None:
        self.event_log_path.parent.mkdir(parents=True, exist_ok=True)
        self.metrics_export_path.parent.mkdir(parents=True, exist_ok=True)
        self.observability_metrics_path.parent.mkdir(parents=True, exist_ok=True)


def default_config(base_dir: Optional[Path] = None) -> AnalyticsConfig:
    base = base_dir or Path(__file__).resolve().parent.parent
    data_dir = base / "data"
    metrics_dir = base / "metrics_output"

    config = AnalyticsConfig(
        event_log_path=data_dir / "events.jsonl",
        metrics_export_path=metrics_dir / "business_metrics.json",
        observability_metrics_path=metrics_dir / "observability_metrics.json",
    )
    config.ensure_directories()
    return config
