# Bot Settings Implementation

This document describes the implementation of the `/settings` command flow with inline keyboards for managing job search filters.

## Features Implemented

### 1. Settings Menu (`/settings` command)
- Main settings menu with inline keyboard buttons
- Options for all filter types:
  - 👨‍💻 Profession Categories
  - 📍 Locations
  - 💰 Salary Floor
  - 📄 Employment Type
  - 🏠 Work Format
  - 📊 Experience Level
- Close button to dismiss the menu

### 2. Filter Management

#### Profession Categories
- Toggle selection from predefined list
- Pagination support (5 items per page)
- Multi-selection enabled
- Instant save on toggle

#### Locations
- Toggle selection from predefined list
- **Pagination** for long lists (5 items per page)
- **Search functionality** - filter locations by query
- **Custom input** - add locations not in the predefined list
- Custom locations are preserved and shown alongside predefined ones
- Multi-selection enabled

#### Salary Floor
- Free-text numeric input
- Validation for positive integers
- Shows current value before input
- Back button to cancel

#### Employment Types
- Toggle selection: Full-time, Part-time, Contract, Internship, Temporary
- Multi-selection enabled
- Simple toggle keyboard (no pagination needed)

#### Work Formats
- Toggle selection: On-site, Hybrid, Remote
- Multi-selection enabled
- Simple toggle keyboard

#### Experience Levels
- Toggle selection: Entry, Junior, Mid, Senior, Lead
- Multi-selection enabled
- Simple toggle keyboard

### 3. Transactional Updates
- All filter updates use SQLAlchemy transactions
- Changes are committed immediately
- Rollback on errors
- Session management with async context managers

### 4. Match Reprocessing
- Triggers on every filter change
- Queues user ID to Redis list (`matching:reprocess`)
- Worker process consumes from queue
- Decoupled architecture allows scaling

### 5. Localization (i18n)
- Full EN/RU support
- Localized button labels
- Localized messages
- User language detected from Telegram profile
- Stored in user record for persistence
- Locale files in Fluent format

### 6. Admin Restrictions
- Optional restriction via environment variables
- `BOT_SETTINGS_ADMIN_ONLY=true` to enable
- `ADMIN_USER_IDS` comma-separated list
- Permission checks on all handlers
- Denied users see toast message

### 7. User Experience
- Toast notifications on save ("✅ Saved!")
- Visual indicators (✅ for selected, ➕ for unselected)
- Pagination controls (⬅️ Previous, ➡️ Next)
- 🔙 Back button on all sub-menus
- State management for multi-step flows
- Callback query answering to prevent timeout

## Architecture

### Database Models

**User Model** (`app/models/user.py`):
```python
class User(TimestampMixin, Base):
    telegram_id: int (unique, indexed)
    username: str (optional)
    language_code: str (default="en")
    is_admin: bool (default=False)
    filter: relationship to Filter (one-to-one)
```

**Filter Model** (`app/models/filter.py`):
```python
class Filter(TimestampMixin, Base):
    user_id: int (foreign key to users)
    profession_categories: List[str] (ARRAY)
    locations: List[str] (ARRAY)
    salary_floor: int (nullable)
    employment_types: List[str] (ARRAY)
    work_formats: List[str] (ARRAY)
    experience_levels: List[str] (ARRAY)
```

### Handlers Structure

**Main Handler** (`services/bot/handlers/settings.py`):
- `cmd_settings` - Entry point for `/settings` command
- `settings_menu_callback` - Return to main menu
- `settings_close_callback` - Close settings
- `settings_categories_callback` - Profession categories handler
- `settings_locations_callback` - Locations handler (with pagination)
- `settings_salary_callback` - Salary input handler
- `settings_employment_callback` - Employment types handler
- `settings_work_format_callback` - Work formats handler
- `settings_experience_callback` - Experience levels handler
- `process_location_search` - Search locations by text
- `process_custom_location` - Add custom location
- `process_salary_input` - Validate and save salary

### Keyboard Builders

**Settings Keyboards** (`services/bot/keyboards/settings.py`):
- `build_settings_menu_keyboard` - Main menu
- `build_paginated_keyboard` - For long lists with pagination
- `build_toggle_keyboard` - For simple multi-select
- `build_close_keyboard` - Simple close button

