import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from aiogram import Dispatcher
from aiogram.types import Message, User, Chat
from app.bot.handlers import register_handlers, start_handler, fallback_handler


@pytest.fixture
def mock_user():
    user = MagicMock(spec=User)
    user.id = 12345
    user.first_name = "Test"
    user.last_name = "User"
    user.username = "testuser"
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
    message.text = "/start"
    message.answer = AsyncMock()
    return message


@pytest.mark.asyncio
async def test_start_handler(mock_message):
    await start_handler(mock_message)
    
    mock_message.answer.assert_called_once()
    call_args = mock_message.answer.call_args[0][0]
    assert "Hello, Test" in call_args
    assert "Welcome to the bot" in call_args


@pytest.mark.asyncio
async def test_start_handler_with_sanitized_text(mock_message):
    await start_handler(mock_message, sanitized_text="<script>alert('xss')</script>")
    
    mock_message.answer.assert_called_once()
    call_args = mock_message.answer.call_args[0][0]
    assert "Hello, Test" in call_args


@pytest.mark.asyncio
async def test_fallback_handler(mock_message):
    mock_message.text = "Hello bot"
    
    await fallback_handler(mock_message)
    
    mock_message.answer.assert_called_once()
    call_args = mock_message.answer.call_args[0][0]
    assert "I received your message" in call_args
    assert "/start command" in call_args


@pytest.mark.asyncio
async def test_fallback_handler_with_sanitized_text(mock_message):
    mock_message.text = "<script>alert('xss')</script>"
    
    await fallback_handler(mock_message, sanitized_text="&lt;script&gt;alert('xss')&lt;/script&gt;")
    
    mock_message.answer.assert_called_once()


def test_register_handlers():
    dp = Dispatcher()
    
    initial_middleware_count = len(dp.message.middleware._middlewares)
    initial_routers_count = len(dp.sub_routers)
    
    register_handlers(dp)
    
    assert len(dp.message.middleware._middlewares) > initial_middleware_count
    assert len(dp.sub_routers) > initial_routers_count
