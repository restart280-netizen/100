import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class NotificationConfig:
    redis_url: str
    telegram_bot_token: str
    lock_ttl: int = 3600  # 1 hour
    max_retries: int = 3
    batch_size: int = 10
    rate_limit_delay: float = 0.1  # 100ms between messages
    worker_interval: int = 30  # 30 seconds between dispatch runs
    metrics_key: str = "notification_metrics"
    
    @classmethod
    def from_env(cls) -> 'NotificationConfig':
        """Create configuration from environment variables."""
        return cls(
            redis_url=os.getenv('REDIS_URL', 'redis://localhost:6379/0'),
            telegram_bot_token=os.getenv('TELEGRAM_BOT_TOKEN', ''),
            lock_ttl=int(os.getenv('NOTIFICATION_LOCK_TTL', '3600')),
            max_retries=int(os.getenv('NOTIFICATION_MAX_RETRIES', '3')),
            batch_size=int(os.getenv('NOTIFICATION_BATCH_SIZE', '10')),
            rate_limit_delay=float(os.getenv('NOTIFICATION_RATE_LIMIT_DELAY', '0.1')),
            worker_interval=int(os.getenv('NOTIFICATION_WORKER_INTERVAL', '30')),
            metrics_key=os.getenv('NOTIFICATION_METRICS_KEY', 'notification_metrics')
        )
        
    def validate(self) -> None:
        """Validate configuration parameters."""
        if not self.redis_url:
            raise ValueError("redis_url is required")
        if not self.telegram_bot_token:
            raise ValueError("telegram_bot_token is required")
        if self.lock_ttl <= 0:
            raise ValueError("lock_ttl must be positive")
        if self.max_retries < 0:
            raise ValueError("max_retries cannot be negative")
        if self.batch_size <= 0:
            raise ValueError("batch_size must be positive")
        if self.rate_limit_delay < 0:
            raise ValueError("rate_limit_delay cannot be negative")
        if self.worker_interval <= 0:
            raise ValueError("worker_interval must be positive")
