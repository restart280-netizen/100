from shared.db.config import get_session
from shared.filters import FilterManager, VacancyMatcher, FilterHelpers
from shared.filters.templates import seed_default_templates, get_default_template_ids_for_onboarding
from shared.schemas.filter import FilterCreate, FilterUpdate


async def example_seed_templates():
    async for session in get_session():
        templates = await seed_default_templates(session)
        await session.commit()
        print(f"Seeded {len(templates)} templates")
        for template in templates:
            print(f"  - {template.name}")


async def example_create_user_filter():
    async for session in get_session():
        manager = FilterManager(session)
        
        filter_data = FilterCreate(
            user_id=123,
            name="Senior Python Backend",
            keywords=["python", "django", "fastapi", "postgresql"],
            work_formats=["remote", "hybrid"],
            seniority_levels=["senior", "lead"],
            min_salary=100000,
            category_tags=["it", "backend", "python"]
        )
        
        new_filter = await manager.create_filter(filter_data)
        await session.commit()
        print(f"Created filter: {new_filter.id} - {new_filter.name}")


async def example_assign_templates_to_user():
    async for session in get_session():
        manager = FilterManager(session)
        
        templates = await manager.get_templates()
        template_ids = [t.id for t in templates[:3]]
        
        assigned = await manager.assign_templates_to_user(
            user_id=123,
            template_ids=template_ids
        )
        await session.commit()
        
        print(f"Assigned {len(assigned)} templates to user 123")
        for filter_obj in assigned:
            print(f"  - {filter_obj.name}")


async def example_onboard_new_user():
    async for session in get_session():
        template_ids = await get_default_template_ids_for_onboarding(session)
        
        helpers = FilterHelpers(session)
        assigned = await helpers.assign_multiple_templates_to_user(
            template_ids=template_ids,
            user_id=456
        )
        
        await session.commit()
        print(f"Onboarded user 456 with {len(assigned)} default filters")


async def example_match_vacancy():
    async for session in get_session():
        from shared.db.repositories.vacancy import VacancyRepository
        
        vacancy_repo = VacancyRepository(session)
        matcher = VacancyMatcher(session)
        
        vacancies = await vacancy_repo.get_all(limit=10)
        
        for vacancy in vacancies:
            matches = await matcher.process_vacancy(vacancy)
            print(f"Vacancy {vacancy.id}: {len(matches)} matches")
            
            for match in matches:
                print(f"  - Filter {match.filter_id}: score={match.score}")
                print(f"    Keywords: {match.matched_keywords}")
                print(f"    Criteria: {match.matched_criteria}")
        
        await session.commit()


async def example_get_user_filters():
    async for session in get_session():
        helpers = FilterHelpers(session)
        
        filters = await helpers.get_user_filter_settings(user_id=123)
        print(f"User 123 has {len(filters)} filters")
        
        for filter_data in filters:
            print(f"  - {filter_data['name']}: {'Active' if filter_data['is_active'] else 'Inactive'}")


async def example_search_templates():
    async for session in get_session():
        helpers = FilterHelpers(session)
        
        it_templates = await helpers.search_templates_by_category("it")
        print(f"Found {len(it_templates)} IT templates")
        
        management_templates = await helpers.search_templates_by_category("management")
        print(f"Found {len(management_templates)} management templates")


async def example_update_filter():
    async for session in get_session():
        manager = FilterManager(session)
        
        update_data = FilterUpdate(
            min_salary=120000,
            work_formats=["remote"],
            is_active=True
        )
        
        updated = await manager.update_filter(filter_id=1, filter_data=update_data)
        await session.commit()
        
        if updated:
            print(f"Updated filter: {updated.id}")


async def example_process_unnotified_matches():
    async for session in get_session():
        matcher = VacancyMatcher(session)
        
        unnotified = await matcher.get_unnotified_matches(limit=50)
        print(f"Found {len(unnotified)} unnotified matches")
        
        for match in unnotified:
            print(f"Match {match.id}: Vacancy {match.vacancy_id} -> Filter {match.filter_id}")
            print(f"  Score: {match.score}")
            
            await matcher.mark_as_notified(match.id)
        
        await session.commit()
        print("Marked all as notified")


async def example_admin_view():
    async for session in get_session():
        helpers = FilterHelpers(session)
        
        all_filters = await helpers.get_filters_for_admin()
        print(f"Total filters in system: {len(all_filters)}")
        
        templates = [f for f in all_filters if f['is_template']]
        user_filters = [f for f in all_filters if not f['is_template']]
        
        print(f"Templates: {len(templates)}")
        print(f"User filters: {len(user_filters)}")


if __name__ == "__main__":
    import asyncio
    
    print("Filter Engine Examples")
    print("=" * 50)
    
    print("\n1. Seeding templates...")
    asyncio.run(example_seed_templates())
    
    print("\n2. Creating user filter...")
    asyncio.run(example_create_user_filter())
    
    print("\n3. Assigning templates to user...")
    asyncio.run(example_assign_templates_to_user())
    
    print("\n4. Onboarding new user...")
    asyncio.run(example_onboard_new_user())
    
    print("\nDone!")
