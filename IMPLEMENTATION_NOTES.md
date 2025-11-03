# Filter Engine Implementation Notes

## Summary

This implementation provides a comprehensive filter management system for the vacancy aggregator, supporting CRUD operations for user-specific filters, global templates, and an intelligent matching engine.

## Implemented Components

### 1. Database Model Extensions

#### Filter Model (`shared/db/models.py`)
- Added `is_template` field to distinguish between user filters and global templates
- Added `category_tags` field for categorization (e.g., "it", "management", "backend")
- Made `user_id` nullable to support global templates
- Added index on `is_template` for efficient template queries

#### VacancyMatch Model (`shared/db/models.py`)
- Added `matched_criteria` field to store detailed match information
- Added index on `notified` field for efficient notification queries
- Stores which specific criteria matched (keywords, salary, location, etc.)

### 2. Schema Updates

#### Filter Schema (`shared/schemas/filter.py`)
- Updated `FilterBase` to support `category_tags` and `is_template`
- Made `user_id` optional to support templates
- Updated `FilterUpdate` schema with new fields

#### VacancyMatch Schema (`shared/schemas/vacancy_match.py`)
- Added `matched_criteria` field with Dict[str, Any] type
- Updated create and update schemas

### 3. Repository Extensions

#### FilterRepository (`shared/db/repositories/filter.py`)
- Added `get_templates()` - Get all active templates
- Added `get_template_by_id()` - Get specific template
- Added `create_from_template()` - Create user filter from template
- Updated existing methods to filter out templates from user queries

### 4. Filter Management Module (`shared/filters/`)

#### FilterManager (`shared/filters/manager.py`)
CRUD operations for filters:
- `create_filter()` - Create new filter
- `get_filter()` - Get filter by ID
- `update_filter()` - Update existing filter
- `delete_filter()` - Delete filter
- `get_user_filters()` - Get all user filters
- `get_active_user_filters()` - Get active user filters
- `activate_filter()` / `deactivate_filter()` - Toggle filter state
- `get_templates()` - Get all templates
- `create_filter_from_template()` - Create user filter from template
- `assign_templates_to_user()` - Bulk assign templates

#### VacancyMatcher (`shared/filters/matcher.py`)
Intelligent matching engine:
- Evaluates vacancies against all active filters
- Checks multiple criteria:
  - Keywords (profession-specific terms)
  - Exclude keywords (negative filtering)
  - Employment type (full-time, part-time, etc.)
  - Work schedule (regular, flexible, shift, remote)
  - Work format (office, remote, hybrid)
  - Seniority levels (intern, junior, middle, senior, lead, principal)
  - Salary range (min/max thresholds)
  - Location (geographic filtering)
  - Category tags (skill-based matching)
- Calculates match score (0-100) based on:
  - Keywords matched: 10 points each
  - Employment type: 5 points
  - Work schedule: 5 points
  - Work format: 10 points
  - Seniority: 8 points
  - Salary: 15 points
  - Location: 12 points
  - Category tags: 7 points
- Creates `VacancyMatch` records with detailed metadata
- Provides methods for notification workflow:
  - `get_unnotified_matches()` - Get matches pending notification
  - `mark_as_notified()` - Mark match as notified

#### Templates (`shared/filters/templates.py`)
Default filter templates:
- 15 predefined templates covering:
  - **IT Roles**: Python, Frontend, Full Stack, DevOps, Data Science, QA, Mobile, Security, DBA, Architect
  - **Management Roles**: Engineering Manager, Product Manager, Project Manager, CTO, Director
- `get_default_templates()` - Returns template data
- `seed_default_templates()` - Seeds templates into database (idempotent)
- `get_default_template_ids_for_onboarding()` - Returns recommended templates for new users

#### FilterHelpers (`shared/filters/helpers.py`)
Helper APIs for bot and admin services:
- **For Bot Services**:
  - `get_available_templates()` - List templates with preview
  - `get_template_details()` - Get full template details
  - `get_user_filter_settings()` - Get user's current filters
  - `assign_template_to_user()` - Assign single template
  - `assign_multiple_templates_to_user()` - Bulk assign
  - `search_templates_by_category()` - Find templates by category
  - `get_templates_by_category()` - Get all templates grouped by category
  - `deactivate_user_filter()` / `activate_user_filter()` - Toggle filters
  - `delete_user_filter()` - Delete user filter
