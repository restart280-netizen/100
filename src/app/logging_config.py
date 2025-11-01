"""Structured logging configuration using loguru."""
import sys
from loguru import logger

from app.config import get_settings


def setup_logging() -> None:
    """Configure structured logging with loguru."""
    settings = get_settings()

    # Remove default handler
    logger.remove()

    # Add custom handler with configuration from settings
    logger.add(
        sys.stdout,
        format=settings.log_format,
        level=settings.log_level,
        colorize=True,
        backtrace=True,
        diagnose=settings.debug,
    )

    # Add file handler for production
    if settings.environment == "production":
        logger.add(
            "logs/app.log",
            rotation="500 MB",
            retention="10 days",
            level=settings.log_level,
            format=settings.log_format,
            backtrace=True,
            diagnose=False,
        )

    logger.info(f"Logging configured with level: {settings.log_level}")


def get_logger():
    """Get the configured logger instance."""
    return logger
