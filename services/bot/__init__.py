from aiogram import Router

from services.bot.handlers.settings import settings_router

router = Router(name="bot")
router.include_router(settings_router)

__all__ = ["router"]
