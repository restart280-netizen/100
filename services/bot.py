"""Bot service with observability features."""

import os
import time
import asyncio
from typing import Dict, Any

from shared.logging import configure_logging, get_logger
from shared.metrics import get_metrics_collector, initialize_metrics, MetricsContext
from shared.health import get_health_manager, initialize_health, RedisHealthCheck


# Configure logging and metrics
configure_logging()
logger = get_logger(__name__)

# Initialize observability
metrics_enabled = os.getenv("METRICS_ENABLED", "true").lower() == "true"
initialize_metrics("bot", start_server=metrics_enabled, use_global_registry=metrics_enabled)
initialize_health("bot", enable_heartbeat=True)

# Get global instances
metrics = get_metrics_collector()
health_manager = get_health_manager()

# Add Redis health check if available
health_manager.add_checker(RedisHealthCheck())


class BotService:
    """Example bot service with observability."""
    
    def __init__(self):
        self.running = False
        self.message_count = 0
        
    async def start(self):
        """Start the bot service."""
        logger.info("Starting bot service")
        self.running = True
        
        # Start background tasks
        tasks = [
            asyncio.create_task(self.message_processor()),
            asyncio.create_task(self.heartbeat_loop()),
        ]
        
        try:
            await asyncio.gather(*tasks)
        except asyncio.CancelledError:
            logger.info("Bot service shutting down")
            self.running = False
            for task in tasks:
                task.cancel()
    
    async def stop(self):
        """Stop the bot service."""
        self.running = False
        logger.info("Bot service stopped")
    
    async def message_processor(self):
        """Simulate message processing."""
        while self.running:
            try:
                with MetricsContext(metrics, "processing"):
                    # Simulate message processing
                    await self.process_message()
                    self.message_count += 1
                    
                    # Update queue size metric (simulated)
                    metrics.set_queue_size("inbox", max(0, 100 - self.message_count % 100))
                    
                    # Sleep between messages
                    await asyncio.sleep(1)
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                metrics.increment_error_counter(type(e).__name__)
                logger.error("Message processing failed", error=str(e))
                await asyncio.sleep(5)  # Back off on error
    
    async def process_message(self):
        """Process a single message."""
        logger.info("Processing message", message_id=self.message_count)
        
        # Simulate processing time
        await asyncio.sleep(0.1)
        
        # Simulate occasional errors
        if self.message_count % 20 == 0:
            raise RuntimeError("Simulated processing error")
        
        metrics.increment_message_counter("success")
        logger.info("Message processed successfully", message_id=self.message_count)
    
    async def heartbeat_loop(self):
        """Background task to update heartbeats."""
        while self.running:
            try:
                metrics.update_heartbeat()
                await asyncio.sleep(30)  # Update every 30 seconds
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Heartbeat update failed", error=str(e))
                await asyncio.sleep(30)
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check for the bot service."""
        return await health_manager.check_health()
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get bot statistics."""
        return {
            "service": "bot",
            "running": self.running,
            "messages_processed": self.message_count,
            "uptime_seconds": time.time() - (getattr(self, 'start_time', time.time())),
            "timestamp": time.time()
        }


# HTTP server for health endpoints
from fastapi import FastAPI
from fastapi.responses import JSONResponse

# Create minimal FastAPI app for health endpoints
app = FastAPI(title="Bot Service Health", description="Health endpoints for bot service")

@app.get("/health")
async def bot_health():
    """Health check endpoint."""
    if not hasattr(bot_service, 'instance'):
        return JSONResponse(
            content={"status": "unhealthy", "message": "Bot service not initialized"},
            status_code=503
        )
    
    health_status = await bot_service.instance.health_check()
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
    if not hasattr(bot_service, 'instance'):
        return JSONResponse(
            content={"error": "Bot service not initialized"},
            status_code=503
        )
    
    stats = await bot_service.instance.get_stats()
    return stats


# Bot service instance
class BotServiceManager:
    """Manager for bot service instance."""
    def __init__(self):
        self.instance = None
    
    def create_instance(self):
        """Create bot service instance."""
        self.instance = BotService()
        return self.instance

bot_service = BotServiceManager()


async def main():
    """Main entry point for bot service."""
    # Create bot instance
    bot = bot_service.create_instance()
    bot.start_time = time.time()
    
    logger.info("Bot service starting up")
    
    try:
        # Start the bot
        await bot.start()
    except KeyboardInterrupt:
        logger.info("Received shutdown signal")
    except Exception as e:
        logger.error("Bot service failed", error=str(e))
    finally:
        await bot.stop()


if __name__ == "__main__":
    # Run bot service
    asyncio.run(main())
