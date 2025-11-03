import pytest
from src.streaming import TelegramHandler


def test_chunk_message_short():
    handler = TelegramHandler(chunk_size=100)
    text = "This is a short message."
    
    chunks = handler.chunk_message(text)
    
    assert len(chunks) == 1
    assert chunks[0] == text


def test_chunk_message_long():
    handler = TelegramHandler(chunk_size=50)
    text = "This is a longer message. " * 10
    
    chunks = handler.chunk_message(text)
    
    assert len(chunks) > 1
    for chunk in chunks:
        assert len(chunk) <= 52


def test_chunk_message_exact_boundary():
    handler = TelegramHandler(chunk_size=20)
    text = "A" * 20
    
    chunks = handler.chunk_message(text)
    
    assert len(chunks) == 1
    assert len(chunks[0]) == 20


def test_format_response_with_metadata():
    text = "Test response"
    metadata = {
        "latency_ms": 150.5,
        "cached": True,
        "documents": [1, 2, 3]
    }
    
    formatted = TelegramHandler.format_response_with_metadata(
        text, metadata, include_debug=True
    )
    
    assert "Test response" in formatted
    assert "150.5" in formatted
    assert "True" in formatted
    assert "3" in formatted


def test_format_response_without_metadata():
    text = "Test response"
    
    formatted = TelegramHandler.format_response_with_metadata(
        text, {}, include_debug=False
    )
    
    assert formatted == text


@pytest.mark.asyncio
async def test_send_chunked_response():
    handler = TelegramHandler(chunk_size=50)
    text = "This is a test message. " * 5
    
    sent_messages = []
    
    async def mock_send_callback(chat_id, text, chunk_index, total_chunks):
        sent_messages.append({
            "chat_id": chat_id,
            "text": text,
            "chunk_index": chunk_index,
            "total_chunks": total_chunks
        })
        return {"status": "sent"}
    
    results = await handler.send_chunked_response(
        text=text,
        chat_id="123",
        send_callback=mock_send_callback
    )
    
    assert len(results) == len(sent_messages)
    assert all(msg["chat_id"] == "123" for msg in sent_messages)
    assert sent_messages[0]["chunk_index"] == 0
