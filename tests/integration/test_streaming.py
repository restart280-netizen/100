import pytest
import asyncio
from unittest.mock import MagicMock, patch, AsyncMock
from src.rag import RAGEngine
from src.streaming import SSEHandler


@pytest.mark.asyncio
async def test_sse_streaming_integration():
    import numpy as np
    engine = RAGEngine()
    engine.model = MagicMock()
    engine.model.encode = MagicMock(return_value=np.array([[0.1] * 384]))
    await engine._load_sample_documents()
    
    mock_cache = MagicMock()
    mock_cache.get_rag_result = AsyncMock(return_value=None)
    mock_cache.set_rag_result = AsyncMock(return_value=True)
    mock_cache.get_session = AsyncMock(return_value=None)
    
    with patch("src.rag.rag_engine.get_redis_cache", return_value=mock_cache):
        stream_generator = engine.query_stream("What is Redis?")
        
        chunks = []
        async for item in stream_generator:
            chunks.append(item)
        
        assert len(chunks) > 0
        assert chunks[-1]["type"] == "complete"
        assert any(chunk["type"] == "chunk" for chunk in chunks)


@pytest.mark.asyncio
async def test_streaming_with_timeout():
    async def slow_generator():
        await asyncio.sleep(0.1)
        yield {"type": "data", "data": "test"}
    
    gen = slow_generator()
    timeout_gen = SSEHandler.wrap_generator_with_timeout(gen, timeout=0.5)
    
    chunks = []
    async for item in timeout_gen:
        chunks.append(item)
    
    assert len(chunks) > 0


@pytest.mark.asyncio
async def test_streaming_timeout_exceeded():
    async def very_slow_generator():
        await asyncio.sleep(2.0)
        yield {"type": "data", "data": "test"}
    
    gen = very_slow_generator()
    timeout_gen = SSEHandler.wrap_generator_with_timeout(gen, timeout=0.1)
    
    chunks = []
    async for item in timeout_gen:
        chunks.append(item)
    
    assert len(chunks) > 0
    assert any(item.get("type") == "error" for item in chunks)
