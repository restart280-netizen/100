import logging

import redis.asyncio as aioredis

from app.config import settings

logger = logging.getLogger(__name__)


async def trigger_match_reprocess(user_telegram_id: int) -> None:
    try:
        redis_client = aioredis.from_url(settings.redis.url, decode_responses=True)
        await redis_client.rpush(settings.redis.task_queue_name, str(user_telegram_id))
        await redis_client.close()
        logger.info(f"Queued match reprocessing for user {user_telegram_id}")
    except Exception as e:
        logger.error(f"Failed to queue match reprocessing for user {user_telegram_id}: {e}")
