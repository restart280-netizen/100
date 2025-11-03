from typing import Optional
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from shared.db.models import Notification, VacancyMatch, DedupKey
from shared.db.repositories.base import BaseRepository


class NotificationRepository(BaseRepository[Notification]):
    def __init__(self, session: AsyncSession):
        super().__init__(Notification, session)

    async def get_by_user_id(
        self, 
        user_id: int, 
        skip: int = 0, 
        limit: int = 100
    ) -> list[Notification]:
        result = await self.session.execute(
            select(Notification)
            .where(Notification.user_id == user_id)
            .order_by(Notification.sent_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_match_id(self, match_id: int) -> list[Notification]:
        result = await self.session.execute(
            select(Notification).where(Notification.match_id == match_id)
        )
        return list(result.scalars().all())

    async def get_undelivered(self, skip: int = 0, limit: int = 100) -> list[Notification]:
        result = await self.session.execute(
            select(Notification)
            .where(Notification.delivered == False)
            .order_by(Notification.sent_at.asc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_unread_by_user(
        self, 
        user_id: int, 
        skip: int = 0, 
        limit: int = 100
    ) -> list[Notification]:
        result = await self.session.execute(
            select(Notification)
            .where(
                Notification.user_id == user_id,
                Notification.read == False
            )
            .order_by(Notification.sent_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def mark_as_delivered(self, id: int) -> Optional[Notification]:
        return await self.update_by_id(id, {"delivered": True})

    async def mark_as_read(self, id: int) -> Optional[Notification]:
        return await self.update_by_id(id, {"read": True})

    async def mark_as_failed(self, id: int, error_message: str) -> Optional[Notification]:
        return await self.update_by_id(id, {
            "delivered": False,
            "error_message": error_message
        })


class VacancyMatchRepository(BaseRepository[VacancyMatch]):
    def __init__(self, session: AsyncSession):
        super().__init__(VacancyMatch, session)

    async def get_by_vacancy_id(
        self, 
        vacancy_id: int, 
        skip: int = 0, 
        limit: int = 100
    ) -> list[VacancyMatch]:
        result = await self.session.execute(
            select(VacancyMatch)
            .where(VacancyMatch.vacancy_id == vacancy_id)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_filter_id(
        self, 
        filter_id: int, 
        skip: int = 0, 
        limit: int = 100
    ) -> list[VacancyMatch]:
        result = await self.session.execute(
            select(VacancyMatch)
            .where(VacancyMatch.filter_id == filter_id)
            .order_by(VacancyMatch.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_by_vacancy_and_filter(
        self, 
        vacancy_id: int, 
        filter_id: int
    ) -> Optional[VacancyMatch]:
        result = await self.session.execute(
            select(VacancyMatch).where(
                VacancyMatch.vacancy_id == vacancy_id,
                VacancyMatch.filter_id == filter_id
            )
        )
        return result.scalars().first()

    async def get_unnotified(self, skip: int = 0, limit: int = 100) -> list[VacancyMatch]:
        result = await self.session.execute(
            select(VacancyMatch)
            .where(VacancyMatch.notified == False)
            .order_by(VacancyMatch.created_at.asc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def mark_as_notified(self, id: int) -> Optional[VacancyMatch]:
        return await self.update_by_id(id, {"notified": True})

    async def create_if_not_exists(
        self, 
        vacancy_id: int, 
        filter_id: int, 
        **kwargs
    ) -> tuple[VacancyMatch, bool]:
        existing = await self.get_by_vacancy_and_filter(vacancy_id, filter_id)
        if existing:
            return existing, False
        
        match = VacancyMatch(
            vacancy_id=vacancy_id,
            filter_id=filter_id,
            **kwargs
        )
        match = await self.create(match)
        return match, True


class DedupKeyRepository(BaseRepository[DedupKey]):
    def __init__(self, session: AsyncSession):
        super().__init__(DedupKey, session)

    async def get_by_hash(self, hash: str) -> Optional[DedupKey]:
        result = await self.session.execute(
            select(DedupKey).where(DedupKey.hash == hash)
        )
        return result.scalars().first()

    async def exists_by_hash(self, hash: str) -> bool:
        result = await self.session.execute(
            select(DedupKey.id).where(DedupKey.hash == hash)
        )
        return result.scalar() is not None

    async def get_by_entity(
        self, 
        entity_type: str, 
        entity_id: int
    ) -> Optional[DedupKey]:
        result = await self.session.execute(
            select(DedupKey).where(
                DedupKey.entity_type == entity_type,
                DedupKey.entity_id == entity_id
            )
        )
        return result.scalars().first()

    async def delete_expired(self) -> int:
        now = datetime.utcnow()
        result = await self.session.execute(
            select(DedupKey).where(
                DedupKey.expires_at.isnot(None),
                DedupKey.expires_at <= now
            )
        )
        expired = result.scalars().all()
        count = 0
        for key in expired:
            await self.session.delete(key)
            count += 1
        await self.session.flush()
        return count

    async def create_if_not_exists(self, hash: str, **kwargs) -> tuple[DedupKey, bool]:
        existing = await self.get_by_hash(hash)
        if existing:
            return existing, False
        
        dedup_key = DedupKey(hash=hash, **kwargs)
        dedup_key = await self.create(dedup_key)
        return dedup_key, True
