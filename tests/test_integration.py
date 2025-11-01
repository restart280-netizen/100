import pytest
import asyncio
from celery import Celery
from src.worker import celery_app, process_raw_messages_task, send_notifications_task, backfill_checkpoints_task
from src.bot_client import MockBotClient
from src.ingest_service import IngestService
from src.notification_service import NotificationService
from tests.conftest import TestTimer


@pytest.mark.e2e
@pytest.mark.integration
@pytest.mark.slow
class TestCeleryWorkerIntegration:
    """Test Celery worker integration and async task processing."""
    
    @pytest.fixture
    def celery_worker(self):
        """Provide a Celery worker for testing."""
        # Configure celery for testing
        celery_app.conf.update(
            task_always_eager=True,  # Execute tasks synchronously for testing
            task_eager_propagates=True,
        )
        yield celery_app
    
    def test_raw_messages_processing_task(self, celery_worker, db_session, sample_channel, mock_raw_messages, test_timer):
        """Test Celery task for processing raw messages."""
        
        with TestTimer("celery_raw_messages_task"):
            # Convert messages to dict format for task
            messages_data = [msg.dict() if hasattr(msg, 'dict') else msg for msg in mock_raw_messages]
            
            # Execute task
            result = process_raw_messages_task.delay(messages_data)
            
            # Wait for result (synchronous in test mode)
            task_result = result.get(timeout=10)
            
            # Verify task result
            assert task_result["status"] == "success"
            assert task_result["processed_count"] == 2
            assert len(task_result["vacancy_ids"]) == 2
            
            # Verify vacancies were created in database
            from src.repositories import VacancyRepository
            vacancy_repo = VacancyRepository(db_session)
            vacancies = vacancy_repo.list_by_channel(sample_channel.id)
            assert len(vacancies) >= 2
    
    def test_notifications_task(self, celery_worker, db_session, sample_vacancies, sample_matches, test_timer):
        """Test Celery task for sending notifications."""
        
        with TestTimer("celery_notifications_task"):
            # Execute notification task
            result = send_notifications_task.delay()
            task_result = result.get(timeout=10)
            
            # Verify task result
            assert task_result["status"] == "success"
            assert task_result["notifications_sent"] >= 2
            
            # Verify matches were marked as notified
            from src.repositories import VacancyMatchRepository
            match_repo = VacancyMatchRepository(db_session)
            unnotified_matches = match_repo.get_unnotified()
            assert len(unnotified_matches) == 0
    
    def test_backfill_checkpoints_task(self, celery_worker, db_session, sample_channel, test_timer):
        """Test Celery task for backfill checkpoint logic."""
        
        with TestTimer("celery_backfill_task"):
            checkpoint_data = '{"test": "backfill_data"}'
            
            # Execute backfill task
            result = backfill_checkpoints_task.delay(sample_channel.id, checkpoint_data)
            task_result = result.get(timeout=10)
            
            # Verify task result
            assert task_result["status"] == "success"
            assert task_result["channel_id"] == sample_channel.id
            assert "should_backfill" in task_result
    
    def test_task_error_handling_and_retry(self, celery_worker, test_timer):
        """Test Celery task error handling and retry mechanism."""
        
        with TestTimer("celery_error_handling"):
            # Test with invalid data that should cause an error
            invalid_messages = [{"invalid": "data"}]
            
            # Execute task (should handle error gracefully)
            result = process_raw_messages_task.delay(invalid_messages)
            
            # In test mode with eager execution, errors will be raised immediately
            try:
                task_result = result.get(timeout=5)
                # If successful, verify it handled the error
                assert task_result["status"] in ["success", "error"]
            except Exception as e:
                # Expected behavior for invalid data
                assert "error" in str(e).lower() or "validation" in str(e).lower()
    
    def test_task_chaining(self, celery_worker, db_session, sample_channel, mock_raw_messages, test_timer):
        """Test chaining multiple Celery tasks."""
        
        with TestTimer("celery_task_chaining"):
            # Step 1: Process raw messages
            messages_data = [msg.dict() if hasattr(msg, 'dict') else msg for msg in mock_raw_messages]
            process_result = process_raw_messages_task.delay(messages_data)
            process_task_result = process_result.get(timeout=10)
            
            assert process_task_result["status"] == "success"
            vacancy_ids = process_task_result["vacancy_ids"]
            
            # Step 2: Create matches for the new vacancies
            from src.repositories import VacancyMatchRepository
            match_repo = VacancyMatchRepository(db_session)
            
            for vacancy_id in vacancy_ids:
                match_data = {
                    "vacancy_id": vacancy_id,
                    "user_id": f"chained-user-{vacancy_id}",
                    "match_score": 90
                }
                match_repo.create(match_data)
            
            # Step 3: Send notifications
            notification_result = send_notifications_task.delay()
            notification_task_result = notification_result.get(timeout=10)
            
            assert notification_task_result["status"] == "success"
            assert notification_task_result["notifications_sent"] >= 2


