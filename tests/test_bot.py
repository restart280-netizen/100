"""Tests for the Telegram bot implementation."""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from aiogram.types import Message, CallbackQuery, User as TelegramUser, Chat
from sqlalchemy.ext.asyncio import AsyncSession

from services.bot.config import BotSettings
from services.bot.models import User, FilterTemplate, VacancyMatch
from services.bot.handlers import start_command, help_command, notifications_command
from services.bot.middleware import DatabaseMiddleware, UserMiddleware, RateLimitMiddleware
from services.bot.notifications import NotificationDispatcher, NotificationQueue


class TestBotConfig:
    """Test bot configuration."""
    
    def test_bot_settings_defaults(self):
        """Test default configuration values."""
        with patch.dict('os.environ', {}, clear=True):
            settings = BotSettings()
            assert settings.service_name == "telegram-bot"
            assert settings.polling_timeout == 30
            assert settings.rate_limit_enabled == True
            assert settings.notification_check_interval == 60
    
    def test_bot_settings_from_env(self):
        """Test configuration from environment variables."""
        env_vars = {
            'TELEGRAM_BOT_TOKEN': 'test-token',
            'TELEGRAM_ADMIN_IDS': '123456789,987654321',
            'POLLING_TIMEOUT': '60',
            'RATE_LIMIT_ENABLED': 'false'
        }
        with patch.dict('os.environ', env_vars, clear=True):
            settings = BotSettings()
            assert settings.bot_token == 'test-token'
            assert settings.admin_ids == [123456789, 987654321]
            assert settings.polling_timeout == 60
            assert settings.rate_limit_enabled == False


@pytest.fixture
async def mock_db_session():
    """Create mock database session."""
    session = AsyncMock(spec=AsyncSession)
    return session


@pytest.fixture
def mock_telegram_user():
    """Create mock Telegram user."""
    return TelegramUser(
        id=123456789,
        is_bot=False,
        first_name="Test",
        username="testuser",
        language_code="en"
    )


@pytest.fixture
def mock_message(mock_telegram_user):
    """Create mock Telegram message."""
    chat = Chat(id=123456789, type="private")
    message = Message(
        message_id=1,
        date=1234567890,
        chat=chat,
        from_user=mock_telegram_user,
        content_type="text",
        options={}
    )
    message.answer = AsyncMock()
    return message


@pytest.fixture
def mock_user():
    """Create mock database user."""
    user = User(
        id=1,
        telegram_id=123456789,
        username="testuser",
        first_name="Test",
        notifications_enabled=True,
        is_active=True,
        is_admin=False
    )
    return user


class TestBotHandlers:
    """Test bot command handlers."""
    
    @pytest.mark.asyncio
    async def test_start_command_new_user(self, mock_message, mock_db_session):
        """Test /start command for new user."""
        # Mock database queries
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = None
        mock_db_session.execute.return_value.scalar_one_or_none.return_value = FilterTemplate(
            id=1,
            name="Default",
            role="user",
            filter_schema={},
            is_default=True,
            is_active=True
        )
        
        # Create new user mock
        new_user = User(
            id=1,
            telegram_id=123456789,
            username="testuser",
            first_name="Test",
            notifications_enabled=True,
            is_active=True,
            filter_template_id=1
        )
        mock_db_session.add.return_value = None
        mock_db_session.commit.return_value = None
        mock_db_session.refresh.return_value = None
        
        with patch('services.bot.handlers.select') as mock_select:
            mock_select.return_value.where.return_value = mock_select
            mock_select.return_value.scalar_one_or_none.return_value = None
            
            with patch('services.bot.handlers.User') as mock_user_class:
                mock_user_class.return_value = new_user
                
                await start_command(mock_message, new_user, mock_db_session)
                
                mock_message.answer.assert_called_once()
                call_args = mock_message.answer.call_args
                assert "Welcome" in call_args[0][0]
                assert call_args[1]['parse_mode'] == "MARKDOWN"
    
    @pytest.mark.asyncio
    async def test_help_command(self, mock_message, mock_user):
        """Test /help command."""
        await help_command(mock_message, mock_user)
        
        mock_message.answer.assert_called_once()
        call_args = mock_message.answer.call_args
        assert "Bot Commands" in call_args[0][0]
        assert call_args[1]['parse_mode'] == "MARKDOWN"
    
    @pytest.mark.asyncio
    async def test_notifications_command_enabled(self, mock_message, mock_user, mock_db_session):
        """Test /notifications command with notifications enabled."""
        mock_user.notifications_enabled = True
        
        await notifications_command(mock_message, mock_user, mock_db_session)
        
        mock_message.answer.assert_called_once()
        call_args = mock_message.answer.call_args
        assert "🟢 Enabled" in call_args[0][0]
        assert call_args[1]['parse_mode'] == "MARKDOWN"


