"""Core analytics emitter for capturing and persisting business metrics events."""

from __future__ import annotations

import logging
from typing import Any, Dict, Iterable, List, Optional, Protocol

from analytics.events import (
    AnalyticsEvent,
    CheckoutEvent,
    ConversionEvent,
    ProductViewEvent,
    ROIEvent,
    RegistrationEvent,
)
from analytics.storage.base import StorageBackend
from analytics.storage.local import LocalStorageBackend

logger = logging.getLogger(__name__)


class EventObserver(Protocol):
    """Protocol for observers interested in analytics events."""

    def process_event(self, event: Dict[str, Any]) -> None:
        """Process a newly captured event."""


class AnalyticsEmitter:
    """Main emitter interface for capturing and persisting product analytics events."""

    def __init__(
        self,
        storage_backend: Optional[StorageBackend] = None,
        observers: Optional[Iterable[EventObserver | Any]] = None,
        enable_logging: bool = True,
    ) -> None:
        self.storage_backend = storage_backend or LocalStorageBackend()
        self.enable_logging = enable_logging
        self._event_buffer: List[Dict[str, Any]] = []
        self._observers: List[EventObserver | Any] = []

        if observers:
            for observer in observers:
                self.register_observer(observer)

        if self.enable_logging and not logging.getLogger().hasHandlers():
            logging.basicConfig(
                level=logging.INFO,
                format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
            )

    def register_observer(self, observer: EventObserver | Any) -> None:
        """Register an observer to receive event notifications."""

        self._observers.append(observer)

    def emit(self, event: AnalyticsEvent) -> bool:
        """Emit a single analytics event to the configured storage backend."""

        try:
            event_data = event.to_dict()

            if self.enable_logging:
                logger.info(
                    "Emitting %s event for user %s",
                    event.event_type.value,
                    event.user_id,
                )

            success = self.storage_backend.store(event_data)

            if success:
                self._event_buffer.append(event_data)
                self._notify_observers(event_data)

            return success

        except Exception as exc:  # pragma: no cover - safety net
            logger.error("Failed to emit event: %s", exc)
            return False

    def emit_batch(self, events: Iterable[AnalyticsEvent]) -> int:
        """Emit multiple events in batch. Returns count of successfully emitted events."""

        success_count = 0
        for event in events:
            if self.emit(event):
                success_count += 1
        return success_count

    def emit_registration(self, **kwargs: Any) -> bool:
        event = RegistrationEvent(**kwargs)
        return self.emit(event)

    def emit_conversion(self, **kwargs: Any) -> bool:
        event = ConversionEvent(**kwargs)
        return self.emit(event)

    def emit_product_view(self, **kwargs: Any) -> bool:
        event = ProductViewEvent(**kwargs)
        return self.emit(event)

    def emit_checkout(self, **kwargs: Any) -> bool:
        event = CheckoutEvent(**kwargs)
        return self.emit(event)

    def emit_roi(self, **kwargs: Any) -> bool:
        event = ROIEvent(**kwargs)
        return self.emit(event)

    def get_buffered_events(self) -> List[Dict[str, Any]]:
        """Return all events emitted during the current session."""

        return self._event_buffer.copy()

    def clear_buffer(self) -> None:
        """Clear the in-memory event buffer."""

        self._event_buffer.clear()

    def flush(self) -> bool:
        """Force flush any buffered data in the storage backend."""

        try:
            if hasattr(self.storage_backend, "flush"):
                self.storage_backend.flush()
            return True
        except Exception as exc:  # pragma: no cover - safety net
            logger.error("Failed to flush storage backend: %s", exc)
            return False

    def _notify_observers(self, event_data: Dict[str, Any]) -> None:
        """Notify registered observers about a new event."""

        for observer in self._observers:
            try:
                if hasattr(observer, "process_event"):
                    observer.process_event(event_data)
                else:
                    observer(event_data)  # type: ignore[call-arg]
            except Exception as exc:  # pragma: no cover - observability safety
                logger.warning("Observer %r failed to process event: %s", observer, exc)
