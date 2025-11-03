from datetime import datetime
from pydantic import BaseModel, ConfigDict
from shared.db.models import SpamStatus


class RawMessageBase(BaseModel):
    channel_id: int
    message_id: int
    text: str | None = None
    raw_data: dict | None = None
    spam_status: SpamStatus = SpamStatus.UNKNOWN
    processed: bool = False


class RawMessageCreate(RawMessageBase):
    pass


class RawMessageUpdate(BaseModel):
    text: str | None = None
    raw_data: dict | None = None
    spam_status: SpamStatus | None = None
    processed: bool | None = None
    processed_at: datetime | None = None


class RawMessage(RawMessageBase):
    id: int
    processed_at: datetime | None = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
