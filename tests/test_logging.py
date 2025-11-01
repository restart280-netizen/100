"""Tests for shared logging functionality."""

import pytest
import logging
from unittest.mock import patch, MagicMock

from shared.logging import configure_logging, get_logger, log_with_context, LoggingMixin


class TestLoggingConfiguration:
    """Test logging configuration."""
    
    def test_configure_logging_defaults(self):
        """Test logging configuration with default values."""
        with patch.dict('os.environ', {}, clear=True):
            configure_logging()
            
            # Check that structlog is configured
            logger = get_logger("test")
            assert logger is not None
    
    def test_configure_logging_with_env_vars(self):
        """Test logging configuration with environment variables."""
        env_vars = {
            'LOG_LEVEL': 'DEBUG',
            'LOG_JSON': 'true',
            'SERVICE_NAME': 'test-service'
        }
        
        with patch.dict('os.environ', env_vars, clear=True):
            configure_logging()
            
            logger = get_logger("test")
            assert logger is not None
    
    def test_configure_logging_with_params(self):
        """Test logging configuration with parameters."""
        configure_logging(
            level='WARNING',
            json_format=False,
            service_name='param-service'
        )
        
        logger = get_logger("test")
        assert logger is not None


class TestLoggerUsage:
    """Test logger usage patterns."""
    
    def test_get_logger(self):
        """Test getting a logger instance."""
        configure_logging()
        
        logger1 = get_logger("test1")
        logger2 = get_logger("test2")
        
        assert logger1 is not None
        assert logger2 is not None
        assert logger1 != logger2
    
    def test_log_with_context(self):
        """Test logging with additional context."""
        configure_logging()
        logger = get_logger("test")
        
        # This should not raise an exception
        log_with_context(logger, "info", "Test message", key1="value1", key2="value2")


class TestLoggingMixin:
    """Test LoggingMixin class."""
    
    def test_logging_mixin(self):
        """Test LoggingMixin functionality."""
        configure_logging()
        
        class TestClass(LoggingMixin):
            def test_method(self):
                return self.logger
        
        instance = TestClass()
        logger = instance.test_method()
        
        assert logger is not None
        assert "TestClass" in str(logger)
