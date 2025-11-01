"""End-to-end tests for RAG integration."""

import pytest
from fastapi.testclient import TestClient
from httpx import AsyncClient
from unittest.mock import AsyncMock, MagicMock, patch
from aiogram import Dispatcher
from aiogram.types import Message, User, Chat

from app.main import app
from app.bot.handlers import register_handlers


@pytest.mark.e2e
class TestRAGWorkflow:
    """Test complete RAG workflow integration."""
    
    @pytest.fixture
    async def async_client(self):
        """Create an async test client."""
        async with AsyncClient(app=app, base_url="http://test") as client:
            yield client
    
    @pytest.mark.asyncio
    async def test_complete_rag_query_workflow(self, async_client):
        """Test complete RAG query workflow."""
        # Step 1: Ingest documents
        ingest_request = {
            "documents": [
                "Python is a high-level programming language.",
                "FastAPI is a modern web framework for Python.",
                "RAG combines retrieval with generation."
            ],
            "source": "test_e2e"
        }
        
        ingest_response = await async_client.post("/api/v1/ingestion", json=ingest_request)
        assert ingest_response.status_code == 200
        ingest_data = ingest_response.json()
        assert ingest_data["status"] == "completed"
        assert ingest_data["processed_count"] == 3
        
        # Step 2: Query the RAG system
        query_request = {
            "query": "What is FastAPI?",
            "top_k": 2
        }
        
        query_response = await async_client.post("/api/v1/rag/query", json=query_request)
        assert query_response.status_code == 200
        query_data = query_response.json()
        
        assert "answer" in query_data
        assert "sources" in query_data
        assert len(query_data["sources"]) <= 2
        assert "query_time_ms" in query_data
        
        # Verify sources structure
        for source in query_data["sources"]:
            assert "content" in source
            assert "metadata" in source
            assert "score" in source
    
    @pytest.mark.asyncio
    async def test_rag_with_filters_workflow(self, async_client):
        """Test RAG workflow with filters."""
        # Ingest documents with metadata
        ingest_request = {
            "documents": [
                "Document about Python programming",
                "Document about JavaScript programming",
                "Document about machine learning"
            ],
            "source": "filtered_test"
        }
        
        await async_client.post("/api/v1/ingestion", json=ingest_request)
        
        # Query with filters
        query_request = {
            "query": "programming",
            "top_k": 5,
            "filters": {"source": "filtered_test"}
        }
        
        response = await async_client.post("/api/v1/rag/query", json=query_request)
        assert response.status_code == 200
        data = response.json()
        assert "answer" in data
        assert "sources" in data
    
    @pytest.mark.asyncio
    async def test_file_upload_ingestion_workflow(self, async_client):
        """Test file upload and ingestion workflow."""
        # This would test file upload, but for now we'll test the endpoint
        # In a real implementation, you'd upload a file
        
        # Test ingestion endpoint
        response = await async_client.post("/api/v1/ingestion/upload")
        # This might fail without file, but should handle gracefully
        assert response.status_code in [200, 422]
    
    @pytest.mark.asyncio
    async def test_rag_performance_metrics(self, async_client):
        """Test RAG performance and metrics."""
        # Make multiple queries to test performance
        queries = [
            "What is Python?",
            "How does FastAPI work?",
            "Explain RAG systems"
        ]
        
        total_time = 0
        for query in queries:
            request = {"query": query, "top_k": 3}
            response = await async_client.post("/api/v1/rag/query", json=request)
            assert response.status_code == 200
            
            data = response.json()
            assert "query_time_ms" in data
            total_time += data["query_time_ms"]
        
        # Check average performance
        avg_time = total_time / len(queries)
        assert avg_time < 1000  # Should be under 1 second per query


@pytest.mark.e2e
class TestTelegramRAGIntegration:
    """Test Telegram bot integration with RAG system."""
    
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
        message.message_id = 1
        message.date = 1234567890
        message.answer = AsyncMock()
        return message
    
    @pytest.fixture
    async def async_client(self):
        """Create an async test client."""
        async with AsyncClient(app=app, base_url="http://test") as client:
            yield client
    
    @pytest.mark.asyncio
    async def test_telegram_triggers_rag_query(self, async_client, mock_message):
        """Test that Telegram messages can trigger RAG queries."""
        # Setup bot dispatcher
        dp = Dispatcher()
        register_handlers(dp)
        
        # Mock a message that should trigger RAG
        mock_message.text = "ask: What is FastAPI?"
        
        # Process through bot
        await dp.feed_update(mock_message)
        
        # Verify bot attempted to respond
        mock_message.answer.assert_called()
        
        # Also test direct RAG endpoint
        rag_response = await async_client.post(
            "/api/v1/rag/query",
            json={"query": "What is FastAPI?"}
        )
        assert rag_response.status_code == 200
    
    @pytest.mark.asyncio
    async def test_telegram_feedback_loop(self, async_client):
        """Test feedback loop from Telegram to RAG system."""
        # Simulate user sending feedback
        feedback_data = {
            "message": "That answer was helpful",
            "user_id": "12345",
            "session_id": "feedback_test"
        }
        
        response = await async_client.post("/api/v1/chat", json=feedback_data)
        assert response.status_code == 200
        
        # Verify feedback is processed
        data = response.json()
        assert "response" in data
    
    @pytest.mark.asyncio
    async def test_concurrent_telegram_rag_requests(self, async_client):
        """Test handling concurrent Telegram and RAG requests."""
        import asyncio
        
        # Create multiple concurrent requests
        tasks = []
        
        # Simulate multiple Telegram updates
        for i in range(5):
            update_data = {
                "update_id": 123456 + i,
                "message": {
                    "message_id": i + 1,
                    "date": 1234567890,
                    "chat": {"id": 12345, "type": "private"},
                    "from": {"id": 12345, "first_name": "Test", "is_bot": False},
                    "text": f"ask: Question {i}"
                }
            }
            
            task = async_client.post(
                "/webhook",
                json=update_data,
                headers={"X-Telegram-Bot-Api-Secret-Token": "test_secret"}
            )
            tasks.append(task)
        
        # Also add direct RAG queries
        for i in range(3):
            task = async_client.post(
                "/api/v1/rag/query",
                json={"query": f"Concurrent query {i}"}
            )
            tasks.append(task)
        
        # Execute all tasks concurrently
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Verify all responses are successful
        for response in responses:
            if isinstance(response, Exception):
                pytest.fail(f"Concurrent request failed: {response}")
            else:
                assert response.status_code in [200, 400]  # 400 might be expected for webhook


