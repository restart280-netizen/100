from datetime import datetime
from pydantic import BaseModel, ConfigDict
from shared.db.models import EmploymentType, WorkSchedule, WorkFormat, Seniority


class VacancyBase(BaseModel):
    raw_message_id: int
    title: str | None = None
    company: str | None = None
    description: str | None = None
    employment_type: EmploymentType | None = None
    work_schedule: WorkSchedule | None = None
    work_format: WorkFormat | None = None
    seniority: Seniority | None = None
    salary_min: int | None = None
    salary_max: int | None = None
    salary_currency: str | None = None
    location: str | None = None
    skills: list[str] | None = None
    parsed_entities: dict | None = None
    metadata: dict | None = None


class VacancyCreate(VacancyBase):
    pass


class VacancyUpdate(BaseModel):
    title: str | None = None
    company: str | None = None
    description: str | None = None
    employment_type: EmploymentType | None = None
    work_schedule: WorkSchedule | None = None
    work_format: WorkFormat | None = None
    seniority: Seniority | None = None
    salary_min: int | None = None
    salary_max: int | None = None
    salary_currency: str | None = None
    location: str | None = None
    skills: list[str] | None = None
    parsed_entities: dict | None = None
    metadata: dict | None = None


class Vacancy(VacancyBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
