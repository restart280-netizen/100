# Project Testing Infrastructure

This project includes a comprehensive testing setup with pytest, coverage, and docker-compose integration.

## Testing

### Running Tests

#### Local Development
```bash
# Run all tests with coverage
make test

# Run only unit tests
make test-unit

# Run only integration tests
make test-integration

# Run with specific test file
pytest tests/test_specific_file.py
```

#### Docker Compose
```bash
# Run tests in docker-compose environment
docker-compose -f docker-compose.test.yml up --build --abort-on-container-exit
```

### Test Structure

- `tests/` - All test files
- `tests/conftest.py` - Pytest fixtures and configuration
- `tests/factories/` - Factory utilities for test data
- `tests/unit/` - Unit tests
- `tests/integration/` - Integration tests

### Fixtures Available

- `async_db_session` - Async database session with test schema
- `redis_client` - Fake Redis client using fakeredis
- `mock_telethon_client` - Mocked Telethon client
- `mock_bot_client` - Mocked Bot client

### Factories

- `UserFactory` - Create test User instances
- `ChannelFactory` - Create test Channel instances
- `RawMessageFactory` - Create test RawMessage instances
- `VacancyFactory` - Create test Vacancy instances

## Coverage

Coverage reports are generated in `.coverage` and `htmlcov/` directory. Target coverage is configured in `.coveragerc`.

## Development

```bash
# Install dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt

# Setup pre-commit hooks (if configured)
pre-commit install
```
