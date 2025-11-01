# End-to-End Test Documentation

This document describes the comprehensive E2E testing strategy for the Telegram FastAPI RAG service.

## Overview

The E2E test suite covers:
- **Telegram conversation flows** - Complete user interactions with the bot
- **RAG integration workflows** - Document ingestion, querying, and retrieval
- **Feedback loop functionality** - User feedback processing and system improvement
- **Compliance messaging** - GDPR, privacy, and regulatory requirements
- **Security validation** - Input sanitization, rate limiting, and authentication

## Test Structure

### Test Categories

1. **Unit Tests** (`-m "not e2e and not smoke"`)
   - Individual component testing
   - FastAPI endpoint unit tests
   - Bot handler unit tests
   - Mocked dependencies

2. **Smoke Tests** (`-m smoke`)
   - Core functionality validation
   - Health endpoint checks
   - Basic bot functionality
   - Critical API endpoints
   - Run on every PR

3. **E2E Tests** (`-m e2e`)
   - Complete workflow testing
   - Integration validation
   - Real-world scenarios
   - Run nightly and on main branch

## Running Tests

### Local Development

```bash
# Install dependencies
poetry install

# Run all tests
poetry run pytest

# Run only unit tests
poetry run pytest -m "not e2e and not smoke"

# Run smoke tests (CI subset)
poetry run pytest -m smoke

# Run E2E tests
poetry run pytest -m e2e

# Run with coverage
poetry run pytest --cov=app --cov=src/app --cov-report=html

# Run specific test file
poetry run pytest tests/test_e2e_telegram_flows.py -v
```

### Docker Environment

```bash
# Build and start services
docker-compose up -d

# Run tests in container
docker-compose exec api poetry run pytest -m smoke

# Stop services
docker-compose down
```

## Test Coverage Areas

### 1. Telegram Conversation Flows

**File**: `tests/test_e2e_telegram_flows.py`

**Coverage**:
- Complete `/start` command flow
- Fallback message handling
- Multiple conversation turns
- Input sanitization
- Rate limiting
- Webhook integration

**Key Tests**:
```python
test_complete_start_conversation_flow()
test_fallback_message_flow()
test_webhook_to_bot_integration()
test_multiple_conversation_turns()
test_input_sanitization_flow()
test_rate_limiting_flow()
```

### 2. RAG Integration Workflows

**File**: `tests/test_e2e_rag_integration.py`

**Coverage**:
- Document ingestion
- Query processing
- Source retrieval
- Performance metrics
- Concurrent request handling
- Data flow consistency

**Key Tests**:
```python
test_complete_rag_query_workflow()
test_rag_with_filters_workflow()
test_file_upload_ingestion_workflow()
test_rag_performance_metrics()
test_concurrent_telegram_rag_requests()
```

### 3. Compliance and Regulatory

**File**: `tests/test_e2e_compliance.py`

**Coverage**:
- Data privacy (GDPR)
- Security compliance
- Regulatory messaging
- Audit trails
- Accessibility

**Key Tests**:
```python
test_data_privacy_compliance()
test_security_compliance()
test_regulatory_messaging()
test_audit_and_logging()
test_accessibility_compliance()
```

### 4. Smoke Tests for CI

**File**: `tests/test_smoke_ci.py`

**Coverage**:
- Core health endpoints
- Basic bot functionality
- Critical API endpoints
- Application startup
- Security basics

**Key Tests**:
```python
test_health_endpoint_smoke()
test_start_command_smoke()
test_webhook_endpoint_smoke()
test_application_configuration_smoke()
test_webhook_security_smoke()
```

## Test Data and Fixtures

### Mock Data

All tests use standardized mock data:

```python
# User mock
mock_user = {
    "id": 12345,
    "first_name": "Test",
    "username": "testuser"
}

# Chat mock
mock_chat = {
    "id": 12345,
    "type": "private"
}

# Message mock
mock_message = {
    "message_id": 1,
    "date": 1234567890,
    "text": "/start"
}
```

### Test Scenarios

#### Telegram Bot Scenarios

1. **New User Onboarding**
   - User sends `/start`
   - Bot responds with welcome message
   - Bot provides usage instructions

2. **Query Processing**
   - User sends question
   - Bot processes via RAG system
   - Bot returns formatted answer

3. **Feedback Collection**
   - User rates response
   - System logs feedback
   - Feedback improves future responses

#### RAG System Scenarios

1. **Document Ingestion**
   - Upload documents
   - Process and index content
   - Store with metadata

2. **Query Processing**
   - Receive user query
   - Search relevant documents
   - Generate contextual response

3. **Performance Validation**
   - Measure query response times
   - Validate source relevance
   - Check system scalability

## CI/CD Integration

### GitHub Actions Workflow

**File**: `.github/workflows/ci.yml`

