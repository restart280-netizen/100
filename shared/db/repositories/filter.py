from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from shared.db.models import Filter
from shared.db.repositories.base import BaseRepository


class FilterRepository(BaseRepository[Filter]):
    def __init__(self, session: AsyncSession):
        super().__init__(Filter, session)

    async def get_by_user_id(self, user_id: int, skip: int = 0, limit: int = 100) -> list[Filter]:
        result = await self.session.execute(
            select(Filter)
            .where(Filter.user_id == user_id, Filter.is_template == False)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_active_by_user_id(self, user_id: int, skip: int = 0, limit: int = 100) -> list[Filter]:
        result = await self.session.execute(
            select(Filter)
            .where(Filter.user_id == user_id, Filter.is_active == True, Filter.is_template == False)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_channel_id(self, channel_id: int, skip: int = 0, limit: int = 100) -> list[Filter]:
        result = await self.session.execute(
            select(Filter)
            .where(Filter.channel_id == channel_id, Filter.is_template == False)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_active_filters(self, skip: int = 0, limit: int = 100) -> list[Filter]:
        result = await self.session.execute(
            select(Filter)
            .where(Filter.is_active == True, Filter.is_template == False)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_templates(self, skip: int = 0, limit: int = 100) -> list[Filter]:
        result = await self.session.execute(
            select(Filter)
            .where(Filter.is_template == True, Filter.is_active == True)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_template_by_id(self, template_id: int) -> Optional[Filter]:
        result = await self.session.execute(
            select(Filter)
            .where(Filter.id == template_id, Filter.is_template == True)
        )
        return result.scalars().first()

    async def create_from_template(self, template_id: int, user_id: int) -> Optional[Filter]:
        template = await self.get_template_by_id(template_id)
        if not template:
            return None
        
        new_filter = Filter(
            user_id=user_id,
            channel_id=template.channel_id,
            name=template.name,
            keywords=template.keywords,
            employment_types=template.employment_types,
            work_schedules=template.work_schedules,
            work_formats=template.work_formats,
            seniority_levels=template.seniority_levels,
            min_salary=template.min_salary,
            max_salary=template.max_salary,
            locations=template.locations,
            exclude_keywords=template.exclude_keywords,
            category_tags=template.category_tags,
            is_template=False,
            is_active=True
        )
        return await self.create(new_filter)

    async def deactivate(self, id: int) -> Optional[Filter]:
        return await self.update_by_id(id, {"is_active": False})

    async def activate(self, id: int) -> Optional[Filter]:
        return await self.update_by_id(id, {"is_active": True})
