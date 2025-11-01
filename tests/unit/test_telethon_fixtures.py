"""
Unit tests for Telethon client fixtures.
"""

import pytest
from unittest.mock import AsyncMock, MagicMock


def test_mock_telethon_client_fixture(mock_telethon_client):
    """Test that mock_telethon_client provides a properly mocked Telethon client."""
    # Client should be an AsyncMock
    assert mock_telethon_client is not None
    assert isinstance(mock_telethon_client, AsyncMock)
    
    # Should have common methods mocked
    assert hasattr(mock_telethon_client, 'start')
    assert hasattr(mock_telethon_client, 'stop')
    assert hasattr(mock_telethon_client, 'is_connected')
    assert hasattr(mock_telethon_client, 'get_me')
    assert hasattr(mock_telethon_client, 'get_entity')
    assert hasattr(mock_telethon_client, 'get_messages')
    assert hasattr(mock_telethon_client, 'send_message')


@pytest.mark.asyncio
async def test_mock_telethon_client_async_methods(mock_telethon_client):
    """Test that async methods are properly mocked."""
    # Test start method
    await mock_telethon_client.start()
    mock_telethon_client.start.assert_called_once()
    
    # Test get_me method
    mock_user = MagicMock()
    mock_telethon_client.get_me.return_value = mock_user
    result = await mock_telethon_client.get_me()
    assert result == mock_user
    mock_telethon_client.get_me.assert_called_once()
    
    # Test get_messages method
    mock_messages = []
    mock_telethon_client.get_messages.return_value = mock_messages
    result = await mock_telethon_client.get_messages('test_entity')
    assert result == mock_messages
    mock_telethon_client.get_messages.assert_called_once_with('test_entity')


def test_mock_telethon_client_sync_methods(mock_telethon_client):
    """Test that sync methods are properly mocked."""
    # Test is_connected method
    mock_telethon_client.is_connected.return_value = True
    result = mock_telethon_client.is_connected()
    assert result is True
    mock_telethon_client.is_connected.assert_called_once()


@pytest.mark.asyncio
async def test_mock_telethon_client_send_message(mock_telethon_client):
    """Test send_message method mocking."""
    mock_message = MagicMock()
    mock_telethon_client.send_message.return_value = mock_message
    
    result = await mock_telethon_client.send_message('test_entity', 'test_message')
    
    assert result == mock_message
    mock_telethon_client.send_message.assert_called_once_with('test_entity', 'test_message')


@pytest.mark.asyncio
async def test_mock_telethon_client_get_entity(mock_telethon_client):
    """Test get_entity method mocking."""
    mock_entity = MagicMock()
    mock_telethon_client.get_entity.return_value = mock_entity
    
    result = await mock_telethon_client.get_entity('test_username')
    
    assert result == mock_entity
    mock_telethon_client.get_entity.assert_called_once_with('test_username')
