"""
Unit tests for Redis fixtures and operations.
"""

import pytest


@pytest.mark.asyncio
async def test_redis_client_fixture(redis_client):
    """Test that redis_client fixture provides a working FakeRedis client."""
    # Client should be a FakeRedis instance
    assert redis_client is not None
    assert hasattr(redis_client, 'set')
    assert hasattr(redis_client, 'get')
    assert hasattr(redis_client, 'delete')
    assert hasattr(redis_client, 'exists')


def test_redis_set_and_get(redis_client):
    """Test basic Redis set and get operations."""
    # Set a value
    result = redis_client.set('test_key', 'test_value')
    assert result is True
    
    # Get the value
    value = redis_client.get('test_key')
    assert value == 'test_value'


def test_redis_set_and_get_with_ttl(redis_client):
    """Test Redis set with TTL and get operations."""
    # Set a value with expiration
    result = redis_client.setex('test_key_ttl', 60, 'test_value_ttl')
    assert result is True
    
    # Get the value
    value = redis_client.get('test_key_ttl')
    assert value == 'test_value_ttl'
    
    # Check TTL
    ttl = redis_client.ttl('test_key_ttl')
    assert 0 < ttl <= 60


def test_redis_delete(redis_client):
    """Test Redis delete operations."""
    # Set and then delete a key
    redis_client.set('test_key_delete', 'test_value')
    assert redis_client.exists('test_key_delete') == 1
    
    result = redis_client.delete('test_key_delete')
    assert result == 1
    assert redis_client.exists('test_key_delete') == 0


def test_redis_exists(redis_client):
    """Test Redis exists operation."""
    # Non-existent key
    assert redis_client.exists('non_existent_key') == 0
    
    # Existing key
    redis_client.set('existing_key', 'value')
    assert redis_client.exists('existing_key') == 1


def test_redis_incr_and_decr(redis_client):
    """Test Redis increment and decrement operations."""
    # Initialize counter
    redis_client.set('counter', '5')
    
    # Increment
    result = redis_client.incr('counter')
    assert result == 6
    assert redis_client.get('counter') == '6'
    
    # Decrement
    result = redis_client.decr('counter')
    assert result == 5
    assert redis_client.get('counter') == '5'


def test_redis_list_operations(redis_client):
    """Test Redis list operations."""
    # Push to list
    redis_client.lpush('test_list', 'item1', 'item2', 'item3')
    
    # Get list length
    assert redis_client.llen('test_list') == 3
    
    # Get range
    items = redis_client.lrange('test_list', 0, -1)
    assert items == ['item3', 'item2', 'item1']
    
    # Pop from list
    item = redis_client.rpop('test_list')
    assert item == 'item1'
    assert redis_client.llen('test_list') == 2


def test_redis_hash_operations(redis_client):
    """Test Redis hash operations."""
    # Set hash fields
    redis_client.hset('user:1', mapping={
        'name': 'John Doe',
        'email': 'john@example.com',
        'age': '30'
    })
    
    # Get single field
    name = redis_client.hget('user:1', 'name')
    assert name == 'John Doe'
    
    # Get all fields
    user_data = redis_client.hgetall('user:1')
    assert user_data == {
        'name': 'John Doe',
        'email': 'john@example.com',
        'age': '30'
    }
    
    # Check field existence
    assert redis_client.hexists('user:1', 'name') == 1
    assert redis_client.hexists('user:1', 'nonexistent') == 0
