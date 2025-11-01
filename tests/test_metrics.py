"""Tests for shared metrics functionality."""

import pytest
import time
from unittest.mock import patch, MagicMock

from shared.metrics import MetricsCollector, MetricsContext, get_metrics_collector, initialize_metrics


class TestMetricsCollector:
    """Test MetricsCollector class."""
    
    def test_metrics_collector_initialization(self):
        """Test MetricsCollector initialization."""
        with patch.dict('os.environ', {'SERVICE_NAME': 'test-service'}, clear=True):
            collector = MetricsCollector(use_global_registry=False)
            
            assert collector.service_name == 'test-service'
            assert collector.message_counter is not None
            assert collector.error_counter is not None
            assert collector.processing_duration is not None
    
    def test_metrics_collector_with_params(self):
        """Test MetricsCollector with custom parameters."""
        collector = MetricsCollector(service_name='custom-service', use_global_registry=False)
        
        assert collector.service_name == 'custom-service'
    
    def test_increment_message_counter(self):
        """Test incrementing message counter."""
        collector = MetricsCollector(use_global_registry=False)
        
        # Should not raise an exception
        collector.increment_message_counter()
        collector.increment_message_counter("success")
        collector.increment_message_counter("error")
    
    def test_increment_error_counter(self):
        """Test incrementing error counter."""
        collector = MetricsCollector(use_global_registry=False)
        
        # Should not raise an exception
        collector.increment_error_counter()
        collector.increment_error_counter("ValueError")
    
    def test_record_processing_duration(self):
        """Test recording processing duration."""
        collector = MetricsCollector(use_global_registry=False)
        
        # Should not raise an exception
        collector.record_processing_duration(0.123)
        collector.record_processing_duration(1.5)
    
    def test_update_heartbeat(self):
        """Test updating heartbeat."""
        collector = MetricsCollector(use_global_registry=False)
        
        # Should not raise an exception
        collector.update_heartbeat()


class TestMetricsContext:
    """Test MetricsContext class."""
    
    def test_metrics_context(self):
        """Test MetricsContext context manager."""
        collector = MetricsCollector(use_global_registry=False)
        
        with MetricsContext(collector, "processing"):
            # Simulate some work
            time.sleep(0.01)
        
        # Context manager should have recorded the duration
        # (we can't easily verify this without accessing Prometheus internals)


class TestGlobalMetrics:
    """Test global metrics functions."""
    
    def test_get_metrics_collector(self):
        """Test getting global metrics collector."""
        # Reset global state for test
        import shared.metrics
        shared.metrics._metrics_collector = None
        
        with patch.dict('os.environ', {'SERVICE_NAME': 'test-service'}, clear=True):
            collector = get_metrics_collector()
            
            assert collector is not None
            assert collector.service_name == 'test-service'
    
    def test_initialize_metrics(self):
        """Test initializing global metrics."""
        # Reset global state for test
        import shared.metrics
        shared.metrics._metrics_collector = None
        
        with patch.dict('os.environ', {'METRICS_ENABLED': 'false'}, clear=True):
            # Should not raise an exception
            initialize_metrics("test-service", start_server=False, use_global_registry=False)
