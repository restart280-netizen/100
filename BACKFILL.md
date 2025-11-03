# Channel Backfill System

This document describes the channel message backfill system, which fetches historical messages from monitored channels to ensure comprehensive data coverage.

## Overview

The backfill system provides:
- **Checkpoint-based recovery**: Tracks the last processed message per channel to enable safe restarts
- **Rate limiting**: Respects API rate limits for both message fetching and channel processing
- **Idempotent inserts**: Uses database unique constraints to prevent duplicate message storage
- **Gap detection**: Re-fetches a window around the last checkpoint to detect and fill gaps
- **Failure tracking**: Monitors consecutive failures and logs warnings
- **Configurable scheduling**: Supports on-startup and periodic backfills
- **Progress metrics**: Exposes per-channel backfill metrics and statistics

## Architecture

### Components

1. **ChannelState Model** (`shared/db/models.py`)
   - Persists checkpoint information per channel
   - Tracks last message ID, timestamp, backfill depth, and failure counts
   - One-to-one relationship with Channel

2. **BackfillService** (`services/ingest/backfill.py`)
   - Core backfill orchestration logic
   - Manages concurrent channel processing with semaphores
   - Implements checkpoint updates and error recovery
   - Integrates with rate limiters and metrics

3. **RateLimiter** (`services/ingest/rate_limiter.py`)
   - Token bucket algorithm for rate limiting
   - Supports both message-level and channel-level limits
   - Async-safe with locks

4. **BackfillMetrics** (`services/ingest/metrics.py`)
   - In-memory metrics tracking
   - Records success/error counts and message volumes
   - Provides per-channel and aggregate statistics

5. **BackfillConfig** (`shared/config/backfill.py`)
   - Environment-based configuration
   - Validates settings with Pydantic
   - Supports runtime configuration

### Database Schema

#### ChannelState Table

```sql
CREATE TABLE channel_states (
    id BIGSERIAL PRIMARY KEY,
    channel_id BIGINT NOT NULL UNIQUE REFERENCES channels(id) ON DELETE CASCADE,
    last_message_id BIGINT,
    last_message_timestamp TIMESTAMP,
    last_backfill_run TIMESTAMP,
    backfill_depth INTEGER NOT NULL DEFAULT 100,
    backfill_failure_count INTEGER NOT NULL DEFAULT 0,
    last_backfill_error TEXT,
    total_messages_backfilled BIGINT NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX ix_channel_states_channel_id ON channel_states(channel_id);
CREATE INDEX ix_channel_states_last_backfill_run ON channel_states(last_backfill_run);
```

## Configuration

All configuration is done via environment variables. See `.env.example` for defaults.

### Environment Variables

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `BACKFILL_ENABLED` | bool | `true` | Enable/disable backfill functionality |
| `BACKFILL_DEPTH` | int | `100` | Number of historical messages to fetch per channel |
| `BACKFILL_CONCURRENCY` | int | `5` | Number of channels to backfill concurrently |
| `BACKFILL_RATE_LIMIT_MESSAGES_PER_SECOND` | float | `10.0` | Message fetch rate limit |
| `BACKFILL_RATE_LIMIT_CHANNELS_PER_MINUTE` | int | `20` | Channel processing rate limit |
| `BACKFILL_ON_STARTUP` | bool | `true` | Run backfill on service startup |
| `BACKFILL_INTERVAL_SECONDS` | int | `3600` | Interval between scheduled backfills (None to disable) |
| `BACKFILL_MAX_RETRY_ATTEMPTS` | int | `3` | Maximum retry attempts for failed backfills |
| `BACKFILL_FAILURE_THRESHOLD` | int | `5` | Consecutive failures before warning |
| `BACKFILL_CHECKPOINT_BATCH_SIZE` | int | `50` | Messages to process before checkpoint update |
| `BACKFILL_GAP_DETECTION_WINDOW` | int | `10` | Messages to re-fetch around last checkpoint |

## Usage

### Basic Usage

```python
from sqlalchemy.ext.asyncio import AsyncSession
from services.ingest.backfill import BackfillService
from services.ingest.message_fetcher import MockMessageFetcher
from shared.config.backfill import BackfillConfig

# Initialize service
config = BackfillConfig.from_env()
fetcher = MockMessageFetcher()  # Replace with real implementation
service = BackfillService(session, fetcher, config)

# Backfill all monitored channels
await service.backfill_all_channels()

# Backfill specific channel
channel = await channel_repo.get(channel_id)
await service.backfill_channel(channel)

# Resume from checkpoint
await service.resume_from_checkpoint(channel_id)

# Run scheduled backfill loop
await service.run_scheduled_backfill()
```

### Message Fetcher Implementation

You need to implement the `MessageFetcher` protocol for your specific messaging platform:

```python
from typing import List, Optional

class TelegramMessageFetcher:
    async def fetch_messages(
        self, channel_id: int, limit: int, offset_id: Optional[int] = None
    ) -> List[dict]:
        # Implement fetching logic for Telegram API
        # Return list of message dictionaries with:
        # - message_id: int
        # - text: str
        # - timestamp: str (ISO format) or datetime
        # - other fields as needed
        pass
```

### Startup Integration

```python
import asyncio
from shared.db.config import get_session

async def startup():
    async with get_session() as session:
        config = BackfillConfig.from_env()
        
        if config.backfill_on_startup:
            fetcher = YourMessageFetcher()
            service = BackfillService(session, fetcher, config)
            await service.backfill_all_channels()
        
        if config.backfill_interval_seconds:
            # Run scheduled backfill in background
            asyncio.create_task(service.run_scheduled_backfill())
```

