# Job Matching Bot

A Telegram bot for managing job search filters with inline keyboards, pagination, and localization support (EN/RU).

## Features

- `/settings` command with inline keyboard interface
- Filter management:
  - Profession categories
  - Locations (with search and custom input)
  - Salary floor (minimum salary)
  - Employment types (Full-time, Part-time, Contract, etc.)
  - Work formats (On-site, Hybrid, Remote)
  - Experience levels (Entry, Junior, Mid, Senior, Lead)
- Pagination for long lists
- Localization support (English and Russian)
- Admin restrictions (optional)
- Transactional filter updates
- Automatic match reprocessing on filter changes

## Requirements

- Python 3.11+
- PostgreSQL 14+
- Redis 6+

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Set up environment variables (copy `.env.example` to `.env` and fill in):
   ```
   BOT_TOKEN=your_telegram_bot_token
   DATABASE_URL=postgresql+asyncpg://user:pass@localhost/dbname
   REDIS_URL=redis://localhost:6379/0
   ADMIN_USER_IDS=123456789  # comma-separated list of admin Telegram IDs (optional)
   ```

3. Run database migrations:
   ```bash
   alembic upgrade head
   ```

4. Start the bot:
   ```bash
   python bot.py
   ```

## Architecture

- `app/` - Core application (config, database, models)
- `services/bot/` - Bot handlers, keyboards, and utilities
  - `handlers/settings.py` - Main settings command and callback handlers
  - `keyboards/settings.py` - Inline keyboard builders
  - `states/settings.py` - FSM states for multi-step flows
  - `utils/` - Helper functions (permissions, i18n, user management)
- `services/matching/` - Match reprocessing logic
- `localization/` - i18n strings (EN/RU)
- `alembic/` - Database migrations

## Usage

1. Start a chat with your bot
2. Send `/settings` command
3. Use inline buttons to navigate and adjust filters
4. Changes are saved immediately and trigger match reprocessing

## Admin Restrictions

To restrict settings access to admins only:

1. Set `BOT_SETTINGS_ADMIN_ONLY=true` in `.env`
2. Add admin Telegram IDs to `ADMIN_USER_IDS` (comma-separated)

## Database Migrations

Generate a new migration:
```bash
alembic revision --autogenerate -m "description"
```

Apply migrations:
```bash
alembic upgrade head
```

Rollback:
```bash
alembic downgrade -1
```

## Development

The bot uses:
- **aiogram 3.x** for Telegram Bot API
- **SQLAlchemy 2.x** with async support
- **Redis** for FSM storage and task queue
- **Alembic** for database migrations
- **Pydantic** for configuration management