- **For Admin Services**:
  - `get_filters_for_admin()` - Admin view of all filters
  - `get_user_statistics()` - User filter statistics
  - `validate_user_owns_filter()` - Ownership validation

### 5. Documentation

- `shared/filters/README.md` - Comprehensive documentation with usage examples
- `shared/filters/examples.py` - Runnable example code
- Updated main `README.md` with filter engine section

## Filter Criteria Coverage

| Requirement | Implementation | Field/Method |
|-------------|----------------|--------------|
| Profession keywords | ✓ | `Filter.keywords` |
| Locations | ✓ | `Filter.locations` |
| Salary thresholds | ✓ | `Filter.min_salary`, `Filter.max_salary` |
| Schedule (full-time/part-time) | ✓ | `Filter.employment_types` |
| Format (remote/on-site/hybrid) | ✓ | `Filter.work_formats` |
| Experience levels | ✓ | `Filter.seniority_levels` |
| Category tags | ✓ | `Filter.category_tags` |

## Integration Points

### Worker Pipeline
```python
from shared.filters import VacancyMatcher

async def process_vacancy(vacancy):
    async for session in get_session():
        matcher = VacancyMatcher(session)
        matches = await matcher.process_vacancy(vacancy)
        await session.commit()
```

### Bot Onboarding
```python
from shared.filters import FilterHelpers
from shared.filters.templates import get_default_template_ids_for_onboarding

async def onboard_user(user_id: int):
    async for session in get_session():
        template_ids = await get_default_template_ids_for_onboarding(session)
        helpers = FilterHelpers(session)
        filters = await helpers.assign_multiple_templates_to_user(template_ids, user_id)
        await session.commit()
```

### Notification Service
```python
from shared.filters import VacancyMatcher

async def send_notifications():
    async for session in get_session():
        matcher = VacancyMatcher(session)
        unnotified = await matcher.get_unnotified_matches(limit=100)
        for match in unnotified:
            await send_to_user(match)
            await matcher.mark_as_notified(match.id)
        await session.commit()
```

### Bot Template Selection
```python
from shared.filters import FilterHelpers

async def show_templates(user_id: int):
    async for session in get_session():
        helpers = FilterHelpers(session)
        categorized = await helpers.get_templates_by_category()
        # Show categories to user in inline keyboard
```

### Admin Dashboard
```python
from shared.filters import FilterHelpers

async def admin_view():
    async for session in get_session():
        helpers = FilterHelpers(session)
        all_filters = await helpers.get_filters_for_admin()
        # Display in admin interface
```

## Match Metadata Structure

Each `VacancyMatch` includes:

```python
{
    "vacancy_id": 123,
    "filter_id": 456,
    "score": 75,
    "matched_keywords": ["python", "django", "backend"],
    "matched_criteria": {
        "employment_type": True,
        "work_format": True,
        "seniority": True,
        "salary": True,
        "location": False,
        "category_tags": True
    },
    "notified": False
}
```

This allows:
- Transparent display of why a match occurred
- Score-based ranking of matches
- Debugging and improvement of matching logic
- User-friendly notification messages

## Default Templates

5 templates are auto-assigned during onboarding:
1. IT: Python Developer
2. IT: Frontend Developer
3. IT: Full Stack Developer
4. Management: Engineering Manager
5. Management: Director

All 15 templates are available for users to browse and assign.

## Testing Considerations

Key test scenarios:
1. Template seeding is idempotent (won't create duplicates)
2. Matching logic correctly evaluates all criteria
3. Score calculation is accurate
4. Filter activation/deactivation works
5. User can only modify their own filters
6. Templates cannot be modified by users
7. Match metadata accurately reflects matched criteria

## Performance Considerations

- Indexes added on `is_template` and `notified` fields
- Matching queries limited to active filters only
- Template queries separate from user filter queries
- Efficient batch processing of vacancies

## Future Enhancements

Potential improvements:
1. Machine learning for score weighting optimization
2. User feedback on match quality
3. A/B testing of different scoring algorithms
4. Template usage analytics
5. Dynamic template creation based on popular filters
6. Collaborative filtering recommendations
7. Advanced keyword matching (synonyms, stemming)
