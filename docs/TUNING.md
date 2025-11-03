# Performance Tuning Guide

This document provides detailed recommendations for optimizing the RAG API performance to achieve P95 latency ≤ 1.5s.

## Table of Contents

1. [Redis Caching Optimization](#redis-caching-optimization)
2. [Request Timeout Configuration](#request-timeout-configuration)
3. [Concurrency and Resource Limits](#concurrency-and-resource-limits)
4. [Embedding Model Selection](#embedding-model-selection)
5. [Hardware Recommendations](#hardware-recommendations)
6. [Monitoring and Metrics](#monitoring-and-metrics)

## Redis Caching Optimization

### Cache TTL Settings

Optimize cache TTL based on your workload:

```bash
# Hot path (frequently accessed)
SESSION_CACHE_TTL=3600  # 1 hour
RAG_CACHE_TTL=1800      # 30 minutes

# Warm path (moderate access)
SESSION_CACHE_TTL=1800  # 30 minutes
RAG_CACHE_TTL=900       # 15 minutes

# Cold path (infrequent access)
SESSION_CACHE_TTL=600   # 10 minutes
RAG_CACHE_TTL=300       # 5 minutes
```

### Redis Configuration

For optimal performance, configure Redis with:

```conf
# redis.conf
maxmemory 2gb
maxmemory-policy allkeys-lru
tcp-backlog 511
timeout 0
tcp-keepalive 300
```

### Connection Pooling

Ensure proper connection pooling:

```python
# Recommended settings
REDIS_MAX_CONNECTIONS=50
REDIS_SOCKET_KEEPALIVE=True
REDIS_SOCKET_CONNECT_TIMEOUT=5
```

## Request Timeout Configuration

### Timeout Hierarchy

Implement timeouts at multiple levels:

1. **Global request timeout**: 1.5s (enforced by middleware)
2. **Database/cache operations**: 0.5s
3. **External API calls**: 1.0s
4. **Embedding generation**: 0.8s

### Environment Variables

```bash
REQUEST_TIMEOUT=1.5
CACHE_OPERATION_TIMEOUT=0.5
EMBEDDING_TIMEOUT=0.8
```

## Concurrency and Resource Limits

### Uvicorn Configuration

Run with optimal worker configuration:

```bash
# For 4-core CPU
uvicorn src.main:app \
    --host 0.0.0.0 \
    --port 8000 \
    --workers 4 \
    --loop uvloop \
    --backlog 2048 \
    --limit-concurrency 1000 \
    --limit-max-requests 10000
```

### Rate Limiting

Configure per-client rate limits:

```bash
RATE_LIMIT_PER_MINUTE=60
MAX_CONCURRENT_REQUESTS=100
```

## Embedding Model Selection

### Model Comparison

| Model | Size | Latency | Quality |
|-------|------|---------|---------|
| all-MiniLM-L6-v2 | 80MB | ~50ms | Good |
| all-MiniLM-L12-v2 | 120MB | ~80ms | Better |
| all-mpnet-base-v2 | 420MB | ~150ms | Best |

**Recommendation**: Use `all-MiniLM-L6-v2` for P95 < 1.5s target

### Model Optimization

```python
# Load model with optimizations
model = SentenceTransformer(
    'all-MiniLM-L6-v2',
    device='cuda'  # Use GPU if available
)
model.half()  # Use FP16 for faster inference
```

## Hardware Recommendations

### Minimum Requirements

- **CPU**: 4 cores @ 2.4GHz
- **RAM**: 8GB
- **Redis**: 2GB dedicated memory
- **Network**: 1Gbps

### Recommended Configuration

- **CPU**: 8 cores @ 3.0GHz
- **RAM**: 16GB
- **Redis**: 4GB dedicated memory
- **SSD**: For model storage
- **Network**: 10Gbps

### Cloud Instance Recommendations

#### AWS
- **API Server**: c6i.2xlarge (8 vCPU, 16GB RAM)
- **Redis**: cache.r6g.large (2 vCPU, 13GB RAM)

#### GCP
- **API Server**: c2-standard-8 (8 vCPU, 32GB RAM)
- **Redis**: M2 (13GB RAM)

#### Azure
- **API Server**: F8s_v2 (8 vCPU, 16GB RAM)
- **Redis**: C1 (6GB RAM)

## Monitoring and Metrics

### Key Metrics to Track

1. **Latency Percentiles**
   - P50, P95, P99
   - Target: P95 ≤ 1.5s

2. **Cache Performance**
   - Hit rate: Target ≥ 80% (hot path)
   - Miss rate: Target ≤ 20%

3. **Throughput**
   - Requests per second
   - Target: ≥ 100 req/s (hot path)

4. **Error Rates**
   - Timeout errors: Target < 1%
   - Server errors: Target < 0.1%

### Monitoring Endpoints

```bash
# Health check
curl http://localhost:8000/health

# Metrics
curl http://localhost:8000/metrics
```

### Sample Prometheus Configuration

```yaml
scrape_configs:
  - job_name: 'rag-api'
    static_configs:
      - targets: ['localhost:8000']
    metrics_path: '/metrics'
    scrape_interval: 15s
```

## Performance Testing

### Load Test Scenarios

#### 1. Hot Path Test
```bash
locust -f loadtests/locustfile.py \
    --tags hot \
    --users 100 \
    --spawn-rate 10 \
    --run-time 60s
```

Expected results:
- P95 latency: < 500ms
- Cache hit rate: > 90%
- Throughput: > 150 req/s

#### 2. Warm Path Test
```bash
locust -f loadtests/locustfile.py \
    --tags warm \
    --users 50 \
    --spawn-rate 5 \
    --run-time 60s
```

Expected results:
- P95 latency: < 1000ms
- Cache hit rate: 50-70%
- Throughput: > 75 req/s

#### 3. Cold Path Test
```bash
locust -f loadtests/locustfile.py \
    --tags cold \
    --users 20 \
    --spawn-rate 2 \
    --run-time 60s
```

Expected results:
- P95 latency: < 1500ms
- Cache hit rate: < 10%
- Throughput: > 25 req/s

## Optimization Checklist

- [ ] Redis caching enabled and configured
- [ ] Connection pooling optimized
- [ ] Request timeouts set appropriately
- [ ] Rate limiting configured
- [ ] Embedding model optimized
- [ ] Uvicorn workers configured for CPU count
- [ ] Load tests passing with P95 < 1.5s
- [ ] Monitoring and alerting set up
- [ ] Cache hit rate > 80% on hot path
- [ ] Error rate < 1%

## Troubleshooting

### High P95 Latency

1. **Check cache hit rate**
   ```bash
   curl http://localhost:8000/metrics | jq '.cache_hit_rate'
   ```
   If < 60%, increase cache TTL

2. **Check Redis latency**
   ```bash
   redis-cli --latency
   ```
   Should be < 1ms

3. **Check system resources**
   ```bash
   top
   free -h
   iostat
   ```

### Low Cache Hit Rate

1. Increase cache TTL values
2. Pre-warm cache with common queries
3. Review cache eviction policy

### Timeout Errors

1. Increase `REQUEST_TIMEOUT` if consistently hitting limit
2. Optimize slow operations
3. Consider async processing for heavy operations

## Contact and Support

For performance issues or optimization questions, refer to:
- Load test reports in `locust-results/`
- Application logs
- Redis monitoring data
