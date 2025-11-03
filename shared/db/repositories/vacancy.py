from typing import Optional
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from shared.db.models import Vacancy, RawMessage, EmploymentType, WorkFormat, Seniority
from shared.db.repositories.base import BaseRepository


class VacancyRepository(BaseRepository[Vacancy]):
    def __init__(self, session: AsyncSession):
        super().__init__(Vacancy, session)

    async def get_by_raw_message_id(self, raw_message_id: int) -> list[Vacancy]:
        result = await self.session.execute(
            select(Vacancy).where(Vacancy.raw_message_id == raw_message_id)
        )
        return list(result.scalars().all())

    async def get_by_employment_type(
        self, 
        employment_type: EmploymentType, 
        skip: int = 0, 
        limit: int = 100
    ) -> list[Vacancy]:
        result = await self.session.execute(
            select(Vacancy)
            .where(Vacancy.employment_type == employment_type)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_work_format(
        self, 
        work_format: WorkFormat, 
        skip: int = 0, 
        limit: int = 100
    ) -> list[Vacancy]:
        result = await self.session.execute(
            select(Vacancy)
            .where(Vacancy.work_format == work_format)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_seniority(
        self, 
        seniority: Seniority, 
        skip: int = 0, 
        limit: int = 100
    ) -> list[Vacancy]:
        result = await self.session.execute(
            select(Vacancy)
            .where(Vacancy.seniority == seniority)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_recent(
        self, 
        hours: int = 24, 
        skip: int = 0, 
        limit: int = 100
    ) -> list[Vacancy]:
        cutoff = datetime.utcnow()
        cutoff = cutoff.replace(hour=cutoff.hour - hours)
        result = await self.session.execute(
            select(Vacancy)
            .where(Vacancy.created_at >= cutoff)
            .order_by(Vacancy.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def search_by_keywords(
        self, 
        keywords: list[str], 
        skip: int = 0, 
        limit: int = 100
    ) -> list[Vacancy]:
        query = select(Vacancy)
        for keyword in keywords:
            query = query.where(
                (Vacancy.title.ilike(f"%{keyword}%")) |
                (Vacancy.description.ilike(f"%{keyword}%")) |
                (Vacancy.company.ilike(f"%{keyword}%"))
            )
        result = await self.session.execute(
            query.offset(skip).limit(limit)
        )
        return list(result.scalars().all())


class RawMessageRepository(BaseRepository[RawMessage]):
    def __init__(self, session: AsyncSession):
        super().__init__(RawMessage, session)

    async def get_by_channel_and_message_id(
        self, 
        channel_id: int, 
        message_id: int
    ) -> Optional[RawMessage]:
        result = await self.session.execute(
            select(RawMessage).where(
                RawMessage.channel_id == channel_id,
                RawMessage.message_id == message_id
            )
        )
        return result.scalars().first()

    async def get_unprocessed(self, skip: int = 0, limit: int = 100) -> list[RawMessage]:
        result = await self.session.execute(
            select(RawMessage)
            .where(RawMessage.processed == False)
            .order_by(RawMessage.created_at.asc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_channel_id(
        self, 
        channel_id: int, 
        skip: int = 0, 
        limit: int = 100
    ) -> list[RawMessage]:
        result = await self.session.execute(
            select(RawMessage)
            .where(RawMessage.channel_id == channel_id)
            .order_by(RawMessage.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def mark_as_processed(self, id: int) -> Optional[RawMessage]:
        return await self.update_by_id(id, {
            "processed": True,
            "processed_at": datetime.utcnow()
        })

    async def create_or_get(
        self, 
        channel_id: int, 
        message_id: int, 
        **kwargs
    ) -> tuple[RawMessage, bool]:
        existing = await self.get_by_channel_and_message_id(channel_id, message_id)
        if existing:
            return existing, False
        
        raw_message = RawMessage(
            channel_id=channel_id,
            message_id=message_id,
            **kwargs
        )
        raw_message = await self.create(raw_message)
        return raw_message, True
