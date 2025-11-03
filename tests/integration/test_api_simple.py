import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from src.api.routes import query_rag, create_session, get_metrics
from src.api.models import QueryRequest, SessionCreateRequest
from src.rag import RAGEngine


@pytest.mark.asyncio
async def test_query_rag_route():
    mock_engine = MagicMock(spec=RAGEngine)
    mock_engine.query = AsyncMock(return_value={
        "query": "test",
        "response": "response",
        "documents": [],
        "session_id": None,
        "cached": False,
        "latency_ms": 50.0
    })
    
    with patch("src.api.routes.rag_engine", mock_engine):
        request = QueryRequest(query="test", use_cache=True)
        result = await query_rag(request)
        
        assert result.query == "test"
        assert result.response == "response"
        assert result.latency_ms == 50.0


@pytest.mark.asyncio
async def test_create_session_route():
    mock_cache = MagicMock()
    mock_cache.set_session = AsyncMock(return_value=True)
    
    with patch("src.api.routes.get_redis_cache", return_value=mock_cache):
        request = SessionCreateRequest(user_name="test_user")
        result = await create_session(request)
        
        assert result.user_name == "test_user"
        assert result.session_id is not None


@pytest.mark.asyncio
async def test_get_metrics_route():
    mock_cache = MagicMock()
    mock_cache.get_stats = AsyncMock(return_value={
        "keyspace_hits": 100,
        "keyspace_misses": 20,
        "hit_rate": 83.33
    })
    
    with patch("src.api.routes.get_redis_cache", return_value=mock_cache):
        with patch("src.api.routes.request_metrics", {
            "total_requests": 100,
            "latencies": [100.0, 200.0, 300.0, 400.0, 500.0]
        }):
            result = await get_metrics()
            
            assert result.total_requests == 100
            assert result.cache_hit_rate > 0
            assert result.avg_latency_ms > 0