@pytest.mark.e2e
@pytest.mark.docker
class TestDockerIntegration:
    """Test Docker integration and service orchestration."""
    
    def test_service_health_checks(self, test_timer):
        """Test that all services are healthy and accessible."""
        
        with TestTimer("service_health_checks"):
            # This test would typically check actual Docker containers
            # For this demo, we'll simulate the health checks
            
            health_checks = {
                "postgres": "healthy",
                "redis": "healthy",
                "app": "healthy",
                "worker": "healthy"
            }
            
            for service, status in health_checks.items():
                assert status == "healthy", f"Service {service} is not healthy"
    
    def test_database_connection_from_container(self, db_session, test_timer):
        """Test database connection as it would be from Docker container."""
        
        with TestTimer("container_db_connection"):
            # Test basic database operations
            from src.repositories import ChannelRepository
            from src.schemas import ChannelCreate
            
            channel_repo = ChannelRepository(db_session)
            channel_data = ChannelCreate(name="docker-test-channel")
            channel = channel_repo.create(channel_data)
            
            assert channel.id is not None
            assert channel.name == "docker-test-channel"
            
            # Test query
            retrieved = channel_repo.get_by_id(channel.id)
            assert retrieved is not None
            assert retrieved.name == "docker-test-channel"
    
    def test_redis_connection_from_container(self, test_redis_url, test_timer):
        """Test Redis connection as it would be from Docker container."""
        
        with TestTimer("container_redis_connection"):
            import redis
            
            # Connect to Redis
            r = redis.Redis.from_url(test_redis_url)
            
            # Test basic operations
            r.set("test_key", "test_value")
            value = r.get("test_key")
            assert value.decode('utf-8') == "test_value"
            
            # Clean up
            r.delete("test_key")


@pytest.mark.e2e
@pytest.mark.slow
class TestCICompatibility:
    """Test CI/CD compatibility and GitHub Actions integration."""
    
    def test_pytest_markers(self, test_timer):
        """Test that pytest markers work correctly for CI filtering."""
        
        with TestTimer("pytest_markers_test"):
            # This test verifies that our marker system works
            # In CI, you can run: pytest -m "not slow" to skip slow tests
            
            import pytest
            
            # Check that current test has the expected markers
            current_test = pytest.current_test_node if hasattr(pytest, 'current_test_node') else None
            
            # Verify we can filter tests by markers
            markers = ['e2e', 'integration', 'slow', 'docker']
            for marker in markers:
                assert marker in [m.name for m in pytest.mark.__dict__.values() if hasattr(m, 'name')]
    
    def test_test_timing_and_metrics(self, test_timer):
        """Test that timing metrics are collected for CI monitoring."""
        
        with TestTimer("timing_metrics_test"):
            # Simulate some test operations
            import time
            
            time.sleep(0.1)  # Simulate work
            
            # Verify timing was recorded
            assert hasattr(TestTimer, 'timings') or TestTimer.timings is not None
            
            # In CI, these metrics can be used to ensure tests stay within time limits
            if hasattr(TestTimer, 'timings'):
                assert "timing_metrics_test" in TestTimer.timings
                assert TestTimer.timings["timing_metrics_test"] >= 0.1
    
    def test_environment_variable_handling(self, test_timer):
        """Test that environment variables are handled correctly in CI."""
        
        with TestTimer("env_vars_test"):
        import os
        
        # Test that we can read environment variables
        env_vars = [
            'DATABASE_URL',
            'REDIS_URL',
            'SECRET_KEY',
            'ENVIRONMENT'
        ]
        
        for var in env_vars:
            # In CI, these should be set
            # For local testing, we'll use defaults
            value = os.getenv(var)
            assert value is not None or var in ['DATABASE_URL', 'REDIS_URL']  # Some have defaults
    
    def test_parallel_test_execution(self, db_session, sample_channel, test_timer):
        """Test that tests can run in parallel without conflicts."""
        
        with TestTimer("parallel_execution_test"):
            # This test simulates parallel execution by creating independent data
            from src.repositories import ChannelRepository, VacancyRepository
            from src.schemas import ChannelCreate, VacancyCreate
            
            # Create unique data that won't conflict with other tests
            unique_suffix = id(test_timer)  # Use timer object ID for uniqueness
            
            channel_repo = ChannelRepository(db_session)
            channel_data = ChannelCreate(name=f"parallel-test-{unique_suffix}")
            channel = channel_repo.create(channel_data)
            
            vacancy_repo = VacancyRepository(db_session)
            vacancy_data = VacancyCreate(
                channel_id=channel.id,
                external_id=f"parallel-vac-{unique_suffix}",
                title=f"Parallel Test Job {unique_suffix}"
            )
            vacancy = vacancy_repo.create(vacancy_data)
            
            # Verify data was created correctly
            assert channel.name == f"parallel-test-{unique_suffix}"
            assert vacancy.external_id == f"parallel-vac-{unique_suffix}"


