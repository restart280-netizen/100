"""Redis client for signaling and caching."""

import json
import asyncio
from typing import Optional, Dict, Any
import redis.asyncio as redis
from shared.logging import get_logger

from ..core.config import settings

logger = get_logger(__name__)


class RedisClient:
    """Async Redis client wrapper."""
    
    def __init__(self):
        self.redis_url = settings.redis_url
        self._client: Optional[redis.Redis] = None
    
    async def connect(self) -> None:
        """Connect to Redis."""
        try:
            self._client = redis.from_url(self.redis_url, decode_responses=True)
            await self._client.ping()
            logger.info("Connected to Redis", redis_url=self.redis_url)
        except Exception as e:
            logger.error("Failed to connect to Redis", error=str(e), redis_url=self.redis_url)
            raise
    
    async def disconnect(self) -> None:
        """Disconnect from Redis."""
        if self._client:
            await self._client.close()
            logger.info("Disconnected from Redis")
    
    @property
    def client(self) -> redis.Redis:
        """Get Redis client."""
        if not self._client:
            raise RuntimeError("Redis client not initialized. Call connect() first.")
        return self._client
    
    async def publish_signal(self, channel: str, message: Dict[str, Any]) -> None:
        """Publish a signal to Redis channel."""
        try:
            await self.client.publish(channel, json.dumps(message))
            logger.debug("Published signal", channel=channel, message=message)
        except Exception as e:
            logger.error("Failed to publish signal", channel=channel, error=str(e))
            raise
    
    async def set_cache(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set a cache value."""
        try:
            serialized_value = json.dumps(value) if not isinstance(value, str) else value
            await self.client.set(key, serialized_value, ex=ttl)
            logger.debug("Set cache", key=key, ttl=ttl)
        except Exception as e:
            logger.error("Failed to set cache", key=key, error=str(e))
            raise
    
    async def get_cache(self, key: str) -> Optional[str]:
        """Get a cache value."""
        try:
            value = await self.client.get(key)
            logger.debug("Got cache", key=key, found=value is not None)
            return value
        except Exception as e:
            logger.error("Failed to get cache", key=key, error=str(e))
            return None
    
    async def delete_cache(self, key: str) -> None:
        """Delete a cache value."""
        try:
            await self.client.delete(key)
            logger.debug("Deleted cache", key=key)
        except Exception as e:
            logger.error("Failed to delete cache", key=key, error=str(e))
            raise


# Global Redis client instance
redis_client = RedisClient()


async def get_redis() -> RedisClient:
    """Get Redis client instance."""
    return redis_client


async def signal_ingest_reload(channel_id: int) -> None:
    """Signal ingest service to reload channel configuration."""
    message = {
        "type": "channel_reload",
        "channel_id": channel_id,
        "timestamp": asyncio.get_event_loop().time()
    }
    
    try:
        await redis_client.publish_signal("ingest:reload", message)
        logger.info("Signaled ingest reload", channel_id=channel_id)
    except Exception as e:
        logger.error("Failed to signal ingest reload", channel_id=channel_id, error=str(e))
        # Don't raise - signaling failures shouldn't break the main operation
