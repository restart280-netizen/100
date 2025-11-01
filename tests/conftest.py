"""
Pytest configuration and fixtures for testing infrastructure.

Provides fixtures for:
- Async database session with test schema
- Redis client (fakeredis)
- Mocked Telethon and Bot clients
- Test database setup and teardown
"""

import asyncio
from typing import AsyncGenerator, Generator
from unittest.mock import AsyncMock, MagicMock

import pytest
import pytest_asyncio
from fakeredis import FakeRedis
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker
from telethon import TelegramClient

# Mock database models (these would be imported from your actual models)
from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean
from sqlalchemy.orm import declarative_base
from sqlalchemy.sql import func

Base = declarative_base()


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(Integer, unique=True, nullable=False)
    username = Column(String(255))
    first_name = Column(String(255))
    last_name = Column(String(255))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class Channel(Base):
    __tablename__ = "channels"
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(Integer, unique=True, nullable=False)
    title = Column(String(255), nullable=False)
    username = Column(String(255))
    type = Column(String(50), nullable=False)  # channel, group, supergroup
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class RawMessage(Base):
    __tablename__ = "raw_messages"
    
    id = Column(Integer, primary_key=True)
    telegram_id = Column(Integer, unique=True, nullable=False)
    channel_id = Column(Integer, nullable=False)
    sender_id = Column(Integer)
    text = Column(Text)
    date = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Vacancy(Base):
    __tablename__ = "vacancies"
    
    id = Column(Integer, primary_key=True)
    message_id = Column(Integer, nullable=False)
    title = Column(String(500), nullable=False)
    description = Column(Text)
    company = Column(String(255))
    salary = Column(String(255))
    location = Column(String(255))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


# Database configuration
TEST_DATABASE_URL = "postgresql+asyncpg://postgres:password@localhost:5432/test_db"


@pytest.fixture(scope="session")
def event_loop() -> Generator:
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session")
async def async_engine():
    """Create async database engine for testing."""
    engine = create_async_engine(TEST_DATABASE_URL, echo=True)
    
    try:
        # Create all tables
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        yield engine
    finally:
        # Drop all tables after tests
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        await engine.dispose()


@pytest_asyncio.fixture
async def async_db_session(async_engine) -> AsyncGenerator[AsyncSession, None]:
    """Create async database session for testing."""
    async_session = sessionmaker(
        async_engine, class_=AsyncSession, expire_on_commit=False
    )
    
    async with async_session() as session:
        # Start a transaction
        transaction = await session.begin()
        try:
            yield session
        finally:
            # Rollback transaction after test
            await transaction.rollback()
            await session.close()


@pytest.fixture
def redis_client() -> FakeRedis:
    """Create a fake Redis client for testing."""
    return FakeRedis(decode_responses=True)


@pytest.fixture
def mock_telethon_client() -> AsyncMock:
    """Create a mocked Telethon client."""
    client = AsyncMock(spec=TelegramClient)
    
    # Mock common methods
    client.start = AsyncMock()
    client.stop = AsyncMock()
    client.is_connected = MagicMock(return_value=True)
    client.get_me = AsyncMock()
    client.get_entity = AsyncMock()
    client.get_messages = AsyncMock(return_value=[])
    client.send_message = AsyncMock()
    
    return client


@pytest.fixture
def mock_bot_client() -> AsyncMock:
    """Create a mocked Telegram Bot client."""
    from telegram import Bot
    bot = AsyncMock(spec=Bot)
    
    # Mock common methods
    bot.get_me = AsyncMock()
    bot.send_message = AsyncMock()
    bot.get_chat = AsyncMock()
    bot.get_chat_administrators = AsyncMock(return_value=[])
    
    return bot


@pytest.fixture
def sample_user_data():
    """Sample user data for testing."""
    return {
        "telegram_id": 12345,
        "username": "testuser",
        "first_name": "Test",
        "last_name": "User",
        "is_active": True,
    }


@pytest.fixture
def sample_channel_data():
    """Sample channel data for testing."""
    return {
        "telegram_id": 67890,
        "title": "Test Channel",
        "username": "testchannel",
        "type": "channel",
        "is_active": True,
    }


@pytest.fixture
def sample_message_data():
    """Sample message data for testing."""
    return {
        "telegram_id": 11111,
        "channel_id": 67890,
        "sender_id": 12345,
        "text": "This is a test message",
        "date": "2023-11-01T12:00:00Z",
    }


@pytest.fixture
def sample_vacancy_data():
    """Sample vacancy data for testing."""
    return {
        "message_id": 11111,
        "title": "Senior Python Developer",
        "description": "We are looking for a senior Python developer...",
        "company": "Tech Corp",
        "salary": "$100k-$150k",
        "location": "Remote",
        "is_active": True,
    }
