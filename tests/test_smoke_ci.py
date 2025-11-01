"""Smoke tests for CI pipeline."""

import pytest
from fastapi.testclient import TestClient
from httpx import AsyncClient
from unittest.mock import AsyncMock, MagicMock, patch
from aiogram import Dispatcher, Bot
from aiogram.types import Message, User, Chat

from app.main import app
from app.bot.handlers import register_handlers


@pytest.mark.smoke
class TestCoreHealthEndpoints:
    """Test core health endpoints for smoke testing."""
    
    @pytest.fixture
    def client(self):
        """Create a test client."""
        return TestClient(app)
    
    def test_health_endpoint_smoke(self, client):
        """Test basic health endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "version" in data
    
    def test_readiness_endpoint_smoke(self, client):
        """Test readiness endpoint."""
        response = client.get("/health/ready")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "ready"
        assert "checks" in data
    
    def test_liveness_endpoint_smoke(self, client):
        """Test liveness endpoint."""
        response = client.get("/health/live")
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "alive"
        assert "timestamp" in data


@pytest.mark.smoke
class TestBasicBotFunctionality:
    """Test basic bot functionality for smoke testing."""
    
    @pytest.fixture
    def mock_user(self):
        """Create a mock user."""
        user = MagicMock(spec=User)
        user.id = 12345
        user.first_name = "Test"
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
        message.answer = AsyncMock()
        return message
    
    @pytest.mark.asyncio
    async def test_start_command_smoke(self, mock_message):
        """Test /start command smoke test."""
        # Setup dispatcher
        dp = Dispatcher()
        register_handlers(dp)
        
        # Test /start command
        mock_message.text = "/start"
        await dp.feed_update(bot=Bot(token="test_token"), update=mock_message)
        
        # Verify response
        mock_message.answer.assert_called_once()
        call_args = mock_message.answer.call_args[0][0]
        assert "Hello" in call_args
    
    @pytest.mark.asyncio
    async def test_fallback_handler_smoke(self, mock_message):
        """Test fallback handler smoke test."""
        # Setup dispatcher
        dp = Dispatcher()
        register_handlers(dp)
        
        # Test fallback
        mock_message.text = "Random message"
        await dp.feed_update(bot=Bot(token="test_token"), update=mock_message)
        
        # Verify response
        mock_message.answer.assert_called_once()
        call_args = mock_message.answer.call_args[0][0]
        assert "received" in call_args.lower()


@pytest.mark.smoke
class TestCriticalAPIEndpoints:
    """Test critical API endpoints for smoke testing."""
    
    @pytest.fixture
    def client(self):
        """Create a test client."""
        return TestClient(app)
    
    def test_webhook_endpoint_smoke(self, client):
        """Test webhook endpoint smoke test."""
        update_data = {
            "update_id": 123456,
            "message": {
                "message_id": 1,
                "date": 1234567890,
                "chat": {"id": 12345, "type": "private"},
                "from": {"id": 12345, "first_name": "Test", "is_bot": False},
                "text": "/start"
            }
        }
        
        # Test with no secret (should fail)
        response = client.post("/webhook", json=update_data)
        assert response.status_code == 400
        
        # Test with invalid secret (should fail)
        response = client.post(
            "/webhook",
            json=update_data,
            headers={"X-Telegram-Bot-Api-Secret-Token": "invalid_secret"}
        )
        assert response.status_code == 400
    
    def test_chat_endpoint_smoke(self, client):
        """Test chat endpoint smoke test."""
        chat_request = {
            "message": "Hello, bot!",
            "user_id": "12345",
            "session_id": "test_session"
        }
        
        response = client.post("/api/v1/chat", json=chat_request)
        assert response.status_code == 200
        
        data = response.json()
        assert "response" in data
        assert "session_id" in data
    
    def test_rag_endpoint_smoke(self, client):
        """Test RAG endpoint smoke test."""
        rag_request = {
            "query": "What is the meaning of life?",
            "top_k": 5
        }
        
        response = client.post("/api/v1/rag/query", json=rag_request)
        assert response.status_code == 200
        
        data = response.json()
        assert "answer" in data
        assert "sources" in data
        assert "query_time_ms" in data
    
    def test_metrics_endpoint_smoke(self, client):
        """Test metrics endpoint smoke test."""
        response = client.get("/api/v1/metrics")
        assert response.status_code == 200
        
        data = response.json()
        assert "metrics" in data
        assert "total_count" in data
        
        # Test metrics summary
        response = client.get("/api/v1/metrics/summary")
        assert response.status_code == 200
        
        summary_data = response.json()
        assert isinstance(summary_data, dict)
    
    def test_ingestion_endpoint_smoke(self, client):
        """Test ingestion endpoint smoke test."""
        ingestion_request = {
            "documents": ["Test document 1", "Test document 2"],
            "source": "test"
        }
        
        response = client.post("/api/v1/ingestion", json=ingestion_request)
        assert response.status_code == 200
        
        data = response.json()
        assert data["status"] == "completed"
        assert "processed_count" in data


@pytest.mark.smoke
class TestApplicationStartup:
    """Test application startup and configuration."""
    
    @pytest.fixture
    def client(self):
        """Create a test client."""
        return TestClient(app)
    
    def test_application_configuration_smoke(self, client):
        """Test that application is properly configured."""
        # Test that the app responds to basic requests
        response = client.get("/health")
        assert response.status_code == 200
        
        # Test that the app has proper CORS headers
        # (This would require actual CORS middleware to be configured)
        
        # Test that the app has proper error handling
        response = client.get("/nonexistent-endpoint")
        assert response.status_code == 404
    
    def test_dependency_injection_smoke(self, client):
        """Test that dependencies are properly injected."""
        # Test health endpoint (uses settings)
        response = client.get("/health")
        assert response.status_code == 200
        
        data = response.json()
        assert "version" in data
        assert "environment" in data


@pytest.mark.smoke
class TestSecurityBasics:
    """Test basic security measures."""
    
    @pytest.fixture
    def client(self):
        """Create a test client."""
        return TestClient(app)
    
    def test_webhook_security_smoke(self, client):
        """Test webhook security basics."""
        update_data = {
            "update_id": 123456,
            "message": {
                "message_id": 1,
                "date": 1234567890,
                "chat": {"id": 12345, "type": "private"},
                "from": {"id": 12345, "first_name": "Test", "is_bot": False},
                "text": "/start"
            }
        }
        
        # Test missing secret
        response = client.post("/webhook", json=update_data)
        assert response.status_code == 400
        
        # Test invalid secret
        response = client.post(
            "/webhook",
            json=update_data,
            headers={"X-Telegram-Bot-Api-Secret-Token": "wrong"}
        )
        assert response.status_code == 400
        
        # Test with valid format (but wrong content)
        response = client.post(
            "/webhook",
            json={"invalid": "data"},
            headers={"X-Telegram-Bot-Api-Secret-Token": "test_secret"}
        )
        # Should handle gracefully
        assert response.status_code in [200, 400, 422]
    
    def test_input_validation_smoke(self, client):
        """Test basic input validation."""
        # Test invalid JSON
        response = client.post(
            "/api/v1/chat",
            data="invalid json",
            headers={"Content-Type": "application/json"}
        )
        assert response.status_code == 422
        
        # Test missing required fields
        response = client.post("/api/v1/chat", json={})
        assert response.status_code == 422