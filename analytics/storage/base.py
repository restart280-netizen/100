"""Base interfaces for analytics storage backends."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Dict, List


class StorageBackend(ABC):
    """Abstract storage backend interface."""

    @abstractmethod
    def store(self, event: Dict[str, object]) -> bool:
        """Persist a single event."""

    @abstractmethod
    def retrieve_all(self) -> List[Dict[str, object]]:
        """Retrieve all stored events."""

    def flush(self) -> None:  # pragma: no cover - optional implementation
        """Optional flush method for storage backends."""
        return None
