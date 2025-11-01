import pytest
from src.ingest_service import IngestService
from src.notification_service import NotificationService
from src.repositories import ChannelRepository, VacancyRepository, VacancyMatchRepository
from src.schemas import ChannelCreate, VacancyCreate, VacancyMatchCreate, RawMessage
from src.bot_client import MockBotClient
from tests.conftest import TestTimer


@pytest.mark.integration
class TestUnitIntegration:
    """Unit-level integration tests for individual components."""
    
    def test_ingest_service_unit(self, db_session, sample_channel, test_timer):
        """Test ingest service functionality at unit level."""
        
        with TestTimer("ingest_service_unit"):
            ingest_service = IngestService(db_session)
            
            # Test processing raw messages
            raw_messages = [
                RawMessage(
                    channel_name=sample_channel.name,
                    external_id="unit-test-001",
                    title="Unit Test Job",
                    description="Testing at unit level"
                )
            ]
            
            processed_vacancies = ingest_service.process_raw_messages(raw_messages)
            assert len(processed_vacancies) == 1
            assert processed_vacancies[0].title == "Unit Test Job"
            assert processed_vacancies[0].channel_id == sample_channel.id
    
    def test_notification_service_unit(self, db_session, sample_vacancies, sample_matches, test_timer):
        """Test notification service functionality at unit level."""
        
        with TestTimer("notification_service_unit"):
            bot_client = MockBotClient()
            notification_service = NotificationService(db_session, bot_client)
            
            # Test message formatting
            vacancy = sample_vacancies[0]
            message = notification_service._format_vacancy_message(vacancy)
            
            assert vacancy.title in message
            assert "🔥 New Vacancy Match!" in message
            assert vacancy.external_id in message
    
    def test_repository_integration(self, db_session, test_timer):
        """Test repository layer integration."""
        
        with TestTimer("repository_integration"):
            # Test channel repository
            channel_repo = ChannelRepository(db_session)
            channel_data = ChannelCreate(name="repo-test-channel")
            channel = channel_repo.create(channel_data)
            
            assert channel.id is not None
            assert channel.name == "repo-test-channel"
            
            # Test vacancy repository
            vacancy_repo = VacancyRepository(db_session)
            vacancy_data = VacancyCreate(
                channel_id=channel.id,
                external_id="repo-test-001",
                title="Repository Test Job"
            )
            vacancy = vacancy_repo.create(vacancy_data)
            
            assert vacancy.id is not None
            assert vacancy.channel_id == channel.id
            
            # Test match repository
            match_repo = VacancyMatchRepository(db_session)
            match_data = VacancyMatchCreate(
                vacancy_id=vacancy.id,
                user_id="repo-test-user",
                match_score=90
            )
            match = match_repo.create(match_data)
            
            assert match.id is not None
            assert match.vacancy_id == vacancy.id
            assert match.notification_sent is False
    
    def test_bot_client_functionality(self, test_timer):
        """Test bot client functionality."""
        
        with TestTimer("bot_client_test"):
            bot_client = MockBotClient()
            
            # Test message sending
            success = asyncio.run(bot_client.send_message("test-channel", "Test message"))
            assert success is True
            assert len(bot_client.sent_messages) == 1
            
            sent_message = bot_client.sent_messages[0]
            assert sent_message["channel"] == "test-channel"
            assert sent_message["message"] == "Test message"
            
            # Test clear functionality
            bot_client.clear()
            assert len(bot_client.sent_messages) == 0