### FSM States

**Settings States** (`services/bot/states/settings.py`):
- `waiting_for_salary_input` - User entering salary
- `waiting_for_location_search` - User entering search query
- `waiting_for_custom_location` - User entering custom location

### Callback Data Format

Callback data uses colon-separated format:
- `settings:menu` - Return to main menu
- `settings:close` - Close settings
- `settings:categories:page=1` - Show categories page 1
- `settings:categories:toggle:Design:1` - Toggle Design, page 1
- `settings:locations:page:2` - Show locations page 2
- `settings:locations:search:1` - Search locations, return to page 1
- `settings:locations:custom:1` - Custom location, return to page 1
- `settings:salary` - Show salary input
- `settings:employment:toggle:Full-time` - Toggle Full-time

## Usage Flow Examples

### Example 1: Selecting Profession Categories
1. User sends `/settings`
2. Bot shows main menu
3. User clicks "👨‍💻 Profession Categories"
4. Bot shows paginated list (page 1)
5. User clicks "✅ Software Engineering" (to deselect)
6. Bot saves change, shows toast "✅ Saved!"
7. Bot updates keyboard to show "➕ Software Engineering"
8. Triggers match reprocessing in background

### Example 2: Adding Custom Location
1. User clicks "📍 Locations"
2. Bot shows paginated list
3. User clicks "✏️ Enter Custom"
4. Bot prompts for text input
5. User types "Austin"
6. Bot saves "Austin", shows toast "✅ Location 'Austin' added!"
7. Bot shows locations list including "Austin"
8. Triggers match reprocessing

### Example 3: Setting Salary Floor
1. User clicks "💰 Salary Floor"
2. Bot shows current salary: 0
3. User types "100000"
4. Bot validates and saves
5. Bot shows "✅ Salary floor updated to: 100000"
6. Bot returns to main menu
7. Triggers match reprocessing

## Configuration

### Environment Variables
```bash
BOT_TOKEN=your_telegram_bot_token
DATABASE_URL=postgresql+asyncpg://user:pass@localhost/db
REDIS_URL=redis://localhost:6379/0
ADMIN_USER_IDS=123456789,987654321  # comma-separated
BOT_SETTINGS_ADMIN_ONLY=false  # true to restrict
DEFAULT_LOCALE=en
TASK_QUEUE_NAME=matching:reprocess
```

### Redis Queue
- Queue name: `matching:reprocess` (configurable)
- Format: User telegram_id as string
- Worker: `services/matching/worker.py`
- Blocking pop with 5s timeout

## Testing

Run the test script to validate keyboard builders:
```bash
python test_settings.py
```

## Deployment

1. Install dependencies: `pip install -r requirements.txt`
2. Set up environment: `cp .env.example .env` and edit
3. Run migrations: `alembic upgrade head`
4. Start bot: `python bot.py`
5. Start worker (separate process): `python -m services.matching.worker`

## Extension Points

### Adding New Filters
1. Add column to `Filter` model
2. Create migration: `alembic revision --autogenerate -m "add_new_filter"`
3. Add constant in `services/bot/constants.py`
4. Add handler in `services/bot/handlers/settings.py`
5. Add button in `build_settings_menu_keyboard`
6. Add localized strings to `LOCALES` dict

### Custom Validation
Add validation logic in the respective message handler:
```python
@settings_router.message(StateFilter(SettingsState.waiting_for_input))
async def process_input(message: Message, state: FSMContext) -> None:
    value = message.text.strip()
    if not is_valid(value):
        await message.answer("Invalid input!")
        return
    # Save value...
```

### External Data Sources
Replace constants with database queries:
```python
from services.data import get_locations
locations = await get_locations(session)
keyboard = build_paginated_keyboard(values=locations, ...)
```

## Performance Considerations

- Pagination prevents large callback data payloads
- Redis for FSM state (fast, distributed)
- Async database operations (non-blocking)
- Decoupled match reprocessing (non-blocking)
- Connection pooling (SQLAlchemy async engine)
- Indexed telegram_id lookups

## Security

- User input validation (salary must be positive int)
- SQL injection prevention (SQLAlchemy ORM)
- Admin restrictions (environment-based)
- No sensitive data in callback data
- Transactional updates (ACID guarantees)
