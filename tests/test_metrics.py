"""Tests for metrics endpoints."""

import pytest
import csv
import io
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession
from prometheus_client import CollectorRegistry

from services.api.models.database import Vacancy, VacancyMatch, DedupKey, Notification
from services.api.core.queries import MetricsQueries


@pytest.fixture
def client():
    """Create test client with mocked dependencies."""
    from fastapi import FastAPI
    from services.api.routers.metrics import router
    
    # Create a minimal test app
    app = FastAPI()
    app.include_router(router, prefix="/api/v1/metrics", tags=["metrics"])
    
    return TestClient(app)


class TestMetricsSummary:
    """Test metrics summary endpoint."""
    
    @pytest.fixture
    def mock_db_session(self):
        """Mock database session."""
        return AsyncMock(spec=AsyncSession)
    
    @pytest.fixture
    def sample_vacancy_data(self):
        """Sample vacancy data for testing."""
        return {
            'total_processed': 1000,
            'spam_count': 50,
            'active_count': 950,
            'spam_rate': 5.0,
            'by_channel': [
                {'channel': 'telegram', 'count': 600, 'spam_count': 30, 'spam_rate': 5.0},
                {'channel': 'email', 'count': 400, 'spam_count': 20, 'spam_rate': 5.0}
            ],
            'by_role_category': [
                {'role_category': 'engineering', 'count': 500, 'spam_count': 25, 'spam_rate': 5.0},
                {'role_category': 'management', 'count': 300, 'spam_count': 15, 'spam_rate': 5.0},
                {'role_category': 'sales', 'count': 200, 'spam_count': 10, 'spam_rate': 5.0}
            ],
            'daily_trend': [
                {'date': '2024-01-01', 'processed': 100, 'spam': 5},
                {'date': '2024-01-02', 'processed': 120, 'spam': 6}
            ]
        }
    
    @pytest.fixture
    def sample_duplicate_data(self):
        """Sample duplicate data for testing."""
        return {
            'total_processed': 1000,
            'duplicates_found': 100,
            'duplicate_rate': 10.0,
            'average_similarity': {
                'overall': 0.85,
                'title': 0.9,
                'company': 0.8,
                'location': 0.75
            }
        }
    
    @pytest.fixture
    def sample_notification_data(self):
        """Sample notification data for testing."""
        return {
            'total_notifications': 800,
            'delivered_count': 750,
            'delivery_rate': 93.75,
            'by_status': [
                {'status': 'delivered', 'count': 750, 'percentage': 93.75},
                {'status': 'pending', 'count': 30, 'percentage': 3.75},
                {'status': 'failed', 'count': 20, 'percentage': 2.5}
            ],
            'by_channel': [
                {'channel': 'telegram', 'count': 500, 'delivered': 480, 'failed': 10, 'delivery_rate': 96.0},
                {'channel': 'email', 'count': 300, 'delivered': 270, 'failed': 10, 'delivery_rate': 90.0}
            ]
        }
    
    @pytest.fixture
    def sample_match_data(self):
        """Sample match data for testing."""
        return {
            'total_matches': 600,
            'average_score': 0.75,
            'by_status': [
                {'status': 'sent', 'count': 400, 'avg_score': 0.8, 'percentage': 66.67},
                {'status': 'pending', 'count': 150, 'avg_score': 0.7, 'percentage': 25.0},
                {'status': 'delivered', 'count': 50, 'avg_score': 0.85, 'percentage': 8.33}
            ],
            'score_distribution': [
                {'score_range': 'high', 'count': 200, 'percentage': 33.33},
                {'score_range': 'medium', 'count': 250, 'percentage': 41.67},
                {'score_range': 'low', 'count': 100, 'percentage': 16.67},
                {'score_range': 'very_low', 'count': 50, 'percentage': 8.33}
            ]
        }
    
    @patch('services.api.routers.metrics.MetricsQueries.get_vacancy_summary')
    @patch('services.api.routers.metrics.MetricsQueries.get_duplicate_summary')
    @patch('services.api.routers.metrics.MetricsQueries.get_notification_summary')
    @patch('services.api.routers.metrics.MetricsQueries.get_match_summary')
    @patch('services.api.routers.metrics.get_db')
    @patch('services.api.routers.metrics.verify_admin_token')
    def test_get_metrics_summary_success(
        self,
        mock_auth,
        mock_get_db,
        mock_match_summary,
        mock_notification_summary,
        mock_duplicate_summary,
        mock_vacancy_summary,
        sample_vacancy_data,
        sample_duplicate_data,
        sample_notification_data,
        sample_match_data
    ):
        """Test successful metrics summary retrieval."""
        # Setup mocks
        mock_auth.return_value = True
        mock_db_session = AsyncMock()
        mock_get_db.return_value = mock_db_session
        
        mock_vacancy_summary.return_value = sample_vacancy_data
        mock_duplicate_summary.return_value = sample_duplicate_data
        mock_notification_summary.return_value = sample_notification_data
        mock_match_summary.return_value = sample_match_data
        
        # Make request
        response = client.get("/api/v1/metrics/summary", headers={"Authorization": "Bearer valid-token"})
        
        # Assertions
        assert response.status_code == 200
        data = response.json()
        
        assert data["vacancy_summary"]["total_processed"] == 1000
        assert data["vacancy_summary"]["spam_rate"] == 5.0
        assert len(data["vacancy_summary"]["by_channel"]) == 2
        assert len(data["vacancy_summary"]["by_role_category"]) == 3
        
        assert data["duplicate_summary"]["duplicate_rate"] == 10.0
        assert data["duplicate_summary"]["average_similarity"]["overall"] == 0.85
        
        assert data["notification_summary"]["delivery_rate"] == 93.75
        assert len(data["notification_summary"]["by_status"]) == 3
        
        assert data["match_summary"]["average_score"] == 0.75
        assert len(data["match_summary"]["score_distribution"]) == 4
        
        assert "generated_at" in data
    
    @patch('services.api.routers.metrics.verify_admin_token')
    def test_get_metrics_summary_unauthorized(self, mock_auth, client):
        """Test metrics summary with invalid auth."""
        mock_auth.side_effect = Exception("Unauthorized")
        
        response = client.get("/api/v1/metrics/summary", headers={"Authorization": "Bearer invalid-token"})
        
        assert response.status_code == 500
    
    @patch('services.api.routers.metrics.MetricsQueries.get_vacancy_summary')
    @patch('services.api.routers.metrics.get_db')
    @patch('services.api.routers.metrics.verify_admin_token')
    def test_get_metrics_summary_with_filters(
        self,
        mock_auth,
        mock_get_db,
        mock_vacancy_summary,
        client
    ):
        """Test metrics summary with date and filter parameters."""
        mock_auth.return_value = True
        mock_db_session = AsyncMock()
        mock_get_db.return_value = mock_db_session
        
        mock_vacancy_summary.return_value = {
            'total_processed': 100,
            'spam_count': 5,
            'active_count': 95,
            'spam_rate': 5.0,
            'by_channel': [],
            'by_role_category': [],
            'daily_trend': []
        }
        
        start_date = "2024-01-01T00:00:00"
        end_date = "2024-01-31T23:59:59"
        channel = "telegram"
        role_category = "engineering"
        
        response = client.get(
            f"/api/v1/metrics/summary?start_date={start_date}&end_date={end_date}&channel={channel}&role_category={role_category}",
            headers={"Authorization": "Bearer valid-token"}
        )
        
        assert response.status_code == 200
        mock_vacancy_summary.assert_called_once_with(
            mock_db_session,
            datetime.fromisoformat(start_date),
            datetime.fromisoformat(end_date),
            channel,
            role_category
        )


