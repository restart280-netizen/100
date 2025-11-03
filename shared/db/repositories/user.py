from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from shared.db.models import User, AdminUser
from shared.db.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, session: AsyncSession):
        super().__init__(User, session)

    async def get_by_telegram_id(self, telegram_id: int) -> Optional[User]:
        result = await self.session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )
        return result.scalars().first()

    async def get_active_users(self, skip: int = 0, limit: int = 100) -> list[User]:
        result = await self.session.execute(
            select(User)
            .where(User.is_active == True)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def create_or_update(self, telegram_id: int, **kwargs) -> User:
        user = await self.get_by_telegram_id(telegram_id)
        if user:
            for key, value in kwargs.items():
                setattr(user, key, value)
            await self.session.flush()
            await self.session.refresh(user)
        else:
            user = User(telegram_id=telegram_id, **kwargs)
            user = await self.create(user)
        return user

    async def deactivate(self, id: int) -> Optional[User]:
        return await self.update_by_id(id, {"is_active": False})


class AdminUserRepository(BaseRepository[AdminUser]):
    def __init__(self, session: AsyncSession):
        super().__init__(AdminUser, session)

    async def get_by_telegram_id(self, telegram_id: int) -> Optional[AdminUser]:
        result = await self.session.execute(
            select(AdminUser).where(AdminUser.telegram_id == telegram_id)
        )
        return result.scalars().first()

    async def get_active_admins(self, skip: int = 0, limit: int = 100) -> list[AdminUser]:
        result = await self.session.execute(
            select(AdminUser)
            .where(AdminUser.is_active == True)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def create_or_update(self, telegram_id: int, **kwargs) -> AdminUser:
        admin = await self.get_by_telegram_id(telegram_id)
        if admin:
            for key, value in kwargs.items():
                setattr(admin, key, value)
            await self.session.flush()
            await self.session.refresh(admin)
        else:
            admin = AdminUser(telegram_id=telegram_id, **kwargs)
            admin = await self.create(admin)
        return admin

    async def deactivate(self, id: int) -> Optional[AdminUser]:
        return await self.update_by_id(id, {"is_active": False})
