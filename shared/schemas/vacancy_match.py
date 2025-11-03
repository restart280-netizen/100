from datetime import datetime
from pydantic import BaseModel, ConfigDict


class VacancyMatchBase(BaseModel):
    vacancy_id: int
    filter_id: int
    score: int | None = None
    matched_keywords: list[str] | None = None
    notified: bool = False


class VacancyMatchCreate(VacancyMatchBase):
    pass


class VacancyMatchUpdate(BaseModel):
    score: int | None = None
    matched_keywords: list[str] | None = None
    notified: bool | None = None


class VacancyMatch(VacancyMatchBase):
    id: int
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
