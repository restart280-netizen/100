from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class ChannelBase(BaseModel):
    name: str
    webhook_url: Optional[str] = None
    is_active: bool = True


class ChannelCreate(ChannelBase):
    pass


class Channel(ChannelBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class VacancyBase(BaseModel):
    external_id: str
    title: str
    description: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    salary: Optional[str] = None


class VacancyCreate(VacancyBase):
    channel_id: int
    raw_data: Optional[str] = None


class Vacancy(VacancyBase):
    id: int
    channel_id: int
    raw_data: Optional[str] = None
    processed_at: datetime
    
    class Config:
        from_attributes = True


class VacancyMatchBase(BaseModel):
    user_id: str
    match_score: int


class VacancyMatchCreate(VacancyMatchBase):
    vacancy_id: int


class VacancyMatch(VacancyMatchBase):
    id: int
    vacancy_id: int
    notified_at: Optional[datetime] = None
    notification_sent: bool = False
    
    class Config:
        from_attributes = True


class IngestCheckpointBase(BaseModel):
    channel_id: int
    last_processed_id: Optional[str] = None
    checkpoint_data: Optional[str] = None


class IngestCheckpoint(IngestCheckpointBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class RawMessage(BaseModel):
    channel_name: str
    external_id: str
    title: str
    description: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    salary: Optional[str] = None
    raw_content: Optional[str] = None