import asyncio
import logging
from aiogram import Bot
from app.config import settings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def setup_webhook():
    bot = Bot(token=settings.bot_token)
    
    try:
        webhook_url = f"{settings.webhook_url}"
        await bot.set_webhook(
            url=webhook_url,
            secret_token=settings.webhook_secret,
            drop_pending_updates=True
        )
        
        webhook_info = await bot.get_webhook_info()
        logger.info(f"Webhook set successfully: {webhook_info.url}")
        logger.info(f"Pending updates: {webhook_info.pending_update_count}")
        
    except Exception as e:
        logger.error(f"Failed to set webhook: {e}")
        raise
    finally:
        await bot.session.close()


async def remove_webhook():
    bot = Bot(token=settings.bot_token)
    
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        logger.info("Webhook removed successfully")
    except Exception as e:
        logger.error(f"Failed to remove webhook: {e}")
    finally:
        await bot.session.close()


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "remove":
        asyncio.run(remove_webhook())
    else:
        asyncio.run(setup_webhook())
