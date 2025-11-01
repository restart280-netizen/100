from sqlalchemy.orm import Session
from src.models import Vacancy, Channel
from src.repositories import VacancyRepository, ChannelRepository, IngestCheckpointRepository
from src.schemas import RawMessage, IngestCheckpointBase
from typing import List, Optional
import logging
import uuid

logger = logging.getLogger(__name__)


class IngestService:
    def __init__(self, db: Session):
        self.db = db
        self.vacancy_repo = VacancyRepository(db)
        self.checkpoint_repo = IngestCheckpointRepository(db)
    
    def process_raw_messages(self, messages: List[RawMessage]) -> List[Vacancy]:
        processed_vacancies = []
        
        for message in messages:
            try:
                # Get or create channel
                channel = self._get_or_create_channel(message.channel_name)
                
                # Check if vacancy already exists
                existing = self.vacancy_repo.get_by_external_id(
                    message.external_id, channel.id
                )
                
                if existing:
                    logger.info(f"Vacancy {message.external_id} already exists, skipping")
                    continue
                
                # Create vacancy
                vacancy_data = {
                    "channel_id": channel.id,
                    "external_id": message.external_id,
                    "title": message.title,
                    "description": message.description,
                    "company": message.company,
                    "location": message.location,
                    "salary": message.salary,
                    "raw_data": message.raw_content,
                }
                
                vacancy = self.vacancy_repo.create(vacancy_data)
                processed_vacancies.append(vacancy)
                
                logger.info(f"Processed vacancy: {vacancy.title} ({vacancy.id})")
                
            except Exception as e:
                logger.error(f"Error processing message {message.external_id}: {e}")
                continue
        
        return processed_vacancies
    
    def _get_or_create_channel(self, channel_name: str) -> Channel:
        channel = self.vacancy_repo.db.query(Channel).filter(Channel.name == channel_name).first()
        
        if not channel:
            from src.schemas import ChannelCreate
            channel_data = ChannelCreate(name=channel_name)
            channel_repo = ChannelRepository(self.db)
            channel = channel_repo.create(channel_data)
            logger.info(f"Created new channel: {channel_name}")
        
        return channel
    
    def save_checkpoint(self, channel_id: int, last_processed_id: str, checkpoint_data: Optional[str] = None):
        checkpoint_data = IngestCheckpointBase(
            channel_id=channel_id,
            last_processed_id=last_processed_id,
            checkpoint_data=checkpoint_data
        )
        self.checkpoint_repo.upsert(checkpoint_data)
        logger.info(f"Saved checkpoint for channel {channel_id}: {last_processed_id}")
    
    def get_checkpoint(self, channel_id: int) -> Optional[str]:
        checkpoint = self.checkpoint_repo.get_by_channel(channel_id)
        return checkpoint.last_processed_id if checkpoint else None
    
    def should_backfill(self, channel_id: int, checkpoint_data: Optional[str] = None) -> bool:
        # Implement backfill logic based on checkpoint data
        # For demo purposes, we'll backfill if no checkpoint exists
        return self.get_checkpoint(channel_id) is None


# ChannelRepository is already imported at the top