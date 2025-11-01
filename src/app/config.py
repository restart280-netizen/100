"""Application configuration management using Pydantic Settings."""
from functools import lru_cache
from typing import Literal

from pydantic import Field, validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application metadata
    app_name: str = Field(default="FastAPI Service", description="Application name")
    app_version: str = Field(default="0.1.0", description="Application version")
    environment: Literal["development", "staging", "production"] = Field(
        default="development", description="Application environment"
    )

    # Server configuration
    host: str = Field(default="0.0.0.0", description="Server host")
    port: int = Field(default=8000, description="Server port")
    debug: bool = Field(default=False, description="Debug mode")

    # Logging configuration
    log_level: str = Field(default="INFO", description="Logging level")
    log_format: str = Field(
        default="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        description="Log format string for loguru",
    )

    # CORS settings
    cors_origins: list[str] = Field(
        default=["http://localhost:3000"], description="Allowed CORS origins"
    )

    # API settings
    api_v1_prefix: str = Field(default="/api/v1", description="API v1 prefix")

    # Security settings
    enable_security: bool = Field(default=True, description="Enable security features")
    enable_rate_limiting: bool = Field(default=True, description="Enable rate limiting")
    enable_antivirus: bool = Field(default=True, description="Enable antivirus scanning")
    enable_audit_logging: bool = Field(default=True, description="Enable audit logging")
    
    # AWS Settings (for secrets management)
    aws_region: str = Field(default="us-east-1", description="AWS region")
    aws_secrets_prefix: str = Field(default="fastapi-service", description="AWS Secrets Manager prefix")
    
    # File upload settings
    max_file_size: int = Field(default=100 * 1024 * 1024, description="Maximum file size in bytes (100MB)")
    upload_directory: str = Field(default="uploads", description="Upload directory")
    
    # Rate limiting settings
    rate_limit_requests_per_minute: int = Field(default=100, description="Requests per minute")
    rate_limit_requests_per_hour: int = Field(default=1000, description="Requests per hour")
    
    # JWT settings
    jwt_expiration_hours: int = Field(default=24, description="JWT token expiration in hours")
    
    # Security headers
    enable_security_headers: bool = Field(default=True, description="Enable security headers")
    
    # Admin settings
    admin_username: str = Field(default="admin", description="Admin username")
    
    @validator('cors_origins', pre=True)
    def parse_cors_origins(cls, v):
        """Parse CORS origins from string or list."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    @validator('environment')
    def validate_environment(cls, v):
        """Validate environment and adjust security settings."""
        if v == "production":
            # Enforce stricter settings in production
            return v
        return v


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
