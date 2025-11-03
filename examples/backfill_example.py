import asyncio
import logging
from shared.db.config import get_session
from shared.db.repositories.channel import ChannelRepository
from services.ingest.backfill import BackfillService
from services.ingest.message_fetcher import MockMessageFetcher
from shared.config.backfill import BackfillConfig

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


async def example_backfill_all():
    logger.info("Example: Backfill all monitored channels")
    
    async for session in get_session():
        config = BackfillConfig.from_env()
        fetcher = MockMessageFetcher()
        service = BackfillService(session, fetcher, config)
        
        await service.backfill_all_channels()
        
        metrics = service.metrics.get_all_metrics()
        logger.info(f"Backfill completed: {metrics}")


async def example_backfill_single_channel(channel_id: int):
    logger.info(f"Example: Backfill single channel {channel_id}")
    
    async for session in get_session():
        channel_repo = ChannelRepository(session)
        channel = await channel_repo.get(channel_id)
        
        if not channel:
            logger.error(f"Channel {channel_id} not found")
            return
        
        config = BackfillConfig.from_env()
        fetcher = MockMessageFetcher()
        service = BackfillService(session, fetcher, config)
        
        success = await service.backfill_channel(channel)
        
        if success:
            logger.info(f"Successfully backfilled channel {channel_id}")
        else:
            logger.error(f"Failed to backfill channel {channel_id}")


async def example_resume_from_checkpoint(channel_id: int):
    logger.info(f"Example: Resume backfill from checkpoint for channel {channel_id}")
    
    async for session in get_session():
        config = BackfillConfig.from_env()
        fetcher = MockMessageFetcher()
        service = BackfillService(session, fetcher, config)
        
        success = await service.resume_from_checkpoint(channel_id)
        
        if success:
            logger.info(f"Successfully resumed backfill for channel {channel_id}")
        else:
            logger.error(f"Failed to resume backfill for channel {channel_id}")


async def example_scheduled_backfill():
    logger.info("Example: Run scheduled backfill loop")
    
    async for session in get_session():
        config = BackfillConfig(
            enabled=True,
            backfill_on_startup=True,
            backfill_interval_seconds=300,
            concurrency=3,
        )
        fetcher = MockMessageFetcher()
        service = BackfillService(session, fetcher, config)
        
        await service.run_scheduled_backfill()


async def example_custom_config():
    logger.info("Example: Backfill with custom configuration")
    
    async for session in get_session():
        config = BackfillConfig(
            enabled=True,
            backfill_depth=50,
            concurrency=2,
            rate_limit_messages_per_second=5.0,
            rate_limit_channels_per_minute=10,
            checkpoint_batch_size=25,
            gap_detection_window=5,
        )
        
        fetcher = MockMessageFetcher()
        service = BackfillService(session, fetcher, config)
        
        await service.backfill_all_channels()
        
        metrics = service.metrics.get_all_metrics()
        logger.info(f"Custom backfill completed: {metrics}")


if __name__ == "__main__":
    logger.info("Starting backfill examples")
    
    asyncio.run(example_backfill_all())