class TestMetricsExport:
    """Test metrics export endpoints."""
    
    @pytest.fixture
    def sample_export_data(self):
        """Sample export data."""
        return [
            {
                'id': 1,
                'title': 'Software Engineer',
                'company': 'Tech Corp',
                'location': 'Remote',
                'salary_min': 80000.0,
                'salary_max': 120000.0,
                'currency': 'USD',
                'role_category': 'engineering',
                'channel': 'telegram',
                'is_active': True,
                'is_spam': False,
                'processed_at': '2024-01-01T10:00:00',
                'created_at': '2024-01-01T09:00:00',
                'updated_at': '2024-01-01T10:00:00'
            },
            {
                'id': 2,
                'title': 'Product Manager',
                'company': 'Startup Inc',
                'location': 'New York',
                'salary_min': 90000.0,
                'salary_max': 130000.0,
                'currency': 'USD',
                'role_category': 'management',
                'channel': 'email',
                'is_active': True,
                'is_spam': False,
                'processed_at': '2024-01-01T11:00:00',
                'created_at': '2024-01-01T08:00:00',
                'updated_at': '2024-01-01T11:00:00'
            }
        ]
    
    @patch('services.api.routers.metrics.MetricsQueries.get_export_data')
    @patch('services.api.routers.metrics.get_db')
    @patch('services.api.routers.metrics.verify_admin_token')
    def test_export_metrics_post_success(
        self,
        mock_auth,
        mock_get_db,
        mock_export_data,
        sample_export_data,
        client
    ):
        """Test successful metrics export via POST."""
        mock_auth.return_value = True
        mock_db_session = AsyncMock()
        mock_get_db.return_value = mock_db_session
        
        headers = ['id', 'title', 'company', 'location', 'salary_min', 'salary_max',
                  'currency', 'role_category', 'channel', 'is_active', 'is_spam',
                  'processed_at', 'created_at', 'updated_at']
        mock_export_data.return_value = (sample_export_data, headers)
        
        export_request = {
            "table": "vacancies",
            "filters": {
                "start_date": "2024-01-01T00:00:00",
                "end_date": "2024-01-31T23:59:59",
                "channel": "telegram",
                "limit": 100
            }
        }
        
        response = client.post(
            "/api/v1/metrics/export",
            json=export_request,
            headers={"Authorization": "Bearer valid-token"}
        )
        
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/csv; charset=utf-8"
        assert "attachment; filename=vacancies_export_" in response.headers["content-disposition"]
        
        # Verify CSV content
        csv_content = response.content.decode('utf-8')
        csv_reader = csv.DictReader(io.StringIO(csv_content))
        rows = list(csv_reader)
        
        assert len(rows) == 2
        assert rows[0]['title'] == 'Software Engineer'
        assert rows[1]['title'] == 'Product Manager'
    
    @patch('services.api.routers.metrics.MetricsQueries.get_export_data')
    @patch('services.api.routers.metrics.get_db')
    @patch('services.api.routers.metrics.verify_admin_token')
    def test_export_metrics_get_success(
        self,
        mock_auth,
        mock_get_db,
        mock_export_data,
        sample_export_data,
        client
    ):
        """Test successful metrics export via GET."""
        mock_auth.return_value = True
        mock_db_session = AsyncMock()
        mock_get_db.return_value = mock_db_session
        
        headers = ['id', 'title', 'company', 'location', 'salary_min', 'salary_max',
                  'currency', 'role_category', 'channel', 'is_active', 'is_spam',
                  'processed_at', 'created_at', 'updated_at']
        mock_export_data.return_value = (sample_export_data, headers)
        
        response = client.get(
            "/api/v1/metrics/export/vacancies?start_date=2024-01-01T00:00:00&limit=50",
            headers={"Authorization": "Bearer valid-token"}
        )
        
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/csv; charset=utf-8"
        
        # Verify CSV content
        csv_content = response.content.decode('utf-8')
        assert "id,title,company,location" in csv_content
        assert "Software Engineer" in csv_content
    
    @patch('services.api.routers.metrics.verify_admin_token')
    def test_export_metrics_invalid_table(self, mock_auth, client):
        """Test export with invalid table name."""
        mock_auth.return_value = True
        
        response = client.get(
            "/api/v1/metrics/export/invalid_table",
            headers={"Authorization": "Bearer valid-token"}
        )
        
        assert response.status_code == 400
        assert "Invalid table" in response.json()["detail"]
    
    @patch('services.api.routers.metrics.MetricsQueries.get_export_data')
    @patch('services.api.routers.metrics.get_db')
    @patch('services.api.routers.metrics.verify_admin_token')
    def test_export_metrics_with_limit_offset(
        self,
        mock_auth,
        mock_get_db,
        mock_export_data,
        client
    ):
        """Test export with limit and offset parameters."""
        mock_auth.return_value = True
        mock_db_session = AsyncMock()
        mock_get_db.return_value = mock_db_session
        
        # Mock data for pagination test
        limited_data = [{'id': 3, 'title': 'Senior Developer'}]
        headers = ['id', 'title']
        mock_export_data.return_value = (limited_data, headers)
        
        response = client.get(
            "/api/v1/metrics/export/vacancies?limit=1&offset=2",
            headers={"Authorization": "Bearer valid-token"}
        )
        
        assert response.status_code == 200
        
        # Verify the query was called with correct parameters
        mock_export_data.assert_called_once_with(
            db=mock_db_session,
            table='vacancies',
            start_date=None,
            end_date=None,
            channel=None,
            role_category=None,
            limit=1,
            offset=2
        )


