from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from shared.db.models import Channel
from shared.db.repositories.base import BaseRepository


class ChannelRepository(BaseRepository[Channel]):
    def __init__(self, session: AsyncSession):
        super().__init__(Channel, session)

    async def get_by_telegram_id(self, telegram_id: int) -> Optional[Channel]:
        result = await self.session.execute(
            select(Channel).where(Channel.telegram_id == telegram_id)
        )
        return result.scalars().first()

    async def get_active_channels(self, skip: int = 0, limit: int = 100) -> list[Channel]:
        result = await self.session.execute(
            select(Channel)
            .where(Channel.is_active == True)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_monitored_channels(self, skip: int = 0, limit: int = 100) -> list[Channel]:
        result = await self.session.execute(
            select(Channel)
            .where(Channel.is_active == True, Channel.is_monitored == True)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def create_or_update(self, telegram_id: int, **kwargs) -> Channel:
        channel = await self.get_by_telegram_id(telegram_id)
        if channel:
            for key, value in kwargs.items():
                setattr(channel, key, value)
            await self.session.flush()
            await self.session.refresh(channel)
        else:
            channel = Channel(telegram_id=telegram_id, **kwargs)
            channel = await self.create(channel)
        return channel

    async def deactivate(self, id: int) -> Optional[Channel]:
        return await self.update_by_id(id, {"is_active": False})

    async def set_monitored(self, id: int, is_monitored: bool) -> Optional[Channel]:
        return await self.update_by_id(id, {"is_monitored": is_monitored})
