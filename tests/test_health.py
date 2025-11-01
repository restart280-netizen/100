"""Tests for shared health functionality."""

import pytest
import asyncio
from unittest.mock import patch, MagicMock, AsyncMock

from shared.health import (
    HealthStatus, HealthCheckResult, HealthChecker, RedisHealthCheck,
    DatabaseHealthCheck, HeartbeatManager, HealthManager, get_health_manager, initialize_health
)


class MockHealthChecker(HealthChecker):
    """Mock health checker for testing."""
    
    def __init__(self, name: str, status: HealthStatus = HealthStatus.HEALTHY):
        super().__init__(name)
        self.status = status
        self.message = f"Mock {name} check"
    
    async def check(self) -> HealthCheckResult:
        return HealthCheckResult(
            status=self.status,
            message=self.message,
            details={"mock": True}
        )


class TestHealthCheckResult:
    """Test HealthCheckResult dataclass."""
    
    def test_health_check_result_creation(self):
        """Test creating HealthCheckResult."""
        result = HealthCheckResult(
            status=HealthStatus.HEALTHY,
            message="Test message"
        )
        
        assert result.status == HealthStatus.HEALTHY
        assert result.message == "Test message"
        assert result.details == {}
        assert result.timestamp is not None
    
    def test_health_check_result_with_details(self):
        """Test creating HealthCheckResult with details."""
        details = {"key": "value", "number": 42}
        result = HealthCheckResult(
            status=HealthStatus.DEGRADED,
            message="Test with details",
            details=details
        )
        
        assert result.status == HealthStatus.DEGRADED
        assert result.details == details


class TestRedisHealthCheck:
    """Test RedisHealthCheck class."""
    
    @patch('shared.health.redis')
    async def test_redis_health_check_success(self, mock_redis):
        """Test successful Redis health check."""
        mock_client = MagicMock()
        mock_client.ping.return_value = True
        mock_redis.from_url.return_value = mock_client
        
        checker = RedisHealthCheck()
        result = await checker.check()
        
        assert result.status == HealthStatus.HEALTHY
        assert "successful" in result.message
    
    @patch('shared.health.redis')
    async def test_redis_health_check_failure(self, mock_redis):
        """Test Redis health check failure."""
        mock_client = MagicMock()
        mock_client.ping.side_effect = Exception("Connection failed")
        mock_redis.from_url.return_value = mock_client
        
        checker = RedisHealthCheck()
        result = await checker.check()
        
        assert result.status == HealthStatus.UNHEALTHY
        assert "failed" in result.message
    
    async def test_redis_health_check_no_library(self):
        """Test Redis health check without redis library."""
        with patch('shared.health.redis', None):
            checker = RedisHealthCheck()
            result = await checker.check()
            
            assert result.status == HealthStatus.UNHEALTHY
            assert "not installed" in result.message


class TestDatabaseHealthCheck:
    """Test DatabaseHealthCheck class."""
    
    async def test_database_health_check_success(self):
        """Test successful database health check."""
        mock_check_func = MagicMock()
        
        checker = DatabaseHealthCheck("test_db", mock_check_func)
        result = await checker.check()
        
        assert result.status == HealthStatus.HEALTHY
        assert "successful" in result.message
    
    async def test_database_health_check_failure(self):
        """Test database health check failure."""
        mock_check_func = MagicMock(side_effect=Exception("DB connection failed"))
        
        checker = DatabaseHealthCheck("test_db", mock_check_func)
        result = await checker.check()
        
        assert result.status == HealthStatus.UNHEALTHY
        assert "failed" in result.message


class TestHeartbeatManager:
    """Test HeartbeatManager class."""
    
    @patch('shared.health.redis')
    async def test_update_heartbeat(self, mock_redis):
        """Test updating heartbeat."""
        mock_client = MagicMock()
        mock_redis.from_url.return_value = mock_client
        
        manager = HeartbeatManager("test-service")
        await manager.update_heartbeat("healthy")
        
        # Verify Redis hset was called
        mock_client.hset.assert_called_once()
        mock_client.expire.assert_called_once()
    
    @patch('shared.health.redis')
    async def test_get_service_heartbeats(self, mock_redis):
        """Test getting service heartbeats."""
        mock_client = MagicMock()
        mock_client.keys.return_value = [b"heartbeat:service1", b"heartbeat:service2"]
        mock_client.hgetall.side_effect = [
            {b"service": b"service1", b"status": b"healthy"},
            {b"service": b"service2", b"status": b"degraded"}
        ]
        mock_redis.from_url.return_value = mock_client
        
        manager = HeartbeatManager("test-service")
        heartbeats = await manager.get_service_heartbeats()
        
        assert len(heartbeats) == 2
        assert "service1" in heartbeats
        assert "service2" in heartbeats


class TestHealthManager:
    """Test HealthManager class."""
    
    async def test_health_manager_initialization(self):
        """Test HealthManager initialization."""
        manager = HealthManager("test-service")
        
        assert manager.service_name == "test-service"
        assert len(manager.checkers) == 0
        assert manager.heartbeat_manager is None
    
    async def test_add_checker(self):
        """Test adding health checker."""
        manager = HealthManager("test-service")
        checker = MockHealthChecker("test-check")
        
        manager.add_checker(checker)
        
        assert len(manager.checkers) == 1
        assert manager.checkers[0] == checker
    
    async def test_check_health_all_healthy(self):
        """Test health check with all checks healthy."""
        manager = HealthManager("test-service")
        manager.add_checker(MockHealthChecker("check1", HealthStatus.HEALTHY))
        manager.add_checker(MockHealthChecker("check2", HealthStatus.HEALTHY))
        
        result = await manager.check_health()
        
        assert result["service"] == "test-service"
        assert result["status"] == "healthy"
        assert len(result["checks"]) == 2
    
    async def test_check_health_with_failure(self):
        """Test health check with one check failed."""
        manager = HealthManager("test-service")
        manager.add_checker(MockHealthChecker("check1", HealthStatus.HEALTHY))
        manager.add_checker(MockHealthChecker("check2", HealthStatus.UNHEALTHY))
        
        result = await manager.check_health()
        
        assert result["status"] == "unhealthy"
        assert result["checks"]["check1"]["status"] == "healthy"
        assert result["checks"]["check2"]["status"] == "unhealthy"
    
    @patch('shared.health.redis')
    async def test_enable_heartbeat(self, mock_redis):
        """Test enabling heartbeat."""
        manager = HealthManager("test-service")
        manager.enable_heartbeat()
        
        assert manager.heartbeat_manager is not None


class TestGlobalHealth:
    """Test global health functions."""
    
    def test_get_health_manager(self):
        """Test getting global health manager."""
        with patch.dict('os.environ', {'SERVICE_NAME': 'test-service'}, clear=True):
            manager = get_health_manager()
            
            assert manager is not None
            assert manager.service_name == "test-service"
    
    def test_initialize_health(self):
        """Test initializing global health."""
        with patch.dict('os.environ', {}, clear=True):
            # Should not raise an exception
            initialize_health("test-service", enable_heartbeat=False)
