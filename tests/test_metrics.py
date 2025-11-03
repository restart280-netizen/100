import pytest
from app.observability.metrics import metrics_collector


def test_metrics_collector_http_requests():
    collector = metrics_collector
    
    collector.record_http_request("GET", "/api/test", 200, 0.123)
    collector.record_http_request("POST", "/api/test", 201, 0.456)
    collector.record_http_request("GET", "/api/test", 500, 0.789)
    
    metrics = collector.get_metrics()
    assert isinstance(metrics, bytes)
    
    metrics_str = metrics.decode('utf-8')
    assert "http_requests_total" in metrics_str
    assert "http_request_duration_seconds" in metrics_str


def test_metrics_collector_ingestion_jobs():
    collector = metrics_collector
    
    collector.record_ingestion_job("success", 1.5)
    collector.record_ingestion_job("error", 0.5)
    
    metrics = collector.get_metrics()
    metrics_str = metrics.decode('utf-8')
    
    assert "ingestion_jobs_total" in metrics_str
    assert "ingestion_job_duration_seconds" in metrics_str


def test_metrics_collector_bot_interactions():
    collector = metrics_collector
    
    collector.record_bot_interaction("message", "success", 0.2)
    collector.record_bot_interaction("command", "success", 0.3)
    
    metrics = collector.get_metrics()
    metrics_str = metrics.decode('utf-8')
    
    assert "bot_interactions_total" in metrics_str
    assert "bot_response_duration_seconds" in metrics_str


def test_metrics_collector_active_requests():
    collector = metrics_collector
    
    initial_value = collector.active_requests._value.get()
    
    collector.increment_active_requests()
    assert collector.active_requests._value.get() == initial_value + 1
    
    collector.decrement_active_requests()
    assert collector.active_requests._value.get() == initial_value


def test_metrics_collector_slo_metrics():
    collector = metrics_collector
    
    collector.update_slo_metrics(99.9, 0.123, 0.456)
    
    assert collector.slo_availability._value.get() == 99.9
    assert collector.slo_latency_p95._value.get() == 0.123
    assert collector.slo_latency_p99._value.get() == 0.456
