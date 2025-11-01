"""Simple tests for metrics endpoints."""

import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient
from fastapi import FastAPI

from services.api.routers.metrics import router


@pytest.fixture
def client():
    """Create test client with mocked dependencies."""
    app = FastAPI()
    app.include_router(router, prefix="/api/v1/metrics", tags=["metrics"])
    return TestClient(app)


class TestMetricsEndpoints:
    """Test metrics endpoints with minimal mocking."""
    
    @patch('services.api.routers.metrics.verify_admin_token')
    def test_summary_endpoint_basic(self, mock_auth, client):
        """Test basic summary endpoint structure."""
        mock_auth.return_value = True
        
        # Mock all the query functions to return simple data
        with patch('services.api.routers.metrics.MetricsQueries.get_vacancy_summary') as mock_vacancy, \
             patch('services.api.routers.metrics.MetricsQueries.get_duplicate_summary') as mock_dup, \
             patch('services.api.routers.metrics.MetricsQueries.get_notification_summary') as mock_notif, \
             patch('services.api.routers.metrics.MetricsQueries.get_match_summary') as mock_match, \
             patch('services.api.routers.metrics.get_db') as mock_get_db:
            
            # Setup return values
            mock_vacancy.return_value = {
                'total_processed': 100,
                'spam_count': 5,
                'active_count': 95,
                'spam_rate': 5.0,
                'by_channel': [{'channel': 'test', 'count': 100, 'spam_count': 5, 'spam_rate': 5.0}],
                'by_role_category': [{'role_category': 'test', 'count': 100, 'spam_count': 5, 'spam_rate': 5.0}],
                'daily_trend': [{'date': '2024-01-01', 'processed': 100, 'spam': 5}]
            }
            
            mock_dup.return_value = {
                'total_processed': 100,
                'duplicates_found': 10,
                'duplicate_rate': 10.0,
                'average_similarity': {'overall': 0.8, 'title': 0.9, 'company': 0.7, 'location': 0.6}
            }
            
            mock_notif.return_value = {
                'total_notifications': 80,
                'delivered_count': 75,
                'delivery_rate': 93.75,
                'by_status': [{'status': 'delivered', 'count': 75, 'percentage': 93.75}],
                'by_channel': [{'channel': 'test', 'count': 80, 'delivered': 75, 'failed': 5, 'delivery_rate': 93.75}]
            }
            
            mock_match.return_value = {
                'total_matches': 60,
                'average_score': 0.75,
                'by_status': [{'status': 'sent', 'count': 60, 'avg_score': 0.75, 'percentage': 100.0}],
                'score_distribution': [{'score_range': 'high', 'count': 30, 'percentage': 50.0}]
            }
            
            mock_get_db.return_value = AsyncMock()
            
            response = client.get("/api/v1/metrics/summary", headers={"Authorization": "Bearer dev-admin-token"})
            
            assert response.status_code == 200
            data = response.json()
            
            # Test basic structure
            assert "vacancy_summary" in data
            assert "duplicate_summary" in data
            assert "notification_summary" in data
            assert "match_summary" in data
            assert "generated_at" in data
            
            # Test vacancy summary
            assert data["vacancy_summary"]["total_processed"] == 100
            assert data["vacancy_summary"]["spam_rate"] == 5.0
            assert len(data["vacancy_summary"]["by_channel"]) == 1
            
            # Test duplicate summary
            assert data["duplicate_summary"]["duplicate_rate"] == 10.0
            assert data["duplicate_summary"]["average_similarity"]["overall"] == 0.8
            
            # Test notification summary
            assert data["notification_summary"]["delivery_rate"] == 93.75
            assert len(data["notification_summary"]["by_status"]) == 1
            
            # Test match summary
            assert data["match_summary"]["average_score"] == 0.75
            assert len(data["match_summary"]["score_distribution"]) == 1
    
    @patch('services.api.routers.metrics.verify_admin_token')
    def test_prometheus_endpoint_enabled(self, mock_auth, client):
        """Test Prometheus endpoint when enabled."""
        mock_auth.return_value = True
        
        with patch('services.api.routers.metrics.settings.metrics_enabled', True):
            response = client.get("/api/v1/metrics/prometheus", headers={"Authorization": "Bearer dev-admin-token"})
            
            assert response.status_code == 200
            assert "text/plain" in response.headers["content-type"]
    
    @patch('services.api.routers.metrics.verify_admin_token')
    def test_prometheus_endpoint_disabled(self, mock_auth, client):
        """Test Prometheus endpoint when disabled."""
        mock_auth.return_value = True
        
        with patch('services.api.routers.metrics.settings.metrics_enabled', False):
            response = client.get("/api/v1/metrics/prometheus", headers={"Authorization": "Bearer dev-admin-token"})
            
            assert response.status_code == 404
            assert "Prometheus metrics are disabled" in response.json()["detail"]
    
    @patch('services.api.routers.metrics.verify_admin_token')
    def test_export_endpoint_invalid_table(self, mock_auth, client):
        """Test export with invalid table name."""
        mock_auth.return_value = True
        
        response = client.get(
            "/api/v1/metrics/export/invalid_table",
            headers={"Authorization": "Bearer dev-admin-token"}
        )
        
        assert response.status_code == 400
        assert "Invalid table" in response.json()["detail"]


if __name__ == "__main__":
    pytest.main([__file__, "-v"])