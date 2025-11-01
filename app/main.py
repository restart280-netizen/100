from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Header, HTTPException
from aiogram import Bot, Dispatcher
from aiogram.types import Update
import logging

from app.config import settings
from app.bot.handlers import register_handlers

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(token=settings.bot_token)
dp = Dispatcher()

register_handlers(dp)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting FastAPI webhook service")
    yield
    await bot.session.close()
    logger.info("Shutdown complete")


app = FastAPI(title="Telegram Bot Webhook Service", lifespan=lifespan)


@app.post("/webhook")
async def webhook_handler(
    request: Request,
    x_telegram_bot_api_secret_token: str = Header(None)
):
    if x_telegram_bot_api_secret_token != settings.webhook_secret:
        logger.warning("Invalid webhook secret")
        raise HTTPException(status_code=403, detail="Invalid secret token")
    
    try:
        data = await request.json()
        logger.info(f"Received update: {data}")
        
        update = Update(**data)
        await dp.feed_update(bot=bot, update=update)
        
        return {"status": "ok"}
    except Exception as e:
        logger.error(f"Error processing update: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    return {"status": "healthy"}