class TestPrometheusMetrics:
    """Test Prometheus metrics endpoint."""
    
    @patch('services.api.routers.metrics.settings.metrics_enabled', True)
    @patch('services.api.routers.metrics.verify_admin_token')
    def test_prometheus_metrics_enabled(self, mock_auth, client):
        """Test Prometheus metrics when enabled."""
        mock_auth.return_value = True
        
        response = client.get(
            "/api/v1/metrics/prometheus",
            headers={"Authorization": "Bearer valid-token"}
        )
        
        assert response.status_code == 200
        assert response.headers["content-type"] == "text/plain; version=0.0.4; charset=utf-8"
        
        content = response.content.decode('utf-8')
        assert "# HELP vacancies_total" in content
        assert "# TYPE vacancies_total counter" in content
        assert "vacancies_total 0" in content
    
    @patch('services.api.routers.metrics.settings.metrics_enabled', False)
    @patch('services.api.routers.metrics.verify_admin_token')
    def test_prometheus_metrics_disabled(self, mock_auth, client):
        """Test Prometheus metrics when disabled."""
        mock_auth.return_value = True
        
        response = client.get(
            "/api/v1/metrics/prometheus",
            headers={"Authorization": "Bearer valid-token"}
        )
        
        assert response.status_code == 404
        assert "Prometheus metrics are disabled" in response.json()["detail"]


