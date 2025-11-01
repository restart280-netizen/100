from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    database_url: str = "postgresql://test_user:test_password@localhost:5432/vacancy_db"
    redis_url: str = "redis://localhost:6379/0"
    secret_key: str = "dev-secret-key"
    environment: str = "development"
    
    # Bot configuration
    bot_token: Optional[str] = None
    
    # Authentication
    access_token_expire_minutes: int = 30
    
    class Config:
        env_file = ".env"


settings = Settings()