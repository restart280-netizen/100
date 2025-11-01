"""
Integration tests that require database connection.

These tests validate end-to-end functionality with real database.
Tests will be skipped if database is not available.
"""

import pytest
from sqlalchemy import select

from tests.conftest import User, Channel, RawMessage, Vacancy
from tests.factories import UserFactory, ChannelFactory, RawMessageFactory, VacancyFactory
from tests.integration.test_parser_outputs import MessageParser


@pytest.mark.asyncio
@pytest.mark.integration
async def test_end_to_end_message_processing(async_db_session):
    """Test end-to-end message processing pipeline."""
    # Create test data
    user = UserFactory.build()
    channel = ChannelFactory.build()
    message = RawMessageFactory.build(
        sender_id=user.telegram_id,
        channel_id=channel.telegram_id,
        text="""
        Title: Frontend Developer
        Company: Web Solutions Inc
        Salary: $80k-$100k
        Location: New York
        
        Looking for frontend developer with React experience. #frontend #react #hiring
        """
    )
    
    # Save to database
    async_db_session.add_all([user, channel, message])
    await async_db_session.flush()
    
    # Process message with parser
    parser = MessageParser()
    
    # Check if it's a job posting
    is_job = parser.is_job_posting(message.text)
    assert is_job is True
    
    # Extract vacancy data
    vacancy_data = parser.parse_vacancy_from_text(message.text)
    assert vacancy_data['title'] == 'Frontend Developer'
    assert vacancy_data['company'] == 'Web Solutions Inc'
    
    # Extract hashtags
    hashtags = parser.extract_hashtags(message.text)
    assert 'frontend' in hashtags
    assert 'react' in hashtags
    assert 'hiring' in hashtags
    
    # Create vacancy record
    vacancy = Vacancy(
        message_id=message.telegram_id,
        title=vacancy_data['title'],
        description=vacancy_data['description'],
        company=vacancy_data['company'],
        salary=vacancy_data['salary'],
        location=vacancy_data['location'],
        is_active=True
    )
    
    async_db_session.add(vacancy)
    await async_db_session.flush()
    
    # Verify vacancy was saved
    result = await async_db_session.execute(
        select(Vacancy).where(Vacancy.message_id == message.telegram_id)
    )
    saved_vacancy = result.scalar_one_or_none()
    
    assert saved_vacancy is not None
    assert saved_vacancy.title == 'Frontend Developer'
    assert saved_vacancy.company == 'Web Solutions Inc'
    assert saved_vacancy.is_active is True


@pytest.mark.asyncio
@pytest.mark.integration
async def test_user_channel_relationship(async_db_session):
    """Test user and channel creation and relationships."""
    # Create user and channel
    user = UserFactory.build()
    channel = ChannelFactory.build()
    
    # Save to database
    async_db_session.add_all([user, channel])
    await async_db_session.flush()
    
    # Verify user was saved
    result = await async_db_session.execute(
        select(User).where(User.telegram_id == user.telegram_id)
    )
    saved_user = result.scalar_one_or_none()
    assert saved_user is not None
    assert saved_user.username == user.username
    
    # Verify channel was saved
    result = await async_db_session.execute(
        select(Channel).where(Channel.telegram_id == channel.telegram_id)
    )
    saved_channel = result.scalar_one_or_none()
    assert saved_channel is not None
    assert saved_channel.title == channel.title


@pytest.mark.asyncio
@pytest.mark.integration
async def test_message_creation_with_foreign_keys(async_db_session):
    """Test message creation with proper foreign key relationships."""
    # Create user and channel first
    user = UserFactory.build()
    channel = ChannelFactory.build()
    async_db_session.add_all([user, channel])
    await async_db_session.flush()
    
    # Create message with references
    message = RawMessageFactory.build(
        sender_id=user.telegram_id,
        channel_id=channel.telegram_id,
        text="Test message content"
    )
    
    async_db_session.add(message)
    await async_db_session.flush()
    
    # Verify message was saved with correct references
    result = await async_db_session.execute(
        select(RawMessage).where(RawMessage.telegram_id == message.telegram_id)
    )
    saved_message = result.scalar_one_or_none()
    
    assert saved_message is not None
    assert saved_message.sender_id == user.telegram_id
    assert saved_message.channel_id == channel.telegram_id
    assert saved_message.text == "Test message content"
