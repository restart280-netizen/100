from datetime import datetime
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from shared.db.models import ChannelState
from shared.db.repositories.base import BaseRepository


class ChannelStateRepository(BaseRepository[ChannelState]):
    def __init__(self, session: AsyncSession):
        super().__init__(ChannelState, session)

    async def get_by_channel_id(self, channel_id: int) -> Optional[ChannelState]:
        result = await self.session.execute(
            select(ChannelState).where(ChannelState.channel_id == channel_id)
        )
        return result.scalars().first()

    async def create_or_update(self, channel_id: int, **kwargs) -> ChannelState:
        state = await self.get_by_channel_id(channel_id)
        if state:
            for key, value in kwargs.items():
                setattr(state, key, value)
            state.updated_at = datetime.utcnow()
            await self.session.flush()
            await self.session.refresh(state)
        else:
            state = ChannelState(channel_id=channel_id, **kwargs)
            state = await self.create(state)
        return state

    async def update_checkpoint(
        self,
        channel_id: int,
        last_message_id: Optional[int] = None,
        last_message_timestamp: Optional[datetime] = None,
        increment_backfilled: int = 0,
    ) -> ChannelState:
        state = await self.get_by_channel_id(channel_id)
        if not state:
            state = ChannelState(
                channel_id=channel_id,
                last_message_id=last_message_id,
                last_message_timestamp=last_message_timestamp,
                total_messages_backfilled=increment_backfilled,
            )
            state = await self.create(state)
        else:
            if last_message_id is not None:
                state.last_message_id = last_message_id
            if last_message_timestamp is not None:
                state.last_message_timestamp = last_message_timestamp
            if increment_backfilled > 0:
                state.total_messages_backfilled += increment_backfilled
            state.updated_at = datetime.utcnow()
            await self.session.flush()
            await self.session.refresh(state)
        return state

    async def record_backfill_success(self, channel_id: int) -> ChannelState:
        state = await self.get_by_channel_id(channel_id)
        if not state:
            state = ChannelState(
                channel_id=channel_id,
                last_backfill_run=datetime.utcnow(),
                backfill_failure_count=0,
            )
            state = await self.create(state)
        else:
            state.last_backfill_run = datetime.utcnow()
            state.backfill_failure_count = 0
            state.last_backfill_error = None
            state.updated_at = datetime.utcnow()
            await self.session.flush()
            await self.session.refresh(state)
        return state

    async def record_backfill_failure(
        self, channel_id: int, error_message: str
    ) -> ChannelState:
        state = await self.get_by_channel_id(channel_id)
        if not state:
            state = ChannelState(
                channel_id=channel_id,
                last_backfill_run=datetime.utcnow(),
                backfill_failure_count=1,
                last_backfill_error=error_message,
            )
            state = await self.create(state)
        else:
            state.last_backfill_run = datetime.utcnow()
            state.backfill_failure_count += 1
            state.last_backfill_error = error_message
            state.updated_at = datetime.utcnow()
            await self.session.flush()
            await self.session.refresh(state)
        return state

    async def get_channels_for_backfill(
        self, limit: int = 100
    ) -> list[ChannelState]:
        result = await self.session.execute(
            select(ChannelState)
            .order_by(ChannelState.last_backfill_run.asc().nullsfirst())
            .limit(limit)
        )
        return list(result.scalars().all())
