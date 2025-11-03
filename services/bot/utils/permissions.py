from aiogram.types import CallbackQuery, Message

from app.config import settings


def is_admin(user_id: int) -> bool:
    if not settings.bot.admin_user_ids:
        return True
    return user_id in settings.bot.admin_user_ids


def check_settings_permission(user_id: int) -> bool:
    if not settings.bot.restrict_settings_to_admins:
        return True
    return is_admin(user_id)


async def require_settings_permission(event: Message | CallbackQuery) -> bool:
    user_id = event.from_user.id if event.from_user else 0
    return check_settings_permission(user_id)
