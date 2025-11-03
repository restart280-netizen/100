"""
Worker script to process match reprocessing tasks from Redis queue.
This would typically run as a separate process/service.
"""

import asyncio
import logging

import redis.asyncio as aioredis
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import async_session_maker
from app.models import Filter, User

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def reprocess_matches_for_user(session: AsyncSession, telegram_id: int) -> None:
    result = await session.execute(
        select(User, Filter)
        .join(Filter, User.id == Filter.user_id)
        .where(User.telegram_id == telegram_id)
    )
    row = result.first()

    if not row:
        logger.warning(f"User with telegram_id={telegram_id} not found")
        return

    user, filter_ = row
    logger.info(f"Reprocessing matches for user {user.telegram_id} (username: {user.username})")
    logger.info(f"  Profession categories: {filter_.profession_categories}")
    logger.info(f"  Locations: {filter_.locations}")
    logger.info(f"  Salary floor: {filter_.salary_floor}")
    logger.info(f"  Employment types: {filter_.employment_types}")
    logger.info(f"  Work formats: {filter_.work_formats}")
    logger.info(f"  Experience levels: {filter_.experience_levels}")


async def process_queue() -> None:
    redis_client = aioredis.from_url(settings.redis.url, decode_responses=True)
    queue_name = settings.redis.task_queue_name

    logger.info(f"Worker started, listening on queue: {queue_name}")

    try:
        while True:
            result = await redis_client.blpop(queue_name, timeout=5)
            if result:
                _, telegram_id_str = result
                telegram_id = int(telegram_id_str)
                logger.info(f"Processing reprocess task for user {telegram_id}")

                async with async_session_maker() as session:
                    await reprocess_matches_for_user(session, telegram_id)

                logger.info(f"Finished processing for user {telegram_id}")
            else:
                await asyncio.sleep(1)
    except KeyboardInterrupt:
        logger.info("Worker shutting down...")
    finally:
        await redis_client.close()


if __name__ == "__main__":
    asyncio.run(process_queue())
