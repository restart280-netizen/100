# Telegram Bot Webhook Service with FastAPI RAG Integration

A comprehensive Telegram bot implementation using aiogram 3.x and FastAPI that processes updates via webhooks with RAG (Retrieval-Augmented Generation) capabilities.

## Features

- **aiogram-based Telegram bot** with webhook support
- **FastAPI service** for handling webhook updates and RAG endpoints
- **RAG Integration** with query processing and document ingestion
- **Health Endpoints**: `/health`, `/health/ready`, `/health/live`
- **Structured Logging** with loguru
- **Rate limiting** to prevent abuse
- **Input sanitization** for security
- **/start command** handler
- **Fallback message** handler for unsupported commands
- **Docker Compose** setup for easy deployment
- **Comprehensive tests** with mocks

## Project Structure

```
.
├── app/
│   ├── __init__.py
│   ├── config.py              # Shared configuration settings
│   ├── main.py                # FastAPI application
│   └── bot/
│       ├── __init__.py
│       ├── handlers.py        # Bot command handlers
│       ├── middleware.py      # Rate limiting & sanitization
│       └── worker.py          # Webhook setup script
├── src/
│   └── app/
│       ├── __init__.py
│       ├── main.py              # FastAPI app initialization
│       ├── config.py            # Settings management
│       ├── logging_config.py    # Logging setup
│       └── routers/
│           ├── health.py        # Health endpoints
│           ├── chat.py          # Chat orchestration (placeholder)
│           ├── rag.py           # RAG endpoints (placeholder)
│           ├── ingestion.py     # Ingestion endpoints (placeholder)
│           └── metrics.py       # Metrics endpoints (placeholder)
├── tests/
│   ├── __init__.py
│   ├── test_bot_handlers.py  # Handler tests
│   ├── test_middleware.py    # Middleware tests
│   ├── test_webhook.py       # Webhook endpoint tests
│   ├── test_health.py
│   └── test_settings.py
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
├── pyproject.toml
├── .env.example
└── README.md
```

## Prerequisites

- Python 3.11+
- Poetry for dependency management (for src/ structure)
- Docker and Docker Compose (optional)

## Configuration

### Environment Variables

Copy `.env.example` to `.env` and configure the following variables:

```bash
# Application Configuration
APP_NAME=FastAPI Service
APP_VERSION=0.1.0
ENVIRONMENT=development

# Server Configuration
HOST=0.0.0.0
PORT=8000
DEBUG=false

# Logging Configuration
LOG_LEVEL=INFO

# CORS Configuration (comma-separated list)
CORS_ORIGINS=*

# API Configuration
API_V1_PREFIX=/api/v1

# Telegram Bot Configuration
BOT_TOKEN=your_bot_token_here          # Get from @BotFather
WEBHOOK_URL=https://your-domain.com/webhook
WEBHOOK_SECRET=your_webhook_secret_here  # Random string for security

# Rate Limiting
RATE_LIMIT_REQUESTS=10
RATE_LIMIT_PERIOD=60
```

### Getting a Bot Token

