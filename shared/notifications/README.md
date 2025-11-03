# Notification Dispatcher System

A robust, Redis-based notification dispatch system for sending vacancy match notifications via Telegram with built-in rate limiting, idempotency, and batch processing capabilities.

## Features

- **Redis-based Locking**: Prevents duplicate notifications using distributed locks
- **Rate Limit Handling**: Automatic exponential backoff for Telegram API rate limits
- **Batch Processing**: Groups notifications by user to avoid Telegram flood limits
- **Idempotency**: Guarantees each user+vacancy pair is notified only once
- **Retry Logic**: Automatic retries with configurable limits and backoff
- **Structured Logging**: Comprehensive logging and metrics collection
- **Graceful Shutdown**: Clean handling of signals and resource cleanup

## Architecture

### Core Components

1. **NotificationDispatcher**: Main dispatcher class handling the notification workflow
2. **Redis Locks**: Distributed locking mechanism for idempotency
3. **Telegram Integration**: Rate-limit-aware Telegram bot integration
4. **Metrics Collection**: Real-time metrics tracking and reporting
5. **Background Worker**: Continuous processing loop for automated dispatching

### Data Flow

```
Database → Pending Matches → Group by User → Template Message → Send via Telegram → Update Status
```

## Installation

```bash
pip install -r requirements.txt
```

## Configuration

The system uses environment variables for configuration:

```bash
# Required
REDIS_URL=redis://localhost:6379/0
TELEGRAM_BOT_TOKEN=your_bot_token_here

# Optional
NOTIFICATION_LOCK_TTL=3600              # Lock TTL in seconds (default: 1 hour)
NOTIFICATION_MAX_RETRIES=3               # Maximum retry attempts (default: 3)
NOTIFICATION_BATCH_SIZE=10               # Matches per dispatch cycle (default: 10)
NOTIFICATION_RATE_LIMIT_DELAY=0.1        # Delay between messages (default: 100ms)
NOTIFICATION_WORKER_INTERVAL=30         # Worker loop interval (default: 30s)
NOTIFICATION_METRICS_KEY=notification_metrics  # Metrics key prefix
```

## Usage

### Running as a Background Worker

```bash
# Set environment variables
export REDIS_URL=redis://localhost:6379/0
export TELEGRAM_BOT_TOKEN=your_token

# Run the worker
python -m shared.notifications.worker
```

### Using the CLI Tool

```bash
# Add sample data for testing
python -m shared.notifications.cli add-samples

# Show pending matches
python -m shared.notifications.cli pending

# Show metrics
python -m shared.notifications.cli metrics

# Run a single dispatch cycle
python -m shared.notifications.cli dispatch --telegram-token your_token

# Clear all data
python -m shared.notifications.cli clear
```

### Programmatic Usage

```python
import asyncio
from shared.notifications.dispatcher import NotificationDispatcher

async def main():
    dispatcher = NotificationDispatcher(
        redis_url="redis://localhost:6379/0",
        telegram_bot_token="your_token"
    )
    
    await dispatcher.initialize()
    
    # Run a single dispatch cycle
    metrics = await dispatcher.dispatch_notifications()
    print(f"Sent: {metrics.total_sent}, Failed: {metrics.total_failed}")
    
    await dispatcher.close()

asyncio.run(main())
```

## Data Models

### VacancyMatch

```python
@dataclass
class VacancyMatch:
    id: int
    user_id: int
    vacancy_id: int
    vacancy_title: str
    vacancy_description: str
    vacancy_salary: Optional[str]
    vacancy_location: Optional[str]
    vacancy_company: Optional[str]
    match_score: float
    created_at: datetime
    retry_count: int = 0
    status: str = NotificationStatus.PENDING.value
```

### NotificationStatus

```python
class NotificationStatus(Enum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    RETRYING = "retrying"
```

## Redis Schema

The system uses the following Redis keys:

- `pending_matches` - List of pending match IDs
- `vacancy_match:{id}` - Hash storing match data
- `notification_lock:{key}` - Distributed locks
- `sent_notification:{user_id}:{vacancy_id}` - Idempotency tracking
- `notification_metrics:{metric_name}` - Counters for metrics

