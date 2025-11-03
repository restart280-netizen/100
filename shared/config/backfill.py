import os
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class BackfillConfig(BaseModel):
    enabled: bool = Field(
        default=True,
        description="Enable/disable backfill functionality"
    )
    backfill_depth: int = Field(
        default=100,
        ge=1,
        le=10000,
        description="Default number of historical messages to fetch per channel"
    )
    concurrency: int = Field(
        default=5,
        ge=1,
        le=50,
        description="Number of channels to backfill concurrently"
    )
    rate_limit_messages_per_second: float = Field(
        default=10.0,
        ge=0.1,
        le=100.0,
        description="Rate limit for message fetching (messages per second)"
    )
    rate_limit_channels_per_minute: int = Field(
        default=20,
        ge=1,
        le=200,
        description="Rate limit for channel processing (channels per minute)"
    )
    backfill_on_startup: bool = Field(
        default=True,
        description="Run backfill on service startup"
    )
    backfill_interval_seconds: Optional[int] = Field(
        default=3600,
        ge=60,
        description="Interval between scheduled backfills (seconds), None to disable"
    )
    max_retry_attempts: int = Field(
        default=3,
        ge=1,
        le=10,
        description="Maximum retry attempts for failed backfills"
    )
    failure_threshold: int = Field(
        default=5,
        ge=1,
        description="Number of consecutive failures before warning"
    )
    checkpoint_batch_size: int = Field(
        default=50,
        ge=1,
        le=500,
        description="Number of messages to process before updating checkpoint"
    )
    gap_detection_window: int = Field(
        default=10,
        ge=1,
        le=100,
        description="Number of messages to re-fetch around last checkpoint to detect gaps"
    )

    @field_validator("backfill_interval_seconds", mode="before")
    @classmethod
    def validate_interval(cls, v):
        if v is None or v == "None" or v == "":
            return None
        return int(v)

    @classmethod
    def from_env(cls) -> "BackfillConfig":
        return cls(
            enabled=os.getenv("BACKFILL_ENABLED", "true").lower() == "true",
            backfill_depth=int(os.getenv("BACKFILL_DEPTH", "100")),
            concurrency=int(os.getenv("BACKFILL_CONCURRENCY", "5")),
            rate_limit_messages_per_second=float(
                os.getenv("BACKFILL_RATE_LIMIT_MESSAGES_PER_SECOND", "10.0")
            ),
            rate_limit_channels_per_minute=int(
                os.getenv("BACKFILL_RATE_LIMIT_CHANNELS_PER_MINUTE", "20")
            ),
            backfill_on_startup=os.getenv("BACKFILL_ON_STARTUP", "true").lower() == "true",
            backfill_interval_seconds=(
                int(os.getenv("BACKFILL_INTERVAL_SECONDS", "3600"))
                if os.getenv("BACKFILL_INTERVAL_SECONDS") and os.getenv("BACKFILL_INTERVAL_SECONDS") != "None"
                else None
            ),
            max_retry_attempts=int(os.getenv("BACKFILL_MAX_RETRY_ATTEMPTS", "3")),
            failure_threshold=int(os.getenv("BACKFILL_FAILURE_THRESHOLD", "5")),
            checkpoint_batch_size=int(os.getenv("BACKFILL_CHECKPOINT_BATCH_SIZE", "50")),
            gap_detection_window=int(os.getenv("BACKFILL_GAP_DETECTION_WINDOW", "10")),
        )
