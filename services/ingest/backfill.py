import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Optional, Protocol
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError

from shared.config.backfill import BackfillConfig
from shared.db.models import Channel, RawMessage, ChannelState
from shared.db.repositories.channel import ChannelRepository
from shared.db.repositories.channel_state import ChannelStateRepository
from services.ingest.metrics import BackfillMetrics
from services.ingest.rate_limiter import RateLimiter

logger = logging.getLogger(__name__)


class MessageFetcher(Protocol):
    async def fetch_messages(
        self, channel_id: int, limit: int, offset_id: Optional[int] = None
    ) -> List[dict]:
        ...


class BackfillService:
    def __init__(
        self,
        session: AsyncSession,
        message_fetcher: MessageFetcher,
        config: Optional[BackfillConfig] = None,
    ):
        self.session = session
        self.message_fetcher = message_fetcher
        self.config = config or BackfillConfig.from_env()
        self.channel_repo = ChannelRepository(session)
        self.state_repo = ChannelStateRepository(session)
        self.metrics = BackfillMetrics()
        self.message_rate_limiter = RateLimiter(
            rate=self.config.rate_limit_messages_per_second
        )
        self.channel_rate_limiter = RateLimiter(
            rate=self.config.rate_limit_channels_per_minute / 60.0
        )

    async def backfill_all_channels(self) -> None:
        if not self.config.enabled:
            logger.info("Backfill is disabled, skipping")
            return

        logger.info("Starting backfill for all monitored channels")
        channels = await self.channel_repo.get_monitored_channels(limit=1000)
        
        if not channels:
            logger.info("No monitored channels found for backfill")
            return

        logger.info(f"Found {len(channels)} monitored channels for backfill")
        
        semaphore = asyncio.Semaphore(self.config.concurrency)
        tasks = [
            self._backfill_channel_with_semaphore(channel, semaphore)
            for channel in channels
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        success_count = sum(1 for r in results if r is True)
        error_count = sum(1 for r in results if isinstance(r, Exception))
        
        logger.info(
            f"Backfill completed: {success_count} successful, {error_count} failed"
        )

    async def _backfill_channel_with_semaphore(
        self, channel: Channel, semaphore: asyncio.Semaphore
    ) -> bool:
        async with semaphore:
            await self.channel_rate_limiter.acquire()
            return await self.backfill_channel(channel)

    async def backfill_channel(self, channel: Channel) -> bool:
        channel_id = channel.id
        telegram_id = channel.telegram_id
        
        logger.info(
            f"Starting backfill for channel {channel.title} "
            f"(id={channel_id}, telegram_id={telegram_id})"
        )
        
        try:
            state = await self.state_repo.get_by_channel_id(channel_id)
            if not state:
                state = await self.state_repo.create_or_update(
                    channel_id=channel_id,
                    backfill_depth=self.config.backfill_depth,
                )
                await self.session.commit()

            if state.backfill_failure_count >= self.config.failure_threshold:
                logger.warning(
                    f"Channel {channel.title} (id={channel_id}) has "
                    f"{state.backfill_failure_count} consecutive failures, "
                    f"last error: {state.last_backfill_error}"
                )

            depth = state.backfill_depth or self.config.backfill_depth
            
            offset_id = None
            if state.last_message_id:
                offset_id = state.last_message_id - self.config.gap_detection_window
                if offset_id < 0:
                    offset_id = None

            messages = await self._fetch_messages_with_rate_limit(
                telegram_id, depth, offset_id
            )
            
            if not messages:
                logger.info(
                    f"No messages to backfill for channel {channel.title} (id={channel_id})"
                )
                await self.state_repo.record_backfill_success(channel_id)
                await self.session.commit()
                return True

            logger.info(
                f"Fetched {len(messages)} messages for channel {channel.title} (id={channel_id})"
            )

            inserted_count = await self._insert_messages(channel_id, messages, state)
            
            await self.state_repo.record_backfill_success(channel_id)
            await self.session.commit()
            
            self.metrics.record_backfill_success(channel_id, inserted_count)
            
            logger.info(
                f"Successfully backfilled {inserted_count} messages for channel "
                f"{channel.title} (id={channel_id})"
            )
            
            return True

        except Exception as e:
            error_msg = str(e)
            logger.error(
                f"Error backfilling channel {channel.title} (id={channel_id}): {error_msg}",
                exc_info=True,
            )
            
            try:
                await self.state_repo.record_backfill_failure(channel_id, error_msg)
                await self.session.commit()
            except Exception as commit_error:
                logger.error(
                    f"Failed to record backfill failure for channel {channel_id}: {commit_error}"
                )
                await self.session.rollback()
            
            self.metrics.record_backfill_error(channel_id, error_msg)
            
            return False

    async def _fetch_messages_with_rate_limit(
        self, telegram_id: int, limit: int, offset_id: Optional[int]
    ) -> List[dict]:
        messages = []
        remaining = limit
        batch_size = min(100, limit)
        
        while remaining > 0:
            await self.message_rate_limiter.acquire()
            
            batch = await self.message_fetcher.fetch_messages(
                channel_id=telegram_id,
                limit=min(batch_size, remaining),
                offset_id=offset_id,
            )
            
            if not batch:
                break
            
            messages.extend(batch)
            remaining -= len(batch)
            
            if len(batch) < batch_size:
                break
            
            offset_id = batch[-1].get("message_id")
        
        return messages

    async def _insert_messages(
        self, channel_id: int, messages: List[dict], state: ChannelState
    ) -> int:
        inserted_count = 0
        batch_count = 0
        last_message_id = state.last_message_id
        last_message_timestamp = state.last_message_timestamp
        
        for msg_data in messages:
            try:
                message_id = msg_data.get("message_id")
                message_timestamp = msg_data.get("timestamp")
                
                if message_timestamp and isinstance(message_timestamp, str):
                    message_timestamp = datetime.fromisoformat(message_timestamp)
                
                raw_message = RawMessage(
                    channel_id=channel_id,
                    message_id=message_id,
                    text=msg_data.get("text"),
                    raw_data=msg_data,
                    created_at=message_timestamp or datetime.utcnow(),
                )
                
                self.session.add(raw_message)
                await self.session.flush()
                
                inserted_count += 1
                batch_count += 1
                
                if not last_message_id or message_id > last_message_id:
                    last_message_id = message_id
                    last_message_timestamp = message_timestamp or datetime.utcnow()
                
                if batch_count >= self.config.checkpoint_batch_size:
                    await self.state_repo.update_checkpoint(
                        channel_id=channel_id,
                        last_message_id=last_message_id,
                        last_message_timestamp=last_message_timestamp,
                        increment_backfilled=batch_count,
                    )
                    await self.session.commit()
                    batch_count = 0
                    
            except IntegrityError:
                await self.session.rollback()
                logger.debug(
                    f"Message {msg_data.get('message_id')} already exists for "
                    f"channel {channel_id}, skipping"
                )
            except Exception as e:
                await self.session.rollback()
                logger.error(
                    f"Error inserting message {msg_data.get('message_id')} for "
                    f"channel {channel_id}: {e}"
                )
        
        if batch_count > 0:
            await self.state_repo.update_checkpoint(
                channel_id=channel_id,
                last_message_id=last_message_id,
                last_message_timestamp=last_message_timestamp,
                increment_backfilled=batch_count,
            )
        
        return inserted_count

    async def resume_from_checkpoint(self, channel_id: int) -> bool:
        logger.info(f"Resuming backfill from checkpoint for channel {channel_id}")
        
        channel = await self.channel_repo.get(channel_id)
        if not channel:
            logger.error(f"Channel {channel_id} not found")
            return False
        
        return await self.backfill_channel(channel)

    async def run_scheduled_backfill(self) -> None:
        if not self.config.enabled or not self.config.backfill_interval_seconds:
            logger.info("Scheduled backfill is disabled")
            return
        
        logger.info(
            f"Starting scheduled backfill loop with interval "
            f"{self.config.backfill_interval_seconds} seconds"
        )
        
        while True:
            try:
                await self.backfill_all_channels()
            except Exception as e:
                logger.error(f"Error in scheduled backfill: {e}", exc_info=True)
            
            await asyncio.sleep(self.config.backfill_interval_seconds)