class TestMetricsQueries:
    """Test metrics query utilities."""
    
    @pytest.fixture
    def mock_db_session(self):
        """Mock database session."""
        return AsyncMock(spec=AsyncSession)
    
    @pytest.mark.asyncio
    async def test_get_vacancy_summary_basic(self, mock_db_session):
        """Test basic vacancy summary query."""
        # Mock database responses
        mock_db_session.scalar.side_effect = [
            1000,  # total_processed
            50,    # spam_count
            950    # active_count
        ]
        
        # Mock execute for grouped queries
        mock_result = AsyncMock()
        mock_result.all.return_value = [
            MagicMock(channel='telegram', count=600, spam_count=30),
            MagicMock(channel='email', count=400, spam_count=20)
        ]
        mock_db_session.execute.return_value = mock_result
        
        result = await MetricsQueries.get_vacancy_summary(mock_db_session)
        
        assert result['total_processed'] == 1000
        assert result['spam_count'] == 50
        assert result['active_count'] == 950
        assert result['spam_rate'] == 5.0
        assert len(result['by_channel']) == 2
    
    @pytest.mark.asyncio
    async def test_get_export_data_vacancies(self, mock_db_session):
        """Test export data retrieval for vacancies."""
        # Mock database response
        mock_row = MagicMock()
        mock_row.__getitem__ = lambda self, index: [1, 'Test Job', 'Test Corp', 'Remote'][index]
        
        mock_result = AsyncMock()
        mock_result.all.return_value = [mock_row]
        mock_result.first.return_value = None
        mock_db_session.execute.return_value = mock_result
        
        data, headers = await MetricsQueries.get_export_data(
            mock_db_session,
            table='vacancies',
            limit=10,
            offset=0
        )
        
        assert len(headers) > 0
        assert 'id' in headers
        assert 'title' in headers
        assert len(data) == 1
    
    @pytest.mark.asyncio
    async def test_get_export_data_invalid_table(self, mock_db_session):
        """Test export data with invalid table name."""
        with pytest.raises(ValueError, match="Unsupported table"):
            await MetricsQueries.get_export_data(
                mock_db_session,
                table='invalid_table'
            )
    
    @pytest.mark.asyncio
    async def test_get_export_data_with_filters(self, mock_db_session):
        """Test export data with filters applied."""
        mock_result = AsyncMock()
        mock_result.all.return_value = []
        mock_db_session.execute.return_value = mock_result
        
        start_date = datetime(2024, 1, 1)
        end_date = datetime(2024, 1, 31)
        
        await MetricsQueries.get_export_data(
            mock_db_session,
            table='vacancies',
            start_date=start_date,
            end_date=end_date,
            channel='telegram',
            role_category='engineering',
            limit=100,
            offset=50
        )
        
        # Verify that execute was called (the actual query construction is tested implicitly)
        mock_db_session.execute.assert_called_once()