class TestBotMiddleware:
    """Test bot middleware."""
    
    @pytest.mark.asyncio
    async def test_database_middleware(self, mock_db_session):
        """Test database middleware."""
        middleware = DatabaseMiddleware()
        handler = AsyncMock()
        event = MagicMock()
        data = {}
        
        with patch('services.bot.middleware.get_db') as mock_get_db:
            mock_get_db.return_value.__aenter__.return_value = mock_db_session
            
            await middleware(handler, event, data)
            
            assert "db_session" in data
            assert data["db_session"] == mock_db_session
            handler.assert_called_once_with(event, data)
    
    @pytest.mark.asyncio
    async def test_rate_limit_middleware_within_limits(self):
        """Test rate limiting within limits."""
        middleware = RateLimitMiddleware()
        handler = AsyncMock()
        
        # Mock message
        mock_user = TelegramUser(id=123456789, is_bot=False, first_name="Test")
        chat = Chat(id=123456789, type="private")
        message = Message(
            message_id=1,
            date=1234567890,
            chat=chat,
            from_user=mock_user,
            content_type="text",
            options={}
        )
        message.answer = AsyncMock()
        
        event = message
        data = {"db_session": AsyncMock(), "user": AsyncMock()}
        
        # Reset rate limit state
        middleware._user_requests = {}
        
        with patch('services.bot.middleware.bot_settings') as mock_settings:
            mock_settings.rate_limit_enabled = True
            mock_settings.rate_limit_requests_per_minute = 20
            mock_settings.rate_limit_burst_size = 5
            
            await middleware(handler, event, data)
            
            handler.assert_called_once_with(event, data)
            message.answer.assert_not_called()
    
    @pytest.mark.asyncio
    async def test_rate_limit_middleware_exceeded(self):
        """Test rate limiting when limits exceeded."""
        middleware = RateLimitMiddleware()
        handler = AsyncMock()
        
        # Mock message
        mock_user = TelegramUser(id=123456789, is_bot=False, first_name="Test")
        chat = Chat(id=123456789, type="private")
        message = Message(
            message_id=1,
            date=1234567890,
            chat=chat,
            from_user=mock_user,
            content_type="text",
            options={}
        )
        message.answer = AsyncMock()
        
        event = message
        data = {"db_session": AsyncMock(), "user": AsyncMock()}
        
        # Set rate limit state to exceed burst limit
        import time
        now = time.time()
        middleware._user_requests = {
            123456789: [now - i for i in range(6)]  # 6 requests (exceeds burst of 5)
        }
        
        with patch('services.bot.middleware.bot_settings') as mock_settings:
            mock_settings.rate_limit_enabled = True
            mock_settings.rate_limit_requests_per_minute = 20
            mock_settings.rate_limit_burst_size = 5
            
            await middleware(handler, event, data)
            
            handler.assert_not_called()
            message.answer.assert_called_once()
            call_args = message.answer.call_args
            assert "Too many requests" in call_args[0][0]


