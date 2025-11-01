"""Bot configuration settings."""

import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class BotSettings(BaseSettings):
    """Bot application settings."""
    
    # Service Configuration
    service_name: str = Field(default="telegram-bot", env="SERVICE_NAME")
    service_version: str = Field(default="1.0.0", env="SERVICE_VERSION")
    environment: str = Field(default="development", env="ENVIRONMENT")
    debug: bool = Field(default=False, env="DEBUG")
    
    # Telegram Bot Configuration
    bot_token: str = Field(default="test-token", env="TELEGRAM_BOT_TOKEN")
    admin_ids: List[int] = Field(default_factory=list, env="TELEGRAM_ADMIN_IDS")
    
    # Database Configuration
    database_url: str = Field(default="sqlite:///./bot.db", env="DATABASE_URL")
    database_echo: bool = Field(default=False, env="DATABASE_ECHO")
    
    # Redis Configuration
    redis_url: str = Field(default="redis://localhost:6379", env="REDIS_URL")
    
    # Polling Configuration
    polling_timeout: int = Field(default=30, env="TELEGRAM_POLLING_TIMEOUT")
    polling_retry_delay: int = Field(default=5, env="TELEGRAM_POLLING_RETRY_DELAY")
    
    # Rate Limiting Configuration
    rate_limit_enabled: bool = Field(default=True, env="RATE_LIMIT_ENABLED")
    rate_limit_requests_per_minute: int = Field(default=20, env="RATE_LIMIT_REQUESTS_PER_MINUTE")
    rate_limit_burst_size: int = Field(default=5, env="RATE_LIMIT_BURST_SIZE")
    
    # Logging Configuration
    log_level: str = Field(default="INFO", env="LOG_LEVEL")
    log_json: bool = Field(default=True, env="LOG_JSON")
    
    # Metrics Configuration
    metrics_enabled: bool = Field(default=True, env="METRICS_ENABLED")
    metrics_port: int = Field(default=8002, env="METRICS_PORT")
    
    # Notification Configuration
    notification_check_interval: int = Field(default=60, env="NOTIFICATION_CHECK_INTERVAL")
    max_notifications_per_batch: int = Field(default=10, env="MAX_NOTIFICATIONS_PER_BATCH")
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
def get_bot_settings():
    """Get bot settings instance."""
    return BotSettings()

# Create default instance (will be reloaded with env vars when needed)
bot_settings = None