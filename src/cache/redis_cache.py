import json
import hashlib
from typing import Any, Optional
import redis.asyncio as redis
from src.config import settings


class RedisCache:
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
    
    @staticmethod
    def _make_key(prefix: str, identifier: str) -> str:
        return f"{prefix}:{identifier}"
    
    @staticmethod
    def _hash_query(query: str) -> str:
        return hashlib.sha256(query.encode()).hexdigest()[:16]
    
    async def get_session(self, session_id: str) -> Optional[dict]:
        key = self._make_key("session", session_id)
        data = await self.redis.get(key)
        if data:
            return json.loads(data)
        return None
    
    async def set_session(self, session_id: str, data: dict, ttl: Optional[int] = None) -> bool:
        key = self._make_key("session", session_id)
        ttl = ttl or settings.session_cache_ttl
        serialized = json.dumps(data)
        await self.redis.setex(key, ttl, serialized)
        return True
    
    async def get_rag_result(self, query: str) -> Optional[dict]:
        query_hash = self._hash_query(query)
        key = self._make_key("rag", query_hash)
        data = await self.redis.get(key)
        if data:
            return json.loads(data)
        return None
    
    async def set_rag_result(self, query: str, result: dict, ttl: Optional[int] = None) -> bool:
        query_hash = self._hash_query(query)
        key = self._make_key("rag", query_hash)
        ttl = ttl or settings.rag_cache_ttl
        serialized = json.dumps(result)
        await self.redis.setex(key, ttl, serialized)
        return True
    
    async def delete_session(self, session_id: str) -> bool:
        key = self._make_key("session", session_id)
        await self.redis.delete(key)
        return True
    
    async def clear_all(self) -> bool:
        await self.redis.flushdb()
        return True
    
    async def get_stats(self) -> dict:
        info = await self.redis.info("stats")
        return {
            "keyspace_hits": info.get("keyspace_hits", 0),
            "keyspace_misses": info.get("keyspace_misses", 0),
            "hit_rate": self._calculate_hit_rate(
                info.get("keyspace_hits", 0),
                info.get("keyspace_misses", 0)
            )
        }
    
    @staticmethod
    def _calculate_hit_rate(hits: int, misses: int) -> float:
        total = hits + misses
        if total == 0:
            return 0.0
        return (hits / total) * 100


_redis_client: Optional[redis.Redis] = None
_cache_instance: Optional[RedisCache] = None


async def init_redis():
    global _redis_client, _cache_instance
    _redis_client = redis.Redis(
        host=settings.redis_host,
        port=settings.redis_port,
        db=settings.redis_db,
        password=settings.redis_password,
        decode_responses=True,
    )
    _cache_instance = RedisCache(_redis_client)


async def close_redis():
    global _redis_client
    if _redis_client:
        await _redis_client.close()


def get_redis_cache() -> RedisCache:
    if _cache_instance is None:
        raise RuntimeError("Redis cache not initialized")
    return _cache_instance
