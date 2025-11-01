"""
Integration tests for API authentication dependencies.

These tests validate that authentication works correctly with database
and Redis integration.
"""

import pytest
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from unittest.mock import AsyncMock

from tests.conftest import User
from tests.factories import UserFactory


# Mock FastAPI dependencies for testing
security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db_session = None,  # This would be injected in real app
    redis_client = None  # This would be injected in real app
):
    """
    Mock authentication dependency that validates tokens against Redis
    and retrieves user from database.
    """
    token = credentials.credentials
    
    # Check if token exists in Redis (cached session)
    if redis_client:
        user_id = redis_client.get(f"auth_token:{token}")
        if not user_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token"
            )
    else:
        # For testing without Redis, extract user_id from token
        try:
            user_id = int(token.split(":")[1])  # mock token format
        except (IndexError, ValueError):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token format"
            )
    
    # Get user from database
    if db_session:
        from sqlalchemy import select
        result = await db_session.execute(
            select(User).where(User.id == int(user_id))
        )
        user = result.scalar_one_or_none()
        
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found or inactive"
            )
        
        return user
    
    # For testing without DB, return mock user
    return UserFactory.build(id=int(user_id))


@pytest.mark.asyncio
async def test_api_auth_dependency_valid_token(async_db_session, redis_client):
    """Test authentication with valid token."""
    # Create and save a user
    user = UserFactory.build()
    async_db_session.add(user)
    await async_db_session.flush()
    
    # Store token in Redis (simulating login)
    token = f"bearer:{user.id}"
    redis_client.set(f"auth_token:{token}", str(user.id))
    
    # Create mock credentials
    from fastapi.security import HTTPAuthorizationCredentials
    credentials = HTTPAuthorizationCredentials(
        scheme="bearer",
        credentials=token
    )
    
    # Test authentication
    result_user = await get_current_user(
        credentials=credentials,
        db_session=async_db_session,
        redis_client=redis_client
    )
    
    assert result_user is not None
    assert result_user.id == user.id
    assert result_user.telegram_id == user.telegram_id


@pytest.mark.asyncio
async def test_api_auth_dependency_invalid_token(async_db_session, redis_client):
    """Test authentication with invalid token."""
    # Create mock credentials with invalid token
    from fastapi.security import HTTPAuthorizationCredentials
    credentials = HTTPAuthorizationCredentials(
        scheme="bearer",
        credentials="invalid_token"
    )
    
    # Test authentication should raise HTTPException
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(
            credentials=credentials,
            db_session=async_db_session,
            redis_client=redis_client
        )
    
    assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED
    assert "Invalid authentication token" in str(exc_info.value.detail)


@pytest.mark.asyncio
async def test_api_auth_dependency_inactive_user(async_db_session, redis_client):
    """Test authentication with inactive user."""
    # Create and save an inactive user
    user = UserFactory.build(is_active=False)
    async_db_session.add(user)
    await async_db_session.flush()
    
    # Store token in Redis
    token = f"bearer:{user.id}"
    redis_client.set(f"auth_token:{token}", str(user.id))
    
    # Create mock credentials
    from fastapi.security import HTTPAuthorizationCredentials
    credentials = HTTPAuthorizationCredentials(
        scheme="bearer",
        credentials=token
    )
    
    # Test authentication should raise HTTPException
    with pytest.raises(HTTPException) as exc_info:
        await get_current_user(
            credentials=credentials,
            db_session=async_db_session,
            redis_client=redis_client
        )
    
    assert exc_info.value.status_code == status.HTTP_401_UNAUTHORIZED
    assert "User not found or inactive" in str(exc_info.value.detail)


@pytest.mark.asyncio
async def test_api_auth_dependency_without_redis():
    """Test authentication fallback without Redis."""
    # Create mock credentials
    from fastapi.security import HTTPAuthorizationCredentials
    credentials = HTTPAuthorizationCredentials(
        scheme="bearer",
        credentials="bearer:12345"  # mock token with user_id
    )
    
    # Test authentication without Redis and DB
    result_user = await get_current_user(
        credentials=credentials,
        db_session=None,
        redis_client=None
    )
    
    assert result_user is not None
    assert result_user.id == 12345


@pytest.mark.asyncio
async def test_api_auth_dependency_token_cache(redis_client):
    """Test that token caching works with Redis."""
    # Store token in cache
    user_id = "99999"
    token = "test_token_123"
    redis_client.set(f"auth_token:{token}", user_id)
    
    # Verify token is cached
    cached_user_id = redis_client.get(f"auth_token:{token}")
    assert cached_user_id == user_id
    
    # Test token expiration
    redis_client.setex(f"auth_token:{token}_exp", 60, user_id)
    ttl = redis_client.ttl(f"auth_token:{token}_exp")
    assert 0 < ttl <= 60
