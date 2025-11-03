from datetime import datetime
from pydantic import BaseModel, ConfigDict


class NotificationBase(BaseModel):
    user_id: int
    match_id: int
    delivered: bool = False
    read: bool = False
    error_message: str | None = None
    metadata: dict | None = None


class NotificationCreate(NotificationBase):
    pass


class NotificationUpdate(BaseModel):
    delivered: bool | None = None
    read: bool | None = None
    error_message: str | None = None
    metadata: dict | None = None


class Notification(NotificationBase):
    id: int
    sent_at: datetime

    model_config = ConfigDict(from_attributes=True)
