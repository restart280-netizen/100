import pytest
from app.observability.slo import SLOTracker, SLOConfig


def test_slo_tracker_availability():
    tracker = SLOTracker()
    
    for _ in range(95):
        tracker.record_request(True, 0.1)
    
    for _ in range(5):
        tracker.record_request(False, 0.1)
    
    availability = tracker.calculate_availability()
    assert availability == 95.0


def test_slo_tracker_latency_percentiles():
    tracker = SLOTracker()
    
    for i in range(100):
        tracker.record_request(True, i * 0.01)
    
    p95 = tracker.calculate_latency_percentile(95)
    p99 = tracker.calculate_latency_percentile(99)
    
    assert p95 is not None
    assert p99 is not None
    assert p95 < p99


def test_slo_tracker_metrics_calculation():
    config = SLOConfig(
        availability_target=99.0,
        latency_p95_target=0.5,
        latency_p99_target=1.0
    )
    tracker = SLOTracker(config)
    
    for _ in range(100):
        tracker.record_request(True, 0.1)
    
    metrics = tracker.calculate_slo_metrics()
    
    assert metrics["availability"] == 100.0
    assert metrics["availability_met"] is True
    assert metrics["latency_p95_met"] is True
    assert metrics["latency_p99_met"] is True
    assert "availability_target" in metrics
    assert "latency_p95_target" in metrics
    assert "latency_p99_target" in metrics


def test_slo_tracker_log_metrics():
    tracker = SLOTracker()
    
    for _ in range(50):
        tracker.record_request(True, 0.1)
    
    metrics = tracker.log_slo_metrics()
    
    assert "availability" in metrics
    assert "latency_p95" in metrics
    assert "latency_p99" in metrics


def test_slo_tracker_stats():
    tracker = SLOTracker()
    
    tracker.record_request(True, 0.1)
    tracker.record_request(True, 0.2)
    tracker.record_request(False, 0.3)
    
    stats = tracker.get_stats()
    
    assert stats["total_requests"] == 3
    assert stats["successful_requests"] == 2
    assert stats["failed_requests"] == 1
    assert stats["window_size"] == 3


def test_slo_tracker_window_size():
    config = SLOConfig(window_size=10)
    tracker = SLOTracker(config)
    
    for i in range(20):
        tracker.record_request(True, 0.1)
    
    stats = tracker.get_stats()
    assert stats["window_size"] == 10
    assert stats["total_requests"] == 20
