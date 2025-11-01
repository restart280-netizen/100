from celery import Celery
from sqlalchemy.orm import Session
from src.database import SessionLocal
from src.ingest_service import IngestService
from src.notification_service import NotificationService
from src.bot_client import MockBotClient
from src.schemas import RawMessage
from typing import List
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create Celery app
celery_app = Celery("vacancy_worker")
celery_app.config_from_object({
    "broker_url": "redis://localhost:6379/0",
    "result_backend": "redis://localhost:6379/0",
    "task_serializer": "json",
    "accept_content": ["json"],
    "result_serializer": "json",
    "timezone": "UTC",
})


@celery_app.task(bind=True, max_retries=3)
def process_raw_messages_task(self, messages_data: List[dict]) -> dict:
    """Process raw messages and create vacancies"""
    try:
        db = SessionLocal()
        ingest_service = IngestService(db)
        
        # Convert dict messages to RawMessage objects
        messages = [RawMessage(**msg_data) for msg_data in messages_data]
        
        processed_vacancies = ingest_service.process_raw_messages(messages)
        
        db.close()
        
        return {
            "status": "success",
            "processed_count": len(processed_vacancies),
            "vacancy_ids": [v.id for v in processed_vacancies]
        }
        
    except Exception as exc:
        logger.error(f"Task failed: {exc}")
        raise self.retry(exc=exc, countdown=60)


@celery_app.task(bind=True, max_retries=3)
def send_notifications_task(self) -> dict:
    """Send pending notifications"""
    try:
        db = SessionLocal()
        bot_client = MockBotClient()
        notification_service = NotificationService(db, bot_client)
        
        notifications_sent = notification_service.process_pending_notifications()
        
        db.close()
        
        return {
            "status": "success",
            "notifications_sent": notifications_sent
        }
        
    except Exception as exc:
        logger.error(f"Notification task failed: {exc}")
        raise self.retry(exc=exc, countdown=60)


@celery_app.task
def backfill_checkpoints_task(channel_id: int, checkpoint_data: str) -> dict:
    """Handle backfill checkpoint logic"""
    try:
        db = SessionLocal()
        ingest_service = IngestService(db)
        
        # Simulate backfill logic
        should_backfill = ingest_service.should_backfill(channel_id, checkpoint_data)
        
        if should_backfill:
            # Simulate backfill processing
            logger.info(f"Starting backfill for channel {channel_id}")
            # In real implementation, would fetch and process historical messages
        
        db.close()
        
        return {
            "status": "success",
            "channel_id": channel_id,
            "should_backfill": should_backfill
        }
        
    except Exception as exc:
        logger.error(f"Backfill task failed: {exc}")
        raise exc