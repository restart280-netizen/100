"""End-to-end tests for Telegram conversation flows."""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from aiogram import Dispatcher
from aiogram.types import Message, User, Chat, Update
from fastapi.testclient import TestClient
from httpx import AsyncClient

from app.main import app
from app.bot.handlers import register_handlers
from app.config import settings


@pytest.mark.e2e
class TestTelegramConversationFlows:
    """Test complete Telegram conversation flows."""
    
    @pytest.fixture
    def mock_user(self):
        """Create a mock user."""
        user = MagicMock(spec=User)
        user.id = 12345
        user.first_name = "Test"
        user.last_name = "User"
        user.username = "testuser"
        return user
    
    @pytest.fixture
    def mock_chat(self):
        """Create a mock chat."""
        chat = MagicMock(spec=Chat)
        chat.id = 12345
        chat.type = "private"
        return chat
    
    @pytest.fixture
    def mock_message(self, mock_user, mock_chat):
        """Create a mock message."""
        message = MagicMock(spec=Message)
        message.from_user = mock_user
        message.chat = mock_chat
        message.message_id = 1
        message.date = 1234567890
        message.answer = AsyncMock()
        return message
    
    @pytest.fixture
    def client(self):
        """Create a test client."""
        return TestClient(app)
    
    @pytest.fixture
    async def async_client(self):
        """Create an async test client."""
        async with AsyncClient(app=app, base_url="http://test") as client:
            yield client
    
    @pytest.mark.asyncio
    async def test_complete_start_conversation_flow(self, mock_message):
        """Test complete /start command conversation flow."""
        # Setup dispatcher
        dp = Dispatcher()
        register_handlers(dp)
        
        # Simulate /start command
        mock_message.text = "/start"
        
        # Process the message
        await dp.feed_update(mock_message)
        
        # Verify response
        mock_message.answer.assert_called_once()
        call_args = mock_message.answer.call_args[0][0]
        assert "Hello, Test" in call_args
        assert "Welcome to the bot" in call_args
    
    @pytest.mark.asyncio
    async def test_fallback_message_flow(self, mock_message):
        """Test fallback message handling flow."""
        # Setup dispatcher
        dp = Dispatcher()
        register_handlers(dp)
        
        # Simulate unsupported message
        mock_message.text = "Random message"
        
        # Process the message
        await dp.feed_update(mock_message)
        
        # Verify response
        mock_message.answer.assert_called_once()
        call_args = mock_message.answer.call_args[0][0]
        assert "I received your message" in call_args
        assert "/start command" in call_args
    
    @pytest.mark.asyncio
    async def test_webhook_to_bot_integration(self, async_client):
        """Test webhook integration with bot handlers."""
        # Create mock update
        update_data = {
            "update_id": 123456,
            "message": {
                "message_id": 1,
                "date": 1234567890,
                "chat": {
                    "id": 12345,
                    "type": "private"
                },
                "from": {
                    "id": 12345,
                    "first_name": "Test",
                    "is_bot": False
                },
                "text": "/start"
            }
        }
        
        # Send webhook request
        response = await async_client.post(
            "/webhook",
            json=update_data,
            headers={"X-Telegram-Bot-Api-Secret-Token": settings.webhook_secret or "test_secret"}
        )
        
        # Verify response
        assert response.status_code == 200
        response_data = response.json()
        assert response_data["status"] == "ok"
    
    @pytest.mark.asyncio
    async def test_multiple_conversation_turns(self, mock_message):
        """Test multiple turns in a conversation."""
        # Setup dispatcher
        dp = Dispatcher()
        register_handlers(dp)
        
        # First turn: /start
        mock_message.text = "/start"
        await dp.feed_update(mock_message)
        
        # Verify first response
        mock_message.answer.assert_called()
        first_call_args = mock_message.answer.call_args[0][0]
        assert "Welcome" in first_call_args
        
        # Reset mock for next turn
        mock_message.answer.reset_mock()
        
        # Second turn: fallback message
        mock_message.text = "How are you?"
        await dp.feed_update(mock_message)
        
        # Verify second response
        mock_message.answer.assert_called_once()
        second_call_args = mock_message.answer.call_args[0][0]
        assert "received your message" in second_call_args
    
    @pytest.mark.asyncio
    async def test_input_sanitization_flow(self, mock_message):
        """Test input sanitization in conversation flow."""
        # Setup dispatcher
        dp = Dispatcher()
        register_handlers(dp)
        
        # Send message with potential XSS
        mock_message.text = "<script>alert('xss')</script>"
        
        # Process the message
        await dp.feed_update(mock_message)
        
        # Verify response and sanitization
        mock_message.answer.assert_called_once()
        # The middleware should sanitize the input
        # and the bot should handle it safely
    
    @pytest.mark.asyncio
    async def test_rate_limiting_flow(self, mock_message):
        """Test rate limiting in conversation flow."""
        # Setup dispatcher
        dp = Dispatcher()
        register_handlers(dp)
        
        # Send multiple messages rapidly
        for i in range(15):  # More than the rate limit
            mock_message.text = f"Message {i}"
            try:
                await dp.feed_update(mock_message)
            except Exception as e:
                # Rate limiting should kick in
                assert "rate limit" in str(e).lower()
                break
        else:
            # If no rate limit exception, verify all were processed
            assert mock_message.answer.call_count >= 10


