"""Local filesystem storage backend for analytics events."""

from __future__ import annotations

import json
from pathlib import Path
from threading import Lock
from typing import Dict, List

from analytics.storage.base import StorageBackend


class LocalStorageBackend(StorageBackend):
    """Persist events to a local JSON Lines file."""

    def __init__(self, path: Path | str | None = None):
        self.path = Path(path) if path else Path("data/events.jsonl")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = Lock()

    def store(self, event: Dict[str, object]) -> bool:
        with self._lock:
            with self.path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(event) + "\n")
        return True

    def retrieve_all(self) -> List[Dict[str, object]]:
        if not self.path.exists():
            return []

        with self._lock:
            with self.path.open("r", encoding="utf-8") as f:
                return [json.loads(line) for line in f if line.strip()]
