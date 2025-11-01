"""Integration tests for the observability framework."""

import pytest
import asyncio
from unittest.mock import patch

from shared.logging import configure_logging, get_logger
from shared.metrics import initialize_metrics, get_metrics_collector
from shared.health import initialize_health, get_health_manager, RedisHealthCheck


class TestIntegration:
    """Integration tests for the complete observability stack."""
    
    def test_full_observability_setup(self):
        """Test setting up the complete observability stack."""
        # Reset global state for test
        import shared.metrics, shared.health
        shared.metrics._metrics_collector = None
        shared.health._health_manager = None
        
        # Configure environment
        with patch.dict('os.environ', {
            'SERVICE_NAME': 'test-service',
            'LOG_LEVEL': 'INFO',
            'LOG_JSON': 'false',
            'METRICS_ENABLED': 'false'  # Don't start metrics server in tests
        }, clear=True):
            # Initialize logging
            configure_logging()
            logger = get_logger("test")
            
            # Initialize metrics
            initialize_metrics("test-service", start_server=False, use_global_registry=False)
            metrics = get_metrics_collector()
            
            # Initialize health
            initialize_health("test-service", enable_heartbeat=False)
            health = get_health_manager()
            
            # Verify all components are initialized
            assert logger is not None
            assert metrics is not None
            assert health is not None
            assert metrics.service_name == "test-service"
            assert health.service_name == "test-service"
    
    @pytest.mark.asyncio
    async def test_logging_and_metrics_integration(self):
        """Test integration between logging and metrics."""
        # Reset global state for test
        import shared.metrics
        shared.metrics._metrics_collector = None
        
        with patch.dict('os.environ', {
            'SERVICE_NAME': 'integration-test',
            'METRICS_ENABLED': 'false'
        }, clear=True):
            # Setup
            configure_logging()
            initialize_metrics("integration-test", start_server=False, use_global_registry=False)
            
            logger = get_logger("test")
            metrics = get_metrics_collector()
            
            # Use logging
            logger.info("Test message", test_key="test_value")
            
            # Use metrics
            metrics.increment_message_counter("success")
            metrics.increment_error_counter("TestError")
            metrics.update_heartbeat()
            
            # Should not raise any exceptions
            assert True
    
    @pytest.mark.asyncio
    async def test_health_check_integration(self):
        """Test health check integration with mock Redis."""
        # Reset global state for test
        import shared.metrics, shared.health
        shared.metrics._metrics_collector = None
        shared.health._health_manager = None
        
        with patch.dict('os.environ', {
            'SERVICE_NAME': 'health-test',
            'METRICS_ENABLED': 'false'
        }, clear=True):
            # Setup
            configure_logging()
            initialize_metrics("health-test", start_server=False, use_global_registry=False)
            initialize_health("health-test", enable_heartbeat=False)
            
            health_manager = get_health_manager()
            
            # Add a mock Redis health check
            with patch('shared.health.redis', None):
                redis_check = RedisHealthCheck()
                health_manager.add_checker(redis_check)
            
            # Perform health check
            result = await health_manager.check_health()
            
            # Verify structure
            assert "service" in result
            assert "status" in result
            assert "timestamp" in result
            assert "checks" in result
            assert result["service"] == "health-test"
            assert "redis" in result["checks"]
    
    @pytest.mark.asyncio
    async def test_service_simulation(self):
        """Test simulating a complete service lifecycle."""
        # Reset global state for test
        import shared.metrics, shared.health
        shared.metrics._metrics_collector = None
        shared.health._health_manager = None
        
        with patch.dict('os.environ', {
            'SERVICE_NAME': 'simulated-service',
            'LOG_LEVEL': 'INFO',
            'LOG_JSON': 'false',
            'METRICS_ENABLED': 'false'
        }, clear=True):
            # Initialize observability
            configure_logging()
            initialize_metrics("simulated-service", start_server=False, use_global_registry=False)
            initialize_health("simulated-service", enable_heartbeat=False)
            
            logger = get_logger("service")
            metrics = get_metrics_collector()
            health_manager = get_health_manager()
            
            # Simulate service operations
            logger.info("Service starting up")
            
            # Simulate processing some messages
            for i in range(5):
                logger.info("Processing message", message_id=i)
                
                # Simulate work
                await asyncio.sleep(0.001)
                
                # Record metrics
                metrics.increment_message_counter("success")
                
                if i % 3 == 0:  # Simulate occasional errors
                    metrics.increment_error_counter("ProcessingError")
            
            # Perform health check
            health_result = await health_manager.check_health()
            
            # Verify service state
            assert health_result["service"] == "simulated-service"
            logger.info("Service shutdown complete")
            
            # Should complete without exceptions
            assert True