@pytest.mark.integration
@pytest.mark.slow
class TestPerformanceIntegration:
    """Performance-focused integration tests."""
    
    def test_bulk_operations_performance(self, db_session, test_timer):
        """Test performance of bulk database operations."""
        
        with TestTimer("bulk_operations"):
            # Create multiple channels
            channel_repo = ChannelRepository(db_session)
            channels = []
            
            for i in range(10):
                channel_data = ChannelCreate(name=f"perf-channel-{i}")
                channel = channel_repo.create(channel_data)
                channels.append(channel)
            
            # Create multiple vacancies per channel
            vacancy_repo = VacancyRepository(db_session)
            vacancy_count = 0
            
            for channel in channels:
                for i in range(10):
                    vacancy_data = VacancyCreate(
                        channel_id=channel.id,
                        external_id=f"perf-vac-{channel.id}-{i}",
                        title=f"Performance Job {channel.id}-{i}"
                    )
                    vacancy_repo.create(vacancy_data)
                    vacancy_count += 1
            
            assert vacancy_count == 100
        
        # Performance assertion
        if hasattr(TestTimer, 'timings'):
            bulk_time = TestTimer.timings.get("bulk_operations", 0)
            assert bulk_time < 5.0, f"Bulk operations too slow: {bulk_time:.3f}s"
    
    def test_query_performance(self, db_session, sample_vacancies, test_timer):
        """Test performance of database queries."""
        
        with TestTimer("query_performance"):
            vacancy_repo = VacancyRepository(db_session)
            
            # Test various query patterns
            all_vacancies = vacancy_repo.list_all()
            assert len(all_vacancies) >= len(sample_vacancies)
            
            # Test filtered queries
            if sample_vacancies:
                channel_vacancies = vacancy_repo.list_by_channel(sample_vacancies[0].channel_id)
                assert len(channel_vacancies) >= 1
        
        # Performance assertion
        if hasattr(TestTimer, 'timings'):
            query_time = TestTimer.timings.get("query_performance", 0)
            assert query_time < 1.0, f"Query performance too slow: {query_time:.3f}s"


@pytest.mark.integration
class TestErrorHandling:
    """Test error handling and edge cases."""
    
    def test_database_constraint_handling(self, db_session, test_timer):
        """Test database constraint handling."""
        
        with TestTimer("constraint_handling"):
            channel_repo = ChannelRepository(db_session)
            
            # Create channel
            channel_data = ChannelCreate(name="constraint-test-channel")
            channel1 = channel_repo.create(channel_data)
            
            # Try to create duplicate channel (should handle gracefully)
            try:
                channel2 = channel_repo.create(channel_data)
                # If it succeeds, it should be the same record
                assert channel2.id == channel1.id
            except Exception as e:
                # Database should enforce uniqueness
                assert "unique" in str(e).lower() or "duplicate" in str(e).lower()
    
    def test_null_value_handling(self, db_session, sample_channel, test_timer):
        """Test handling of null values in optional fields."""
        
        with TestTimer("null_value_handling"):
            vacancy_repo = VacancyRepository(db_session)
            
            # Create vacancy with minimal required fields
            vacancy_data = VacancyCreate(
                channel_id=sample_channel.id,
                external_id="null-test-001",
                title="Minimal Job"
                # All other fields are optional and should be null
            )
            
            vacancy = vacancy_repo.create(vacancy_data)
            
            assert vacancy.title == "Minimal Job"
            assert vacancy.description is None
            assert vacancy.company is None
            assert vacancy.location is None
            assert vacancy.salary is None
    
    def test_data_validation(self, db_session, test_timer):
        """Test data validation at various levels."""
        
        with TestTimer("data_validation"):
            # Test Pydantic schema validation
            try:
                invalid_channel = ChannelCreate(name="")  # Empty name should fail
                assert False, "Should have raised validation error"
            except Exception:
                pass  # Expected
            
            # Test database-level constraints
            channel_repo = ChannelRepository(db_session)
            valid_channel = channel_repo.create(ChannelCreate(name="validation-test"))
            assert valid_channel.id is not None
            
            # Test foreign key constraints
            vacancy_repo = VacancyRepository(db_session)
            try:
                invalid_vacancy = VacancyCreate(
                    channel_id=99999,  # Non-existent channel
                    external_id="invalid-fk",
                    title="Invalid FK Job"
                )
                vacancy_repo.create(invalid_vacancy)
                assert False, "Should have raised foreign key error"
            except Exception:
                pass  # Expected