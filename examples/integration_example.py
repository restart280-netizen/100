"""
Example integration of the notification dispatcher with existing systems.
This shows how to integrate the dispatcher with your database and worker infrastructure.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from typing import List, Optional

# Assume you have existing database models
class DatabaseVacancyMatch:
    """Example database model for vacancy matches."""
    def __init__(self, **kwargs):
        self.id = kwargs.get('id')
        self.user_id = kwargs.get('user_id')
        self.vacancy_id = kwargs.get('vacancy_id')
        self.vacancy_title = kwargs.get('vacancy_title')
        self.vacancy_description = kwargs.get('vacancy_description')
        self.vacancy_salary = kwargs.get('vacancy_salary')
        self.vacancy_location = kwargs.get('vacancy_location')
        self.vacancy_company = kwargs.get('vacancy_company')
        self.match_score = kwargs.get('match_score')
        self.created_at = kwargs.get('created_at')
        self.retry_count = kwargs.get('retry_count', 0)
        self.status = kwargs.get('status', 'pending')


class Database:
    """Example database wrapper."""
    def __init__(self, connection_string: str):
        self.connection_string = connection_string
        
    async def get_pending_matches(self, limit: int = 10) -> List[DatabaseVacancyMatch]:
        """
        Query your actual database for pending vacancy matches.
        
        This is an example - replace with your actual database query.
        """
        # Example SQL query:
        # SELECT * FROM vacancy_matches 
        # WHERE status = 'pending' 
        # ORDER BY created_at ASC 
        # LIMIT $1
        
        # For demonstration, we'll return some mock data
        return [
            DatabaseVacancyMatch(
                id=1,
                user_id=12345,
                vacancy_id=1001,
                vacancy_title="Senior Python Developer",
                vacancy_description="Great opportunity for experienced Python developer",
                vacancy_salary="180000 RUB",
                vacancy_location="Moscow",
                vacancy_company="Tech Corp",
                match_score=0.92,
                created_at=datetime.utcnow() - timedelta(minutes=30)
            ),
            DatabaseVacancyMatch(
                id=2,
                user_id=67890,
                vacancy_id=1002,
                vacancy_title="Data Scientist",
                vacancy_description="Join our data science team",
                vacancy_salary="200000 RUB",
                vacancy_location="Remote",
                vacancy_company="DataScience Co",
                match_score=0.88,
                created_at=datetime.utcnow() - timedelta(minutes=45)
            )
        ]
    
    async def update_match_status(self, match_id: int, status: str, retry_count: int = None):
        """
        Update match status in your database.
        
        Example SQL:
        UPDATE vacancy_matches 
        SET status = $1, retry_count = COALESCE($2, retry_count)
        WHERE id = $3
        """
        pass


class CustomNotificationDispatcher:
    """
    Custom dispatcher that integrates with your existing database.
    """
    
    def __init__(self, database: Database, redis_url: str, telegram_bot_token: str):
        from shared.notifications.dispatcher import NotificationDispatcher, VacancyMatch, NotificationStatus
        
        self.database = database
        self.base_dispatcher = NotificationDispatcher(
            redis_url=redis_url,
            telegram_bot_token=telegram_bot_token
        )
        self.logger = logging.getLogger(__name__)
    
    async def initialize(self):
        """Initialize the dispatcher."""
        await self.base_dispatcher.initialize()
    
    async def close(self):
        """Close connections."""
        await self.base_dispatcher.close()
    
    async def get_pending_vacancy_matches(self, limit: Optional[int] = None) -> List['VacancyMatch']:
        """Get pending matches from your database."""
        # Query your database
        db_matches = await self.database.get_pending_matches(limit or self.base_dispatcher.batch_size)
        
        # Convert to dispatcher model
        matches = []
        for db_match in db_matches:
            from shared.notifications.dispatcher import VacancyMatch
            match = VacancyMatch(
                id=db_match.id,
                user_id=db_match.user_id,
                vacancy_id=db_match.vacancy_id,
                vacancy_title=db_match.vacancy_title,
                vacancy_description=db_match.vacancy_description,
                vacancy_salary=db_match.vacancy_salary,
                vacancy_location=db_match.vacancy_location,
                vacancy_company=db_match.vacancy_company,
                match_score=db_match.match_score,
                created_at=db_match.created_at,
                retry_count=db_match.retry_count,
                status=db_match.status
            )
            matches.append(match)
        
        return matches
    
    async def update_match_status(self, match, status):
        """Update match status in your database."""
        from shared.notifications.dispatcher import NotificationStatus
        
        # Update in database
        await self.database.update_match_status(
            match.id, 
            status.value,
            match.retry_count if status == NotificationStatus.RETRYING else None
        )
        
        # Also update in Redis for idempotency
        await self.base_dispatcher.update_match_status(match, status)
    
    async def dispatch_notifications(self):
        """Dispatch notifications using your database."""
        # Override the get_pending_vacancy_matches method temporarily
        original_method = self.base_dispatcher.get_pending_vacancy_matches
        self.base_dispatcher.get_pending_vacancy_matches = self.get_pending_vacancy_matches
        
        # Override the update_match_status method
        original_update = self.base_dispatcher.update_match_status
        self.base_dispatcher.update_match_status = self.update_match_status
        
        try:
            # Run the dispatch
            metrics = await self.base_dispatcher.dispatch_notifications()
            return metrics
        finally:
            # Restore original methods
            self.base_dispatcher.get_pending_vacancy_matches = original_method
            self.base_dispatcher.update_match_status = original_update


# Example worker integration
class ExistingWorkerSystem:
    """Example of integrating with existing worker infrastructure."""
    
    def __init__(self):
        # Initialize your existing components
        self.database = Database("postgresql://user:pass@localhost/db")
        self.notification_dispatcher = CustomNotificationDispatcher(
            database=self.database,
            redis_url="redis://localhost:6379/0",
            telegram_bot_token="your_bot_token"
        )
    
    async def process_notifications_task(self):
        """Task that can be added to your existing worker queue."""
        try:
            await self.notification_dispatcher.initialize()
            
            # Run a single dispatch cycle
            metrics = await self.notification_dispatcher.dispatch_notifications()
            
            self.logger.info(f"Notification dispatch complete: {metrics}")
            
            return {
                "success": True,
                "metrics": metrics,
                "processed_at": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            self.logger.error(f"Notification dispatch failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "processed_at": datetime.utcnow().isoformat()
            }
        finally:
            await self.notification_dispatcher.close()


# Example usage
async def main():
    """Example of how to use the integrated dispatcher."""
    logging.basicConfig(level=logging.INFO)
    
    # Initialize the system
    worker_system = ExistingWorkerSystem()
    
    # Run the notification task
    result = await worker_system.process_notifications_task()
    
    print(f"Task result: {result}")


# Example of integration with Celery or other task queues
def create_notification_task():
    """Create a Celery task for notifications."""
    try:
        from celery import Celery
        
        app = Celery('notifications')
        
        @app.task(bind=True, max_retries=3)
        def send_notifications(self):
            """Celery task for sending notifications."""
            import asyncio
            
            try:
                worker_system = ExistingWorkerSystem()
                result = asyncio.run(worker_system.process_notifications_task())
                return result
                
            except Exception as exc:
                # Retry with exponential backoff
                countdown = 2 ** self.request.retries
                self.retry(countdown=countdown, exc=exc)
                
        return send_notifications
        
    except ImportError:
        print("Celery not available - example task not created")
        return None


if __name__ == "__main__":
    # Run the example
    asyncio.run(main())
