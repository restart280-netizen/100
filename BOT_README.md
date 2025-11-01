# Telegram Bot Core Implementation

This document describes the aiogram-based Telegram bot implementation for vacancy notifications.

## Features

### Core Functionality
- **User Registration**: Automatic user registration on `/start` command
- **Command Handlers**: `/start`, `/help`, `/notifications`, `/settings`, `/stats`
- **Inline Keyboards**: Quick action buttons for user interaction
- **Notification System**: Real-time vacancy matching and delivery
- **Rate Limiting**: Configurable rate limiting for commands and notifications
- **Error Handling**: Centralized error handling with user-friendly messages

### Middleware Stack
1. **DatabaseMiddleware**: Injects database sessions
2. **UserMiddleware**: User authentication and session management
3. **RateLimitMiddleware**: Command rate limiting
4. **ErrorHandlingMiddleware**: Centralized error handling

### Database Models
- **User**: Telegram user data and preferences
- **FilterTemplate**: Predefined role-based filter templates
- **VacancyMatch**: Vacancy notification records
- **UserSession**: User interaction sessions

### Notification System
- **NotificationDispatcher**: Background processing of pending notifications
- **NotificationQueue**: Redis-based queue management
- **Rate Limiting**: Per-user notification rate limiting
- **Batch Processing**: Configurable batch sizes for efficiency

## Configuration

### Environment Variables

```bash
# Service Configuration
SERVICE_NAME=telegram-bot
SERVICE_VERSION=1.0.0
LOG_LEVEL=INFO
LOG_JSON=true
METRICS_ENABLED=true
METRICS_PORT=8003

# Telegram Bot Configuration
TELEGRAM_BOT_TOKEN=your-telegram-bot-token-here
TELEGRAM_ADMIN_IDS=123456789,987654321
TELEGRAM_POLLING_TIMEOUT=30
TELEGRAM_POLLING_RETRY_DELAY=5

# Database Configuration
DATABASE_URL=sqlite:///./bot.db
DATABASE_ECHO=false

# Redis Configuration
REDIS_URL=redis://localhost:6379

# Rate Limiting Configuration
RATE_LIMIT_ENABLED=true
RATE_LIMIT_REQUESTS_PER_MINUTE=20
RATE_LIMIT_BURST_SIZE=5

# Notification Configuration
NOTIFICATION_CHECK_INTERVAL=60
MAX_NOTIFICATIONS_PER_BATCH=10
```

## Usage

### Local Development

1. **Install dependencies**:
   ```bash
   make install
   ```

2. **Run the bot locally**:
   ```bash
   make dev-bot
   ```

3. **With custom environment**:
   ```bash
   TELEGRAM_BOT_TOKEN=your-token TELEGRAM_ADMIN_IDS=123456789 python run_bot.py
   ```

### Docker Development

1. **Build and start all services**:
   ```bash
   make quick-start
   ```

2. **View bot logs**:
   ```bash
   make logs-bot
   ```

3. **Check bot health**:
   ```bash
   curl http://localhost:8002/health
   ```

## Commands

### User Commands
- `/start` - Register user and send onboarding message
- `/help` - Show available commands and features
- `/notifications` - Toggle notifications or send test notification
- `/settings` - Configure user preferences and filters
- `/stats` - View user statistics and account info

### Admin Commands (admin users only)
- All user commands are available to admins
- Admin status is determined by `TELEGRAM_ADMIN_IDS` configuration

## Notification Flow

1. **Vacancy Match Creation**: External system creates vacancy matches via `NotificationDispatcher.add_vacancy_match()`
2. **Queue Processing**: Background dispatcher processes pending notifications
3. **Rate Limiting**: Per-user rate limiting prevents spam
4. **Message Formatting**: Vacancy details formatted with MarkdownV2
5. **Delivery**: Sent via Telegram API with inline keyboards
6. **Status Tracking**: Delivery status tracked in database

## Error Handling

### Command Errors
- User-friendly error messages
- Detailed logging for debugging
- Graceful degradation

### Notification Errors
- Retry mechanism with exponential backoff
- Failed notification tracking
- Automatic cleanup of old failed notifications

### Database Errors
- Connection pooling and retry logic
- Transaction rollback on errors
- Health check integration

## Monitoring

### Health Endpoints
- `/health` - Overall service health
- `/health/services` - Individual service health
- `/stats` - Bot statistics and metrics

### Metrics
- Command execution counts
- Notification delivery rates
- Error rates by type
- User activity metrics

### Logging
- Structured JSON logging
- Contextual information (user_id, command, etc.)
- Error stack traces
- Performance metrics

## Security

### Rate Limiting
- Command rate limiting: 20 requests/minute, burst of 5
- Notification rate limiting: 5 notifications/hour per user
- Redis-based distributed rate limiting

### Input Validation
- Pydantic models for configuration validation
- SQL injection prevention via SQLAlchemy
- Sanitization of user input

### Access Control
- Admin-only commands via user ID verification
- User authentication via Telegram user ID
- Session-based interaction tracking

## Testing

### Unit Tests
```bash
python -m pytest tests/test_bot/ -v
```

### Integration Tests
```bash
python -m pytest tests/test_integration/ -v
```

### Bot Testing
Use Telegram Bot API test environment or create a test bot token for development.

## Deployment

### Production Considerations
- Use PostgreSQL instead of SQLite for production
- Configure Redis with persistence
- Set up proper SSL/TLS for Redis connections
- Configure monitoring and alerting
- Use environment-specific configuration files

### Docker Deployment
```bash
# Build and deploy
docker-compose up -d bot

# Scale bot instances
docker-compose up -d --scale bot=3
```

## Troubleshooting

### Common Issues

1. **Bot token invalid**:
   - Verify `TELEGRAM_BOT_TOKEN` is correct
   - Check bot is not disabled by Telegram

2. **Database connection errors**:
   - Verify database URL is correct
   - Check database server is running
   - Verify database permissions

3. **Redis connection errors**:
   - Verify Redis URL is correct
   - Check Redis server is running
   - Verify network connectivity

4. **Rate limiting issues**:
   - Check rate limit configuration
   - Monitor Redis for rate limit keys
   - Adjust limits if too restrictive

### Debug Mode
Enable debug logging:
```bash
LOG_LEVEL=DEBUG LOG_JSON=false make dev-bot
```

## Contributing

### Code Style
- Follow PEP 8
- Use type hints
- Add docstrings for all functions
- Write tests for new features

### Adding New Commands
1. Add command handler in `services/bot/handlers.py`
2. Update help text
3. Add tests
4. Update documentation

### Adding New Middleware
1. Create middleware class in `services/bot/middleware.py`
2. Add to middleware stack in `services/bot/main.py`
3. Add tests
4. Update documentation