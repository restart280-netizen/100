"""Configuration settings for Admin API."""

import os
from typing import List, Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings."""
    
    # Service Configuration
    service_name: str = Field(default="admin-api")
    service_version: str = Field(default="1.0.0")
    environment: str = Field(default="development")
    debug: bool = Field(default=False)
    
    # API Configuration
    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000)
    api_prefix: str = Field(default="/api/v1")
    
    # Database Configuration
    database_url: str = Field(default="sqlite:///./admin.db")
    database_echo: bool = Field(default=False)
    
    # Redis Configuration
    redis_url: str = Field(default="redis://localhost:6379")
    
    # Authentication Configuration
    admin_token: str = Field(default="dev-admin-token")
    allowed_user_ids: List[str] = Field(default_factory=list)
    
    # CORS Configuration
    cors_origins: List[str] = Field(default_factory=lambda: ["*"])
    cors_allow_credentials: bool = Field(default=True)
    cors_allow_methods: List[str] = Field(default_factory=lambda: ["*"])
    cors_allow_headers: List[str] = Field(default_factory=lambda: ["*"])
    
    # Logging Configuration
    log_level: str = Field(default="INFO")
    log_json: bool = Field(default=True)
    
    # Metrics Configuration
    metrics_enabled: bool = Field(default=True)
    metrics_port: int = Field(default=8001)
    
    model_config = {
        "env_file": ".env",
        "case_sensitive": False
    }


# Global settings instance
settings = Settings()