@pytest.mark.e2e
class TestRAGDataFlow:
    """Test RAG data flow and consistency."""
    
    @pytest.fixture
    async def async_client(self):
        """Create an async test client."""
        async with AsyncClient(app=app, base_url="http://test") as client:
            yield client
    
    @pytest.mark.asyncio
    async def test_data_ingestion_to_query_flow(self, async_client):
        """Test complete data flow from ingestion to query."""
        # Step 1: Ingest specific knowledge
        knowledge_base = [
            "The capital of France is Paris.",
            "Paris is known for the Eiffel Tower.",
            "The Eiffel Tower was built in 1889."
        ]
        
        ingest_response = await async_client.post(
            "/api/v1/ingestion",
            json={"documents": knowledge_base, "source": "test_knowledge"}
        )
        assert ingest_response.status_code == 200
        
        # Step 2: Query the ingested knowledge
        query_response = await async_client.post(
            "/api/v1/rag/query",
            json={"query": "What is the capital of France and what is it known for?"}
        )
        assert query_response.status_code == 200
        
        query_data = query_response.json()
        assert "answer" in query_data
        assert "sources" in query_data
        
        # Step 3: Verify answer contains relevant information
        answer = query_data["answer"].lower()
        assert "paris" in answer
        assert "france" in answer
    
    @pytest.mark.asyncio
    async def test_rag_source_tracking(self, async_client):
        """Test that RAG properly tracks and returns sources."""
        # Ingest documents with identifiable content
        documents = [
            "This is document A about topic X",
            "This is document B about topic Y",
            "This is document C about topic Z"
        ]
        
        await async_client.post(
            "/api/v1/ingestion",
            json={"documents": documents, "source": "source_tracking_test"}
        )
        
        # Query and check sources
        response = await async_client.post(
            "/api/v1/rag/query",
            json={"query": "topic X", "top_k": 5}
        )
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify sources are properly structured
        for source in data["sources"]:
            assert "content" in source
            assert "metadata" in source
            assert "score" in source
            assert 0 <= source["score"] <= 1  # Score should be between 0 and 1
    
    @pytest.mark.asyncio
    async def test_rag_error_handling(self, async_client):
        """Test RAG error handling and edge cases."""
        # Test empty query
        response = await async_client.post(
            "/api/v1/rag/query",
            json={"query": "", "top_k": 5}
        )
        # Should handle gracefully
        assert response.status_code in [200, 400, 422]
        
        # Test very long query
        long_query = "test " * 1000
        response = await async_client.post(
            "/api/v1/rag/query",
            json={"query": long_query, "top_k": 5}
        )
        # Should handle gracefully
        assert response.status_code in [200, 400, 422]
        
        # Test invalid top_k
        response = await async_client.post(
            "/api/v1/rag/query",
            json={"query": "test", "top_k": -1}
        )
        # Should handle gracefully
        assert response.status_code in [200, 400, 422]


@pytest.mark.e2e
class TestRAGIntegrationMetrics:
    """Test RAG integration with metrics system."""
    
    @pytest.fixture
    async def async_client(self):
        """Create an async test client."""
        async with AsyncClient(app=app, base_url="http://test") as client:
            yield client
    
    @pytest.mark.asyncio
    async def test_rag_metrics_collection(self, async_client):
        """Test that RAG operations generate metrics."""
        # Make some RAG queries
        for i in range(3):
            await async_client.post(
                "/api/v1/rag/query",
                json={"query": f"Test query {i}", "top_k": 3}
            )
        
        # Check metrics
        metrics_response = await async_client.get("/api/v1/metrics")
        assert metrics_response.status_code == 200
        
        metrics_data = metrics_response.json()
        assert "metrics" in metrics_data
        assert metrics_data["total_count"] > 0
        
        # Check metrics summary
        summary_response = await async_client.get("/api/v1/metrics/summary")
        assert summary_response.status_code == 200
        
        summary_data = summary_response.json()
        assert isinstance(summary_data, dict)
        assert "total_requests" in summary_data
        assert "avg_response_time" in summary_data