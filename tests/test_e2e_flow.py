import pytest
import asyncio
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from src.main import app
from src.database import get_db
from src.models import Channel, Vacancy, VacancyMatch
from src.repositories import ChannelRepository, VacancyRepository, VacancyMatchRepository
from src.schemas import ChannelCreate, VacancyCreate, VacancyMatchCreate
from src.auth import create_access_token
from tests.conftest import TestTimer


@pytest.mark.e2e
@pytest.mark.integration
class TestIngestWorkerNotificationFlow:
    """End-to-end tests for ingest → worker → notification flow."""
    
    def test_complete_flow_ingest_to_notification(self, app_db_override, db_session, mock_raw_messages, test_timer):
        """Test complete flow: seed channel → enqueue messages → run worker → verify persistence → send notifications."""
        
        # Override database dependency
        app.dependency_overrides[get_db] = app_db_override
        
        with TestTimer("complete_flow"):
            client = TestClient(app)
            
            # Step 1: Get auth token
            token_response = client.post("/auth/token")
            assert token_response.status_code == 200
            token = token_response.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}
            
            # Step 2: Create channel
            channel_data = {"name": "test-channel", "webhook_url": "https://hooks.slack.com/test"}
            channel_response = client.post("/admin/channels/", json=channel_data, headers=headers)
            assert channel_response.status_code == 200
            channel = channel_response.json()
            
            # Step 3: Ingest mock messages
            with TestTimer("ingest_messages"):
                ingest_response = client.post("/admin/ingest/mock-messages", json=mock_raw_messages, headers=headers)
                assert ingest_response.status_code == 200
                result = ingest_response.json()
                assert result["processed_count"] == 2
                assert len(result["vacancy_ids"]) == 2
            
            # Step 4: Verify Vacancy persistence
            with TestTimer("verify_persistence"):
                vacancies_response = client.get("/admin/vacancies/", headers=headers)
                assert vacancies_response.status_code == 200
                vacancies = vacancies_response.json()
                assert len(vacancies) >= 2
                
                # Check specific vacancies were created
                vacancy_titles = [v["title"] for v in vacancies]
                assert "Frontend Developer" in vacancy_titles
                assert "DevOps Engineer" in vacancy_titles
            
            # Step 5: Create vacancy matches
            with TestTimer("create_matches"):
                for vacancy in vacancies[:2]:  # Use the first 2 vacancies
                    match_data = {
                        "vacancy_id": vacancy["id"],
                        "user_id": f"test-user-{vacancy['id']}",
                        "match_score": 85
                    }
                    # Create match directly in DB for this test
                    match_repo = VacancyMatchRepository(db_session)
                    match_create = VacancyMatchCreate(**match_data)
                    match_repo.create(match_create)
            
            # Step 6: Verify matches exist
            matches_response = client.get("/admin/matches/", headers=headers)
            assert matches_response.status_code == 200
            matches = matches_response.json()
            assert len(matches) >= 2
            
            # Step 7: Test notification service (mocked)
            from src.bot_client import MockBotClient
            from src.notification_service import NotificationService
            
            bot_client = MockBotClient()
            notification_service = NotificationService(db_session, bot_client)
            
            with TestTimer("send_notifications"):
                notifications_sent = asyncio.run(notification_service.process_pending_notifications())
                assert notifications_sent >= 2
            
            # Step 8: Verify bot client received messages
            assert len(bot_client.sent_messages) >= 2
            sent_titles = [msg["message"] for msg in bot_client.sent_messages]
            assert any("Frontend Developer" in title for title in sent_titles)
            assert any("DevOps Engineer" in title for title in sent_titles)
            
            # Step 9: Verify notifications marked as sent
            updated_matches_response = client.get("/admin/matches/", headers=headers)
            updated_matches = updated_matches_response.json()
            unnotified_matches = [m for m in updated_matches if not m["notification_sent"]]
            assert len(unnotified_matches) == 0
    
    def test_duplicate_message_handling(self, app_db_override, mock_raw_messages, test_timer):
        """Test that duplicate messages are handled correctly."""
        
        app.dependency_overrides[get_db] = app_db_override
        client = TestClient(app)
        
        with TestTimer("duplicate_handling"):
            # Get auth token
            token_response = client.post("/auth/token")
            token = token_response.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}
            
            # Create channel
            channel_data = {"name": "dup-test-channel"}
            channel_response = client.post("/admin/channels/", json=channel_data, headers=headers)
            assert channel_response.status_code == 200
            
            # Ingest messages first time
            ingest_response1 = client.post("/admin/ingest/mock-messages", json=mock_raw_messages, headers=headers)
            assert ingest_response1.status_code == 200
            result1 = ingest_response1.json()
            assert result1["processed_count"] == 2
            
            # Ingest same messages again (should skip duplicates)
            ingest_response2 = client.post("/admin/ingest/mock-messages", json=mock_raw_messages, headers=headers)
            assert ingest_response2.status_code == 200
            result2 = ingest_response2.json()
            assert result2["processed_count"] == 0  # No new messages processed
            
            # Verify only 2 vacancies exist
            vacancies_response = client.get("/admin/vacancies/", headers=headers)
            vacancies = vacancies_response.json()
            assert len(vacancies) == 2
    
    def test_error_handling_and_recovery(self, app_db_override, test_timer):
        """Test error handling and recovery mechanisms."""
        
        app.dependency_overrides[get_db] = app_db_override
        client = TestClient(app)
        
        with TestTimer("error_handling"):
            # Get auth token
            token_response = client.post("/auth/token")
            token = token_response.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}
            
            # Test invalid message data
            invalid_messages = [
                {
                    "channel_name": "test-channel",
                    # Missing required fields
                    "title": "Incomplete Job"
                }
            ]
            
            ingest_response = client.post("/admin/ingest/mock-messages", json=invalid_messages, headers=headers)
            # Should handle gracefully - either reject or process what it can
            assert ingest_response.status_code in [200, 422]
            
            # Test unauthorized access
            unauthorized_response = client.post("/admin/ingest/mock-messages", json=mock_raw_messages)
            assert unauthorized_response.status_code == 401


