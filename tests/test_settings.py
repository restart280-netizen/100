"""Tests for settings module."""
import os
from unittest.mock import patch

import pytest

from app.config import Settings


class TestSettings:
    """Test suite for application settings."""

    def test_default_settings(self):
        """Test that default settings are loaded correctly."""
        settings = Settings()
        
        assert settings.bot_token == "123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11"
        assert settings.webhook_url == "http://localhost:8000/webhook"
        assert settings.webhook_secret == "test_secret"
        assert settings.api_host == "0.0.0.0"
        assert settings.api_port == 8000
        assert settings.rate_limit_requests == 10
        assert settings.rate_limit_period == 60

    def test_environment_override(self):
        """Test that environment variables override defaults."""
        with patch.dict(os.environ, {
            "BOT_TOKEN": "test_token",
            "WEBHOOK_URL": "http://test.com/webhook",
            "WEBHOOK_SECRET": "test_secret",
            "API_HOST": "127.0.0.1",
            "API_PORT": "9000",
            "RATE_LIMIT_REQUESTS": "20",
            "RATE_LIMIT_PERIOD": "120",
        }):
            settings = Settings()
            
            assert settings.bot_token == "test_token"
            assert settings.webhook_url == "http://test.com/webhook"
            assert settings.webhook_secret == "test_secret"
            assert settings.api_host == "127.0.0.1"
            assert settings.api_port == 9000
            assert settings.rate_limit_requests == 20
            assert settings.rate_limit_period == 120

    def test_settings_instantiation(self):
        """Test that settings can be instantiated multiple times."""
        settings1 = Settings()
        settings2 = Settings()
        
        # Should be different instances but same values
        assert settings1 is not settings2
        assert settings1.bot_token == settings2.bot_token

    def test_webhook_configuration(self):
        """Test webhook configuration defaults."""
        settings = Settings()
        assert settings.webhook_url == "http://localhost:8000/webhook"
        assert settings.webhook_secret == "test_secret"

    def test_rate_limiting_defaults(self):
        """Test rate limiting defaults."""
        settings = Settings()
        assert settings.rate_limit_requests == 10
        assert settings.rate_limit_period == 60
