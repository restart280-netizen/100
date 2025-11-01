"""Health check utilities for services."""

import os
import time
import asyncio
from typing import Dict, Any, Optional, List, Callable
from dataclasses import dataclass
from enum import Enum

try:
    import redis
except ImportError:
    redis = None


class HealthStatus(Enum):
    """Health check status enumeration."""
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy" 
    DEGRADED = "degraded"


@dataclass
class HealthCheckResult:
    """Result of a health check."""
    status: HealthStatus
    message: str
    details: Dict[str, Any] = None
    timestamp: float = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = time.time()
        if self.details is None:
            self.details = {}


class HealthChecker:
    """Base class for health check implementations."""
    
    def __init__(self, name: str):
        self.name = name
    
    async def check(self) -> HealthCheckResult:
        """
        Perform the health check.
        
        Returns:
            HealthCheckResult with the check outcome
        """
        raise NotImplementedError("Subclasses must implement check method")


class RedisHealthCheck(HealthChecker):
    """Redis health check implementation."""
    
    def __init__(self, name: str = "redis", redis_url: str = None):
        super().__init__(name)
        self.redis_url = redis_url or os.getenv("REDIS_URL", "redis://localhost:6379")
        self._redis_client = None
    
    def _get_client(self):
        """Get Redis client (lazy initialization)."""
        if self._redis_client is None and redis:
            self._redis_client = redis.from_url(self.redis_url)
        return self._redis_client
    
    async def check(self) -> HealthCheckResult:
        """Check Redis connectivity."""
        if not redis:
            return HealthCheckResult(
                status=HealthStatus.UNHEALTHY,
                message="Redis library not installed",
                details={"error": "redis package not available"}
            )
        
        try:
            client = self._get_client()
            if not client:
                return HealthCheckResult(
                    status=HealthStatus.UNHEALTHY,
                    message="Failed to create Redis client",
                    details={"redis_url": self.redis_url}
                )
            
            # Test Redis connection
            start_time = time.time()
            await asyncio.get_event_loop().run_in_executor(None, client.ping)
            response_time = time.time() - start_time
            
            return HealthCheckResult(
                status=HealthStatus.HEALTHY,
                message="Redis connection successful",
                details={
                    "redis_url": self.redis_url,
                    "response_time_ms": round(response_time * 1000, 2)
                }
            )
            
        except Exception as e:
            return HealthCheckResult(
                status=HealthStatus.UNHEALTHY,
                message=f"Redis connection failed: {str(e)}",
                details={"redis_url": self.redis_url, "error": str(e)}
            )


class DatabaseHealthCheck(HealthChecker):
    """Generic database health check."""
    
    def __init__(self, name: str, check_func: Callable[[], Any]):
        super().__init__(name)
        self.check_func = check_func
    
    async def check(self) -> HealthCheckResult:
        """Check database connectivity."""
        try:
            start_time = time.time()
            await asyncio.get_event_loop().run_in_executor(None, self.check_func)
            response_time = time.time() - start_time
            
            return HealthCheckResult(
                status=HealthStatus.HEALTHY,
                message=f"{self.name} connection successful",
                details={"response_time_ms": round(response_time * 1000, 2)}
            )
            
        except Exception as e:
            return HealthCheckResult(
                status=HealthStatus.UNHEALTHY,
                message=f"{self.name} connection failed: {str(e)}",
                details={"error": str(e)}
            )


