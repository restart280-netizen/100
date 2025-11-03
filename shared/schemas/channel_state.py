from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class ChannelStateBase(BaseModel):
    channel_id: int
    last_message_id: Optional[int] = None
    last_message_timestamp: Optional[datetime] = None
    last_backfill_run: Optional[datetime] = None
    backfill_depth: int = Field(default=100, ge=1, le=10000)
    backfill_failure_count: int = Field(default=0, ge=0)
    last_backfill_error: Optional[str] = None
    total_messages_backfilled: int = Field(default=0, ge=0)


class ChannelStateCreate(ChannelStateBase):
    pass


class ChannelStateUpdate(BaseModel):
    last_message_id: Optional[int] = None
    last_message_timestamp: Optional[datetime] = None
    last_backfill_run: Optional[datetime] = None
    backfill_depth: Optional[int] = Field(default=None, ge=1, le=10000)
    backfill_failure_count: Optional[int] = Field(default=None, ge=0)
    last_backfill_error: Optional[str] = None
    total_messages_backfilled: Optional[int] = Field(default=None, ge=0)


class ChannelState(ChannelStateBase):
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
