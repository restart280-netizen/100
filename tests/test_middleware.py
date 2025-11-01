import pytest
from unittest.mock import AsyncMock, MagicMock
from aiogram.types import Message, User, Chat
from app.bot.middleware import RateLimitMiddleware, InputSanitizationMiddleware


@pytest.fixture
def mock_user():
    user = MagicMock(spec=User)
    user.id = 12345
    user.first_name = "Test"
    return user


@pytest.fixture
def mock_chat():
    chat = MagicMock(spec=Chat)
    chat.id = 12345
    chat.type = "private"
    return chat


@pytest.fixture
def mock_message(mock_user, mock_chat):
    message = MagicMock(spec=Message)
    message.from_user = mock_user
    message.chat = mock_chat
    message.text = "Hello"
    message.answer = AsyncMock()
    return message


@pytest.mark.asyncio
async def test_input_sanitization_middleware(mock_message):
    middleware = InputSanitizationMiddleware()
    handler = AsyncMock()
    data = {}
    
    mock_message.text = "<script>alert('xss')</script>"
    
    await middleware(handler, mock_message, data)
    
    assert 'sanitized_text' in data
    assert data['sanitized_text'] == "&lt;script&gt;alert(&#x27;xss&#x27;)&lt;/script&gt;"
    handler.assert_called_once()


@pytest.mark.asyncio
async def test_rate_limit_middleware_allows_normal_requests(mock_message):
    middleware = RateLimitMiddleware(rate_limit=5, period=60)
    handler = AsyncMock()
    data = {}
    
    await middleware(handler, mock_message, data)
    
    handler.assert_called_once()


@pytest.mark.asyncio
async def test_rate_limit_middleware_blocks_excessive_requests(mock_message):
    middleware = RateLimitMiddleware(rate_limit=2, period=60)
    handler = AsyncMock()
    
    for i in range(2):
        data = {}
        await middleware(handler, mock_message, data)
    
    assert handler.call_count == 2
    
    data = {}
    await middleware(handler, mock_message, data)
    
    assert handler.call_count == 2
    mock_message.answer.assert_called_once_with("Rate limit exceeded. Please try again later.")
