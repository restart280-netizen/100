# Performance-Optimized RAG API with Caching and Streaming

A high-performance RAG (Retrieval-Augmented Generation) API service with Redis caching, SSE streaming, and Telegram bot integration.

## Features

- **Redis Caching**: Session context and RAG results caching for improved performance
- **Server-Sent Events (SSE)**: Streaming responses for real-time updates
- **Telegram Integration**: Chunked responses for Telegram bot
- **Request Budgets & Timeouts**: Ensures P95 latency ≤ 1.5s
- **Load Testing Suite**: Comprehensive load tests with Locust
- **Performance Monitoring**: Built-in metrics and monitoring

## Architecture

```
├── src/
│   ├── api/              # FastAPI application and endpoints
│   ├── cache/            # Redis caching layer
│   ├── rag/              # RAG implementation
│   ├── streaming/        # SSE and Telegram streaming
│   ├── config.py         # Configuration management
│   └── main.py           # Application entry point
├── tests/                # Unit and integration tests
├── loadtests/            # Load testing scenarios
└── docs/                 # Documentation and tuning guides
```

## Setup

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Start Redis:
```bash
docker run -d -p 6379:6379 redis:7-alpine
```

3. Configure environment variables:
```bash
cp .env.example .env
# Edit .env with your settings
```

4. Run the application:
```bash
uvicorn src.main:app --host 0.0.0.0 --port 8000
```

## Load Testing

Run load tests to verify P95 latency targets:

```bash
# Hot path (cached data)
locust -f loadtests/locustfile.py --tags hot --headless -u 100 -r 10 -t 60s

# Warm path (partial cache)
locust -f loadtests/locustfile.py --tags warm --headless -u 50 -r 5 -t 60s

# Cold path (no cache)
locust -f loadtests/locustfile.py --tags cold --headless -u 20 -r 2 -t 60s
```

## Performance Tuning Recommendations

See [docs/TUNING.md](docs/TUNING.md) for detailed tuning recommendations.

### Key Metrics

- **P95 Latency Target**: ≤ 1.5s
- **Cache Hit Rate Target**: ≥ 80% (hot path)
- **Throughput Target**: ≥ 100 req/s (hot path)

## Testing

Run unit and integration tests:

```bash
# All tests
pytest

# With coverage
pytest --cov=src --cov-report=html

# Integration tests only
pytest tests/integration/
```

## API Endpoints

- `POST /api/v1/query`: Submit RAG query
- `GET /api/v1/stream`: SSE streaming endpoint
- `POST /api/v1/telegram/webhook`: Telegram webhook
- `GET /health`: Health check endpoint
- `GET /metrics`: Prometheus-style metrics

## License

MIT
