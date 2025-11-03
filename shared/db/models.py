import enum
from datetime import datetime
from typing import List
from sqlalchemy import (
    Column, Integer, String, Boolean, DateTime, ForeignKey, Text, 
    Enum, Index, UniqueConstraint, BigInteger, JSON
)
from sqlalchemy.orm import relationship
from shared.db.config import Base


class EmploymentType(str, enum.Enum):
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    TEMPORARY = "temporary"
    INTERNSHIP = "internship"
    FREELANCE = "freelance"


class WorkSchedule(str, enum.Enum):
    REGULAR = "regular"
    FLEXIBLE = "flexible"
    SHIFT = "shift"
    REMOTE = "remote"


class WorkFormat(str, enum.Enum):
    OFFICE = "office"
    REMOTE = "remote"
    HYBRID = "hybrid"


class Seniority(str, enum.Enum):
    INTERN = "intern"
    JUNIOR = "junior"
    MIDDLE = "middle"
    SENIOR = "senior"
    LEAD = "lead"
    PRINCIPAL = "principal"


class SpamStatus(str, enum.Enum):
    NOT_SPAM = "not_spam"
    SPAM = "spam"
    UNKNOWN = "unknown"


class User(Base):
    __tablename__ = "users"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False, index=True)
    username = Column(String(255), nullable=True)
    first_name = Column(String(255), nullable=True)
    last_name = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    filters = relationship("Filter", back_populates="user", cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="user", cascade="all, delete-orphan")


class AdminUser(Base):
    __tablename__ = "admin_users"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False, index=True)
    username = Column(String(255), nullable=True)
    first_name = Column(String(255), nullable=True)
    last_name = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    permissions = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)


class Channel(Base):
    __tablename__ = "channels"

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    telegram_id = Column(BigInteger, unique=True, nullable=False, index=True)
    username = Column(String(255), nullable=True)
    title = Column(String(255), nullable=True)
    description = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    is_monitored = Column(Boolean, default=True, nullable=False)
    meta_data = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    raw_messages = relationship("RawMessage", back_populates="channel", cascade="all, delete-orphan")
    filters = relationship("Filter", back_populates="channel")
    state = relationship("ChannelState", back_populates="channel", uselist=False, cascade="all, delete-orphan")


