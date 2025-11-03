# Quick Start Guide

This guide will help you get the RAG API up and running quickly.

## Prerequisites

- Python 3.11+
- Redis (or Docker)
- 4GB+ RAM

## Option 1: Local Setup (Recommended for Development)

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Start Redis

Using Docker:
```bash
docker run -d -p 6379:6379 redis:7-alpine
```

Or install Redis locally and start it:
```bash
redis-server
```

### 3. Configure Environment

```bash
cp .env.example .env
# Edit .env if needed (defaults work for local development)
```

### 4. Run the Application

```bash
python -m uvicorn src.main:app --host 0.0.0.0 --port 8000
```

Or using Make:
```bash
make run
```

### 5. Verify It's Working

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "healthy",
  "redis_connected": true,
  "cache_stats": {...}
}
```

## Option 2: Docker Compose (Recommended for Testing)

### 1. Start All Services

```bash
docker-compose up -d
```

This will start:
- Redis on port 6379
- API server on port 8000

### 2. Verify Services

```bash
curl http://localhost:8000/health
```

## Testing the API

### 1. Simple Query

```bash
curl -X POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is Redis?",
    "use_cache": true
  }'
```

### 2. Create Session

```bash
curl -X POST http://localhost:8000/api/v1/session \
  -H "Content-Type: application/json" \
  -d '{
    "user_name": "test_user",
    "metadata": {"source": "quickstart"}
  }'
```

Save the `session_id` from the response.

### 3. Query with Session

```bash
curl -X POST http://localhost:8000/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is caching?",
    "session_id": "YOUR_SESSION_ID",
    "use_cache": true
  }'
```

### 4. Test SSE Streaming

```bash
curl -N http://localhost:8000/api/v1/stream?query=What%20is%20SSE?
```

You should see streaming responses.

### 5. Check Metrics

```bash
curl http://localhost:8000/metrics
```

## Running Tests

### Unit Tests

```bash
pytest tests/unit/ -v
```

### Integration Tests

```bash
pytest tests/integration/ -v
```

### All Tests with Coverage

```bash
make test-coverage
```

## Running Load Tests

### Prerequisites

Ensure the application is running.

### Run All Load Test Scenarios

```bash
cd loadtests
./run_tests.sh
```

Or using Make:
```bash
make load-test
```

### View Results

Load test reports will be generated in `locust-results/`:
- `hot-path-report.html`
- `warm-path-report.html`
- `cold-path-report.html`
- `mixed-workload-report.html`

Open them in a browser to see detailed results.

## API Documentation

Once the server is running, visit:
- **Interactive API docs**: http://localhost:8000/docs
- **Alternative docs**: http://localhost:8000/redoc

## Common Issues

### Redis Connection Failed

**Error:** `Redis cache not initialized`

**Solution:** 
1. Check Redis is running: `redis-cli ping` (should return PONG)
2. Verify `REDIS_HOST` and `REDIS_PORT` in `.env`

### Port Already in Use

**Error:** `Address already in use`

**Solution:**
```bash
# Find process using port 8000
lsof -ti:8000 | xargs kill -9

# Or use a different port
uvicorn src.main:app --port 8001
```

### Slow First Request

The first request loads the embedding model (~80MB), which takes 5-10 seconds.
Subsequent requests will be fast.

## Next Steps

1. Review the [Tuning Guide](docs/TUNING.md) for performance optimization
2. Check the [Load Test Report](docs/LOAD_TEST_REPORT.md) for performance benchmarks
3. Explore the API endpoints in the interactive documentation
4. Customize the RAG documents in `src/rag/rag_engine.py`

## Stopping Services

### Local Setup
Press `Ctrl+C` in the terminal running uvicorn.

### Docker Compose
```bash
docker-compose down
```

Or:
```bash
make stop
```

## Support

For issues or questions:
1. Check the [Tuning Guide](docs/TUNING.md)
2. Review test output in `pytest` or load test reports
3. Check application logs
