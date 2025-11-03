# Filters Engine

This module implements a comprehensive filter management system for matching vacancies against user preferences and global templates.

## Overview

The filters engine consists of:

1. **Filter Manager** - CRUD operations for user filters and templates
2. **Vacancy Matcher** - Matching algorithm to evaluate vacancies against filters
3. **Templates** - Predefined filter templates for common job types
4. **Helpers** - Utility functions for bot and admin services

## Features

### Filter Management

- Create, read, update, delete user-specific filters
- Support for global filter templates
- Template-based filter creation for quick onboarding
- Filter activation/deactivation

### Filter Criteria

Filters support the following criteria:

- **Keywords** - Profession-specific keywords to search for
- **Exclude Keywords** - Keywords to exclude from matches
- **Locations** - Geographic location filtering
- **Salary Range** - Minimum and maximum salary thresholds
- **Employment Type** - full_time, part_time, contract, temporary, internship, freelance
- **Work Schedule** - regular, flexible, shift, remote
- **Work Format** - office, remote, hybrid
- **Seniority Levels** - intern, junior, middle, senior, lead, principal
- **Category Tags** - Custom tags for categorization

### Vacancy Matching

The matching engine:

1. Evaluates each processed vacancy against active filters
2. Checks all filter criteria (keywords, location, salary, etc.)
3. Calculates a match score (0-100) based on matched criteria
4. Creates `VacancyMatch` records with detailed metadata
5. Tracks which specific criteria matched for transparency

### Match Metadata

Each `VacancyMatch` includes:

- **Score** - Overall match score (0-100)
- **Matched Keywords** - List of keywords that matched
- **Matched Criteria** - Dictionary showing which criteria matched:
  - employment_type
  - work_schedule
  - work_format
  - seniority
  - salary
  - location
  - category_tags

### Default Templates

The system includes 15 predefined templates:

**IT Roles:**
- Python Developer
- Frontend Developer
- Full Stack Developer
- DevOps Engineer
- Data Scientist
- QA Engineer
- Mobile Developer
- Security Engineer
- Database Administrator
- System Architect

**Management Roles:**
- Engineering Manager
- Product Manager
- Project Manager
- CTO
- Director

## Usage

### Filter Manager

```python
from shared.db.config import get_session
from shared.filters import FilterManager
from shared.schemas.filter import FilterCreate

async def manage_filters():
    async for session in get_session():
        manager = FilterManager(session)
        
        # Create a new filter
        filter_data = FilterCreate(
            user_id=123,
            name="Python Backend Jobs",
            keywords=["python", "django", "fastapi"],
            work_formats=["remote"],
            seniority_levels=["middle", "senior"],
            min_salary=80000
        )
        new_filter = await manager.create_filter(filter_data)
        
        # Get user's filters
        filters = await manager.get_user_filters(user_id=123)
        
        # Get templates
        templates = await manager.get_templates()
        
        # Create filter from template
        filter_from_template = await manager.create_filter_from_template(
            template_id=1,
            user_id=123
        )
```

### Vacancy Matcher

```python
from shared.db.config import get_session
from shared.filters import VacancyMatcher
from shared.db.repositories.vacancy import VacancyRepository

async def process_vacancies():
    async for session in get_session():
        matcher = VacancyMatcher(session)
        vacancy_repo = VacancyRepository(session)
        
        # Get unprocessed vacancies
        vacancies = await vacancy_repo.get_all(limit=100)
        
        # Process each vacancy
        for vacancy in vacancies:
            matches = await matcher.process_vacancy(vacancy)
            print(f"Created {len(matches)} matches for vacancy {vacancy.id}")
        
        # Get unnotified matches for notification
        unnotified = await matcher.get_unnotified_matches(limit=50)
        for match in unnotified:
            # Send notification...
            await matcher.mark_as_notified(match.id)
```

### Templates

```python
from shared.db.config import get_session
from shared.filters import seed_default_templates, get_default_templates

async def setup_templates():
    async for session in get_session():
        # Seed default templates
        templates = await seed_default_templates(session)
        print(f"Created {len(templates)} templates")
        
        # Get template data
        template_data = get_default_templates()
        for template in template_data:
            print(f"Template: {template['name']}")
```

