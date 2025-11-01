#!/usr/bin/env python3
"""Sample data generator for testing metrics functionality."""

import asyncio
import random
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession

from services.api.models.database import Vacancy, VacancyMatch, DedupKey, Notification, AsyncSessionLocal
from shared.logging import configure_logging, get_logger

# Configure logging
configure_logging(level="INFO", json_format=False, service_name="sample-data")
logger = get_logger(__name__)


# Sample data
SAMPLE_COMPANIES = [
    "Tech Corp", "Startup Inc", "Digital Solutions", "Cloud Systems", 
    "Data Analytics", "AI Innovations", "Web Services", "Mobile First"
]

SAMPLE_TITLES = [
    "Software Engineer", "Senior Developer", "Product Manager", 
    "Data Scientist", "DevOps Engineer", "UX Designer", 
    "Backend Developer", "Frontend Developer", "Full Stack Developer"
]

SAMPLE_LOCATIONS = [
    "Remote", "New York", "San Francisco", "London", "Berlin", 
    "Tokyo", "Sydney", "Toronto", "Amsterdam", "Singapore"
]

ROLE_CATEGORIES = [
    "engineering", "management", "design", "sales", "marketing", "hr"
]

CHANNELS = ["telegram", "email", "slack", "discord"]

USER_IDS = [f"user_{i}" for i in range(1, 101)]


async def create_sample_vacancies(db: AsyncSession, count: int = 1000):
    """Create sample vacancy data."""
    logger.info(f"Creating {count} sample vacancies...")
    
    vacancies = []
    for i in range(count):
        # Random date within last 30 days
        created_at = datetime.utcnow() - timedelta(
            days=random.randint(0, 30),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59)
        )
        
        vacancy = Vacancy(
            title=random.choice(SAMPLE_TITLES),
            description=f"Sample job description for position {i+1}",
            company=random.choice(SAMPLE_COMPANIES),
            location=random.choice(SAMPLE_LOCATIONS),
            salary_min=random.randint(50000, 150000),
            salary_max=random.randint(80000, 200000),
            currency="USD",
            role_category=random.choice(ROLE_CATEGORIES),
            channel=random.choice(CHANNELS),
            external_id=f"ext_{i+1}",
            is_active=random.choice([True, True, True, False]),  # 75% active
            is_spam=random.choice([True, False, False, False, False]),  # 20% spam
            processed_at=created_at + timedelta(minutes=random.randint(5, 30)),
            created_at=created_at,
            updated_at=created_at + timedelta(hours=random.randint(1, 24))
        )
        vacancies.append(vacancy)
    
    db.add_all(vacancies)
    await db.commit()
    logger.info(f"Created {len(vacancies)} vacancies")
    
    return vacancies


async def create_sample_matches(db: AsyncSession, vacancies: list, count: int = 600):
    """Create sample vacancy matches."""
    logger.info(f"Creating {count} sample vacancy matches...")
    
    matches = []
    for i in range(count):
        vacancy = random.choice(vacancies)
        created_at = vacancy.created_at + timedelta(minutes=random.randint(10, 60))
        
        match = VacancyMatch(
            vacancy_id=vacancy.id,
            user_id=random.choice(USER_IDS),
            match_score=random.uniform(0.3, 0.95),
            match_reasons=[f"reason_{j}" for j in range(random.randint(1, 4))],
            status=random.choice(["pending", "sent", "delivered", "failed"]),
            sent_at=created_at + timedelta(minutes=random.randint(5, 30)) if random.random() > 0.3 else None,
            delivered_at=created_at + timedelta(hours=random.randint(1, 6)) if random.random() > 0.5 else None,
            created_at=created_at,
            updated_at=created_at + timedelta(hours=random.randint(1, 12))
        )
        matches.append(match)
    
    db.add_all(matches)
    await db.commit()
    logger.info(f"Created {len(matches)} vacancy matches")
    
    return matches


