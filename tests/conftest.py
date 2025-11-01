import pytest
import asyncio
from typing import Generator, Dict, Any
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from testcontainers.postgres import PostgresContainer
from testcontainers.redis import RedisContainer
from src.database import Base, get_db
from src.models import Channel, Vacancy, VacancyMatch, IngestCheckpoint
from src.config import settings
import time
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
def postgres_container():
    """Start a PostgreSQL container for tests."""
    with PostgresContainer("postgres:15-alpine") as postgres:
        yield postgres


@pytest.fixture(scope="session")
def redis_container():
    """Start a Redis container for tests."""
    with RedisContainer("redis:7-alpine") as redis:
        yield redis


@pytest.fixture(scope="session")
def test_db_url(postgres_container):
    """Get the database URL from the container."""
    return postgres_container.get_connection_url()


@pytest.fixture(scope="session")
def test_redis_url(redis_container):
    """Get the Redis URL from the container."""
    return redis_container.get_connection_url()


@pytest.fixture(scope="function")
def db_engine(test_db_url):
    """Create a test database engine."""
    engine = create_engine(
        test_db_url,
        poolclass=StaticPool,
        connect_args={
            "check_same_thread": False,
        },
    )
    
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(scope="function")
def db_session(db_engine):
    """Create a test database session."""
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="function")
def app_db_override(db_session):
    """Override the database dependency for FastAPI app."""
    def override_get_db():
        try:
            yield db_session
        finally:
            pass
    
    return override_get_db


@pytest.fixture
def sample_channel(db_session):
    """Create a sample channel for testing."""
    channel = Channel(
        name="test-channel",
        webhook_url="https://hooks.slack.com/test",
        is_active=True
    )
    db_session.add(channel)
    db_session.commit()
    db_session.refresh(channel)
    return channel


@pytest.fixture
def sample_vacancies(db_session, sample_channel):
    """Create sample vacancies for testing."""
    vacancies = [
        Vacancy(
            channel_id=sample_channel.id,
            external_id="vac-001",
            title="Senior Python Developer",
            description="Develop amazing Python applications",
            company="Tech Corp",
            location="Remote",
            salary="$120k-$150k",
            raw_data='{"source": "test"}'
        ),
        Vacancy(
            channel_id=sample_channel.id,
            external_id="vac-002",
            title="Data Scientist",
            description="Analyze data and build ML models",
            company="Data Inc",
            location="New York",
            salary="$130k-$160k",
            raw_data='{"source": "test"}'
        ),
    ]
    
    for vacancy in vacancies:
        db_session.add(vacancy)
    
    db_session.commit()
    
    for vacancy in vacancies:
        db_session.refresh(vacancy)
    
    return vacancies


@pytest.fixture
def sample_matches(db_session, sample_vacancies):
    """Create sample vacancy matches for testing."""
    matches = []
    for vacancy in sample_vacancies:
        match = VacancyMatch(
            vacancy_id=vacancy.id,
            user_id=f"user-{vacancy.id}",
            match_score=85
        )
        db_session.add(match)
        matches.append(match)
    
    db_session.commit()
    
    for match in matches:
        db_session.refresh(match)
    
    return matches


@pytest.fixture
def mock_raw_messages():
    """Sample raw messages for ingest testing."""
    return [
        {
            "channel_name": "test-channel",
            "external_id": "msg-001",
            "title": "Frontend Developer",
            "description": "Build beautiful user interfaces",
            "company": "UI Studio",
            "location": "San Francisco",
            "salary": "$100k-$130k",
            "raw_content": "Frontend Developer position available"
        },
        {
            "channel_name": "test-channel",
            "external_id": "msg-002",
            "title": "DevOps Engineer",
            "description": "Manage cloud infrastructure",
            "company": "Cloud Systems",
            "location": "Remote",
            "salary": "$110k-$140k",
            "raw_content": "DevOps Engineer wanted"
        }
    ]


class TestTimer:
    """Context manager for timing test operations."""
    
    def __init__(self, name: str):
        self.name = name
        self.start_time = None
        self.end_time = None
    
    def __enter__(self):
        self.start_time = time.time()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.end_time = time.time()
        duration = self.end_time - self.start_time
        logger.info(f"⏱️  {self.name}: {duration:.3f}s")
        
        # Store timing metrics for later analysis
        if not hasattr(TestTimer, 'timings'):
            TestTimer.timings = {}
        TestTimer.timings[self.name] = duration


@pytest.fixture
def test_timer():
    """Provide a timer for measuring test execution times."""
    return TestTimer