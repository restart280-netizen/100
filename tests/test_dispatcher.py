import asyncio
import json
import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch

from shared.notifications.dispatcher import (
    NotificationDispatcher,
    VacancyMatch,
    NotificationStatus,
    DispatcherMetrics
)
from shared.notifications.config import NotificationConfig


@pytest.fixture
async def dispatcher():
    """Create a test dispatcher instance."""
    config = NotificationConfig(
        redis_url="redis://localhost:6379/1",  # Use test DB
        telegram_bot_token="test_token",
        batch_size=5,
        rate_limit_delay=0.01  # Faster for tests
    )
    dispatcher = NotificationDispatcher(
        redis_url=config.redis_url,
        telegram_bot_token=config.telegram_bot_token,
        batch_size=config.batch_size,
        rate_limit_delay=config.rate_limit_delay
    )
    
    await dispatcher.initialize()
    
    # Clear test data
    if dispatcher.redis_client:
        await dispatcher.redis_client.flushdb()
    
    yield dispatcher
    
    await dispatcher.close()


@pytest.fixture
def sample_vacancy_match():
    """Create a sample vacancy match."""
    return VacancyMatch(
        id=1,
        user_id=12345,
        vacancy_id=1001,
        vacancy_title="Senior Python Developer",
        vacancy_description="Great opportunity for Python developer",
        vacancy_salary="150000 RUB",
        vacancy_location="Moscow",
        vacancy_company="Tech Corp",
        match_score=0.85,
        created_at=datetime.utcnow()
    )


