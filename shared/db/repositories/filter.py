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
            .where(Filter.user_id == user_id)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_active_by_user_id(self, user_id: int, skip: int = 0, limit: int = 100) -> list[Filter]:
        result = await self.session.execute(
            select(Filter)
            .where(Filter.user_id == user_id, Filter.is_active == True)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_channel_id(self, channel_id: int, skip: int = 0, limit: int = 100) -> list[Filter]:
        result = await self.session.execute(
            select(Filter)
            .where(Filter.channel_id == channel_id)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_active_filters(self, skip: int = 0, limit: int = 100) -> list[Filter]:
        result = await self.session.execute(
            select(Filter)
            .where(Filter.is_active == True)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def deactivate(self, id: int) -> Optional[Filter]:
        return await self.update_by_id(id, {"is_active": False})

    async def activate(self, id: int) -> Optional[Filter]:
        return await self.update_by_id(id, {"is_active": True})
