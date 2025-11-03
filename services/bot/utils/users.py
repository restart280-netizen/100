from __future__ import annotations

from typing import Optional

from aiogram.types import User as TelegramUser
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Filter, User


def _resolve_language(telegram_user: TelegramUser) -> str:
    if telegram_user.language_code:
        return telegram_user.language_code.split("-")[0]
    return "en"


async def get_or_create_user(session: AsyncSession, telegram_user: TelegramUser) -> User:
    result = await session.execute(select(User).where(User.telegram_id == telegram_user.id))
    user: Optional[User] = result.scalar_one_or_none()

    if user:
        language = _resolve_language(telegram_user)
        if user.language_code != language:
            user.language_code = language
        if telegram_user.username and user.username != telegram_user.username:
            user.username = telegram_user.username
        return user

    user = User(
        telegram_id=telegram_user.id,
        username=telegram_user.username,
        language_code=_resolve_language(telegram_user),
    )
    session.add(user)
    await session.flush()

    filter_ = Filter(user_id=user.id)
    session.add(filter_)
    user.filter = filter_

    return user


async def ensure_user_with_filter(session: AsyncSession, telegram_user: TelegramUser) -> tuple[User, Filter]:
    user = await get_or_create_user(session, telegram_user)
    if user.filter is None:
        filter_ = Filter(user_id=user.id)
        session.add(filter_)
        await session.flush()
        user.filter = filter_
    return user, user.filter