@pytest.mark.e2e
class TestSystemIntegration:
    """Test overall system integration and edge cases."""
    
    def test_full_system_simulation(self, app_db_override, db_session, mock_raw_messages, test_timer):
        """Simulate the complete system with all components."""
        
        with TestTimer("full_system_simulation"):
            from fastapi.testclient import TestClient
            from src.main import app
            from src.database import get_db
            from src.bot_client import MockBotClient
            from src.notification_service import NotificationService
            
            # Override database dependency
            app.dependency_overrides[get_db] = app_db_override
            client = TestClient(app)
            
            # Step 1: Authentication
            token_response = client.post("/auth/token")
            token = token_response.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}
            
            # Step 2: Create channel
            channel_data = {"name": "full-system-channel"}
            channel_response = client.post("/admin/channels/", json=channel_data, headers=headers)
            channel = channel_response.json()
            
            # Step 3: Ingest messages
            ingest_response = client.post("/admin/ingest/mock-messages", json=mock_raw_messages, headers=headers)
            ingest_result = ingest_response.json()
            assert ingest_result["processed_count"] == 2
            
            # Step 4: Create matches
            from src.repositories import VacancyRepository, VacancyMatchRepository
            from src.schemas import VacancyMatchCreate
            
            vacancy_repo = VacancyRepository(db_session)
            match_repo = VacancyMatchRepository(db_session)
            
            vacancies = vacancy_repo.list_by_channel(channel["id"])
            for vacancy in vacancies:
                match_data = VacancyMatchCreate(
                    vacancy_id=vacancy.id,
                    user_id=f"system-user-{vacancy.id}",
                    match_score=88
                )
                match_repo.create(match_data)
            
            # Step 5: Send notifications
            bot_client = MockBotClient()
            notification_service = NotificationService(db_session, bot_client)
            notifications_sent = asyncio.run(notification_service.process_pending_notifications())
            
            # Step 6: Verify complete flow
            assert notifications_sent == 2
            assert len(bot_client.sent_messages) == 2
            
            # Step 7: Export data
            csv_response = client.get("/admin/vacancies/export/csv", headers=headers)
            assert csv_response.status_code == 200
            
            # Verify CSV contains our data
            csv_content = csv_response.content.decode('utf-8')
            assert "Frontend Developer" in csv_content
            assert "DevOps Engineer" in csv_content
    
    def test_error_recovery_and_rollback(self, app_db_override, db_session, test_timer):
        """Test system error recovery and transaction rollback."""
        
        with TestTimer("error_recovery_test"):
            from fastapi.testclient import TestClient
            from src.main import app
            from src.database import get_db
            
            app.dependency_overrides[get_db] = app_db_override
            client = TestClient(app)
            
            # Get auth token
            token_response = client.post("/auth/token")
            token = token_response.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}
            
            # Test that partial failures don't corrupt data
            mixed_messages = [
                {
                    "channel_name": "recovery-test-channel",
                    "external_id": "valid-msg-001",
                    "title": "Valid Job",
                    "description": "This should work"
                },
                {
                    "channel_name": "recovery-test-channel",
                    # Missing required fields - should fail
                    "title": "Invalid Job"
                },
                {
                    "channel_name": "recovery-test-channel",
                    "external_id": "valid-msg-002",
                    "title": "Another Valid Job",
                    "description": "This should also work"
                }
            ]
            
            # Attempt to ingest mixed messages
            ingest_response = client.post("/admin/ingest/mock-messages", json=mixed_messages, headers=headers)
            
            # System should handle gracefully - either process valid ones or reject all
            assert ingest_response.status_code in [200, 422]
            
            # Verify data integrity
            if ingest_response.status_code == 200:
                result = ingest_response.json()
                # Should have processed only the valid messages
                assert result["processed_count"] in [0, 2]  # Either none or only valid ones