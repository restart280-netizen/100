from sqlalchemy.orm import Session
from sqlalchemy import func
from src.models import Vacancy, VacancyMatch
from src.repositories import VacancyRepository, VacancyMatchRepository
from src.bot_client import BotClient
from typing import List
import logging

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, db: Session, bot_client: BotClient):
        self.db = db
        self.bot_client = bot_client
        self.vacancy_repo = VacancyRepository(db)
        self.match_repo = VacancyMatchRepository(db)
    
    async def process_pending_notifications(self) -> int:
        unnotified_matches = self.match_repo.get_unnotified()
        notifications_sent = 0
        
        for match in unnotified_matches:
            vacancy = self.vacancy_repo.get_by_id(match.vacancy_id)
            if vacancy and vacancy.channel:
                message = self._format_vacancy_message(vacancy)
                success = await self.bot_client.send_message(
                    vacancy.channel.webhook_url or vacancy.channel.name,
                    message
                )
                
                if success:
                    self.match_repo.mark_notified(match.id)
                    notifications_sent += 1
                    logger.info(f"Sent notification for vacancy {vacancy.id} to user {match.user_id}")
                else:
                    logger.error(f"Failed to send notification for vacancy {vacancy.id}")
        
        return notifications_sent
    
    def _format_vacancy_message(self, vacancy: Vacancy) -> str:
        message = f"🔥 New Vacancy Match! 🔥\n\n"
        message += f"📌 {vacancy.title}\n"
        
        if vacancy.company:
            message += f"🏢 {vacancy.company}\n"
        
        if vacancy.location:
            message += f"📍 {vacancy.location}\n"
        
        if vacancy.salary:
            message += f"💰 {vacancy.salary}\n"
        
        if vacancy.description:
            message += f"\n{vacancy.description[:200]}...\n"
        
        message += f"\nID: {vacancy.external_id}"
        return message
    
    async def send_test_message(self, channel: str, message: str) -> bool:
        return await self.bot_client.send_message(channel, message)