import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock
import redis.asyncio as redis
from src.cache.redis_cache import RedisCache
from src.rag import RAGEngine


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
async def mock_redis():
    mock = AsyncMock(spec=redis.Redis)
    mock.get = AsyncMock(return_value=None)
    mock.setex = AsyncMock(return_value=True)
    mock.delete = AsyncMock(return_value=1)
    mock.flushdb = AsyncMock(return_value=True)
    mock.info = AsyncMock(return_value={
        "keyspace_hits": 100,
        "keyspace_misses": 20
    })
    return mock


@pytest.fixture
async def redis_cache(mock_redis):
    return RedisCache(mock_redis)


@pytest.fixture
async def rag_engine():
    engine = RAGEngine()
    engine.model = MagicMock()
    engine.model.encode = MagicMock(side_effect=lambda x: [[0.1] * 384] * len(x) if isinstance(x, list) else [[0.1] * 384])
    await engine._load_sample_documents()
    return engine
