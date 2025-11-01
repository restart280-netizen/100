"""Centralized secrets management with AWS Secrets Manager and fallback to dotenv."""
import json
import os
from typing import Any, Dict, Optional

import boto3
from botocore.exceptions import ClientError
from loguru import logger

from app.config import get_settings


class SecretsManager:
    """Centralized secrets management supporting AWS Secrets Manager and dotenv fallback."""

    def __init__(self):
        self.settings = get_settings()
        self._secrets_cache: Dict[str, Any] = {}
        self._aws_client = None

    @property
    def aws_client(self):
        """Lazy initialization of AWS Secrets Manager client."""
        if self._aws_client is None and self.settings.aws_region:
            try:
                self._aws_client = boto3.client(
                    "secretsmanager",
                    region_name=self.settings.aws_region
                )
                logger.info("AWS Secrets Manager client initialized")
            except Exception as e:
                logger.warning(f"Failed to initialize AWS Secrets Manager: {e}")
        return self._aws_client

    def get_secret(self, secret_key: str, default: Optional[Any] = None) -> Any:
        """
        Get secret value with fallback chain:
        1. Memory cache
        2. AWS Secrets Manager
        3. Environment variables
        4. Default value
        """
        # Check cache first
        if secret_key in self._secrets_cache:
            return self._secrets_cache[secret_key]

        # Try AWS Secrets Manager
        if self.aws_client and self.settings.aws_secrets_prefix:
            aws_secret_key = f"{self.settings.aws_secrets_prefix}/{secret_key}"
            try:
                response = self.aws_client.get_secret_value(SecretId=aws_secret_key)
                secret_string = response["SecretString"]
                
                # Parse JSON secrets or return raw string
                try:
                    secret_value = json.loads(secret_string)
                    if isinstance(secret_value, dict) and secret_key in secret_value:
                        value = secret_value[secret_key]
                    else:
                        value = secret_string
                except json.JSONDecodeError:
                    value = secret_string
                
                self._secrets_cache[secret_key] = value
                logger.info(f"Retrieved secret '{secret_key}' from AWS Secrets Manager")
                return value
                
            except ClientError as e:
                logger.warning(f"AWS Secrets Manager error for '{secret_key}': {e}")
            except Exception as e:
                logger.error(f"Unexpected error retrieving secret '{secret_key}': {e}")

        # Fallback to environment variables
        env_value = os.getenv(secret_key.upper())
        if env_value is not None:
            self._secrets_cache[secret_key] = env_value
            logger.info(f"Retrieved secret '{secret_key}' from environment variables")
            return env_value

        # Return default value
        if default is not None:
            logger.warning(f"Using default value for secret '{secret_key}'")
            return default

        logger.error(f"Secret '{secret_key}' not found and no default provided")
        raise ValueError(f"Secret '{secret_key}' not found")

    def get_database_url(self) -> str:
        """Get database connection URL from secrets."""
        return self.get_secret("DATABASE_URL", "sqlite:///./app.db")

    def get_jwt_secret_key(self) -> str:
        """Get JWT secret key for authentication."""
        return self.get_secret("JWT_SECRET_KEY", "your-secret-key-change-in-production")

    def get_api_keys(self) -> list[str]:
        """Get list of valid API keys for external access."""
        api_keys_str = self.get_secret("API_KEYS", "default-api-key")
        return [key.strip() for key in api_keys_str.split(",")]

    def get_admin_password_hash(self) -> str:
        """Get admin password hash for basic authentication."""
        return self.get_secret("ADMIN_PASSWORD_HASH", "$2b$12$default.hash.change.in.production")

    def get_redis_url(self) -> str:
        """Get Redis connection URL for rate limiting."""
        return self.get_secret("REDIS_URL", "redis://localhost:6379")

    def get_clamav_socket(self) -> str:
        """Get ClamAV socket path for antivirus scanning."""
        return self.get_secret("CLAMAV_SOCKET", "/tmp/clamd.socket")

    def clear_cache(self) -> None:
        """Clear secrets cache - useful for testing or secret rotation."""
        self._secrets_cache.clear()
        logger.info("Secrets cache cleared")


# Global instance
secrets_manager = SecretsManager()