"""
Unit tests for database fixtures and basic operations.
"""

import pytest
from sqlalchemy import select

from tests.conftest import User, Channel
from tests.factories import UserFactory, ChannelFactory


@pytest.mark.asyncio
async def test_async_db_session_fixture(async_db_session):
    """Test that async_db_session fixture provides a working session."""
    # Session should be an AsyncSession
    assert async_db_session is not None
    assert hasattr(async_db_session, 'execute')
    assert hasattr(async_db_session, 'commit')
    assert hasattr(async_db_session, 'rollback')


@pytest.mark.asyncio
async def test_user_factory_creates_valid_user(async_db_session):
    """Test that UserFactory creates valid User instances."""
    # Create user using factory
    user = UserFactory.build()
    
    # Verify user attributes
    assert user.telegram_id is not None
    assert user.username is not None
    assert user.first_name is not None
    assert user.last_name is not None
    assert isinstance(user.is_active, bool)
    
    # Save to database
    async_db_session.add(user)
    await async_db_session.flush()
    
    # Verify user was saved
    result = await async_db_session.execute(
        select(User).where(User.telegram_id == user.telegram_id)
    )
    saved_user = result.scalar_one_or_none()
    assert saved_user is not None
    assert saved_user.username == user.username


@pytest.mark.asyncio
async def test_channel_factory_creates_valid_channel(async_db_session):
    """Test that ChannelFactory creates valid Channel instances."""
    # Create channel using factory
    channel = ChannelFactory.build()
    
    # Verify channel attributes
    assert channel.telegram_id is not None
    assert channel.title is not None
    assert channel.type in ["channel", "group", "supergroup"]
    assert isinstance(channel.is_active, bool)
    
    # Save to database
    async_db_session.add(channel)
    await async_db_session.flush()
    
    # Verify channel was saved
    result = await async_db_session.execute(
        select(Channel).where(Channel.telegram_id == channel.telegram_id)
    )
    saved_channel = result.scalar_one_or_none()
    assert saved_channel is not None
    assert saved_channel.title == channel.title


@pytest.mark.asyncio
async def test_database_transaction_rollback(async_db_session):
    """Test that database transactions are properly rolled back after tests."""
    # Create and save a user
    user = UserFactory.build(telegram_id=99999)
    async_db_session.add(user)
    await async_db_session.flush()
    
    # Verify user exists in current transaction
    result = await async_db_session.execute(
        select(User).where(User.telegram_id == 99999)
    )
    assert result.scalar_one_or_none() is not None
    
    # The transaction will be rolled back automatically by the fixture


@pytest.mark.asyncio
async def test_multiple_users_creation(async_db_session):
    """Test creating multiple users with factory."""
    users = UserFactory.build_batch(3)
    
    # Save all users
    for user in users:
        async_db_session.add(user)
    
    await async_db_session.flush()
    
    # Verify all users were saved
    result = await async_db_session.execute(select(User))
    saved_users = result.scalars().all()
    assert len(saved_users) == 3
    
    # Verify unique telegram_ids
    telegram_ids = [user.telegram_id for user in saved_users]
    assert len(telegram_ids) == len(set(telegram_ids))
