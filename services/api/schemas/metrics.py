"""Pydantic schemas for metrics endpoints."""

from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class ChannelStats(BaseModel):
    """Channel statistics."""
    channel: Optional[str] = None
    count: int
    spam_count: int = 0
    spam_rate: float = 0.0


class RoleCategoryStats(BaseModel):
    """Role category statistics."""
    role_category: Optional[str] = None
    count: int
    spam_count: int = 0
    spam_rate: float = 0.0


class DailyTrend(BaseModel):
    """Daily processing trend."""
    date: Optional[str] = None
    processed: int
    spam: int = 0


class VacancySummary(BaseModel):
    """Vacancy processing summary."""
    total_processed: int
    spam_count: int
    active_count: int
    spam_rate: float
    by_channel: List[ChannelStats]
    by_role_category: List[RoleCategoryStats]
    daily_trend: List[DailyTrend]


class SimilarityStats(BaseModel):
    """Similarity statistics."""
    overall: float = 0.0
    title: float = 0.0
    company: float = 0.0
    location: float = 0.0


class DuplicateSummary(BaseModel):
    """Duplicate detection summary."""
    total_processed: int
    duplicates_found: int
    duplicate_rate: float
    average_similarity: SimilarityStats


class NotificationStatusStats(BaseModel):
    """Notification status statistics."""
    status: str
    count: int
    percentage: float


class NotificationChannelStats(BaseModel):
    """Notification channel statistics."""
    channel: str
    count: int
    delivered: int = 0
    failed: int = 0
    delivery_rate: float = 0.0


class NotificationSummary(BaseModel):
    """Notification delivery summary."""
    total_notifications: int
    delivered_count: int
    delivery_rate: float
    by_status: List[NotificationStatusStats]
    by_channel: List[NotificationChannelStats]


class MatchStatusStats(BaseModel):
    """Match status statistics."""
    status: str
    count: int
    avg_score: float = 0.0
    percentage: float = 0.0


class MatchScoreDistribution(BaseModel):
    """Match score distribution."""
    score_range: str
    count: int
    percentage: float = 0.0


class MatchSummary(BaseModel):
    """Vacancy matching summary."""
    total_matches: int
    average_score: float
    by_status: List[MatchStatusStats]
    score_distribution: List[MatchScoreDistribution]


class MetricsSummaryResponse(BaseModel):
    """Complete metrics summary response."""
    vacancy_summary: VacancySummary
    duplicate_summary: DuplicateSummary
    notification_summary: NotificationSummary
    match_summary: MatchSummary
    generated_at: datetime = Field(default_factory=datetime.utcnow)


class ExportFilters(BaseModel):
    """Export request filters."""
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    channel: Optional[str] = None
    role_category: Optional[str] = None
    limit: Optional[int] = Field(None, ge=1, le=10000)
    offset: int = Field(0, ge=0)


class ExportRequest(BaseModel):
    """Export request model."""
    table: str = Field(..., pattern="^(vacancies|vacancy_matches|dedup_keys|notifications)$")
    filters: Optional[ExportFilters] = None


class ExportResponse(BaseModel):
    """Export response metadata."""
    table: str
    total_records: int
    exported_records: int
    filters: Optional[ExportFilters] = None
    generated_at: datetime = Field(default_factory=datetime.utcnow)