class HeartbeatManager:
    """Manages service heartbeats via Redis."""
    
    def __init__(self, service_name: str, redis_url: str = None):
        self.service_name = service_name
        self.redis_url = redis_url or os.getenv("REDIS_URL", "redis://localhost:6379")
        self.heartbeat_key = f"heartbeat:{service_name}"
        self._redis_client = None
        
    def _get_client(self):
        """Get Redis client (lazy initialization)."""
        if self._redis_client is None and redis:
            self._redis_client = redis.from_url(self.redis_url)
        return self._redis_client
    
    async def update_heartbeat(self, status: str = "healthy"):
        """
        Update service heartbeat in Redis.
        
        Args:
            status: Current service status
        """
        if not redis:
            return
            
        try:
            client = self._get_client()
            if client:
                heartbeat_data = {
                    "service": self.service_name,
                    "status": status,
                    "timestamp": str(int(time.time())),
                    "last_seen": time.strftime("%Y-%m-%d %H:%M:%S UTC", time.gmtime())
                }
                
                # Set heartbeat with expiration (e.g., 5 minutes)
                await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: client.hset(self.heartbeat_key, mapping=heartbeat_data)
                )
                await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: client.expire(self.heartbeat_key, 300)  # 5 minutes
                )
                
        except Exception:
            # Don't let heartbeat failures crash the service
            pass
    
    async def get_service_heartbeats(self) -> Dict[str, Dict[str, str]]:
        """
        Get all service heartbeats.
        
        Returns:
            Dictionary mapping service names to heartbeat data
        """
        if not redis:
            return {}
            
        try:
            client = self._get_client()
            if not client:
                return {}
                
            pattern = "heartbeat:*"
            keys = await asyncio.get_event_loop().run_in_executor(None, client.keys, pattern)
            
            heartbeats = {}
            for key in keys:
                if isinstance(key, bytes):
                    key = key.decode('utf-8')
                    
                service_name = key.replace("heartbeat:", "")
                heartbeat_data = await asyncio.get_event_loop().run_in_executor(
                    None, client.hgetall, key
                )
                
                # Convert bytes to strings
                if heartbeat_data:
                    heartbeats[service_name] = {
                        k.decode('utf-8') if isinstance(k, bytes) else k: 
                        v.decode('utf-8') if isinstance(v, bytes) else v
                        for k, v in heartbeat_data.items()
                    }
                    
            return heartbeats
            
        except Exception:
            return {}


class HealthManager:
    """Manages health checks for a service."""
    
    def __init__(self, service_name: str):
        self.service_name = service_name
        self.checkers: List[HealthChecker] = []
        self.heartbeat_manager = None
        
    def add_checker(self, checker: HealthChecker):
        """Add a health checker."""
        self.checkers.append(checker)
        
    def enable_heartbeat(self, redis_url: str = None):
        """Enable heartbeat tracking via Redis."""
        self.heartbeat_manager = HeartbeatManager(self.service_name, redis_url)
        
    async def check_health(self) -> Dict[str, Any]:
        """
        Perform all health checks.
        
        Returns:
            Dictionary with overall health status and individual check results
        """
        results = {}
        overall_status = HealthStatus.HEALTHY
        
        for checker in self.checkers:
            try:
                result = await checker.check()
                results[checker.name] = {
                    "status": result.status.value,
                    "message": result.message,
                    "details": result.details,
                    "timestamp": result.timestamp
                }
                
                # Determine overall status
                if result.status == HealthStatus.UNHEALTHY:
                    overall_status = HealthStatus.UNHEALTHY
                elif result.status == HealthStatus.DEGRADED and overall_status == HealthStatus.HEALTHY:
                    overall_status = HealthStatus.DEGRADED
                    
            except Exception as e:
                results[checker.name] = {
                    "status": HealthStatus.UNHEALTHY.value,
                    "message": f"Health check failed: {str(e)}",
                    "details": {"error": str(e)},
                    "timestamp": time.time()
                }
                overall_status = HealthStatus.UNHEALTHY
        
        # Update heartbeat if enabled
        if self.heartbeat_manager:
            await self.heartbeat_manager.update_heartbeat(overall_status.value)
        
        return {
            "service": self.service_name,
            "status": overall_status.value,
            "timestamp": time.time(),
            "checks": results
        }
    
    async def get_service_health(self) -> Dict[str, Any]:
        """
        Get health status of all services (if heartbeat is enabled).
        
        Returns:
            Dictionary with heartbeat information for all services
        """
        if not self.heartbeat_manager:
            return {"error": "Heartbeat not enabled"}
            
        heartbeats = await self.heartbeat_manager.get_service_heartbeats()
        return {
            "services": heartbeats,
            "timestamp": time.time()
        }


# Global health manager instance
_health_manager: Optional[HealthManager] = None


def get_health_manager() -> HealthManager:
    """Get or create the global health manager."""
    global _health_manager
    if _health_manager is None:
        service_name = os.getenv("SERVICE_NAME", "unknown")
        _health_manager = HealthManager(service_name)
    return _health_manager


def initialize_health(service_name: str, enable_heartbeat: bool = True):
    """
    Initialize health checks for the current service.
    
    Args:
        service_name: Name of the service
        enable_heartbeat: Whether to enable heartbeat tracking
    """
    global _health_manager
    _health_manager = HealthManager(service_name)
    
    if enable_heartbeat:
        _health_manager.enable_heartbeat()
