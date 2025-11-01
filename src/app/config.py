"""Application configuration settings."""

from typing import List
from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings."""
    
    # Application
    app_name: str = Field(default="FastAPI Service", description="Application name")
    app_version: str = Field(default="0.1.0", description="Application version")
    environment: str = Field(default="development", description="Environment")
    
    # Server
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8000, description="Server port")
    debug: bool = Field(default=False, description="Debug mode")
    
    # Logging
    log_level: str = Field(default="INFO", description="Logging level")
    
    # CORS
    cors_origins: List[str] = Field(default=["*"], description="CORS origins")
    
    # API
    api_v1_prefix: str = Field(default="/api/v1", description="API v1 prefix")
    
    # Telegram Bot
    bot_token: str = Field(default="", description="Telegram bot token")
    webhook_url: str = Field(default="", description="Webhook URL")
    webhook_secret: str = Field(default="", description="Webhook secret")
    
    # Rate Limiting
    rate_limit_requests: int = Field(default=10, description="Rate limit requests")
    rate_limit_period: int = Field(default=60, description="Rate limit period in seconds")
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()