# Vacancy Ingest System - End-to-End Tests

This project implements a comprehensive end-to-end test suite for a vacancy ingestion and notification system. The system includes:

- **Ingest Service**: Processes raw vacancy messages from various channels
- **Worker Service**: Asynchronous task processing with Celery
- **Notification Service**: Sends notifications via bot clients
- **Admin API**: FastAPI endpoints for management and CSV export
- **Database**: PostgreSQL with SQLAlchemy ORM and Alembic migrations
- **Caching**: Redis for task queue and caching

## Architecture

```
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Raw Messages  │───▶│  Ingest Service  │───▶│   PostgreSQL    │
└─────────────────┘    └──────────────────┘    └─────────────────┘
                                │                        │
                                ▼                        ▼
┌─────────────────┐    ┌──────────────────┐    ┌─────────────────┐
│   Admin API     │◀───│  Celery Worker   │◀───│     Redis       │
└─────────────────┘    └──────────────────┘    └─────────────────┘
         │                           │
         ▼                           ▼
┌─────────────────┐    ┌──────────────────┐
│   CSV Export    │    │  Notifications   │
└─────────────────┘    └──────────────────┘
                                │
                                ▼
                       ┌─────────────────┐
                       │   Bot Client    │
                       └─────────────────┘
```

## Features

### Core Functionality
- ✅ Message ingestion from multiple channels
- ✅ Duplicate message detection and handling
- ✅ Async task processing with Celery
- ✅ Notification dispatch via bot clients
- ✅ Checkpoint-based backfill logic
- ✅ Admin authentication and authorization

### Admin Endpoints
- ✅ Channel management (CRUD operations)
- ✅ Vacancy listing and filtering
- ✅ CSV export functionality
- ✅ Match management
- ✅ Mock message ingestion for testing

### Testing Infrastructure
- ✅ End-to-end flow testing
- ✅ Integration testing with real databases
- ✅ Performance benchmarking
- ✅ Error handling and recovery testing
- ✅ Docker orchestration
- ✅ CI/CD pipeline with GitHub Actions

## Quick Start

### Prerequisites
- Python 3.11+
- Docker & Docker Compose
- PostgreSQL 15
- Redis 7

### Installation

1. **Clone and setup**
```bash
git clone <repository-url>
cd vacancy-ingest-system
```

2. **Install dependencies**
```bash
poetry install --with dev
```

3. **Start services with Docker**
```bash
docker-compose up -d
```

4. **Run database migrations**
```bash
poetry run alembic upgrade head
```

5. **Run tests**
```bash
# Run all tests
poetry run pytest

# Run specific test categories
poetry run pytest -m e2e          # End-to-end tests
poetry run pytest -m integration   # Integration tests
poetry run pytest -m docker        # Docker-dependent tests
poetry run pytest -m slow          # Performance tests
```

## Testing Strategy

### Test Categories

#### 1. End-to-End Flow Tests (`test_e2e_flow.py`)
- Complete ingest → worker → notification pipeline
- Message processing and persistence verification
- Bot client notification testing
- Performance metrics collection

#### 2. Admin Endpoint Tests (`test_admin_endpoints.py`)
- Authentication and authorization
- CRUD operations via REST API
- CSV export functionality
- Error handling and validation

#### 3. Backfill Checkpoint Tests (`test_backfill_checkpoints.py`)
- Checkpoint creation and retrieval
- Service restart behavior
- Backfill decision logic
- Multi-channel checkpoint handling

#### 4. Integration Tests (`test_integration.py`)
- Celery worker integration
- Docker service orchestration
- CI/CD compatibility
- System-wide error recovery

#### 5. Unit Integration Tests (`test_unit_integration.py`)
- Component-level testing
- Repository pattern validation
- Performance benchmarking
- Edge case handling

### Test Markers

```bash
# Run tests by category
pytest -m e2e              # End-to-end tests
pytest -m integration       # Integration tests  
pytest -m docker           # Docker-dependent tests
pytest -m slow             # Performance/slow tests
pytest -m "not slow"       # Exclude slow tests (CI-friendly)
```

