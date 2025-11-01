"""Tests for settings module."""
import os
from unittest.mock import patch

import pytest

from app.config import Settings, get_settings


class TestSettings:
    """Test suite for application settings."""

    def test_default_settings(self):
        """Test that default settings are loaded correctly."""
        settings = Settings()
        
        assert settings.app_name == "FastAPI Service"
        assert settings.app_version == "0.1.0"
        assert settings.environment == "development"
        assert settings.host == "0.0.0.0"
        assert settings.port == 8000
        assert settings.debug is False
        assert settings.log_level == "INFO"

    def test_environment_override(self):
        """Test that environment variables override defaults."""
        with patch.dict(os.environ, {
            "APP_NAME": "Test Service",
            "APP_VERSION": "1.0.0",
            "ENVIRONMENT": "production",
            "PORT": "9000",
            "DEBUG": "true",
            "LOG_LEVEL": "DEBUG",
        }):
            # Clear the cache to force reload
            get_settings.cache_clear()
            settings = get_settings()
            
            assert settings.app_name == "Test Service"
            assert settings.app_version == "1.0.0"
            assert settings.environment == "production"
            assert settings.port == 9000
            assert settings.debug is True
            assert settings.log_level == "DEBUG"
            
            # Clean up cache after test
            get_settings.cache_clear()

    def test_settings_caching(self):
        """Test that settings are cached properly."""
        settings1 = get_settings()
        settings2 = get_settings()
        
        # Should be the same instance due to caching
        assert settings1 is settings2

    def test_cors_origins_default(self):
        """Test default CORS origins."""
        settings = Settings()
        assert settings.cors_origins == ["*"]

    def test_api_prefix_default(self):
        """Test default API prefix."""
        settings = Settings()
        assert settings.api_v1_prefix == "/api/v1"

    def test_environment_values(self):
        """Test that environment accepts only valid values."""
        # Valid environments
        valid_envs = ["development", "staging", "production"]
        
        for env in valid_envs:
            with patch.dict(os.environ, {"ENVIRONMENT": env}):
                settings = Settings()
                assert settings.environment == env

    def teardown_method(self):
        """Clear settings cache after each test."""
        get_settings.cache_clear()
