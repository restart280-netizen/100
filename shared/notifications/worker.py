#!/usr/bin/env python3
"""
Notification worker script for processing vacancy match notifications.
Can be run as a standalone process or integrated into existing worker infrastructure.
"""

import asyncio
import logging
import signal
import sys
from pathlib import Path

# Add the project root to Python path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from shared.notifications.dispatcher import run_notification_dispatcher
from shared.notifications.config import NotificationConfig


def setup_logging():
    """Setup structured logging for the notification worker."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('notification_worker.log')
        ]
    )


class NotificationWorker:
    """Notification worker with graceful shutdown support."""
    
    def __init__(self, config: NotificationConfig):
        self.config = config
        self.running = False
        self.dispatch_task = None
        self.logger = logging.getLogger(__name__)
        
    async def start(self):
        """Start the notification worker."""
        self.running = True
        self.logger.info("Starting notification worker...")
        
        try:
            self.dispatch_task = asyncio.create_task(
                run_notification_dispatcher(
                    redis_url=self.config.redis_url,
                    telegram_bot_token=self.config.telegram_bot_token,
                    interval=self.config.worker_interval,
                    lock_ttl=self.config.lock_ttl,
                    max_retries=self.config.max_retries,
                    batch_size=self.config.batch_size,
                    rate_limit_delay=self.config.rate_limit_delay,
                    metrics_key=self.config.metrics_key
                )
            )
            
            await self.dispatch_task
            
        except asyncio.CancelledError:
            self.logger.info("Notification worker cancelled")
        except Exception as e:
            self.logger.error(f"Notification worker error: {e}")
            raise
        finally:
            self.running = False
            self.logger.info("Notification worker stopped")
            
    async def stop(self):
        """Stop the notification worker gracefully."""
        self.logger.info("Stopping notification worker...")
        self.running = False
        
        if self.dispatch_task:
            self.dispatch_task.cancel()
            try:
                await self.dispatch_task
            except asyncio.CancelledError:
                pass


async def main():
    """Main entry point for the notification worker."""
    setup_logging()
    logger = logging.getLogger(__name__)
    
    try:
        # Load configuration
        config = NotificationConfig.from_env()
        config.validate()
        
        logger.info(f"Loaded configuration: {config}")
        
        # Create and start worker
        worker = NotificationWorker(config)
        
        # Setup signal handlers for graceful shutdown
        def signal_handler(signum, frame):
            logger.info(f"Received signal {signum}, initiating shutdown...")
            asyncio.create_task(worker.stop())
            
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        # Run the worker
        await worker.start()
        
    except Exception as e:
        logger.error(f"Failed to start notification worker: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