class TestMetricsEdgeCases:
    """Test edge cases and error handling."""
    
    @patch('services.api.routers.metrics.MetricsQueries.get_vacancy_summary')
    @patch('services.api.routers.metrics.get_db')
    @patch('services.api.routers.metrics.verify_admin_token')
    def test_empty_metrics_response(self, mock_auth, mock_get_db, mock_vacancy_summary, client):
        """Test metrics response with empty data."""
        mock_auth.return_value = True
        mock_db_session = AsyncMock()
        mock_get_db.return_value = mock_db_session
        
        # Return empty data
        mock_vacancy_summary.return_value = {
            'total_processed': 0,
            'spam_count': 0,
            'active_count': 0,
            'spam_rate': 0.0,
            'by_channel': [],
            'by_role_category': [],
            'daily_trend': []
        }
        
        # Mock other summary methods to return empty data
        with patch('services.api.routers.metrics.MetricsQueries.get_duplicate_summary') as mock_dup, \
             patch('services.api.routers.metrics.MetricsQueries.get_notification_summary') as mock_notif, \
             patch('services.api.routers.metrics.MetricsQueries.get_match_summary') as mock_match:
            
            mock_dup.return_value = {
                'total_processed': 0,
                'duplicates_found': 0,
                'duplicate_rate': 0.0,
                'average_similarity': {'overall': 0.0, 'title': 0.0, 'company': 0.0, 'location': 0.0}
            }
            mock_notif.return_value = {
                'total_notifications': 0,
                'delivered_count': 0,
                'delivery_rate': 0.0,
                'by_status': [],
                'by_channel': []
            }
            mock_match.return_value = {
                'total_matches': 0,
                'average_score': 0.0,
                'by_status': [],
                'score_distribution': []
            }
        
        response = client.get(
            "/api/v1/metrics/summary",
            headers={"Authorization": "Bearer valid-token"}
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["vacancy_summary"]["total_processed"] == 0
        assert data["duplicate_summary"]["duplicate_rate"] == 0.0
        assert data["notification_summary"]["delivery_rate"] == 0.0
        assert data["match_summary"]["average_score"] == 0.0
    
    @patch('services.api.routers.metrics.MetricsQueries.get_export_data')
    @patch('services.api.routers.metrics.get_db')
    @patch('services.api.routers.metrics.verify_admin_token')
    def test_export_large_dataset(self, mock_auth, mock_get_db, mock_export_data, client):
        """Test export with large dataset."""
        mock_auth.return_value = True
        mock_db_session = AsyncMock()
        mock_get_db.return_value = mock_db_session
        
        # Mock large dataset
        large_data = [{'id': i, 'title': f'Job {i}'} for i in range(5000)]
        headers = ['id', 'title']
        mock_export_data.return_value = (large_data, headers)
        
        response = client.get(
            "/api/v1/metrics/export/vacancies?limit=5000",
            headers={"Authorization": "Bearer valid-token"}
        )
        
        assert response.status_code == 200
        csv_content = response.content.decode('utf-8')
        lines = csv_content.split('\n')
        # Should have header + 5000 data lines + empty line at end
        assert len(lines) == 5002
    
    @patch('services.api.routers.metrics.MetricsQueries.get_vacancy_summary')
    @patch('services.api.routers.metrics.get_db')
    @patch('services.api.routers.metrics.verify_admin_token')
    def test_database_error_handling(self, mock_auth, mock_get_db, mock_vacancy_summary, client):
        """Test handling of database errors."""
        mock_auth.return_value = True
        mock_db_session = AsyncMock()
        mock_get_db.return_value = mock_db_session
        
        # Simulate database error
        mock_vacancy_summary.side_effect = Exception("Database connection failed")
        
        response = client.get(
            "/api/v1/metrics/summary",
            headers={"Authorization": "Bearer valid-token"}
        )
        
        assert response.status_code == 500
        assert "Failed to generate metrics summary" in response.json()["detail"]