1. Open Telegram and search for [@BotFather](https://t.me/botfather)
2. Send `/newbot` command
3. Follow the instructions to create your bot
4. Copy the token provided by BotFather

## Installation

### Local Development

1. **Install dependencies:**

```bash
pip install -r requirements.txt
```

Or using Poetry (for src/ structure):
```bash
poetry install
poetry shell
```

2. **Create and configure `.env` file:**

```bash
cp .env.example .env
# Edit .env with your configuration
```

3. **Run the FastAPI service:**

```bash
uvicorn app.main:app --reload
```

Or using Poetry:
```bash
poetry run uvicorn app.main:app --reload
```

4. **Set up the webhook (in another terminal):**

```bash
python -m app.bot.worker
```

### Docker Deployment

1. **Create `.env` file:**

```bash
cp .env.example .env
# Edit .env with your configuration
```

2. **Start services:**

```bash
docker-compose up -d
```

3. **Check logs:**

```bash
docker-compose logs -f
```

4. **Stop services:**

```bash
docker-compose down
```

## API Endpoints

### Health Endpoints

- `GET /health` - General health check
- `GET /health/ready` - Readiness probe (Kubernetes)
- `GET /health/live` - Liveness probe (Kubernetes)

### API v1 Endpoints (Placeholders)

- `POST /api/v1/chat` - Chat orchestration
- `POST /api/v1/rag/query` - RAG query
- `POST /api/v1/ingestion` - Data ingestion
- `GET /api/v1/metrics` - Metrics

### `POST /webhook`

Receives updates from Telegram.

**Headers:**
- `X-Telegram-Bot-Api-Secret-Token`: Webhook secret for authentication

**Request Body:**
Telegram Update object (JSON)

**Response:**
```json
{
  "status": "ok"
}
```

## Bot Commands

- `/start` - Welcome message
- Any other message - Fallback response

## Testing

Run the test suite:

```bash
pytest
```

Run tests with coverage:
```bash
pytest --cov=app tests/
```

Run specific test file:
```bash
pytest tests/test_bot_handlers.py -v
```

Run E2E tests:
```bash
pytest -m e2e
```

Run smoke tests (subset for CI):
```bash
pytest -m smoke
```

## Webhook Configuration Steps

### 1. Deploy the FastAPI Service

Make sure your FastAPI service is accessible from the internet. You'll need:

- A domain or public IP
- HTTPS enabled (Telegram requires HTTPS for webhooks)
- Port 8000 accessible (or configure a reverse proxy)

### 2. Configure Environment Variables

Set the `WEBHOOK_URL` in your `.env` file:

```
WEBHOOK_URL=https://your-domain.com/webhook
```

### 3. Set the Webhook

#### Using the bot-worker service:

```bash
python -m app.bot.worker
```

#### Or manually via Docker:

```bash
docker-compose run bot-worker
```

#### To remove the webhook:

```bash
python -m app.bot.worker remove
```

### 4. Verify Webhook Setup

Check the webhook status:

```bash
curl -X GET "https://api.telegram.org/bot<YOUR_BOT_TOKEN>/getWebhookInfo"
```

## Local Testing

For local testing without a public domain, you can use ngrok or similar tunneling services:

1. **Install ngrok:**

```bash
# Download from https://ngrok.com/
```

2. **Start ngrok:**

```bash
ngrok http 8000
```

3. **Update `.env` with ngrok URL:**

```
WEBHOOK_URL=https://your-ngrok-url.ngrok.io/webhook
```

4. **Set up webhook:**

```bash
python -m app.bot.worker
```

### Simulating Telegram Updates Locally

You can send a simulated update directly to the webhook endpoint:

```bash
curl -X POST http://localhost:8000/webhook \
  -H "Content-Type: application/json" \
  -H "X-Telegram-Bot-Api-Secret-Token: test_secret" \
  -d '{
    "update_id": 123456,
    "message": {
      "message_id": 1,
      "date": 1234567890,
      "chat": {
        "id": 12345,
        "type": "private"
      },
      "from": {
        "id": 12345,
        "first_name": "Test",
        "is_bot": false
      },
      "text": "/start"
    }
  }'
```

Or use the provided script:

```bash
python simulate_telegram_update.py "/start"
```

## Security Features

### Input Sanitization

All incoming messages are sanitized to prevent XSS and injection attacks. The `InputSanitizationMiddleware` escapes HTML entities in user input.

### Rate Limiting

The `RateLimitMiddleware` prevents abuse by limiting the number of requests per user:
- Default: 10 requests per 60 seconds
- Configurable via environment variables

### Webhook Secret

All webhook requests must include the correct secret token in the `X-Telegram-Bot-Api-Secret-Token` header.

## Development

### Adding New Commands

1. Add handler in `app/bot/handlers.py`:

```python
@router.message(Command("mycommand"))
async def my_command_handler(message: Message):
    await message.answer("My response")
```

2. Add tests in `tests/test_bot_handlers.py`

### Adding New Middleware

1. Create middleware in `app/bot/middleware.py`
2. Register in `app/bot/handlers.py` in the `register_handlers` function

### Adding New API Endpoints

1. Create router in `src/app/routers/`
2. Register in `src/app/main.py`

## CI/CD Integration

### E2E Tests

E2E tests are marked with `@pytest.mark.e2e` and cover:
- Complete Telegram conversation flows
- RAG integration workflows
- Feedback loop functionality
- Compliance messaging

### Smoke Tests

Smoke tests are marked with `@pytest.mark.smoke` and include:
- Core health endpoints
- Basic bot functionality
- Critical API endpoints

### CI Configuration

The CI workflow runs:
- All unit tests on every PR
- Smoke tests on every PR
- Full E2E tests on nightly runs

## License

MIT