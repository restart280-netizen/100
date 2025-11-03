from datetime import datetime
from pydantic import BaseModel, ConfigDict


class DedupKeyBase(BaseModel):
    hash: str
    entity_type: str
    entity_id: int | None = None
    metadata: dict | None = None
    expires_at: datetime | None = None


class DedupKeyCreate(DedupKeyBase):
    pass


class DedupKeyUpdate(BaseModel):
    entity_id: int | None = None
    metadata: dict | None = None
    expires_at: datetime | None = None


class DedupKey(DedupKeyBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