## Features

### Checkpoint Management

The system maintains checkpoints for each channel:
- **Last Message ID**: Tracks the highest message ID processed
- **Last Message Timestamp**: Records when the last message was sent
- **Batch Updates**: Checkpoints are updated every N messages (configurable)
- **Atomic Updates**: Uses database transactions for consistency

### Gap Detection and Recovery

To handle service restarts and potential message gaps:
1. On restart, the system fetches from `last_message_id - gap_window`
2. Duplicate messages are rejected via unique constraint
3. New messages fill gaps in the historical record

### Rate Limiting

Two-tier rate limiting:
1. **Message Rate Limit**: Controls API request rate (messages/second)
2. **Channel Rate Limit**: Spreads channel processing over time (channels/minute)

Both use token bucket algorithm for smooth rate control.

### Idempotent Inserts

The `RawMessage` model has a unique constraint on `(channel_id, message_id)`:
- Duplicate inserts are automatically rejected
- No data corruption from repeated backfills
- Safe for retry logic

### Failure Handling

- **Automatic Retries**: Failed backfills are retried up to max attempts
- **Failure Counter**: Tracks consecutive failures per channel
- **Warning Threshold**: Logs warnings when failures exceed threshold
- **Error Recording**: Last error message is persisted for debugging

### Metrics and Monitoring

Track backfill progress with built-in metrics:
```python
metrics = service.metrics

# Get channel-specific metrics
channel_metrics = metrics.get_channel_metrics(channel_id)
# Returns: success_count, error_count, messages_backfilled, last_backfill_time, last_error

# Get aggregate metrics
all_metrics = metrics.get_all_metrics()
# Returns: total_channels, total_successes, total_errors, total_messages_backfilled, channels
```

## Monitoring and Observability

### Logging

The service logs:
- INFO: Backfill start/completion, progress updates
- WARNING: Channels exceeding failure threshold
- ERROR: Backfill failures with stack traces
- DEBUG: Duplicate message skips

### Metrics

Monitor these key metrics:
- Backfill success/error rate per channel
- Total messages backfilled
- Last backfill time per channel
- Consecutive failure counts

### Health Checks

Check backfill health by:
1. Querying `channel_states` table for recent `last_backfill_run`
2. Monitoring `backfill_failure_count` for high values
3. Checking service metrics for error rates

## Performance Considerations

### Concurrency

- Default concurrency: 5 channels
- Increase for faster backfills (up to 50)
- Consider database connection pool size
- Balance against rate limits

### Rate Limits

- Message rate: 10/second (36,000/hour)
- Channel rate: 20/minute (1,200/hour)
- Adjust based on your API limits
- Use burst capacity for short spikes

### Checkpoint Frequency

- Default batch size: 50 messages
- Larger batches = better performance, longer replay on crash
- Smaller batches = more DB writes, faster recovery

### Database Impact

- Bulk inserts use batch commits
- Indexes on message_id and channel_id for fast lookups
- Consider partitioning for very large tables

## Troubleshooting

### Backfill Not Running

1. Check `BACKFILL_ENABLED=true`
2. Verify channels are marked as `is_monitored=true`
3. Check service logs for errors
4. Ensure database connectivity

### High Failure Counts

1. Check `last_backfill_error` in `channel_states`
2. Verify message fetcher implementation
3. Check rate limit settings
4. Review API credentials/permissions

### Duplicate Messages

- Should not occur due to unique constraint
- If happening, check message_id extraction logic
- Verify database constraint exists

### Gaps in Message History

1. Increase `BACKFILL_GAP_DETECTION_WINDOW`
2. Manually trigger backfill with lower offset_id
3. Check for API limitations (some platforms limit history access)

### Performance Issues

1. Reduce `BACKFILL_CONCURRENCY`
2. Increase rate limits if API allows
3. Optimize message fetcher implementation
4. Consider database indexing

## Migration Guide

To enable backfill on existing systems:

1. **Run Database Migration**
   ```sql
   -- Create channel_states table (see schema above)
   -- Or use your migration tool
   ```

2. **Update Configuration**
   ```bash
   # Add to .env
   BACKFILL_ENABLED=true
   BACKFILL_DEPTH=100
   # ... other settings
   ```

3. **Initialize Channel States**
   ```python
   # Create initial states for existing channels
   for channel in await channel_repo.get_monitored_channels():
       await state_repo.create_or_update(
           channel_id=channel.id,
           backfill_depth=100,
       )
   ```

4. **Start Backfill**
   ```python
   await service.backfill_all_channels()
   ```

## Best Practices

1. **Start Small**: Begin with low concurrency and rate limits
2. **Monitor First**: Watch metrics before increasing limits
3. **Test Fetcher**: Verify message fetcher with single channel
4. **Gradual Rollout**: Enable for subset of channels initially
5. **Set Alerts**: Monitor failure counts and error rates
6. **Regular Cleanup**: Archive old messages if needed
7. **Backup Data**: Before first backfill run
8. **Document Limits**: Know your API rate limits
9. **Schedule Wisely**: Run backfills during off-peak hours
10. **Review Logs**: Check for patterns in failures

## Future Enhancements

Potential improvements:
- Priority-based backfill (VIP channels first)
- Adaptive rate limiting based on API responses
- Incremental backfill (only new messages)
- Multi-region support for distributed backfills
- Prometheus metrics export
- GraphQL API for metrics querying
- Automated gap detection and repair
- Backfill scheduling per channel type
