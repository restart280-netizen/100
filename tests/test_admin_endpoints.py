import pytest
import io
import csv
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from src.main import app
from src.database import get_db
from src.models import Channel, Vacancy
from src.repositories import ChannelRepository, VacancyRepository
from src.schemas import ChannelCreate, VacancyCreate
from src.auth import create_access_token
from tests.conftest import TestTimer


@pytest.mark.e2e
@pytest.mark.integration
class TestAdminEndpoints:
    """Test FastAPI admin endpoints with temporary database."""
    
    def test_admin_endpoints_with_auth(self, app_db_override, db_session, sample_vacancies, test_timer):
        """Test admin endpoints against temporary database with authentication."""
        
        app.dependency_overrides[get_db] = app_db_override
        client = TestClient(app)
        
        with TestTimer("admin_endpoints_test"):
            # Step 1: Get auth token
            token_response = client.post("/auth/token")
            assert token_response.status_code == 200
            token = token_response.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}
            
            # Step 2: Test health endpoint (no auth required)
            health_response = client.get("/admin/health")
            assert health_response.status_code == 200
            assert health_response.json()["status"] == "healthy"
            
            # Step 3: Test channels endpoint
            channels_response = client.get("/admin/channels/", headers=headers)
            assert channels_response.status_code == 200
            channels = channels_response.json()
            assert len(channels) >= 1  # At least our sample channel
            
            # Step 4: Test creating a new channel
            new_channel_data = {
                "name": "admin-test-channel",
                "webhook_url": "https://hooks.slack.com/admin-test",
                "is_active": True
            }
            create_channel_response = client.post("/admin/channels/", json=new_channel_data, headers=headers)
            assert create_channel_response.status_code == 200
            created_channel = create_channel_response.json()
            assert created_channel["name"] == "admin-test-channel"
            
            # Step 5: Test vacancies endpoint
            vacancies_response = client.get("/admin/vacancies/", headers=headers)
            assert vacancies_response.status_code == 200
            vacancies = vacancies_response.json()
            assert len(vacancies) >= len(sample_vacancies)
            
            # Step 6: Test vacancies filtered by channel
            filtered_response = client.get("/admin/vacancies/?channel_id=1", headers=headers)
            assert filtered_response.status_code == 200
            filtered_vacancies = filtered_response.json()
            
            # Step 7: Test CSV export
            with TestTimer("csv_export"):
                csv_response = client.get("/admin/vacancies/export/csv", headers=headers)
                assert csv_response.status_code == 200
                assert csv_response.headers["content-type"] == "text/csv; charset=utf-8"
                assert "attachment; filename=vacancies.csv" in csv_response.headers["content-disposition"]
                
                # Parse CSV content
                csv_content = csv_response.content.decode('utf-8')
                csv_reader = csv.reader(io.StringIO(csv_content))
                rows = list(csv_reader)
                
                # Check header
                expected_header = ["ID", "Channel ID", "External ID", "Title", "Company", "Location", "Salary", "Description", "Processed At"]
                assert rows[0] == expected_header
                
                # Check data rows exist
                assert len(rows) > 1  # Header + at least one data row
                
                # Verify sample data in CSV
                csv_text = csv_content.lower()
                assert "senior python developer" in csv_text
                assert "data scientist" in csv_text
    
    def test_authentication_enforcement(self, app_db_override):
        """Test that authentication is properly enforced on admin endpoints."""
        
        app.dependency_overrides[get_db] = app_db_override
        client = TestClient(app)
        
        # Test endpoints without authentication
        endpoints_to_test = [
            ("/admin/channels/", "GET"),
            ("/admin/channels/", "POST"),
            ("/admin/vacancies/", "GET"),
            ("/admin/vacancies/export/csv", "GET"),
            ("/admin/matches/", "GET"),
            ("/admin/ingest/mock-messages", "POST"),
        ]
        
        for endpoint, method in endpoints_to_test:
            if method == "GET":
                response = client.get(endpoint)
            else:
                response = client.post(endpoint, json={})
            
            assert response.status_code == 401, f"Endpoint {endpoint} should require authentication"
            
            error_detail = response.json()
            assert "detail" in error_detail
            assert "Could not validate credentials" in error_detail["detail"]
    
    def test_invalid_token_handling(self, app_db_override):
        """Test handling of invalid authentication tokens."""
        
        app.dependency_overrides[get_db] = app_db_override
        client = TestClient(app)
        
        # Test with invalid token
        invalid_headers = {"Authorization": "Bearer invalid-token"}
        response = client.get("/admin/channels/", headers=invalid_headers)
        assert response.status_code == 401
        
        # Test with malformed token
        malformed_headers = {"Authorization": "Bearer"}
        response = client.get("/admin/channels/", headers=malformed_headers)
        assert response.status_code == 403  # FastAPI returns 403 for malformed bearer
    
    def test_csv_export_with_filtering(self, app_db_override, db_session, test_timer):
        """Test CSV export functionality with channel filtering."""
        
        app.dependency_overrides[get_db] = app_db_override
        client = TestClient(app)
        
        with TestTimer("csv_export_filtered"):
            # Get auth token
            token_response = client.post("/auth/token")
            token = token_response.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}
            
            # Create multiple channels with vacancies
            channel_repo = ChannelRepository(db_session)
            vacancy_repo = VacancyRepository(db_session)
            
            channels = []
            for i in range(3):
                channel_data = ChannelCreate(name=f"csv-test-channel-{i}")
                channel = channel_repo.create(channel_data)
                channels.append(channel)
                
                # Add vacancies to each channel
                for j in range(2):
                    vacancy_data = VacancyCreate(
                        channel_id=channel.id,
                        external_id=f"csv-vac-{i}-{j}",
                        title=f"CSV Test Job {i}-{j}",
                        company=f"Company {i}",
                        location=f"Location {i}"
                    )
                    vacancy_repo.create(vacancy_data)
            
            # Test CSV export for specific channel
            csv_response = client.get(f"/admin/vacancies/export/csv?channel_id={channels[0].id}", headers=headers)
            assert csv_response.status_code == 200
            
            # Parse and verify CSV contains only channel 0 data
            csv_content = csv_response.content.decode('utf-8')
            csv_reader = csv.reader(io.StringIO(csv_content))
            rows = list(csv_reader)
            
            # Should have header + 2 data rows for channel 0
            assert len(rows) == 3
            
            # Verify all vacancies are from channel 0
            for i in range(1, len(rows)):
                assert rows[i][1] == str(channels[0].id)  # Channel ID column
                assert "CSV Test Job 0-" in rows[i][3]  # Title column
    
    def test_ingest_mock_messages_endpoint(self, app_db_override, mock_raw_messages, test_timer):
        """Test the mock messages ingest endpoint."""
        
        app.dependency_overrides[get_db] = app_db_override
        client = TestClient(app)
        
        with TestTimer("mock_messages_ingest"):
            # Get auth token
            token_response = client.post("/auth/token")
            token = token_response.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}
            
            # Test ingesting mock messages
            ingest_response = client.post("/admin/ingest/mock-messages", json=mock_raw_messages, headers=headers)
            assert ingest_response.status_code == 200
            
            result = ingest_response.json()
            assert "status" in result
            assert result["status"] == "success"
            assert "processed_count" in result
            assert "vacancy_ids" in result
            assert len(result["vacancy_ids"]) == result["processed_count"]
            
            # Verify the vacancies were actually created
            vacancies_response = client.get("/admin/vacancies/", headers=headers)
            vacancies = vacancies_response.json()
            
            # Check our mock messages were processed
            vacancy_titles = [v["title"] for v in vacancies]
            assert "Frontend Developer" in vacancy_titles
            assert "DevOps Engineer" in vacancy_titles
    
    def test_error_handling_in_admin_endpoints(self, app_db_override, test_timer):
        """Test error handling in admin endpoints."""
        
        app.dependency_overrides[get_db] = app_db_override
        client = TestClient(app)
        
        # Get auth token
        token_response = client.post("/auth/token")
        token = token_response.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}
        
        # Test creating channel with duplicate name
        channel_data = {"name": "duplicate-test"}
        create_response1 = client.post("/admin/channels/", json=channel_data, headers=headers)
        assert create_response1.status_code == 200
        
        create_response2 = client.post("/admin/channels/", json=channel_data, headers=headers)
        # Should handle duplicate gracefully (either 400 or 200 with existing data)
        assert create_response2.status_code in [200, 400]
        
        # Test filtering by non-existent channel
        filtered_response = client.get("/admin/vacancies/?channel_id=99999", headers=headers)
        assert filtered_response.status_code == 200
        vacancies = filtered_response.json()
        assert len(vacancies) == 0
        
        # Test ingesting invalid message data
        invalid_messages = [
            {
                # Missing required fields
                "title": "Incomplete job"
            }
        ]
        
        ingest_response = client.post("/admin/ingest/mock-messages", json=invalid_messages, headers=headers)
        # Should handle gracefully
        assert ingest_response.status_code in [200, 422]