@pytest.mark.e2e
@pytest.mark.slow
class TestPerformanceMetrics:
    """Test performance and timing metrics."""
    
    def test_bulk_ingest_performance(self, app_db_override, test_timer):
        """Test performance of bulk message ingestion."""
        
        app.dependency_overrides[get_db] = app_db_override
        client = TestClient(app)
        
        # Create large batch of messages
        large_batch = []
        for i in range(100):
            large_batch.append({
                "channel_name": "perf-test-channel",
                "external_id": f"perf-msg-{i:03d}",
                "title": f"Job Title {i}",
                "description": f"Description for job {i}",
                "company": f"Company {i}",
                "location": "Remote",
                "salary": f"${100+i}k-${120+i}k"
            })
        
        with TestTimer("bulk_ingest_100_messages"):
            # Get auth token
            token_response = client.post("/auth/token")
            token = token_response.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}
            
            # Create channel
            channel_data = {"name": "perf-test-channel"}
            client.post("/admin/channels/", json=channel_data, headers=headers)
            
            # Ingest large batch
            ingest_response = client.post("/admin/ingest/mock-messages", json=large_batch, headers=headers)
            assert ingest_response.status_code == 200
            result = ingest_response.json()
            assert result["processed_count"] == 100
        
        # Performance assertion - should complete within reasonable time
        if hasattr(TestTimer, 'timings'):
            ingest_time = TestTimer.timings.get("bulk_ingest_100_messages", 0)
            assert ingest_time < 10.0, f"Bulk ingest took too long: {ingest_time:.3f}s"
    
    def test_notification_batch_performance(self, app_db_override, db_session, test_timer):
        """Test performance of batch notification sending."""
        
        app.dependency_overrides[get_db] = app_db_override
        client = TestClient(app)
        
        with TestTimer("batch_notifications_50"):
            # Get auth token
            token_response = client.post("/auth/token")
            token = token_response.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}
            
            # Create channel and vacancies
            channel_data = {"name": "notif-test-channel"}
            channel_response = client.post("/admin/channels/", json=channel_data, headers=headers)
            channel_id = channel_response.json()["id"]
            
            # Create 50 vacancies
            vacancy_repo = VacancyRepository(db_session)
            match_repo = VacancyMatchRepository(db_session)
            
            for i in range(50):
                vacancy_data = VacancyCreate(
                    channel_id=channel_id,
                    external_id=f"notif-vac-{i}",
                    title=f"Notification Job {i}",
                    description="Test job for notifications"
                )
                vacancy = vacancy_repo.create(vacancy_data)
                
                # Create match for each vacancy
                match_data = VacancyMatchCreate(
                    vacancy_id=vacancy.id,
                    user_id=f"user-{i}",
                    match_score=80
                )
                match_repo.create(match_data)
            
            # Send notifications
            from src.bot_client import MockBotClient
            from src.notification_service import NotificationService
            
            bot_client = MockBotClient()
            notification_service = NotificationService(db_session, bot_client)
            
            notifications_sent = asyncio.run(notification_service.process_pending_notifications())
            assert notifications_sent == 50
            assert len(bot_client.sent_messages) == 50
        
        # Performance assertion
        if hasattr(TestTimer, 'timings'):
            notification_time = TestTimer.timings.get("batch_notifications_50", 0)
            assert notification_time < 5.0, f"Batch notifications took too long: {notification_time:.3f}s"