async def create_sample_dedup_keys(db: AsyncSession, vacancies: list, count: int = 200):
    """Create sample deduplication keys."""
    logger.info(f"Creating {count} sample dedup keys...")
    
    dedup_keys = []
    for i in range(count):
        vacancy = random.choice(vacancies)
        created_at = vacancy.created_at + timedelta(minutes=random.randint(1, 10))
        
        # 40% are duplicates
        is_duplicate = random.random() < 0.4
        
        dedup_key = DedupKey(
            key_hash=f"hash_{i+1}",
            vacancy_id=vacancy.id,
            title_similarity=random.uniform(0.5, 0.95),
            company_similarity=random.uniform(0.4, 0.9),
            location_similarity=random.uniform(0.3, 0.85),
            overall_similarity=random.uniform(0.4, 0.9),
            is_duplicate=is_duplicate,
            duplicate_of_id=random.choice([v.id for v in vacancies]) if is_duplicate else None,
            created_at=created_at,
            updated_at=created_at + timedelta(minutes=random.randint(5, 30))
        )
        dedup_keys.append(dedup_key)
    
    db.add_all(dedup_keys)
    await db.commit()
    logger.info(f"Created {len(dedup_keys)} dedup keys")
    
    return dedup_keys


async def create_sample_notifications(db: AsyncSession, matches: list, count: int = 800):
    """Create sample notifications."""
    logger.info(f"Creating {count} sample notifications...")
    
    notifications = []
    for i in range(count):
        match = random.choice(matches)
        created_at = match.created_at + timedelta(minutes=random.randint(5, 30))
        
        status_weights = ["delivered"] * 70 + ["pending"] * 15 + ["sent"] * 10 + ["failed"] * 5
        status = random.choice(status_weights)
        
        notification = Notification(
            vacancy_match_id=match.id,
            user_id=match.user_id,
            channel=random.choice(CHANNELS),
            message_id=f"msg_{i+1}" if status != "pending" else None,
            status=status,
            error_message="Delivery failed" if status == "failed" else None,
            retry_count=random.randint(0, 3) if status == "failed" else 0,
            sent_at=created_at + timedelta(minutes=random.randint(1, 15)) if status != "pending" else None,
            delivered_at=created_at + timedelta(hours=random.randint(1, 4)) if status == "delivered" else None,
            created_at=created_at,
            updated_at=created_at + timedelta(hours=random.randint(1, 8))
        )
        notifications.append(notification)
    
    db.add_all(notifications)
    await db.commit()
    logger.info(f"Created {len(notifications)} notifications")
    
    return notifications


async def main():
    """Main function to create sample data."""
    logger.info("Starting sample data generation...")
    
    async with AsyncSessionLocal() as db:
        try:
            # Create vacancies first
            vacancies = await create_sample_vacancies(db, count=1000)
            
            # Create matches
            matches = await create_sample_matches(db, vacancies, count=600)
            
            # Create dedup keys
            await create_sample_dedup_keys(db, vacancies, count=200)
            
            # Create notifications
            await create_sample_notifications(db, matches, count=800)
            
            logger.info("Sample data generation completed successfully!")
            
            # Print summary
            from sqlalchemy import select, func
            
            vacancy_count = await db.scalar(select(func.count(Vacancy.id)))
            match_count = await db.scalar(select(func.count(VacancyMatch.id)))
            dedup_count = await db.scalar(select(func.count(DedupKey.id)))
            notification_count = await db.scalar(select(func.count(Notification.id)))
            
            logger.info(f"Database summary:")
            logger.info(f"  Vacancies: {vacancy_count}")
            logger.info(f"  Vacancy matches: {match_count}")
            logger.info(f"  Dedup keys: {dedup_count}")
            logger.info(f"  Notifications: {notification_count}")
            
        except Exception as e:
            logger.error(f"Error creating sample data: {e}")
            await db.rollback()
            raise


if __name__ == "__main__":
    asyncio.run(main())