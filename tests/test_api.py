import pytest
import os
from fastapi.testclient import TestClient

# Disable S3 export for tests
os.environ["S3_EXPORT_ENABLED"] = "false"

from app.main import app

client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert "message" in data
    assert "version" in data


def test_health_check():
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


def test_readiness_check():
    response = client.get("/ready")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ready"


def test_prometheus_metrics_endpoint():
    response = client.get("/metrics/prometheus")
    assert response.status_code == 200
    assert "http_requests_total" in response.text
    assert "http_request_duration_seconds" in response.text


def test_slo_metrics_endpoint():
    response = client.get("/metrics/slo")
    assert response.status_code == 200
    data = response.json()
    assert "availability" in data
    assert "latency_p95" in data
    assert "latency_p99" in data
    assert "availability_target" in data


def test_ingestion_job():
    payload = {
        "job_id": "test-job-123",
        "records": [
            {"id": 1, "data": "test1"},
            {"id": 2, "data": "test2"}
        ]
    }
    
    response = client.post("/ingestion/jobs", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["job_id"] == "test-job-123"
    assert data["status"] == "completed"
    assert data["records_processed"] == 2


def test_get_job_status():
    response = client.get("/ingestion/jobs/test-job-123")
    assert response.status_code == 200
    data = response.json()
    assert data["job_id"] == "test-job-123"
    assert data["status"] == "completed"


def test_bot_interaction():
    payload = {
        "interaction_type": "message",
        "user_id": "user123",
        "message": "Hello bot"
    }
    
    response = client.post("/bot/interact", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["user_id"] == "user123"
    assert data["interaction_type"] == "message"
    assert "response" in data


def test_metrics_collected_after_requests():
    client.get("/health")
    client.get("/ready")
    
    response = client.get("/metrics/prometheus")
    metrics = response.text
    
    assert 'method="GET"' in metrics
    assert 'endpoint="/health"' in metrics or 'endpoint="/ready"' in metrics
