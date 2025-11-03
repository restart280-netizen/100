from __future__ import annotations

from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import ARRAY, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.user import User


class Filter(TimestampMixin, Base):
    __tablename__ = "filters"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)

    profession_categories: Mapped[List[str]] = mapped_column(ARRAY(String), nullable=True, default=list)
    locations: Mapped[List[str]] = mapped_column(ARRAY(String), nullable=True, default=list)
    salary_floor: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    employment_types: Mapped[List[str]] = mapped_column(ARRAY(String), nullable=True, default=list)
    work_formats: Mapped[List[str]] = mapped_column(ARRAY(String), nullable=True, default=list)
    experience_levels: Mapped[List[str]] = mapped_column(ARRAY(String), nullable=True, default=list)

    user: Mapped["User"] = relationship(back_populates="filter")
