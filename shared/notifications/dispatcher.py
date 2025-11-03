import asyncio
import json
import logging
import time
from contextlib import asynccontextmanager
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set, Tuple
from enum import Enum

import redis.asyncio as redis
from telegram import Bot
from telegram.error import RetryAfter, TelegramError


class NotificationStatus(Enum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"
    RETRYING = "retrying"


@dataclass
class VacancyMatch:
    id: int
    user_id: int
    vacancy_id: int
    vacancy_title: str
    vacancy_description: str
    vacancy_salary: Optional[str]
    vacancy_location: Optional[str]
    vacancy_company: Optional[str]
    match_score: float
    created_at: datetime
    retry_count: int = 0
    status: str = NotificationStatus.PENDING.value


@dataclass
class NotificationMessage:
    user_id: int
    text: str
    vacancy_matches: List[VacancyMatch]


@dataclass
class DispatcherMetrics:
    total_processed: int = 0
    total_sent: int = 0
    total_failed: int = 0
    total_retries: int = 0
    telegram_rate_limits: int = 0
    processing_time_ms: float = 0.0


class NotificationDispatcher:
    def __init__(
        self,
        redis_url: str,
        telegram_bot_token: str,
        lock_ttl: int = 3600,
        max_retries: int = 3,
        batch_size: int = 10,
        rate_limit_delay: float = 0.1,
        metrics_key: str = "notification_metrics"
    ):
        self.redis_url = redis_url
        self.telegram_bot_token = telegram_bot_token
        self.lock_ttl = lock_ttl
        self.max_retries = max_retries
        self.batch_size = batch_size
        self.rate_limit_delay = rate_limit_delay
        self.metrics_key = metrics_key
        
        self.redis_client: Optional[redis.Redis] = None
        self.bot: Optional[Bot] = None
        self.logger = logging.getLogger(__name__)
        
    async def initialize(self):
        """Initialize Redis connection and Telegram bot."""
        self.redis_client = redis.from_url(self.redis_url, decode_responses=True)
        self.bot = Bot(token=self.telegram_bot_token)
        self.logger.info("Notification dispatcher initialized")
        
    async def close(self):
        """Close connections."""
        if self.redis_client:
            await self.redis_client.close()
        if self.bot:
            await self.bot.close()
            
    @asynccontextmanager
    async def redis_lock(self, key: str, ttl: Optional[int] = None):
        """Redis-based distributed lock with automatic cleanup."""
        if not self.redis_client:
            raise RuntimeError("Redis client not initialized")
            
        lock_key = f"notification_lock:{key}"
        ttl = ttl or self.lock_ttl
        identifier = f"{int(time.time())}-{id(asyncio.current_task())}"
        
        # Try to acquire lock
        acquired = await self.redis_client.set(lock_key, identifier, nx=True, ex=ttl)
        
        if not acquired:
            raise RuntimeError(f"Could not acquire lock for key: {key}")
            
        try:
            yield identifier
        finally:
            # Release lock only if we still own it
            current_identifier = await self.redis_client.get(lock_key)
            if current_identifier == identifier:
                await self.redis_client.delete(lock_key)
                
    async def get_pending_vacancy_matches(self, limit: Optional[int] = None) -> List[VacancyMatch]:
        """Retrieve pending vacancy matches from database."""
        # This would typically query your database
        # For now, we'll use Redis as a simple store
        if not self.redis_client:
            raise RuntimeError("Redis client not initialized")
            
        limit = limit or self.batch_size
        matches = []
        
        # Get pending matches from Redis queue
        pending_keys = await self.redis_client.lrange("pending_matches", 0, limit - 1)
        
        for key in pending_keys:
            data = await self.redis_client.hgetall(f"vacancy_match:{key}")
            if data:
                try:
                    match = VacancyMatch(
                        id=int(data['id']),
                        user_id=int(data['user_id']),
                        vacancy_id=int(data['vacancy_id']),
                        vacancy_title=data['vacancy_title'],
                        vacancy_description=data['vacancy_description'],
                        vacancy_salary=data.get('vacancy_salary'),
                        vacancy_location=data.get('vacancy_location'),
                        vacancy_company=data.get('vacancy_company'),
                        match_score=float(data['match_score']),
                        created_at=datetime.fromisoformat(data['created_at']),
                        retry_count=int(data.get('retry_count', 0)),
                        status=data.get('status', NotificationStatus.PENDING.value)
                    )
                    matches.append(match)
                except (KeyError, ValueError) as e:
                    self.logger.error(f"Error parsing vacancy match {key}: {e}")
                    
        return matches
        
    async def group_matches_by_user(self, matches: List[VacancyMatch]) -> Dict[int, List[VacancyMatch]]:
        """Group vacancy matches by user ID for batch sending."""
        grouped = {}
        for match in matches:
            if match.user_id not in grouped:
                grouped[match.user_id] = []
            grouped[match.user_id].append(match)
        return grouped
        
    def template_message(self, user_matches: List[VacancyMatch]) -> str:
        """Create notification message from vacancy matches."""
        if not user_matches:
            return ""
            
        count = len(user_matches)
        if count == 1:
            match = user_matches[0]
            message = f"🎯 New vacancy match for you!\n\n"
            message += f"📌 {match.vacancy_title}\n"
            if match.vacancy_company:
                message += f"🏢 {match.vacancy_company}\n"
            if match.vacancy_location:
                message += f"📍 {match.vacancy_location}\n"
            if match.vacancy_salary:
                message += f"💰 {match.vacancy_salary}\n"
            message += f"\n{match.vacancy_description[:200]}{'...' if len(match.vacancy_description) > 200 else ''}"
            message += f"\n\nMatch score: {match.match_score:.1%}"
        else:
            message = f"🎯 You have {count} new vacancy matches!\n\n"
            for i, match in enumerate(user_matches[:5], 1):  # Limit to top 5
                message += f"{i}. {match.vacancy_title}"
                if match.vacancy_company:
                    message += f" at {match.vacancy_company}"
                message += f" (score: {match.match_score:.1%})\n"
                
            if count > 5:
                message += f"\n... and {count - 5} more matches"
                
        return message
        
    async def send_telegram_message(self, user_id: int, text: str) -> bool:
        """Send message via Telegram with rate limit handling."""
        if not self.bot:
            raise RuntimeError("Telegram bot not initialized")
            
        try:
            await self.bot.send_message(chat_id=user_id, text=text, parse_mode='HTML')
            await asyncio.sleep(self.rate_limit_delay)  # Base rate limiting
            return True
            
        except RetryAfter as e:
            # Handle Telegram rate limiting with exponential backoff
            retry_after = e.retry_after
            self.logger.warning(f"Telegram rate limit for user {user_id}, waiting {retry_after}s")
            
            # Record rate limit hit
            await self.record_metric("telegram_rate_limits", 1)
            
            # Exponential backoff
            backoff_time = min(retry_after * 2, 60)  # Cap at 60 seconds
            await asyncio.sleep(backoff_time)
            
            # Retry once after rate limit
            try:
                await self.bot.send_message(chat_id=user_id, text=text, parse_mode='HTML')
                return True
            except Exception as retry_error:
                self.logger.error(f"Retry failed for user {user_id}: {retry_error}")
                return False
                
        except TelegramError as e:
            self.logger.error(f"Telegram error for user {user_id}: {e}")
            return False
            
        except Exception as e:
            self.logger.error(f"Unexpected error sending to user {user_id}: {e}")
            return False
            
    async def update_match_status(self, match: VacancyMatch, status: NotificationStatus):
        """Update vacancy match status in storage."""
        if not self.redis_client:
            return
            
        key = f"vacancy_match:{match.id}"
        await self.redis_client.hset(key, "status", status.value)
        
        if status == NotificationStatus.SENT:
            # Remove from pending queue
            await self.redis_client.lrem("pending_matches", 0, str(match.id))
        elif status == NotificationStatus.FAILED:
            # Update retry count
            await self.redis_client.hset(key, "retry_count", match.retry_count)
            
    async def record_metric(self, metric_name: str, value: int):
        """Record metrics in Redis."""
        if not self.redis_client:
            return
            
        metrics_key = f"{self.metrics_key}:{metric_name}"
        await self.redis_client.incrby(metrics_key, value)
        await self.redis_client.expire(metrics_key, 86400)  # 24 hour TTL
        
    async def get_metrics(self) -> DispatcherMetrics:
        """Get current metrics."""
        if not self.redis_client:
            return DispatcherMetrics()
            
        metrics = DispatcherMetrics()
        
        # Get individual metrics
        total_processed = await self.redis_client.get(f"{self.metrics_key}:total_processed")
        total_sent = await self.redis_client.get(f"{self.metrics_key}:total_sent")
        total_failed = await self.redis_client.get(f"{self.metrics_key}:total_failed")
        total_retries = await self.redis_client.get(f"{self.metrics_key}:total_retries")
        telegram_rate_limits = await self.redis_client.get(f"{self.metrics_key}:telegram_rate_limits")
        
        metrics.total_processed = int(total_processed or 0)
        metrics.total_sent = int(total_sent or 0)
        metrics.total_failed = int(total_failed or 0)
        metrics.total_retries = int(total_retries or 0)
        metrics.telegram_rate_limits = int(telegram_rate_limits or 0)
        
        return metrics
        
    async def process_user_batch(self, user_id: int, matches: List[VacancyMatch]) -> Tuple[int, int]:
        """Process a batch of matches for a single user."""
        sent_count = 0
        failed_count = 0
        
        # Check if we already sent notifications for these matches
        lock_key = f"user_vacancy:{user_id}"
        
        try:
            async with self.redis_lock(lock_key, ttl=self.lock_ttl):
                # Filter out already processed matches
                new_matches = []
                for match in matches:
                    match_key = f"{user_id}:{match.vacancy_id}"
                    if not await self.redis_client.exists(f"sent_notification:{match_key}"):
                        new_matches.append(match)
                        
                if not new_matches:
                    self.logger.info(f"No new matches to process for user {user_id}")
                    return sent_count, failed_count
                    
                # Template message
                message_text = self.template_message(new_matches)
                
                # Send message
                success = await self.send_telegram_message(user_id, message_text)
                
                if success:
                    sent_count = len(new_matches)
                    # Mark as sent
                    for match in new_matches:
                        match_key = f"{user_id}:{match.vacancy_id}"
                        await self.redis_client.setex(
                            f"sent_notification:{match_key}", 
                            self.lock_ttl * 24,  # Keep for 24 hours
                            "1"
                        )
                        await self.update_match_status(match, NotificationStatus.SENT)
                        
                    await self.record_metric("total_sent", sent_count)
                    self.logger.info(f"Successfully sent {sent_count} notifications to user {user_id}")
                    
                else:
                    failed_count = len(new_matches)
                    for match in new_matches:
                        match.retry_count += 1
                        if match.retry_count >= self.max_retries:
                            await self.update_match_status(match, NotificationStatus.FAILED)
                        else:
                            await self.update_match_status(match, NotificationStatus.RETRYING)
                            
                    await self.record_metric("total_failed", failed_count)
                    await self.record_metric("total_retries", failed_count)
                    self.logger.error(f"Failed to send {failed_count} notifications to user {user_id}")
                    
        except RuntimeError as e:
            # Lock acquisition failed - skip this user
            self.logger.warning(f"Could not acquire lock for user {user_id}: {e}")
            return 0, len(matches)
            
        return sent_count, failed_count
        
    async def dispatch_notifications(self) -> DispatcherMetrics:
        """Main dispatch method - process pending notifications."""
        start_time = time.time()
        metrics = DispatcherMetrics()
        
        try:
            # Get pending matches
            pending_matches = await self.get_pending_vacancy_matches(self.batch_size)
            metrics.total_processed = len(pending_matches)
            
            if not pending_matches:
                self.logger.info("No pending notifications to process")
                return metrics
                
            await self.record_metric("total_processed", len(pending_matches))
            
            # Group by user
            user_matches = await self.group_matches_by_user(pending_matches)
            
            # Process each user's batch
            total_sent = 0
            total_failed = 0
            
            for user_id, matches in user_matches.items():
                sent, failed = await self.process_user_batch(user_id, matches)
                total_sent += sent
                total_failed += failed
                
                # Small delay between users to avoid bursts
                await asyncio.sleep(self.rate_limit_delay)
                
            metrics.total_sent = total_sent
            metrics.total_failed = total_failed
            
            metrics.processing_time_ms = (time.time() - start_time) * 1000
            
            self.logger.info(
                f"Dispatch complete: {metrics.total_processed} processed, "
                f"{metrics.total_sent} sent, {metrics.total_failed} failed, "
                f"{metrics.processing_time_ms:.2f}ms"
            )
            
            return metrics
            
        except Exception as e:
            self.logger.error(f"Error in notification dispatch: {e}")
            metrics.processing_time_ms = (time.time() - start_time) * 1000
            return metrics
            
    async def run_worker_loop(self, interval: int = 30):
        """Run the dispatcher as a continuous worker."""
        self.logger.info(f"Starting notification dispatcher worker with {interval}s interval")
        
        while True:
            try:
                metrics = await self.dispatch_notifications()
                
                # Log structured metrics
                log_data = {
                    "event": "notification_dispatch_complete",
                    "metrics": asdict(metrics),
                    "timestamp": datetime.utcnow().isoformat()
                }
                self.logger.info(json.dumps(log_data))
                
            except Exception as e:
                self.logger.error(f"Worker loop error: {e}")
                
            await asyncio.sleep(interval)


# Background task runner for integration with workers
async def run_notification_dispatcher(
    redis_url: str,
    telegram_bot_token: str,
    interval: int = 30,
    **kwargs
):
    """Background task that runs the notification dispatcher."""
    dispatcher = NotificationDispatcher(
        redis_url=redis_url,
        telegram_bot_token=telegram_bot_token,
        **kwargs
    )
    
    try:
        await dispatcher.initialize()
        await dispatcher.run_worker_loop(interval)
    finally:
        await dispatcher.close()