### Performance Metrics

The test suite includes comprehensive timing metrics:

```python
with TestTimer("operation_name"):
    # Test code here
    pass
```

Metrics are automatically collected and can be used to ensure tests stay within CI time limits.

## API Endpoints

### Authentication
```http
POST /auth/token
# Returns JWT access token for admin operations
```

### Admin Endpoints (Authenticated)

#### Channels
```http
GET    /admin/channels/           # List all channels
POST   /admin/channels/           # Create new channel
```

#### Vacancies
```http
GET    /admin/vacancies/          # List vacancies (optional ?channel_id filter)
GET    /admin/vacancies/export/csv # Export vacancies as CSV
```

#### Matches
```http
GET    /admin/matches/            # List unnotified matches
```

#### Ingestion
```http
POST   /admin/ingest/mock-messages # Ingest mock messages for testing
```

#### Health
```http
GET    /admin/health              # Health check endpoint
```

## Configuration

### Environment Variables
```bash
DATABASE_URL=postgresql://user:pass@localhost:5432/vacancy_db
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=your-secret-key
ENVIRONMENT=development|test|production
```

### Database Configuration
The system uses PostgreSQL with SQLAlchemy ORM. Database migrations are managed with Alembic.

```bash
# Create new migration
poetry run alembic revision --autogenerate -m "Description"

# Apply migrations
poetry run alembic upgrade head

# Rollback migrations
poetry run alembic downgrade -1
```

## Docker Orchestration

### Services
- **postgres**: PostgreSQL 15 database
- **redis**: Redis 7 for caching and task queue
- **app**: FastAPI application server
- **worker**: Celery worker for async tasks

### Development Workflow
```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f app
docker-compose logs -f worker

# Stop services
docker-compose down
```

## CI/CD Pipeline

The GitHub Actions workflow includes:

1. **Environment Setup**
   - Python 3.11 installation
   - Poetry dependency management
   - Service health checks

2. **Quality Assurance**
   - Code formatting (Black, isort)
   - Linting (Flake8)
   - Type checking (MyPy)

3. **Testing**
   - Unit tests with coverage
   - Integration tests
   - End-to-end flow tests
   - Performance benchmarks

4. **Docker Testing**
   - Container build verification
   - Service orchestration testing
   - API endpoint validation

### Test Performance Requirements

- **Unit tests**: < 30 seconds total
- **Integration tests**: < 2 minutes total  
- **E2E tests**: < 5 minutes total
- **Full suite**: < 10 minutes total

## Development Guidelines

### Code Style
- Python 3.11+ type hints
- Black code formatting
- isort import organization
- Flake8 linting rules
- MyPy static type checking

### Testing Best Practices
- Use descriptive test names
- Include performance timing
- Test both happy path and error cases
- Use fixtures for test data setup
- Mock external dependencies appropriately

### Error Handling
- Graceful degradation for partial failures
- Transaction rollback on errors
- Comprehensive error logging
- User-friendly error messages

## Troubleshooting

### Common Issues

#### Database Connection
```bash
# Check PostgreSQL is running
docker-compose logs postgres

# Test connection
psql $DATABASE_URL -c "SELECT 1;"
```

#### Redis Connection
```bash
# Check Redis is running
docker-compose logs redis

# Test connection
redis-cli -u $REDIS_URL ping
```

#### Test Failures
```bash
# Run with verbose output
pytest -v --tb=short

# Run specific failing test
pytest tests/test_file.py::test_function

# Skip slow tests in CI
pytest -m "not slow"
```

### Performance Issues
- Monitor test execution times
- Use pytest markers to skip expensive tests in CI
- Optimize database queries with proper indexing
- Consider connection pooling for high-load tests

## Contributing

1. Follow the existing code style and patterns
2. Add comprehensive tests for new features
3. Update documentation as needed
4. Ensure CI pipeline passes before merging
5. Include performance metrics for new functionality

## License

This project is licensed under the MIT License - see the LICENSE file for details.