## Rate Limiting

The system implements multi-level rate limiting:

1. **Base Delay**: Configurable delay between messages (`NOTIFICATION_RATE_LIMIT_DELAY`)
2. **Telegram Rate Limits**: Automatic handling of `RetryAfter` errors with exponential backoff
3. **User-level Throttling**: Small delays between processing different users
4. **Batch Size Limits**: Configurable batch size to prevent message bursts

## Metrics

The system tracks the following metrics:

- `total_processed` - Total matches processed
- `total_sent` - Successfully sent notifications
- `total_failed` - Failed notifications
- `total_retries` - Retry attempts
- `telegram_rate_limits` - Telegram rate limit hits

## Error Handling

### Telegram Errors

- **Rate Limits**: Automatic retry with exponential backoff
- **API Errors**: Logged and marked as failed
- **Network Issues**: Retried according to configuration

### Redis Errors

- **Connection Issues**: Logged and retried
- **Lock Failures**: Skipped processing (will be retried in next cycle)

### Retry Logic

- Failed notifications are retried up to `max_retries` times
- Each retry increments the `retry_count`
- After `max_retries`, matches are marked as `FAILED`

## Integration with Existing Systems

### Database Integration

Replace the `get_pending_vacancy_matches` method to query your actual database:

```python
async def get_pending_vacancy_matches(self, limit: Optional[int] = None) -> List[VacancyMatch]:
    # Query your database here
    async with database.transaction():
        results = await database.fetch("""
            SELECT * FROM vacancy_matches 
            WHERE status = 'pending' 
            ORDER BY created_at ASC 
            LIMIT $1
        """, limit or self.batch_size)
        
        return [VacancyMatch(**result) for result in results]
```

### Worker Integration

Integrate with your existing worker infrastructure:

```python
# In your worker task
from shared.notifications.dispatcher import NotificationDispatcher

async def process_notifications():
    dispatcher = NotificationDispatcher(
        redis_url=settings.redis_url,
        telegram_bot_token=settings.telegram_token
    )
    await dispatcher.initialize()
    
    try:
        metrics = await dispatcher.dispatch_notifications()
        return metrics
    finally:
        await dispatcher.close()
```

## Monitoring

### Structured Logs

The system emits structured JSON logs for monitoring:

```json
{
  "event": "notification_dispatch_complete",
  "metrics": {
    "total_processed": 10,
    "total_sent": 8,
    "total_failed": 2,
    "total_retries": 0,
    "telegram_rate_limits": 0,
    "processing_time_ms": 1250.5
  },
  "timestamp": "2024-01-01T12:00:00.000Z"
}
```

### Health Checks

Monitor the system health by checking:

1. Redis connectivity
2. Telegram bot token validity
3. Processing latency
4. Success/failure rates
5. Queue depth

## Security Considerations

1. **Telegram Token**: Store securely using environment variables or secret management
2. **Redis Security**: Use Redis authentication and TLS in production
3. **Rate Limiting**: Configured to respect Telegram API limits
4. **Input Validation**: All user inputs are validated before processing

## Development

### Running Tests

```bash
# Install development dependencies
pip install -r requirements-dev.txt

# Run tests
pytest tests/
```

### Local Development

```bash
# Start Redis locally
docker run -d -p 6379:6379 redis:7-alpine

# Add sample data
python -m shared.notifications.cli add-samples

# Test dispatch (requires Telegram token)
python -m shared.notifications.cli dispatch --telegram-token your_token
```

## Troubleshooting

### Common Issues

1. **Redis Connection Failed**
   - Check Redis URL and connectivity
   - Verify Redis is running and accessible

2. **Telegram Token Invalid**
   - Verify bot token is correct
   - Check bot has necessary permissions

3. **Rate Limit Exceeded**
   - Monitor `telegram_rate_limits` metric
   - Adjust `rate_limit_delay` if needed

4. **Duplicate Notifications**
   - Check Redis lock TTL settings
   - Verify idempotency keys are being set

### Debug Mode

Enable debug logging:

```python
import logging
logging.getLogger('shared.notifications').setLevel(logging.DEBUG)
```

## License

[Add your license information here]
