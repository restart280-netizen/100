import logging
from datetime import datetime
from typing import Dict, Optional
from collections import defaultdict

logger = logging.getLogger(__name__)


class BackfillMetrics:
    def __init__(self):
        self.backfill_success_count: Dict[int, int] = defaultdict(int)
        self.backfill_error_count: Dict[int, int] = defaultdict(int)
        self.messages_backfilled: Dict[int, int] = defaultdict(int)
        self.last_backfill_time: Dict[int, datetime] = {}
        self.last_error: Dict[int, str] = {}

    def record_backfill_success(self, channel_id: int, message_count: int) -> None:
        self.backfill_success_count[channel_id] += 1
        self.messages_backfilled[channel_id] += message_count
        self.last_backfill_time[channel_id] = datetime.utcnow()
        
        if channel_id in self.last_error:
            del self.last_error[channel_id]
        
        logger.info(
            f"Backfill metrics for channel {channel_id}: "
            f"success_count={self.backfill_success_count[channel_id]}, "
            f"total_messages={self.messages_backfilled[channel_id]}"
        )

    def record_backfill_error(self, channel_id: int, error_message: str) -> None:
        self.backfill_error_count[channel_id] += 1
        self.last_error[channel_id] = error_message
        self.last_backfill_time[channel_id] = datetime.utcnow()
        
        logger.error(
            f"Backfill error for channel {channel_id}: "
            f"error_count={self.backfill_error_count[channel_id]}, "
            f"error={error_message}"
        )

    def get_channel_metrics(self, channel_id: int) -> Dict:
        return {
            "channel_id": channel_id,
            "success_count": self.backfill_success_count.get(channel_id, 0),
            "error_count": self.backfill_error_count.get(channel_id, 0),
            "messages_backfilled": self.messages_backfilled.get(channel_id, 0),
            "last_backfill_time": self.last_backfill_time.get(channel_id),
            "last_error": self.last_error.get(channel_id),
        }

    def get_all_metrics(self) -> Dict:
        channels = set(
            list(self.backfill_success_count.keys())
            + list(self.backfill_error_count.keys())
        )
        
        return {
            "total_channels": len(channels),
            "total_successes": sum(self.backfill_success_count.values()),
            "total_errors": sum(self.backfill_error_count.values()),
            "total_messages_backfilled": sum(self.messages_backfilled.values()),
            "channels": {
                channel_id: self.get_channel_metrics(channel_id)
                for channel_id in channels
            },
        }

    def reset(self) -> None:
        self.backfill_success_count.clear()
        self.backfill_error_count.clear()
        self.messages_backfilled.clear()
        self.last_backfill_time.clear()
        self.last_error.clear()
