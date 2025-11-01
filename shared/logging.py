"""Structured logging configuration using structlog."""

import os
import sys
import logging
import structlog
from typing import Any, Dict
from datetime import datetime


def configure_logging(
    level: str = None,
    json_format: bool = None,
    service_name: str = None
) -> None:
    """
    Configure structured logging for the application.
    
    Args:
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        json_format: Whether to use JSON formatting (True) or pretty printing (False)
        service_name: Name of the service for log correlation
    """
    # Get configuration from environment if not provided
    log_level = level or os.getenv("LOG_LEVEL", "INFO").upper()
    use_json = json_format if json_format is not None else os.getenv("LOG_JSON", "false").lower() == "true"
    service = service_name or os.getenv("SERVICE_NAME", "unknown")
    
    # Configure standard logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level, logging.INFO)
    )
    
    # Configure structlog processors
    processors = [
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
    ]
    
    if use_json:
        processors.append(structlog.processors.JSONRenderer())
    else:
        processors.append(structlog.dev.ConsoleRenderer())
    
    structlog.configure(
        processors=processors,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        wrapper_class=structlog.stdlib.BoundLogger,
        cache_logger_on_first_use=True,
    )
    
    # Add service context to all loggers
    structlog.contextvars.bind_contextvars(service=service)


def get_logger(name: str = None) -> structlog.BoundLogger:
    """
    Get a structured logger instance.
    
    Args:
        name: Logger name (usually __name__)
        
    Returns:
        Structured logger instance
    """
    return structlog.get_logger(name)


def log_with_context(
    logger: structlog.BoundLogger,
    level: str,
    message: str,
    **context: Any
) -> None:
    """
    Log a message with additional context.
    
    Args:
        logger: Structured logger instance
        level: Log level (debug, info, warning, error, critical)
        message: Log message
        **context: Additional context to include in the log entry
    """
    log_method = getattr(logger, level.lower(), logger.info)
    log_method(message, **context)


class LoggingMixin:
    """Mixin class to add logging capabilities to any class."""
    
    @property
    def logger(self) -> structlog.BoundLogger:
        """Get a logger for this class."""
        return get_logger(self.__class__.__module__ + "." + self.__class__.__name__)
