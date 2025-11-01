"""Notification dispatcher for processing and sending vacancy matches."""

import asyncio
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from aiogram import Bot
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, and_
import redis.asyncio as aioredis

from .models import get_db, VacancyMatch, User
from .config import get_bot_settings
from .handlers import send_vacancy_notification
from shared.logging import get_logger

logger = get_logger(__name__)


class NotificationDispatcher:
    """Dispatcher for processing and sending vacancy notifications."""
    
    def __init__(self, bot: Bot, redis_client: aioredis.Redis):
        self.bot = bot
        self.redis = redis_client
        self.running = False
        self._task: Optional[asyncio.Task] = None
    
    async def start(self):
        """Start the notification dispatcher."""
        if self.running:
            return
        
        self.running = True
        self._task = asyncio.create_task(self._notification_loop())
        logger.info("Notification dispatcher started")
    
    async def stop(self):
        """Stop the notification dispatcher."""
        self.running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
        logger.info("Notification dispatcher stopped")
    
    async def _notification_loop(self):
        """Main notification processing loop."""
        settings = get_bot_settings()
        while self.running:
            try:
                await self._process_pending_notifications()
                await asyncio.sleep(settings.notification_check_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(
                    "Error in notification loop",
                    error=str(e),
                    error_type=type(e).__name__
                )
                await asyncio.sleep(30)  # Back off on error
    
    async def _process_pending_notifications(self):
        """Process pending vacancy notifications."""
        async with get_db() as db_session:
            # Get pending notifications for users with enabled notifications
            result = await db_session.execute(
                select(VacancyMatch, User)
                .join(User, VacancyMatch.user_id == User.id)
                .where(
                    and_(
                        VacancyMatch.status == "pending",
                        User.notifications_enabled == True,
                        User.is_active == True
                    )
                )
                .order_by(VacancyMatch.created_at)
                .limit(settings.max_notifications_per_batch)
            )
            
            pending_matches = result.all()
            
            if not pending_matches:
                return
            
            logger.info(
                "Processing pending notifications",
                count=len(pending_matches)
            )
            
            # Process each notification
            for vacancy_match, user in pending_matches:
                try:
                    await self._send_notification(db_session, vacancy_match, user)
                except Exception as e:
                    logger.error(
                        "Error sending notification",
                        error=str(e),
                        vacancy_match_id=vacancy_match.id,
                        user_id=user.telegram_id
                    )
                    await self._mark_notification_failed(db_session, vacancy_match)
    
    async def _send_notification(self, db_session: AsyncSession, vacancy_match: VacancyMatch, user: User):
        """Send a single notification."""
        # Check if user is rate limited for notifications
        if await self._is_notification_rate_limited(user.telegram_id):
            logger.info(
                "User notification rate limited",
                user_id=user.telegram_id
            )
            return
        
        try:
            # Send notification
            await send_vacancy_notification(user.telegram_id, vacancy_match.vacancy_data)
            
            # Mark as sent
            await self._mark_notification_sent(db_session, vacancy_match)
            
            logger.info(
                "Notification sent successfully",
                vacancy_match_id=vacancy_match.id,
                user_id=user.telegram_id
            )
            
        except Exception as e:
            logger.error(
                "Failed to send notification",
                error=str(e),
                vacancy_match_id=vacancy_match.id,
                user_id=user.telegram_id
            )
            await self._mark_notification_failed(db_session, vacancy_match)
    
    async def _mark_notification_sent(self, db_session: AsyncSession, vacancy_match: VacancyMatch):
        """Mark notification as sent."""
        vacancy_match.status = "sent"
        vacancy_match.sent_at = datetime.utcnow()
        vacancy_match.notification_attempts += 1
        vacancy_match.last_notification_attempt = datetime.utcnow()
        await db_session.commit()
    
    async def _mark_notification_failed(self, db_session: AsyncSession, vacancy_match: VacancyMatch):
        """Mark notification as failed."""
        vacancy_match.notification_attempts += 1
        vacancy_match.last_notification_attempt = datetime.utcnow()
        
        # Mark as permanently failed after 3 attempts
        if vacancy_match.notification_attempts >= 3:
            vacancy_match.status = "failed"
        
        await db_session.commit()
    
    async def _is_notification_rate_limited(self, user_id: int) -> bool:
        """Check if user is rate limited for notifications."""
        try:
            # Use Redis for rate limiting
            key = f"notification_rate_limit:{user_id}"
            current_count = await self.redis.get(key)
            
            if current_count is None:
                # First notification in this window
                await self.redis.setex(key, 3600, 1)  # 1 hour window
                return False
            
            count = int(current_count)
            if count >= 5:  # Max 5 notifications per hour
                return True
            
            # Increment counter
            await self.redis.incr(key)
            return False
            
        except Exception as e:
            logger.error(
                "Error checking notification rate limit",
                error=str(e),
                user_id=user_id
            )
            # Fail open - allow notification if Redis is down
            return False
    
    async def add_vacancy_match(self, user_id: int, vacancy_data: Dict[str, Any], match_score: int = None):
        """Add a new vacancy match for a user."""
        async with get_db() as db_session:
            # Check if this vacancy already exists for the user
            vacancy_id = vacancy_data.get("id", str(hash(str(vacancy_data))))
            
            result = await db_session.execute(
                select(VacancyMatch).where(
                    and_(
                        VacancyMatch.user_id == user_id,
                        VacancyMatch.vacancy_id == vacancy_id,
                        VacancyMatch.status.in_(["pending", "sent"])
                    )
                )
            )
            existing_match = result.scalar_one_or_none()
            
            if existing_match:
                logger.debug(
                    "Vacancy match already exists",
                    vacancy_id=vacancy_id,
                    user_id=user_id
                )
                return existing_match
            
            # Create new vacancy match
            vacancy_match = VacancyMatch(
                user_id=user_id,
                vacancy_id=vacancy_id,
                vacancy_data=vacancy_data,
                match_score=match_score,
                status="pending"
            )
            
            db_session.add(vacancy_match)
            await db_session.commit()
            await db_session.refresh(vacancy_match)
            
            logger.info(
                "New vacancy match added",
                vacancy_match_id=vacancy_match.id,
                user_id=user_id,
                vacancy_id=vacancy_id
            )
            
            return vacancy_match
    
    async def get_user_stats(self, user_id: int) -> Dict[str, int]:
        """Get notification statistics for a user."""
        async with get_db() as db_session:
            from sqlalchemy import func
            
            result = await db_session.execute(
                select(
                    func.count(VacancyMatch.id).label('total'),
                    func.sum(func.case((VacancyMatch.status == 'sent', 1), else_=0)).label('sent'),
                    func.sum(func.case((VacancyMatch.status == 'pending', 1), else_=0)).label('pending'),
                    func.sum(func.case((VacancyMatch.status == 'failed', 1), else_=0)).label('failed')
                ).where(VacancyMatch.user_id == user_id)
            )
            stats = result.first()
            
            return {
                'total': stats.total or 0,
                'sent': stats.sent or 0,
                'pending': stats.pending or 0,
                'failed': stats.failed or 0
            }
    
    async def cleanup_old_matches(self, days: int = 30):
        """Clean up old vacancy matches."""
        async with get_db() as db_session:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            
            # Delete old matches
            from sqlalchemy import delete
            
            await db_session.execute(
                delete(VacancyMatch).where(
                    and_(
                        VacancyMatch.created_at < cutoff_date,
                        VacancyMatch.status.in_(["sent", "failed"])
                    )
                )
            )
            await db_session.commit()
            
            logger.info(
                "Cleaned up old vacancy matches",
                days=days,
                cutoff_date=cutoff_date.isoformat()
            )


class NotificationQueue:
    """Queue for managing notification processing."""
    
    def __init__(self, redis_client: aioredis.Redis):
        self.redis = redis_client
        self.queue_key = "notification_queue"
        self.processing_key = "notification_processing"
    
    async def enqueue(self, user_id: int, vacancy_data: Dict[str, Any], priority: int = 0):
        """Add notification to queue."""
        import json
        
        item = {
            "user_id": user_id,
            "vacancy_data": vacancy_data,
            "priority": priority,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        # Add to Redis list
        await self.redis.lpush(self.queue_key, json.dumps(item))
        
        logger.debug(
            "Notification queued",
            user_id=user_id,
            priority=priority
        )
    
    async def dequeue(self, timeout: int = 5) -> Optional[Dict[str, Any]]:
        """Get next notification from queue."""
        import json
        
        # Use BRPOP for blocking pop with timeout
        result = await self.redis.brpop(self.queue_key, timeout=timeout)
        
        if result:
            _, item_json = result
            return json.loads(item_json)
        
        return None
    
    async def size(self) -> int:
        """Get queue size."""
        return await self.redis.llen(self.queue_key)
    
    async def clear(self):
        """Clear the queue."""
        await self.redis.delete(self.queue_key)