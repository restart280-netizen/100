from aiogram import Dispatcher, Router
from aiogram.filters import Command
from aiogram.types import Message
import logging

from app.bot.middleware import RateLimitMiddleware, InputSanitizationMiddleware
from app.config import settings

logger = logging.getLogger(__name__)


def create_router() -> Router:
    router = Router()
    
    @router.message(Command("start"))
    async def start_handler(message: Message, **kwargs):
        user_name = message.from_user.first_name if message.from_user else "there"
        sanitized_name = kwargs.get('sanitized_text', user_name)
        
        response_text = f"Hello, {user_name}! Welcome to the bot. Use /start to see this message again."
        logger.info(f"Start command received from user {message.from_user.id if message.from_user else 'unknown'}")
        
        await message.answer(response_text)
    
    @router.message()
    async def fallback_handler(message: Message, **kwargs):
        response_text = (
            "I received your message! Currently, I only support the /start command. "
            "More features coming soon!"
        )
        logger.info(f"Fallback handler triggered for user {message.from_user.id if message.from_user else 'unknown'}")
        
        await message.answer(response_text)
    
    return router


async def start_handler(message: Message, **kwargs):
    user_name = message.from_user.first_name if message.from_user else "there"
    sanitized_name = kwargs.get('sanitized_text', user_name)
    
    response_text = f"Hello, {user_name}! Welcome to the bot. Use /start to see this message again."
    logger.info(f"Start command received from user {message.from_user.id if message.from_user else 'unknown'}")
    
    await message.answer(response_text)


async def fallback_handler(message: Message, **kwargs):
    response_text = (
        "I received your message! Currently, I only support the /start command. "
        "More features coming soon!"
    )
    logger.info(f"Fallback handler triggered for user {message.from_user.id if message.from_user else 'unknown'}")
    
    await message.answer(response_text)


def register_handlers(dp: Dispatcher):
    dp.message.middleware(InputSanitizationMiddleware())
    dp.message.middleware(
        RateLimitMiddleware(
            rate_limit=settings.rate_limit_requests,
            period=settings.rate_limit_period
        )
    )
    
    router = create_router()
    dp.include_router(router)
    logger.info("Handlers registered successfully")
