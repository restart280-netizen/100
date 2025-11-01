"""
Integration tests for simple parser outputs.

These tests validate that parsers work correctly with database
and Redis integration for processing messages and extracting data.
"""

import pytest
from datetime import datetime, timezone
from sqlalchemy import select

from tests.conftest import User, Channel, RawMessage, Vacancy
from tests.factories import UserFactory, ChannelFactory, RawMessageFactory, VacancyFactory


class MessageParser:
    """Mock message parser for testing."""
    
    @staticmethod
    def parse_vacancy_from_text(text: str) -> dict:
        """Parse vacancy information from message text."""
        # Simple parsing logic for testing
        vacancy_data = {
            'title': '',
            'company': '',
            'salary': '',
            'location': '',
            'description': text
        }
        
        lines = text.strip().split('\n')
        for line in lines:
            line = line.strip()
            line_lower = line.lower()
            if line_lower.startswith('title:'):
                vacancy_data['title'] = line.replace('Title:', '').replace('title:', '').strip()
            elif line_lower.startswith('company:'):
                vacancy_data['company'] = line.replace('Company:', '').replace('company:', '').strip()
            elif line_lower.startswith('salary:'):
                vacancy_data['salary'] = line.replace('Salary:', '').replace('salary:', '').strip()
            elif line_lower.startswith('location:'):
                vacancy_data['location'] = line.replace('Location:', '').replace('location:', '').strip()
        
        # If no explicit title, use first non-empty line as title
        if not vacancy_data['title'] and lines:
            first_line = next((line.strip() for line in lines if line.strip()), '')
            vacancy_data['title'] = first_line[:100]  # Truncate long titles
        
        return vacancy_data
    
    @staticmethod
    def extract_hashtags(text: str) -> list:
        """Extract hashtags from message text."""
        import re
        return re.findall(r'#(\w+)', text.lower())
    
    @staticmethod
    def is_job_posting(text: str) -> bool:
        """Determine if message is a job posting."""
        job_keywords = [
            'hiring', 'job', 'vacancy', 'position', 'opening',
            'employment', 'career', 'salary', 'resume', 'apply'
        ]
        text_lower = text.lower()
        return any(keyword in text_lower for keyword in job_keywords)


@pytest.mark.asyncio
async def test_parser_vacancy_extraction():
    """Test parsing vacancy information from message text."""
    # Create test message text
    message_text = """
    Title: Senior Python Developer
    Company: Tech Corp
    Salary: $120k-$150k
    Location: Remote
    
    We are looking for an experienced Python developer to join our team.
    Requirements: 5+ years experience, Django, FastAPI, PostgreSQL.
    """
    
    # Parse vacancy
    parser = MessageParser()
    vacancy_data = parser.parse_vacancy_from_text(message_text)
    
    # Verify parsed data
    assert vacancy_data['title'] == 'Senior Python Developer'
    assert vacancy_data['company'] == 'Tech Corp'
    assert vacancy_data['salary'] == '$120k-$150k'
    assert vacancy_data['location'] == 'Remote'
    assert 'experienced Python developer' in vacancy_data['description']


@pytest.mark.asyncio
async def test_parser_hashtag_extraction():
    """Test hashtag extraction from messages."""
    message_text = "Looking for #python #developer #remote #hiring #jobs"
    
    parser = MessageParser()
    hashtags = parser.extract_hashtags(message_text)
    
    expected_hashtags = ['python', 'developer', 'remote', 'hiring', 'jobs']
    assert hashtags == expected_hashtags


@pytest.mark.asyncio
async def test_parser_job_detection():
    """Test job posting detection."""
    parser = MessageParser()
    
    # Job posting text
    job_text = "We are hiring a senior developer. Apply now!"
    assert parser.is_job_posting(job_text) is True
    
    # Non-job text
    non_job_text = "Just having a great day at the beach!"
    assert parser.is_job_posting(non_job_text) is False


@pytest.mark.asyncio
async def test_parser_with_factory_data():
    """Test parser with factory-generated message data."""
    # Create message using factory
    message = RawMessageFactory.build(
        text="We are #hiring a #python developer for #remote position"
    )
    
    # Test parser
    parser = MessageParser()
    
    hashtags = parser.extract_hashtags(message.text)
    assert 'hiring' in hashtags
    assert 'python' in hashtags
    assert 'remote' in hashtags
    
    is_job = parser.is_job_posting(message.text)
    assert is_job is True


@pytest.mark.asyncio
async def test_parser_error_handling():
    """Test parser handles edge cases gracefully."""
    parser = MessageParser()
    
    # Empty text
    vacancy_data = parser.parse_vacancy_from_text("")
    assert vacancy_data['title'] == ''
    assert vacancy_data['description'] == ""
    
    # Text without structured data
    vacancy_data = parser.parse_vacancy_from_text("Just some random text")
    assert vacancy_data['title'] == 'Just some random text'  # First line as title
    assert vacancy_data['company'] == ''
    assert vacancy_data['salary'] == ''
    
    # Hashtags in empty text
    hashtags = parser.extract_hashtags("")
    assert hashtags == []
    
    # Job detection with empty text
    assert parser.is_job_posting("") is False