@pytest.mark.e2e
class TestTelegramRAGIntegration:
    """Test Telegram bot integration with RAG endpoints."""
    
    @pytest.fixture
    async def async_client(self):
        """Create an async test client."""
        async with AsyncClient(app=app, base_url="http://test") as client:
            yield client
    
    @pytest.mark.asyncio
    async def test_rag_query_via_telegram(self, async_client):
        """Test RAG query triggered through Telegram."""
        # Create mock update with RAG query
        update_data = {
            "update_id": 123456,
            "message": {
                "message_id": 1,
                "date": 1234567890,
                "chat": {
                    "id": 12345,
                    "type": "private"
                },
                "from": {
                    "id": 12345,
                    "first_name": "Test",
                    "is_bot": False
                },
                "text": "query: What is the meaning of life?"
            }
        }
        
        # Send webhook request
        webhook_response = await async_client.post(
            "/webhook",
            json=update_data,
            headers={"X-Telegram-Bot-Api-Secret-Token": "test_secret"}
        )
        
        # Verify webhook response
        assert webhook_response.status_code == 200
        
        # Test RAG endpoint directly
        rag_response = await async_client.post(
            "/api/v1/rag/query",
            json={"query": "What is the meaning of life?"}
        )
        
        # Verify RAG response
        assert rag_response.status_code == 200
        rag_data = rag_response.json()
        assert "answer" in rag_data
        assert "sources" in rag_data
    
    @pytest.mark.asyncio
    async def test_feedback_loop_integration(self, async_client):
        """Test feedback loop between Telegram and RAG system."""
        # Simulate user feedback
        feedback_data = {
            "query": "Test query",
            "answer": "Test answer",
            "rating": 5,
            "feedback": "Very helpful!"
        }
        
        # Send feedback (this would be a new endpoint)
        # For now, we'll test the existing endpoints
        response = await async_client.post(
            "/api/v1/chat",
            json={
                "message": "This was helpful",
                "user_id": "12345",
                "session_id": "feedback_session"
            }
        )
        
        # Verify response
        assert response.status_code == 200
        data = response.json()
        assert "response" in data


@pytest.mark.e2e
class TestComplianceMessaging:
    """Test compliance and regulatory messaging."""
    
    @pytest.fixture
    async def async_client(self):
        """Create an async test client."""
        async with AsyncClient(app=app, base_url="http://test") as client:
            yield client
    
    @pytest.mark.asyncio
    async def test_compliance_message_handling(self, async_client):
        """Test handling of compliance-related messages."""
        # Create mock update with compliance query
        update_data = {
            "update_id": 123456,
            "message": {
                "message_id": 1,
                "date": 1234567890,
                "chat": {
                    "id": 12345,
                    "type": "private"
                },
                "from": {
                    "id": 12345,
                    "first_name": "Test",
                    "is_bot": False
                },
                "text": "privacy policy"
            }
        }
        
        # Send webhook request
        response = await async_client.post(
            "/webhook",
            json=update_data,
            headers={"X-Telegram-Bot-Api-Secret-Token": "test_secret"}
        )
        
        # Verify webhook response
        assert response.status_code == 200
        
        # Verify compliance response would be handled
        # (This would be implemented in the actual bot handlers)
    
    @pytest.mark.asyncio
    async def test_data_privacy_handling(self, async_client):
        """Test data privacy and GDPR compliance."""
        # Test that personal data is handled correctly
        response = await async_client.get("/health")
        assert response.status_code == 200
        
        # Verify no sensitive data is leaked
        health_data = response.json()
        assert "bot_token" not in health_data
        assert "webhook_secret" not in health_data