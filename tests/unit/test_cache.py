import pytest
import json
from src.cache.redis_cache import RedisCache


@pytest.mark.asyncio
async def test_hash_query():
    query1 = "What is Redis?"
    query2 = "What is Redis?"
    query3 = "What is Python?"
    
    hash1 = RedisCache._hash_query(query1)
    hash2 = RedisCache._hash_query(query2)
    hash3 = RedisCache._hash_query(query3)
    
    assert hash1 == hash2
    assert hash1 != hash3
    assert len(hash1) == 16


@pytest.mark.asyncio
async def test_set_and_get_session(redis_cache, mock_redis):
    session_id = "test-session-123"
    session_data = {"user_name": "test_user", "created_at": 123456789}
    
    mock_redis.get.return_value = json.dumps(session_data)
    
    await redis_cache.set_session(session_id, session_data)
    result = await redis_cache.get_session(session_id)
    
    assert result == session_data
    mock_redis.setex.assert_called_once()


@pytest.mark.asyncio
async def test_get_session_not_found(redis_cache, mock_redis):
    mock_redis.get.return_value = None
    
    result = await redis_cache.get_session("non-existent")
    
    assert result is None


@pytest.mark.asyncio
async def test_set_and_get_rag_result(redis_cache, mock_redis):
    query = "What is caching?"
    rag_result = {
        "query": query,
        "response": "Caching is...",
        "documents": []
    }
    
    mock_redis.get.return_value = json.dumps(rag_result)
    
    await redis_cache.set_rag_result(query, rag_result)
    result = await redis_cache.get_rag_result(query)
    
    assert result == rag_result
    mock_redis.setex.assert_called_once()


@pytest.mark.asyncio
async def test_delete_session(redis_cache, mock_redis):
    session_id = "test-session-123"
    
    await redis_cache.delete_session(session_id)
    
    mock_redis.delete.assert_called_once()


@pytest.mark.asyncio
async def test_cache_stats(redis_cache, mock_redis):
    stats = await redis_cache.get_stats()
    
    assert "keyspace_hits" in stats
    assert "keyspace_misses" in stats
    assert "hit_rate" in stats
    assert stats["hit_rate"] > 0


@pytest.mark.asyncio
async def test_calculate_hit_rate():
    hit_rate = RedisCache._calculate_hit_rate(80, 20)
    assert hit_rate == 80.0
    
    hit_rate = RedisCache._calculate_hit_rate(0, 0)
    assert hit_rate == 0.0
