# Vacancy Aggregator - Shared Database Models

This repository contains the shared database models, schemas, and repositories for the vacancy aggregator system.

## Project Structure

```
shared/
├── db/
│   ├── config.py           # Database engine and session configuration
│   ├── models.py           # SQLAlchemy ORM models
│   └── repositories/       # Data access layer
│       ├── base.py         # Base repository with common CRUD operations
│       ├── user.py         # User and AdminUser repositories
│       ├── channel.py      # Channel repository
│       ├── channel_state.py # ChannelState repository
│       ├── filter.py       # Filter repository
│       ├── vacancy.py      # Vacancy and RawMessage repositories
│       └── notification.py # Notification, VacancyMatch, and DedupKey repositories
├── schemas/                # Pydantic schemas for data validation
│   ├── user.py
│   ├── channel.py
│   ├── channel_state.py
│   ├── raw_message.py
│   ├── vacancy.py
│   ├── filter.py
│   ├── notification.py
│   ├── vacancy_match.py
│   └── dedup_key.py
└── config/                 # Configuration modules
    └── backfill.py         # Backfill configuration

services/
└── ingest/                 # Message ingestion and backfill
    ├── backfill.py         # Backfill service
    ├── rate_limiter.py     # Rate limiting utilities
    ├── metrics.py          # Metrics tracking
    └── message_fetcher.py  # Message fetcher interface

examples/
└── backfill_example.py     # Example usage of backfill system

tests/
└── test_backfill.py        # Backfill system tests

migrations/
└── 001_add_channel_state.sql # Database migration for channel_states table
```

## Database Models

### User Models
- **User**: Regular users who subscribe to vacancy notifications
- **AdminUser**: Administrative users with special permissions

### Channel Models
- **Channel**: Telegram channels being monitored for vacancies
- **ChannelState**: Backfill checkpoint state for each channel

### Message Processing Models
- **RawMessage**: Raw messages from channels (with unique constraint on channel_id + message_id)
- **Vacancy**: Parsed vacancy information from raw messages

### Filtering and Matching Models
- **Filter**: User-defined filters for vacancies
- **VacancyMatch**: Matches between vacancies and filters

### Notification Models
- **Notification**: Notification delivery records

### Utility Models
- **DedupKey**: Deduplication keys with unique hash constraint

## Enumerations

- **EmploymentType**: full_time, part_time, contract, temporary, internship, freelance
- **WorkSchedule**: regular, flexible, shift, remote
- **WorkFormat**: office, remote, hybrid
- **Seniority**: intern, junior, middle, senior, lead, principal
- **SpamStatus**: not_spam, spam, unknown

## Database Configuration

The database configuration is driven by environment variables. Copy `.env.example` to `.env` and configure:

```bash
# Database credentials
DB_USER=postgres
DB_PASSWORD=postgres
DB_HOST=localhost
DB_PORT=5432
DB_NAME=vacancies

# Connection pooling
DB_POOL_SIZE=10
DB_MAX_OVERFLOW=20
DB_POOL_TIMEOUT=30
DB_POOL_RECYCLE=3600
DB_USE_POOLING=true

# Retry configuration
DB_MAX_RETRIES=3
DB_RETRY_MULTIPLIER=1
DB_RETRY_MIN_WAIT=1
DB_RETRY_MAX_WAIT=10
```

## Usage Examples

### Basic Session Usage

```python
from shared.db.config import get_session

async def example():
    async for session in get_session():
        # Your database operations here
        pass
```

### Using Repositories

```python
from shared.db.config import get_session
from shared.db.repositories.user import UserRepository
from shared.db.repositories.channel import ChannelRepository

async def create_user_example():
    async for session in get_session():
        user_repo = UserRepository(session)
        
        # Create or update user
        user = await user_repo.create_or_update(
            telegram_id=123456789,
            username="john_doe",
            first_name="John",
            last_name="Doe"
        )
        
        # Get user by telegram_id
        user = await user_repo.get_by_telegram_id(123456789)
        
        # Get all active users
        active_users = await user_repo.get_active_users()

async def manage_channels():
    async for session in get_session():
        channel_repo = ChannelRepository(session)
        
        # Create or update channel
        channel = await channel_repo.create_or_update(
            telegram_id=-1001234567890,
            title="Tech Jobs",
            is_monitored=True
        )
        
        # Get monitored channels
        monitored = await channel_repo.get_monitored_channels()
```

### Creating Filters and Matching

```python
from shared.db.config import get_session
from shared.db.repositories.filter import FilterRepository
from shared.db.repositories.vacancy import VacancyRepository
from shared.db.repositories.notification import VacancyMatchRepository

async def create_filter_and_match():
    async for session in get_session():
        filter_repo = FilterRepository(session)
        vacancy_repo = VacancyRepository(session)
        match_repo = VacancyMatchRepository(session)
        
        # Create a filter
        filter_obj = await filter_repo.create(Filter(
            user_id=1,
            name="Python Remote Jobs",
            keywords=["python", "django", "fastapi"],
            work_formats=["remote"],
            seniority_levels=["middle", "senior"],
            min_salary=80000
        ))
        
        # Search vacancies
        vacancies = await vacancy_repo.search_by_keywords(["python"])
        
        # Create matches
        for vacancy in vacancies:
            match, created = await match_repo.create_if_not_exists(
                vacancy_id=vacancy.id,
                filter_id=filter_obj.id,
                score=85,
                matched_keywords=["python"]
            )
```

### Deduplication

```python
from shared.db.config import get_session
from shared.db.repositories.notification import DedupKeyRepository
import hashlib

async def dedup_example():
    async for session in get_session():
        dedup_repo = DedupKeyRepository(session)
        
        # Create hash for message
        message_hash = hashlib.sha256(b"message content").hexdigest()
        
        # Check if already processed
        if await dedup_repo.exists_by_hash(message_hash):
            print("Already processed")
            return
        
        # Create dedup key
        dedup_key, created = await dedup_repo.create_if_not_exists(
            hash=message_hash,
            entity_type="raw_message",
            entity_id=123
        )
        
        # Clean up expired keys
        deleted_count = await dedup_repo.delete_expired()
```

## Installation

```bash
pip install -r requirements.txt
```

## Database Migrations

To create database migrations, use Alembic or your preferred migration tool with the models defined in `shared/db/models.py`.

## Features

- **Async/Await**: All database operations are asynchronous using SQLAlchemy's async engine
- **Connection Pooling**: Configurable connection pooling with QueuePool
- **Automatic Retries**: Built-in retry logic for transient database errors
- **Type Safety**: Pydantic schemas for data validation and serialization
- **Repository Pattern**: Clean separation of data access logic
- **Relationships**: Proper foreign key relationships with cascading deletes
- **Indexes**: Strategic indexes for query performance
- **Unique Constraints**: Deduplication at the database level
- **JSON Columns**: Flexible storage for metadata and parsed entities
- **Message Backfill**: Checkpoint-based backfill system for historical messages

## Message Backfill System

The project includes a comprehensive backfill system for ingesting historical messages from channels. Key features:

- **Checkpoint Management**: Tracks last processed message per channel for safe restarts
- **Rate Limiting**: Respects API rate limits for both messages and channels
- **Idempotent Inserts**: Prevents duplicate messages via database constraints
- **Gap Detection**: Re-fetches messages around checkpoints to detect and fill gaps
- **Failure Tracking**: Monitors and logs repeated failures with automatic retries
- **Progress Metrics**: Exposes per-channel backfill metrics and statistics
- **Configurable**: Environment-based configuration for all aspects

See [BACKFILL.md](BACKFILL.md) for detailed documentation on the backfill system.