class TestNotificationDispatcher:
    """Test cases for NotificationDispatcher."""
    
    @pytest.mark.asyncio
    async def test_initialization(self, dispatcher):
        """Test dispatcher initialization."""
        assert dispatcher.redis_client is not None
        assert dispatcher.bot is not None
        assert dispatcher.lock_ttl == 3600
        assert dispatcher.max_retries == 3
        assert dispatcher.batch_size == 5
    
    @pytest.mark.asyncio
    async def test_redis_lock(self, dispatcher):
        """Test Redis-based locking mechanism."""
        lock_key = "test_lock"
        
        # First acquisition should succeed
        async with dispatcher.redis_lock(lock_key, ttl=10) as lock_id:
            assert lock_id is not None
            
            # Nested acquisition should fail
            with pytest.raises(RuntimeError):
                async with dispatcher.redis_lock(lock_key, ttl=10):
                    pass
    
    @pytest.mark.asyncio
    async def test_store_and_retrieve_vacancy_match(self, dispatcher, sample_vacancy_match):
        """Test storing and retrieving vacancy matches."""
        # Store match in Redis
        key = f"vacancy_match:{sample_vacancy_match.id}"
        await dispatcher.redis_client.hset(key, mapping={
            'id': str(sample_vacancy_match.id),
            'user_id': str(sample_vacancy_match.user_id),
            'vacancy_id': str(sample_vacancy_match.vacancy_id),
            'vacancy_title': sample_vacancy_match.vacancy_title,
            'vacancy_description': sample_vacancy_match.vacancy_description,
            'vacancy_salary': sample_vacancy_match.vacancy_salary,
            'vacancy_location': sample_vacancy_match.vacancy_location,
            'vacancy_company': sample_vacancy_match.vacancy_company,
            'match_score': str(sample_vacancy_match.match_score),
            'created_at': sample_vacancy_match.created_at.isoformat(),
            'retry_count': '0',
            'status': NotificationStatus.PENDING.value
        })
        
        # Add to pending queue
        await dispatcher.redis_client.lpush("pending_matches", str(sample_vacancy_match.id))
        
        # Retrieve
        matches = await dispatcher.get_pending_vacancy_matches()
        assert len(matches) == 1
        assert matches[0].id == sample_vacancy_match.id
        assert matches[0].user_id == sample_vacancy_match.user_id
        assert matches[0].vacancy_title == sample_vacancy_match.vacancy_title
    
    @pytest.mark.asyncio
    async def test_group_matches_by_user(self, dispatcher):
        """Test grouping matches by user."""
        matches = [
            VacancyMatch(1, 100, 1001, "Job 1", "Desc", None, None, None, 0.8, datetime.utcnow()),
            VacancyMatch(2, 100, 1002, "Job 2", "Desc", None, None, None, 0.9, datetime.utcnow()),
            VacancyMatch(3, 200, 1003, "Job 3", "Desc", None, None, None, 0.7, datetime.utcnow()),
        ]
        
        grouped = await dispatcher.group_matches_by_user(matches)
        
        assert len(grouped) == 2
        assert len(grouped[100]) == 2
        assert len(grouped[200]) == 1
        assert grouped[100][0].vacancy_title == "Job 1"
        assert grouped[100][1].vacancy_title == "Job 2"
        assert grouped[200][0].vacancy_title == "Job 3"
    
    def test_template_message_single_match(self, dispatcher):
        """Test message templating for single match."""
        match = VacancyMatch(
            1, 123, 1001, "Senior Python Developer", "Great job", 
            "150000 RUB", "Moscow", "Tech Corp", 0.85, datetime.utcnow()
        )
        
        message = dispatcher.template_message([match])
        
        assert "Senior Python Developer" in message
        assert "Tech Corp" in message
        assert "Moscow" in message
        assert "150000 RUB" in message
        assert "85%" in message or "0.85" in message
    
    def test_template_message_multiple_matches(self, dispatcher):
        """Test message templating for multiple matches."""
        matches = [
            VacancyMatch(1, 123, 1001, "Job 1", "Desc", None, None, "Company 1", 0.8, datetime.utcnow()),
            VacancyMatch(2, 123, 1002, "Job 2", "Desc", None, None, "Company 2", 0.9, datetime.utcnow()),
            VacancyMatch(3, 123, 1003, "Job 3", "Desc", None, None, "Company 3", 0.7, datetime.utcnow()),
        ]
        
        message = dispatcher.template_message(matches)
        
        assert "3 new vacancy matches" in message
        assert "Job 1" in message
        assert "Job 2" in message
        assert "Job 3" in message
        assert "Company 1" in message
        assert "80%" in message or "0.80" in message
    
    @pytest.mark.asyncio
    async def test_send_telegram_message_success(self, dispatcher):
        """Test successful Telegram message sending."""
        dispatcher.bot = AsyncMock()
        
        result = await dispatcher.send_telegram_message(12345, "Test message")
        
        assert result is True
        dispatcher.bot.send_message.assert_called_once_with(
            chat_id=12345, text="Test message", parse_mode='HTML'
        )
    
    @pytest.mark.asyncio
    async def test_send_telegram_message_rate_limit(self, dispatcher):
        """Test Telegram rate limit handling."""
        from telegram.error import RetryAfter
        
        dispatcher.bot = AsyncMock()
        # First call raises rate limit, second succeeds
        dispatcher.bot.send_message.side_effect = [
            RetryAfter(retry_after=1),
            None
        ]
        
        result = await dispatcher.send_telegram_message(12345, "Test message")
        
        assert result is True
        assert dispatcher.bot.send_message.call_count == 2
    
    @pytest.mark.asyncio
    async def test_send_telegram_message_failure(self, dispatcher):
        """Test Telegram message sending failure."""
        from telegram.error import TelegramError
        
        dispatcher.bot = AsyncMock()
        dispatcher.bot.send_message.side_effect = TelegramError("API Error")
        
        result = await dispatcher.send_telegram_message(12345, "Test message")
        
        assert result is False
    
    @pytest.mark.asyncio
    async def test_update_match_status(self, dispatcher, sample_vacancy_match):
        """Test updating match status."""
        # Store match first
        key = f"vacancy_match:{sample_vacancy_match.id}"
        await dispatcher.redis_client.hset(key, mapping={
            'id': str(sample_vacancy_match.id),
            'user_id': str(sample_vacancy_match.user_id),
            'vacancy_id': str(sample_vacancy_match.vacancy_id),
            'vacancy_title': sample_vacancy_match.vacancy_title,
            'vacancy_description': sample_vacancy_match.vacancy_description,
            'vacancy_salary': sample_vacancy_match.vacancy_salary,
            'vacancy_location': sample_vacancy_match.vacancy_location,
            'vacancy_company': sample_vacancy_match.vacancy_company,
            'match_score': str(sample_vacancy_match.match_score),
            'created_at': sample_vacancy_match.created_at.isoformat(),
            'retry_count': '0',
            'status': NotificationStatus.PENDING.value
        })
        
        # Update status
        await dispatcher.update_match_status(sample_vacancy_match, NotificationStatus.SENT)
        
        # Check update
        status = await dispatcher.redis_client.hget(key, "status")
        assert status == NotificationStatus.SENT.value
    
    @pytest.mark.asyncio
    async def test_record_and_get_metrics(self, dispatcher):
        """Test metrics recording and retrieval."""
        # Record some metrics
        await dispatcher.record_metric("total_sent", 5)
        await dispatcher.record_metric("total_failed", 2)
        await dispatcher.record_metric("telegram_rate_limits", 1)
        
        # Get metrics
        metrics = await dispatcher.get_metrics()
        
        assert metrics.total_sent == 5
        assert metrics.total_failed == 2
        assert metrics.telegram_rate_limits == 1
        assert metrics.total_processed == 0  # Not recorded yet
    
    @pytest.mark.asyncio
    async def test_process_user_batch_new_matches(self, dispatcher, sample_vacancy_match):
        """Test processing a batch of new matches for a user."""
        # Mock Telegram sending
        dispatcher.bot = AsyncMock()
        
        # Store match
        key = f"vacancy_match:{sample_vacancy_match.id}"
        await dispatcher.redis_client.hset(key, mapping={
            'id': str(sample_vacancy_match.id),
            'user_id': str(sample_vacancy_match.user_id),
            'vacancy_id': str(sample_vacancy_match.vacancy_id),
            'vacancy_title': sample_vacancy_match.vacancy_title,
            'vacancy_description': sample_vacancy_match.vacancy_description,
            'vacancy_salary': sample_vacancy_match.vacancy_salary,
            'vacancy_location': sample_vacancy_match.vacancy_location,
            'vacancy_company': sample_vacancy_match.vacancy_company,
            'match_score': str(sample_vacancy_match.match_score),
            'created_at': sample_vacancy_match.created_at.isoformat(),
            'retry_count': '0',
            'status': NotificationStatus.PENDING.value
        })
        
        # Process batch
        sent, failed = await dispatcher.process_user_batch(
            sample_vacancy_match.user_id, 
            [sample_vacancy_match]
        )
        
        assert sent == 1
        assert failed == 0
        dispatcher.bot.send_message.assert_called_once()
        
        # Check idempotency key is set
        idempotency_key = f"{sample_vacancy_match.user_id}:{sample_vacancy_match.vacancy_id}"
        exists = await dispatcher.redis_client.exists(f"sent_notification:{idempotency_key}")
        assert exists
    
    @pytest.mark.asyncio
    async def test_process_user_batch_duplicate_matches(self, dispatcher, sample_vacancy_match):
        """Test that duplicate matches are not sent."""
        # Set idempotency key first
        idempotency_key = f"{sample_vacancy_match.user_id}:{sample_vacancy_match.vacancy_id}"
        await dispatcher.redis_client.setex(
            f"sent_notification:{idempotency_key}",
            3600,
            "1"
        )
        
        # Mock Telegram sending
        dispatcher.bot = AsyncMock()
        
        # Process batch
        sent, failed = await dispatcher.process_user_batch(
            sample_vacancy_match.user_id, 
            [sample_vacancy_match]
        )
        
        assert sent == 0
        assert failed == 0
        dispatcher.bot.send_message.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_dispatch_notifications_empty(self, dispatcher):
        """Test dispatch when no pending notifications."""
        metrics = await dispatcher.dispatch_notifications()
        
        assert metrics.total_processed == 0
        assert metrics.total_sent == 0
        assert metrics.total_failed == 0
    
    @pytest.mark.asyncio
    async def test_dispatch_notifications_with_matches(self, dispatcher):
        """Test dispatch with pending matches."""
        # Create test matches
        matches = [
            VacancyMatch(1, 100, 1001, "Job 1", "Desc", None, None, None, 0.8, datetime.utcnow()),
            VacancyMatch(2, 200, 1002, "Job 2", "Desc", None, None, None, 0.9, datetime.utcnow()),
        ]
        
        # Store matches in Redis
        for match in matches:
            key = f"vacancy_match:{match.id}"
            await dispatcher.redis_client.hset(key, mapping={
                'id': str(match.id),
                'user_id': str(match.user_id),
                'vacancy_id': str(match.vacancy_id),
                'vacancy_title': match.vacancy_title,
                'vacancy_description': match.vacancy_description,
                'vacancy_salary': match.vacancy_salary,
                'vacancy_location': match.vacancy_location,
                'vacancy_company': match.vacancy_company,
                'match_score': str(match.match_score),
                'created_at': match.created_at.isoformat(),
                'retry_count': '0',
                'status': NotificationStatus.PENDING.value
            })
            await dispatcher.redis_client.lpush("pending_matches", str(match.id))
        
        # Mock Telegram sending
        dispatcher.bot = AsyncMock()
        
        # Run dispatch
        metrics = await dispatcher.dispatch_notifications()
        
        assert metrics.total_processed == 2
        assert metrics.total_sent == 2
        assert metrics.total_failed == 0
        assert dispatcher.bot.send_message.call_count == 2