**Pipeline Stages**:

1. **Test Stage** (All PRs)
   - Unit tests
   - Smoke tests
   - Linting and type checking
   - Coverage reporting

2. **E2E Stage** (Nightly + Main)
   - Full E2E test suite
   - Integration validation
   - Performance benchmarks

3. **Security Stage** (All PRs)
   - Security scanning
   - Dependency vulnerability check
   - Code analysis

4. **Deploy Stage** (Main branch)
   - Docker image build
   - Staging deployment
   - Production deployment

### Test Markers

```python
# pytest.ini configuration
markers = [
    "e2e: marks tests as end-to-end tests",
    "smoke: marks tests as smoke tests for CI",
    "unit: marks tests as unit tests"
]
```

### Coverage Requirements

- **Unit Tests**: >80% code coverage
- **Smoke Tests**: Core path coverage
- **E2E Tests**: Workflow coverage

## Performance Benchmarks

### Response Time Targets

- **Health endpoints**: <100ms
- **Bot responses**: <500ms
- **RAG queries**: <2s
- **Document ingestion**: <5s per document

### Concurrent Load Testing

```python
# Example concurrent test
async def test_concurrent_requests():
    tasks = []
    for i in range(10):
        task = client.post("/api/v1/rag/query", json={"query": f"test {i}"})
        tasks.append(task)
    
    responses = await asyncio.gather(*tasks)
    assert all(r.status_code == 200 for r in responses)
```

## Environment Configuration

### Test Environment Variables

```bash
# .env.test
BOT_TOKEN=test_token_for_ci
WEBHOOK_SECRET=test_secret_for_ci
LOG_LEVEL=DEBUG
ENVIRONMENT=testing
```

### Docker Test Environment

```yaml
# docker-compose.test.yml
version: '3.8'
services:
  test-api:
    build: .
    environment:
      - ENVIRONMENT=testing
    command: pytest -m smoke
```

## Debugging and Troubleshooting

### Common Issues

1. **Async Test Failures**
   - Ensure `@pytest.mark.asyncio` decorator
   - Use `AsyncClient` for HTTP tests
   - Properly await async calls

2. **Mock Configuration**
   - Verify mock specifications
   - Check call arguments
   - Validate call counts

3. **Database/External Services**
   - Use test databases
   - Mock external APIs
   - Clean up test data

### Debug Commands

```bash
# Run with verbose output
pytest -v -s

# Run specific test with debugging
pytest tests/test_e2e_telegram_flows.py::TestTelegramConversationFlows::test_complete_start_conversation_flow -v -s

# Stop on first failure
pytest -x

# Run with Python debugger
pytest --pdb
```

## Test Maintenance

### Adding New Tests

1. **Unit Tests**
   - Create `test_*.py` file
   - Use descriptive test names
   - Mock external dependencies
   - Mark with appropriate markers

2. **E2E Tests**
   - Follow existing patterns
   - Use realistic test data
   - Test complete workflows
   - Include cleanup steps

3. **Smoke Tests**
   - Focus on critical paths
   - Keep tests fast
   - Avoid external dependencies
   - Ensure reliability

### Test Data Management

```python
# Use fixtures for reusable test data
@pytest.fixture
def test_document():
    return {
        "content": "Test document content",
        "metadata": {"source": "test", "type": "document"}
    }

# Clean up after tests
@pytest.fixture(autouse=True)
def cleanup_test_data():
    yield
    # Cleanup code here
```

## Best Practices

### Test Design

1. **Arrange-Act-Assert Pattern**
   ```python
   def test_example():
       # Arrange
       setup_test_data()
       
       # Act
       response = make_request()
       
       # Assert
       assert response.status_code == 200
   ```

2. **Independent Tests**
   - No test dependencies
   - Isolated test data
   - Deterministic results

3. **Clear Test Names**
   ```python
   def test_user_can_query_rag_system_and_receive_relevant_answer():
       # Clear, descriptive name
   ```

### Error Handling

```python
# Handle expected failures gracefully
with pytest.raises(ValueError):
    invalid_operation()

# Use custom assertions
def assert_valid_rag_response(response):
    assert "answer" in response
    assert "sources" in response
    assert len(response["sources"]) > 0
```

## Continuous Improvement

### Metrics to Track

- Test execution time
- Flaky test identification
- Coverage trends
- Performance regression

### Regular Reviews

- Monthly test suite review
- Quarterly performance benchmarking
- Annual test strategy update
- Continuous feedback integration

## Conclusion

This E2E test suite provides comprehensive coverage of the Telegram FastAPI RAG service, ensuring reliability, security, and compliance. The modular structure allows for easy maintenance and extension as the system evolves.

For questions or contributions to the test suite, please refer to the development guidelines or create an issue in the project repository.