@pytest.mark.e2e
@pytest.mark.docker
class TestDatabaseMigrations:
    """Test database migrations and setup."""
    
    def test_database_schema_creation(self, db_session, test_timer):
        """Test that database schema is created correctly."""
        
        with TestTimer("database_schema_test"):
            # Test that all tables exist
            from sqlalchemy import inspect
            inspector = inspect(db_session.bind)
            
            expected_tables = ["channels", "vacancies", "vacancy_matches", "ingest_checkpoints"]
            existing_tables = inspector.get_table_names()
            
            for table in expected_tables:
                assert table in existing_tables, f"Table {table} not found in database"
            
            # Test table structure
            channels_columns = [col['name'] for col in inspector.get_columns('channels')]
            expected_channel_columns = ['id', 'name', 'webhook_url', 'is_active', 'created_at', 'updated_at']
            
            for col in expected_channel_columns:
                assert col in channels_columns, f"Column {col} not found in channels table"
    
    def test_foreign_key_constraints(self, db_session, test_timer):
        """Test that foreign key constraints work properly."""
        
        with TestTimer("foreign_key_test"):
            from src.repositories import VacancyRepository, ChannelRepository
            from src.schemas import ChannelCreate, VacancyCreate
            
            # Create channel
            channel_repo = ChannelRepository(db_session)
            channel_data = ChannelCreate(name="fk-test-channel")
            channel = channel_repo.create(channel_data)
            
            # Create valid vacancy (should work)
            vacancy_repo = VacancyRepository(db_session)
            vacancy_data = VacancyCreate(
                channel_id=channel.id,
                external_id="fk-test-vacancy",
                title="Test Job"
            )
            vacancy = vacancy_repo.create(vacancy_data)
            assert vacancy.id is not None
            
            # Test foreign key relationship
            retrieved_vacancy = vacancy_repo.get_by_id(vacancy.id)
            assert retrieved_vacancy.channel_id == channel.id