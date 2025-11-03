"""Notification dispatch system for vacancy matches."""

from .dispatcher import (
    NotificationDispatcher,
    VacancyMatch,
    NotificationStatus,
    DispatcherMetrics,
    run_notification_dispatcher
)
from .config import NotificationConfig

__all__ = [
    "NotificationDispatcher",
    "VacancyMatch", 
    "NotificationStatus",
    "DispatcherMetrics",
    "NotificationConfig",
    "run_notification_dispatcher"
]
