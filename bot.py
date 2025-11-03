import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.fsm.storage.redis import RedisStorage
from aiogram.utils.i18n import I18nMiddleware

from app.config import settings
from services.bot import router

logging.basicConfig(level=logging.INFO)


def create_bot() -> tuple[Bot, Dispatcher]:
    storage = RedisStorage.from_url(settings.redis.url)
    dp = Dispatcher(storage=storage)

    bot = Bot(token=settings.bot.token, parse_mode=ParseMode.HTML)
    dp.include_router(router)

    i18n_middleware = I18nMiddleware(domain="bot", path="localization/locales")
    dp.message.middleware(i18n_middleware)
    dp.callback_query.middleware(i18n_middleware)

    return bot, dp


async def main() -> None:
    bot, dp = create_bot()
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
