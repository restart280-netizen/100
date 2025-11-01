"""Tests for health endpoints."""
import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


class TestHealthEndpoints:
    """Test suite for health check endpoints."""

    def test_health_check(self):
        """Test general health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "ok"
        assert "timestamp" in data
        assert "version" in data
        assert "environment" in data

    def test_readiness_check(self):
        """Test readiness probe endpoint."""
        response = client.get("/health/ready")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "ready"
        assert "timestamp" in data
        assert "version" in data
        assert "environment" in data

    def test_liveness_check(self):
        """Test liveness probe endpoint."""
        response = client.get("/health/live")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "live"
        assert "timestamp" in data
        assert "version" in data
        assert "environment" in data

    def test_health_response_format(self):
        """Test that health responses have correct format."""
        response = client.get("/health")
        data = response.json()
        
        # Verify all required fields are present
        required_fields = ["status", "timestamp", "version", "environment"]
        for field in required_fields:
            assert field in data, f"Missing required field: {field}"
        
        # Verify timestamp is in correct format
        assert "T" in data["timestamp"] or " " in data["timestamp"]
