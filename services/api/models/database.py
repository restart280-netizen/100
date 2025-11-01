"""Database models and session management."""

import asyncio
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import Column, Integer, String, DateTime, Text, Boolean, JSON, ForeignKey, Float
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from ..core.config import settings

# Create async engine
engine = create_async_engine(
    settings.database_url.replace("sqlite://", "sqlite+aiosqlite://"),
    echo=settings.database_echo,
    future=True
)

# Create async session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)

# Base class for models
Base = declarative_base()


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Get database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


async def init_db() -> None:
    """Initialize database tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


class Channel(Base):
    """Channel model for CRUD operations."""
    
    __tablename__ = "channels"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, index=True, nullable=False)
    description = Column(Text, nullable=True)
    platform = Column(String(100), nullable=False)  # e.g., "slack", "discord", "teams"
    config = Column(JSON, nullable=True)  # Channel-specific configuration
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class FilterTemplate(Base):
    """Filter template model for predefined role-based filters."""
    
    __tablename__ = "filter_templates"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), unique=True, index=True, nullable=False)
    description = Column(Text, nullable=True)
    role = Column(String(100), nullable=False)  # e.g., "director", "it", "hr"
    filter_schema = Column(JSON, nullable=False)  # Filter configuration schema
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class Vacancy(Base):
    """Vacancy model for job postings."""
    
    __tablename__ = "vacancies"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(500), nullable=False, index=True)
    description = Column(Text, nullable=False)
    company = Column(String(255), nullable=True, index=True)
    location = Column(String(255), nullable=True, index=True)
    salary_min = Column(Float, nullable=True)
    salary_max = Column(Float, nullable=True)
    currency = Column(String(10), nullable=True)
    role_category = Column(String(100), nullable=True, index=True)  # e.g., "engineering", "management", "sales"
    channel = Column(String(100), nullable=True, index=True)  # Source channel
    external_id = Column(String(255), nullable=True, index=True)  # ID from source system
    is_active = Column(Boolean, default=True, nullable=False)
    is_spam = Column(Boolean, default=False, nullable=False)
    processed_at = Column(DateTime(timezone=True), server_default=func.now())
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    matches = relationship("VacancyMatch", back_populates="vacancy")


class VacancyMatch(Base):
    """Vacancy match model for tracking user-vacancy matches."""
    
    __tablename__ = "vacancy_matches"
    
    id = Column(Integer, primary_key=True, index=True)
    vacancy_id = Column(Integer, ForeignKey("vacancies.id"), nullable=False, index=True)
    user_id = Column(String(255), nullable=False, index=True)
    match_score = Column(Float, nullable=True)  # Confidence score 0-1
    match_reasons = Column(JSON, nullable=True)  # Array of match reasons
    status = Column(String(50), default="pending", nullable=False)  # pending, sent, delivered, failed
    sent_at = Column(DateTime(timezone=True), nullable=True)
    delivered_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    vacancy = relationship("Vacancy", back_populates="matches")


class DedupKey(Base):
    """Deduplication key model for identifying duplicate vacancies."""
    
    __tablename__ = "dedup_keys"
    
    id = Column(Integer, primary_key=True, index=True)
    key_hash = Column(String(255), unique=True, nullable=False, index=True)
    vacancy_id = Column(Integer, ForeignKey("vacancies.id"), nullable=True, index=True)
    title_similarity = Column(Float, nullable=True)
    company_similarity = Column(Float, nullable=True)
    location_similarity = Column(Float, nullable=True)
    overall_similarity = Column(Float, nullable=True)
    is_duplicate = Column(Boolean, default=False, nullable=False)
    duplicate_of_id = Column(Integer, ForeignKey("vacancies.id"), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())


class Notification(Base):
    """Notification model for tracking sent notifications."""
    
    __tablename__ = "notifications"
    
    id = Column(Integer, primary_key=True, index=True)
    vacancy_match_id = Column(Integer, ForeignKey("vacancy_matches.id"), nullable=False, index=True)
    user_id = Column(String(255), nullable=False, index=True)
    channel = Column(String(100), nullable=False, index=True)  # e.g., "telegram", "email", "slack"
    message_id = Column(String(255), nullable=True)  # ID from notification service
    status = Column(String(50), default="pending", nullable=False)  # pending, sent, delivered, failed, bounced
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0, nullable=False)
    sent_at = Column(DateTime(timezone=True), nullable=True)
    delivered_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
