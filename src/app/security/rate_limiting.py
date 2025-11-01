"""Rate limiting middleware using Redis backend."""
import time
from typing import Dict, Optional

from fastapi import Request, Response, HTTPException, status
from loguru import logger
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address
from slowapi.middleware import SlowAPIMiddleware
import redis.asyncio as redis

from app.security.secrets import secrets_manager


class RedisBackend:
    """Redis backend for rate limiting."""

    def __init__(self):
        self._redis_client: Optional[redis.Redis] = None

    async def get_redis_client(self) -> redis.Redis:
        """Get Redis client with lazy initialization."""
        if self._redis_client is None:
            try:
                redis_url = secrets_manager.get_redis_url()
                self._redis_client = redis.from_url(redis_url, decode_responses=True)
                # Test connection
                await self._redis_client.ping()
                logger.info("Redis client initialized for rate limiting")
            except Exception as e:
                logger.error(f"Failed to initialize Redis client: {e}")
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="Rate limiting service unavailable"
                )
        return self._redis_client

    async def close(self):
        """Close Redis connection."""
        if self._redis_client:
            await self._redis_client.close()


redis_backend = RedisBackend()


def get_request_id(request: Request) -> str:
    """Get unique identifier for rate limiting."""
    # Try API key first, then IP address
    api_key = request.headers.get("X-API-Key")
    if api_key:
        return f"api_key:{api_key}"
    
    # Fall back to IP address
    return f"ip:{get_remote_address(request)}"


# Initialize rate limiter
limiter = Limiter(
    key_func=get_request_id,
    storage_uri="redis://localhost",  # Will be overridden by RedisBackend
    default_limits=["1000/hour", "100/minute"]
)


class SecurityRateLimitMiddleware:
    """Enhanced rate limiting with security features."""

    def __init__(self, app):
        self.app = app
        self.limiter = limiter

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request = Request(scope, receive)
        
        # Apply different rate limits based on endpoint and authentication
        try:
            await self._apply_rate_limits(request)
        except RateLimitExceeded as e:
            response = Response(
                content='{"detail": "Rate limit exceeded"}',
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                headers={"Retry-After": str(e.detail.retry_after)}
            )
            await response(scope, receive, send)
            return

        await self.app(scope, receive, send)

    async def _apply_rate_limits(self, request: Request):
        """Apply rate limits based on request characteristics."""
        path = request.url.path
        method = request.method
        
        # Different limits for different endpoints
        if path.startswith("/api/v1/chat"):
            # Chat endpoints are more restrictive
            if await self._is_authenticated(request):
                await self.limiter.check("100/hour")(request)
            else:
                await self.limiter.check("10/hour")(request)
        
        elif path.startswith("/api/v1/ingestion"):
            # File upload endpoints
            await self.limiter.check("50/hour")(request)
        
        elif path.startswith("/admin"):
            # Admin endpoints - very restrictive
            await self.limiter.check("200/hour")(request)
        
        elif path.startswith("/api/v1/metrics"):
            # Metrics endpoints
            await self.limiter.check("500/hour")(request)
        
        else:
            # Default limits
            await self.limiter.check("1000/hour")(request)

    async def _is_authenticated(self, request: Request) -> bool:
        """Check if request is authenticated."""
        api_key = request.headers.get("X-API-Key")
        if not api_key:
            return False
        
        try:
            valid_keys = secrets_manager.get_api_keys()
            return api_key in valid_keys
        except Exception:
            return False


class DDoSProtection:
    """DDoS protection and anomaly detection."""

    def __init__(self):
        self.request_counts: Dict[str, list] = {}

    async def check_suspicious_activity(self, request: Request) -> bool:
        """Check for suspicious request patterns."""
        client_id = get_request_id(request)
        current_time = time.time()
        
        # Initialize client tracking
        if client_id not in self.request_counts:
            self.request_counts[client_id] = []
        
        # Clean old requests (older than 1 minute)
        self.request_counts[client_id] = [
            req_time for req_time in self.request_counts[client_id]
            if current_time - req_time < 60
        ]
        
        # Add current request
        self.request_counts[client_id].append(current_time)
        
        # Check for suspicious patterns
        request_count = len(self.request_counts[client_id])
        
        # More than 100 requests in 1 minute is suspicious
        if request_count > 100:
            logger.warning(f"Suspicious activity detected from {client_id}: {request_count} requests/minute")
            return True
        
        # Check for rapid bursts (more than 20 in 10 seconds)
        recent_requests = [
            req_time for req_time in self.request_counts[client_id]
            if current_time - req_time < 10
        ]
        if len(recent_requests) > 20:
            logger.warning(f"Rapid burst detected from {client_id}: {len(recent_requests)} requests/10s")
            return True
        
        return False


# Global DDoS protection instance
ddos_protection = DDoSProtection()


# Rate limit exception handler
async def rate_limit_exception_handler(request: Request, exc: RateLimitExceeded):
    """Custom rate limit exception handler."""
    logger.warning(f"Rate limit exceeded for {get_request_id(request)}: {exc.detail}")
    
    return Response(
        content='{"detail": "Rate limit exceeded. Please try again later."}',
        status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        headers={
            "Retry-After": str(getattr(exc.detail, 'retry_after', 60)),
            "X-RateLimit-Limit": str(getattr(exc.detail, 'limit', 'unknown')),
            "X-RateLimit-Remaining": str(getattr(exc.detail, 'remaining', 0)),
            "X-RateLimit-Reset": str(getattr(exc.detail, 'reset', int(time.time()) + 60))
        }
    )


# Middleware factory
def create_security_rate_limit_middleware(app):
    """Create and configure security rate limiting middleware."""
    # Add SlowAPI middleware
    app.add_middleware(SlowAPIMiddleware)
    
    # Add custom security middleware
    app.add_middleware(SecurityRateLimitMiddleware)
    
    # Add exception handler
    app.add_exception_handler(RateLimitExceeded, rate_limit_exception_handler)
    
    return app