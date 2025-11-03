from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict


class ChannelBase(BaseModel):
    telegram_id: int
    username: str | None = None
    title: str | None = None
    description: str | None = None
    is_active: bool = True
    is_monitored: bool = True
    metadata: dict | None = None


class ChannelCreate(ChannelBase):
    pass


class ChannelUpdate(BaseModel):
    username: str | None = None
    title: str | None = None
    description: str | None = None
    is_active: bool | None = None
    is_monitored: bool | None = None
    metadata: dict | None = None


class Channel(ChannelBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