class TestNotificationDispatcher:
    """Test notification dispatcher."""
    
    @pytest.mark.asyncio
    async def test_notification_dispatcher_init(self):
        """Test notification dispatcher initialization."""
        mock_bot = AsyncMock()
        mock_redis = AsyncMock()
        
        dispatcher = NotificationDispatcher(mock_bot, mock_redis)
        
        assert dispatcher.bot == mock_bot
        assert dispatcher.redis == mock_redis
        assert dispatcher.running == False
        assert dispatcher._task is None
    
    @pytest.mark.asyncio
    async def test_add_vacancy_match(self):
        """Test adding vacancy match."""
        mock_bot = AsyncMock()
        mock_redis = AsyncMock()
        dispatcher = NotificationDispatcher(mock_bot, mock_redis)
        
        vacancy_data = {
            "id": "test-vacancy-1",
            "title": "Test Job",
            "company": "Test Company"
        }
        
        with patch('services.bot.notifications.get_db') as mock_get_db:
            mock_session = AsyncMock()
            mock_get_db.return_value.__aenter__.return_value = mock_session
            
            # Mock no existing match
            mock_session.execute.return_value.scalar_one_or_none.return_value = None
            
            # Mock new match creation
            new_match = VacancyMatch(
                id=1,
                user_id=1,
                vacancy_id="test-vacancy-1",
                vacancy_data=vacancy_data,
                status="pending"
            )
            mock_session.add.return_value = None
            mock_session.commit.return_value = None
            mock_session.refresh.return_value = None
            
            with patch('services.bot.notifications.VacancyMatch') as mock_match_class:
                mock_match_class.return_value = new_match
                
                result = await dispatcher.add_vacancy_match(1, vacancy_data)
                
                assert result == new_match
                mock_session.add.assert_called_once()
                mock_session.commit.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_add_vacancy_match_existing(self):
        """Test adding existing vacancy match."""
        mock_bot = AsyncMock()
        mock_redis = AsyncMock()
        dispatcher = NotificationDispatcher(mock_bot, mock_redis)
        
        vacancy_data = {
            "id": "test-vacancy-1",
            "title": "Test Job",
            "company": "Test Company"
        }
        
        with patch('services.bot.notifications.get_db') as mock_get_db:
            mock_session = AsyncMock()
            mock_get_db.return_value.__aenter__.return_value = mock_session
            
            # Mock existing match
            existing_match = VacancyMatch(
                id=1,
                user_id=1,
                vacancy_id="test-vacancy-1",
                vacancy_data=vacancy_data,
                status="pending"
            )
            mock_session.execute.return_value.scalar_one_or_none.return_value = existing_match
            
            result = await dispatcher.add_vacancy_match(1, vacancy_data)
            
            assert result == existing_match
            mock_session.add.assert_not_called()


class TestNotificationQueue:
    """Test notification queue."""
    
    @pytest.mark.asyncio
    async def test_notification_queue_enqueue(self):
        """Test enqueueing notification."""
        mock_redis = AsyncMock()
        queue = NotificationQueue(mock_redis)
        
        vacancy_data = {"title": "Test Job", "company": "Test Company"}
        
        await queue.enqueue(123456789, vacancy_data, priority=1)
        
        mock_redis.lpush.assert_called_once()
        call_args = mock_redis.lpush.call_args
        assert call_args[0][0] == queue.queue_key
        
        # Check the JSON structure
        import json
        queued_data = json.loads(call_args[0][1])
        assert queued_data["user_id"] == 123456789
        assert queued_data["vacancy_data"] == vacancy_data
        assert queued_data["priority"] == 1
    
    @pytest.mark.asyncio
    async def test_notification_queue_dequeue(self):
        """Test dequeueing notification."""
        mock_redis = AsyncMock()
        queue = NotificationQueue(mock_redis)
        
        import json
        test_data = {
            "user_id": 123456789,
            "vacancy_data": {"title": "Test Job"},
            "priority": 1,
            "timestamp": "2023-01-01T00:00:00"
        }
        
        mock_redis.brpop.return_value = (queue.queue_key, json.dumps(test_data))
        
        result = await queue.dequeue()
        
        assert result == test_data
        mock_redis.brpop.assert_called_once_with(queue.queue_key, timeout=5)
    
    @pytest.mark.asyncio
    async def test_notification_queue_size(self):
        """Test getting queue size."""
        mock_redis = AsyncMock()
        queue = NotificationQueue(mock_redis)
        
        mock_redis.llen.return_value = 5
        
        size = await queue.size()
        
        assert size == 5
        mock_redis.llen.assert_called_once_with(queue.queue_key)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])