class ChannelState(Base):
    __tablename__ = "channel_states"
    __table_args__ = (
        Index("ix_channel_states_channel_id", "channel_id", unique=True),
        Index("ix_channel_states_last_backfill_run", "last_backfill_run"),
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    channel_id = Column(BigInteger, ForeignKey("channels.id", ondelete="CASCADE"), nullable=False, unique=True)
    last_message_id = Column(BigInteger, nullable=True)
    last_message_timestamp = Column(DateTime, nullable=True)
    last_backfill_run = Column(DateTime, nullable=True)
    backfill_depth = Column(Integer, default=100, nullable=False)
    backfill_failure_count = Column(Integer, default=0, nullable=False)
    last_backfill_error = Column(Text, nullable=True)
    total_messages_backfilled = Column(BigInteger, default=0, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    channel = relationship("Channel", back_populates="state")


class RawMessage(Base):
    __tablename__ = "raw_messages"
    __table_args__ = (
        UniqueConstraint("channel_id", "message_id", name="uq_channel_message"),
        Index("ix_raw_messages_channel_id", "channel_id"),
        Index("ix_raw_messages_message_id", "message_id"),
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    channel_id = Column(BigInteger, ForeignKey("channels.id", ondelete="CASCADE"), nullable=False)
    message_id = Column(BigInteger, nullable=False)
    text = Column(Text, nullable=True)
    raw_data = Column(JSON, nullable=True)
    spam_status = Column(Enum(SpamStatus), default=SpamStatus.UNKNOWN, nullable=False)
    processed = Column(Boolean, default=False, nullable=False)
    processed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    channel = relationship("Channel", back_populates="raw_messages")
    vacancies = relationship("Vacancy", back_populates="raw_message", cascade="all, delete-orphan")


class Vacancy(Base):
    __tablename__ = "vacancies"
    __table_args__ = (
        Index("ix_vacancies_raw_message_id", "raw_message_id"),
        Index("ix_vacancies_employment_type", "employment_type"),
        Index("ix_vacancies_seniority", "seniority"),
        Index("ix_vacancies_work_format", "work_format"),
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    raw_message_id = Column(BigInteger, ForeignKey("raw_messages.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(500), nullable=True)
    company = Column(String(255), nullable=True)
    description = Column(Text, nullable=True)
    employment_type = Column(Enum(EmploymentType), nullable=True)
    work_schedule = Column(Enum(WorkSchedule), nullable=True)
    work_format = Column(Enum(WorkFormat), nullable=True)
    seniority = Column(Enum(Seniority), nullable=True)
    salary_min = Column(Integer, nullable=True)
    salary_max = Column(Integer, nullable=True)
    salary_currency = Column(String(10), nullable=True)
    location = Column(String(255), nullable=True)
    skills = Column(JSON, nullable=True)
    parsed_entities = Column(JSON, nullable=True)
    meta_data = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    raw_message = relationship("RawMessage", back_populates="vacancies")
    matches = relationship("VacancyMatch", back_populates="vacancy", cascade="all, delete-orphan")


class Filter(Base):
    __tablename__ = "filters"
    __table_args__ = (
        Index("ix_filters_user_id", "user_id"),
        Index("ix_filters_channel_id", "channel_id"),
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    channel_id = Column(BigInteger, ForeignKey("channels.id", ondelete="CASCADE"), nullable=True)
    name = Column(String(255), nullable=True)
    keywords = Column(JSON, nullable=True)
    employment_types = Column(JSON, nullable=True)
    work_schedules = Column(JSON, nullable=True)
    work_formats = Column(JSON, nullable=True)
    seniority_levels = Column(JSON, nullable=True)
    min_salary = Column(Integer, nullable=True)
    max_salary = Column(Integer, nullable=True)
    locations = Column(JSON, nullable=True)
    exclude_keywords = Column(JSON, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="filters")
    channel = relationship("Channel", back_populates="filters")
    matches = relationship("VacancyMatch", back_populates="filter", cascade="all, delete-orphan")


class VacancyMatch(Base):
    __tablename__ = "vacancy_matches"
    __table_args__ = (
        UniqueConstraint("vacancy_id", "filter_id", name="uq_vacancy_filter"),
        Index("ix_vacancy_matches_vacancy_id", "vacancy_id"),
        Index("ix_vacancy_matches_filter_id", "filter_id"),
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    vacancy_id = Column(BigInteger, ForeignKey("vacancies.id", ondelete="CASCADE"), nullable=False)
    filter_id = Column(BigInteger, ForeignKey("filters.id", ondelete="CASCADE"), nullable=False)
    score = Column(Integer, nullable=True)
    matched_keywords = Column(JSON, nullable=True)
    notified = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    vacancy = relationship("Vacancy", back_populates="matches")
    filter = relationship("Filter", back_populates="matches")
    notifications = relationship("Notification", back_populates="match", cascade="all, delete-orphan")


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        Index("ix_notifications_user_id", "user_id"),
        Index("ix_notifications_match_id", "match_id"),
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    user_id = Column(BigInteger, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    match_id = Column(BigInteger, ForeignKey("vacancy_matches.id", ondelete="CASCADE"), nullable=False)
    sent_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    delivered = Column(Boolean, default=False, nullable=False)
    read = Column(Boolean, default=False, nullable=False)
    error_message = Column(Text, nullable=True)
    meta_data = Column(JSON, nullable=True)

    user = relationship("User", back_populates="notifications")
    match = relationship("VacancyMatch", back_populates="notifications")


class DedupKey(Base):
    __tablename__ = "dedup_keys"
    __table_args__ = (
        Index("ix_dedup_keys_hash", "hash", unique=True),
        Index("ix_dedup_keys_created_at", "created_at"),
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    hash = Column(String(64), unique=True, nullable=False)
    entity_type = Column(String(50), nullable=False)
    entity_id = Column(BigInteger, nullable=True)
    meta_data = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=True)
