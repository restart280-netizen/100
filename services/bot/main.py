"""Main bot application using aiogram with long polling."""

import asyncio
import signal
import sys
from typing import Dict, Any

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
import redis.asyncio as aioredis

from .config import get_bot_settings
from .models import init_db
from .middleware import (
    DatabaseMiddleware,
    UserMiddleware,
    RateLimitMiddleware,
    ErrorHandlingMiddleware
)
from .handlers import router as handlers_router
from .notifications import NotificationDispatcher
from shared.logging import configure_logging, get_logger
from shared.metrics import get_metrics_collector, initialize_metrics, MetricsContext
from shared.health import get_health_manager, initialize_health, RedisHealthCheck

# Configure logging
settings = get_bot_settings()
configure_logging(
    level=settings.log_level,
    json_format=settings.log_json,
    service_name=settings.service_name
)
logger = get_logger(__name__)

# Initialize observability
initialize_metrics(
    settings.service_name,
    start_server=settings.metrics_enabled,
    use_global_registry=settings.metrics_enabled
)
initialize_health(
    settings.service_name,
    enable_heartbeat=True
)

# Get global instances
metrics = get_metrics_collector()
health_manager = get_health_manager()


class TelegramBot:
    """Main telegram bot application."""
    
    def __init__(self):
        self.bot: Bot = None
        self.dispatcher: Dispatcher = None
        self.redis: aioredis.Redis = None
        self.notification_dispatcher: NotificationDispatcher = None
        self.running = False
        self._shutdown_event = asyncio.Event()
    
    async def initialize(self):
        """Initialize bot components."""
        try:
            # Get settings
            settings = get_bot_settings()
            
            # Initialize bot
            self.bot = Bot(
                token=settings.bot_token,
                default=DefaultBotProperties(
                    parse_mode=ParseMode.MARKDOWN,
                    disable_web_page_preview=False
                )
            )
            
            # Initialize dispatcher
            self.dispatcher = Dispatcher()
            
            # Initialize Redis
            self.redis = aioredis.from_url(settings.redis_url)
            await self.redis.ping()
            
            # Add Redis health check
            health_manager.add_checker(RedisHealthCheck(self.redis))
            
            # Initialize database
            await init_db()
            
            # Initialize notification dispatcher
            self.notification_dispatcher = NotificationDispatcher(self.bot, self.redis)
            
            # Setup middleware
            self._setup_middleware()
            
            # Include handlers
            self.dispatcher.include_router(handlers_router)
            
            # Setup shutdown handlers
            self._setup_signal_handlers()
            
            logger.info("Bot initialized successfully")
            
        except Exception as e:
            logger.error("Failed to initialize bot", error=str(e))
            raise
    
    def _setup_middleware(self):
        """Setup bot middleware."""
        # Add middleware in order
        self.dispatcher.update.middleware(ErrorHandlingMiddleware())
        self.dispatcher.update.middleware(DatabaseMiddleware())
        self.dispatcher.update.middleware(UserMiddleware())
        self.dispatcher.update.middleware(RateLimitMiddleware())
        
        logger.info("Bot middleware configured")
    
    def _setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown."""
        def signal_handler(signum, frame):
            logger.info("Received shutdown signal", signal=signum)
            asyncio.create_task(self.shutdown())
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
    
    async def start(self):
        """Start the bot."""
        if self.running:
            logger.warning("Bot is already running")
            return
        
        try:
            await self.initialize()
            self.running = True
            
            # Start notification dispatcher
            await self.notification_dispatcher.start()
            
            # Get bot info
            bot_info = await self.bot.get_me()
            logger.info(
                "Bot starting",
                username=bot_info.username,
                id=bot_info.id
            )
            
            # Start polling
            await self.dispatcher.start_polling(
                self.bot,
                timeout=settings.polling_timeout,
                retry_delay=settings.polling_retry_delay
            )
            
        except Exception as e:
            logger.error("Bot startup failed", error=str(e))
            await self.shutdown()
            raise
    
    async def stop(self):
        """Stop the bot."""
        if not self.running:
            return
        
        self.running = False
        logger.info("Stopping bot...")
        
        try:
            # Stop notification dispatcher
            if self.notification_dispatcher:
                await self.notification_dispatcher.stop()
            
            # Stop dispatcher
            if self.dispatcher:
                await self.dispatcher.stop_polling()
            
            # Close Redis connection
            if self.redis:
                await self.redis.close()
            
            # Close bot session
            if self.bot:
                await self.bot.session.close()
            
            logger.info("Bot stopped successfully")
            
        except Exception as e:
            logger.error("Error during bot shutdown", error=str(e))
    
    async def shutdown(self):
        """Graceful shutdown."""
        self._shutdown_event.set()
        await self.stop()
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check."""
        health_status = await health_manager.check_health()
        
        # Add bot-specific health info
        health_status.update({
            "bot": {
                "running": self.running,
                "initialized": self.bot is not None,
                "notifications_enabled": self.notification_dispatcher.running if self.notification_dispatcher else False
            }
        })
        
        return health_status
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get bot statistics."""
        stats = {
            "service": settings.service_name,
            "version": settings.service_version,
            "environment": settings.environment,
            "running": self.running,
            "polling": self.dispatcher and self.dispatcher._running,
            "notifications": {
                "enabled": self.notification_dispatcher.running if self.notification_dispatcher else False,
                "queue_size": await self.notification_dispatcher._notification_queue.size() if self.notification_dispatcher else 0
            },
            "timestamp": asyncio.get_event_loop().time()
        }
        
        return stats


# Global bot instance
bot_app = TelegramBot()


# HTTP server for health endpoints
from fastapi import FastAPI
from fastapi.responses import JSONResponse

# Create minimal FastAPI app for health endpoints
app = FastAPI(title="Telegram Bot Health", description="Health endpoints for telegram bot")

@app.get("/health")
async def bot_health():
    """Health check endpoint."""
    if not bot_app.bot:
        return JSONResponse(
            content={"status": "unhealthy", "message": "Bot not initialized"},
            status_code=503
        )
    
    health_status = await bot_app.health_check()
    status_code = 200 if health_status["status"] == "healthy" else 503
    
    return JSONResponse(content=health_status, status_code=status_code)

@app.get("/health/services")
async def bot_services_health():
    """Get health status of all services."""
    services_status = await health_manager.get_service_health()
    return services_status

@app.get("/stats")
async def bot_stats():
    """Get bot statistics."""
    if not bot_app.bot:
        return JSONResponse(
            content={"error": "Bot not initialized"},
            status_code=503
        )
    
    stats = await bot_app.get_stats()
    return stats


async def main():
    """Main entry point for bot application."""
    logger.info("Starting Telegram Bot Application")
    
    try:
        await bot_app.start()
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt")
    except Exception as e:
        logger.error("Bot application failed", error=str(e))
        sys.exit(1)
    finally:
        await bot_app.stop()


if __name__ == "__main__":
    # Run bot application
    asyncio.run(main())