### Helper Functions for Bot Services

```python
from shared.db.config import get_session
from shared.filters import FilterHelpers

async def bot_integration():
    async for session in get_session():
        helpers = FilterHelpers(session)
        
        # Get available templates for user selection
        templates = await helpers.get_available_templates()
        
        # Get templates by category
        categorized = await helpers.get_templates_by_category()
        it_templates = categorized.get("it", [])
        
        # Assign templates during onboarding
        assigned = await helpers.assign_multiple_templates_to_user(
            template_ids=[1, 2, 3],
            user_id=123
        )
        
        # Get user's filter settings
        user_filters = await helpers.get_user_filter_settings(user_id=123)
        
        # Deactivate a filter
        success = await helpers.deactivate_user_filter(
            filter_id=5,
            user_id=123
        )
```

### Helper Functions for Admin Services

```python
from shared.db.config import get_session
from shared.filters import FilterHelpers

async def admin_operations():
    async for session in get_session():
        helpers = FilterHelpers(session)
        
        # Get all filters (admin view)
        all_filters = await helpers.get_filters_for_admin()
        
        # Get filters for specific user
        user_filters = await helpers.get_filters_for_admin(user_id=123)
        
        # Get user statistics
        stats = await helpers.get_user_statistics(user_id=123)
        print(f"User has {stats['total_filters']} filters")
        print(f"Active: {stats['active_filters']}")
```

## Auto-Assignment During Onboarding

For new user onboarding via bot:

```python
from shared.db.config import get_session
from shared.filters.templates import get_default_template_ids_for_onboarding
from shared.filters import FilterHelpers

async def onboard_user(user_id: int):
    async for session in get_session():
        # Get recommended templates for onboarding
        template_ids = await get_default_template_ids_for_onboarding(session)
        
        # Assign to user
        helpers = FilterHelpers(session)
        assigned_filters = await helpers.assign_multiple_templates_to_user(
            template_ids=template_ids,
            user_id=user_id
        )
        
        await session.commit()
        return assigned_filters
```

## Match Scoring Algorithm

The match score (0-100) is calculated based on:

- **Keywords matched**: 10 points per keyword
- **Employment type match**: 5 points
- **Work schedule match**: 5 points
- **Work format match**: 10 points
- **Seniority match**: 8 points
- **Salary match**: 15 points
- **Location match**: 12 points
- **Category tags match**: 7 points

Maximum score is capped at 100.

## Database Schema Changes

The filter engine adds the following fields to existing models:

### Filter Model
- `is_template` - Boolean flag for template filters
- `category_tags` - JSON array of category tags
- `user_id` - Made nullable to support global templates

### VacancyMatch Model
- `matched_criteria` - JSON dictionary of matched criteria details

## Integration Points

### Worker Pipeline Integration

```python
# In your worker pipeline, after parsing a vacancy:
from shared.filters import VacancyMatcher

async def process_vacancy(vacancy):
    async for session in get_session():
        matcher = VacancyMatcher(session)
        matches = await matcher.process_vacancy(vacancy)
        await session.commit()
        return matches
```

### Notification Service Integration

```python
# In your notification service:
from shared.filters import VacancyMatcher

async def send_notifications():
    async for session in get_session():
        matcher = VacancyMatcher(session)
        unnotified = await matcher.get_unnotified_matches(limit=100)
        
        for match in unnotified:
            # Send notification to user
            await send_to_user(match)
            await matcher.mark_as_notified(match.id)
        
        await session.commit()
```

## Testing

```python
import pytest
from shared.db.config import get_session
from shared.filters import FilterManager, VacancyMatcher

@pytest.mark.asyncio
async def test_filter_creation():
    async for session in get_session():
        manager = FilterManager(session)
        # Test filter creation
        # ...

@pytest.mark.asyncio
async def test_vacancy_matching():
    async for session in get_session():
        matcher = VacancyMatcher(session)
        # Test matching logic
        # ...
```
