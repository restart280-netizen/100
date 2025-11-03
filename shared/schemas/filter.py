from datetime import datetime
from pydantic import BaseModel, ConfigDict


class FilterBase(BaseModel):
    user_id: int
    channel_id: int | None = None
    name: str | None = None
    keywords: list[str] | None = None
    employment_types: list[str] | None = None
    work_schedules: list[str] | None = None
    work_formats: list[str] | None = None
    seniority_levels: list[str] | None = None
    min_salary: int | None = None
    max_salary: int | None = None
    locations: list[str] | None = None
    exclude_keywords: list[str] | None = None
    is_active: bool = True


class FilterCreate(FilterBase):
    pass


class FilterUpdate(BaseModel):
    channel_id: int | None = None
    name: str | None = None
    keywords: list[str] | None = None
    employment_types: list[str] | None = None
    work_schedules: list[str] | None = None
    work_formats: list[str] | None = None
    seniority_levels: list[str] | None = None
    min_salary: int | None = None
    max_salary: int | None = None
    locations: list[str] | None = None
    exclude_keywords: list[str] | None = None
    is_active: bool | None = None


class Filter(FilterBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
