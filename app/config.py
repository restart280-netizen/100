from __future__ import annotations

from typing import List, Optional

from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class BotSettings(BaseModel):
    token: str = Field("dummy-token", alias="BOT_TOKEN")
    admin_user_ids: List[int] = Field(default_factory=list, alias="ADMIN_USER_IDS")
    restrict_settings_to_admins: bool = Field(default=False, alias="BOT_SETTINGS_ADMIN_ONLY")

    @field_validator("admin_user_ids", mode="before")
    @classmethod
    def parse_admin_ids(cls, value: Optional[str | list[int]]) -> List[int]:
        if value is None:
            return []
        if isinstance(value, list):
            return [int(v) for v in value]
        if isinstance(value, str):
            return [int(v.strip()) for v in value.split(",") if v.strip()]
        raise TypeError("ADMIN_USER_IDS must be a comma-separated string or list of ints")


class DatabaseSettings(BaseModel):
    url: str = Field("postgresql+asyncpg://user:pass@localhost/db", alias="DATABASE_URL")


class RedisSettings(BaseModel):
    url: str = Field("redis://localhost:6379/0", alias="REDIS_URL")
    task_queue_name: str = Field(default="matching:reprocess", alias="TASK_QUEUE_NAME")


class Settings(BaseSettings):
    bot: BotSettings = Field(default_factory=BotSettings)
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    redis: RedisSettings = Field(default_factory=RedisSettings)
    default_locale: str = Field(default="en", alias="DEFAULT_LOCALE")

    model_config = SettingsConfigDict(env_file=".env", env_nested_delimiter="__", extra="ignore")


settings = Settings()  # type: ignore[arg-type]
