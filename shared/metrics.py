"""Metrics collection using Prometheus client."""

import os
import time
from typing import Dict, Any, Optional
from prometheus_client import Counter, Histogram, Gauge, Info, start_http_server, REGISTRY
from prometheus_client.core import CollectorRegistry


class MetricsCollector:
    """Centralized metrics collection for services."""
    
    def __init__(
        self,
        service_name: str = None,
        registry: CollectorRegistry = None,
        use_global_registry: bool = True
    ):
        """
        Initialize metrics collector.
        
        Args:
            service_name: Name of the service for metric labels
            registry: Custom registry (defaults to global REGISTRY)
            use_global_registry: Whether to use the global registry
        """
        self.service_name = service_name or os.getenv("SERVICE_NAME", "unknown")
        
        if registry:
            self.registry = registry
        elif use_global_registry:
            self.registry = REGISTRY
        else:
            # Create a new isolated registry for testing
            self.registry = CollectorRegistry()
        
        # Common labels for all metrics
        self.common_labels = {"service": self.service_name}
        
        # Initialize metrics
        self._setup_metrics()
    
    def _setup_metrics(self):
        """Set up all Prometheus metrics."""
        # Counters
        self.message_counter = Counter(
            "messages_processed_total",
            "Total number of messages processed",
            ["service", "status"],
            registry=self.registry
        )
        
        self.error_counter = Counter(
            "errors_total", 
            "Total number of errors",
            ["service", "error_type"],
            registry=self.registry
        )
        
        self.http_requests_total = Counter(
            "http_requests_total",
            "Total number of HTTP requests",
            ["service", "method", "endpoint", "status"],
            registry=self.registry
        )
        
        # Histograms
        self.processing_duration = Histogram(
            "processing_duration_seconds",
            "Time spent processing messages",
            ["service"],
            registry=self.registry
        )
        
        self.http_request_duration = Histogram(
            "http_request_duration_seconds",
            "Time spent handling HTTP requests",
            ["service", "method", "endpoint"],
            registry=self.registry
        )
        
        # Gauges
        self.active_connections = Gauge(
            "active_connections",
            "Number of active connections",
            ["service"],
            registry=self.registry
        )
        
        self.queue_size = Gauge(
            "queue_size",
            "Current queue size",
            ["service", "queue_name"],
            registry=self.registry
        )
        
        self.heartbeat = Gauge(
            "service_heartbeat",
            "Service heartbeat timestamp",
            ["service"],
            registry=self.registry
        )
        
        # Info
        self.service_info = Info(
            "service_info",
            "Service information",
            registry=self.registry
        )
        
        # Business metrics
        self.vacancies_total = Counter(
            "vacancies_total",
            "Total number of vacancies processed",
            ["service", "status"],
            registry=self.registry
        )
        
        self.duplicates_total = Counter(
            "duplicates_total",
            "Total number of duplicates found",
            ["service"],
            registry=self.registry
        )
        
        self.notifications_total = Counter(
            "notifications_total",
            "Total number of notifications sent",
            ["service", "status"],
            registry=self.registry
        )
        
        self.matches_total = Counter(
            "matches_total",
            "Total number of matches made",
            ["service", "status"],
            registry=self.registry
        )
        
        # Set initial service info
        self.service_info.info({
            "service": self.service_name,
            "version": os.getenv("SERVICE_VERSION", "unknown"),
            "started_at": str(int(time.time()))
        })
    
    def increment_message_counter(self, status: str = "success"):
        """Increment message processing counter."""
        self.message_counter.labels(service=self.service_name, status=status).inc()
    
    def increment_error_counter(self, error_type: str = "unknown"):
        """Increment error counter."""
        self.error_counter.labels(service=self.service_name, error_type=error_type).inc()
    
    def increment_http_requests(self, method: str, endpoint: str, status: str):
        """Increment HTTP request counter."""
        self.http_requests_total.labels(
            service=self.service_name,
            method=method,
            endpoint=endpoint,
            status=status
        ).inc()
    
    def record_processing_duration(self, duration: float):
        """Record message processing duration."""
        self.processing_duration.labels(service=self.service_name).observe(duration)
    
    def record_http_request_duration(self, duration: float, method: str, endpoint: str):
        """Record HTTP request duration."""
        self.http_request_duration.labels(
            service=self.service_name,
            method=method,
            endpoint=endpoint
        ).observe(duration)
    
    def set_active_connections(self, count: int):
        """Set active connections gauge."""
        self.active_connections.labels(service=self.service_name).set(count)
    
    def set_queue_size(self, queue_name: str, size: int):
        """Set queue size gauge."""
        self.queue_size.labels(service=self.service_name, queue_name=queue_name).set(size)
    
    def update_heartbeat(self):
        """Update heartbeat timestamp."""
        self.heartbeat.labels(service=self.service_name).set(time.time())
    
    def increment_vacancies_total(self, status: str = "processed"):
        """Increment vacancies counter."""
        self.vacancies_total.labels(service=self.service_name, status=status).inc()
    
    def increment_duplicates_total(self):
        """Increment duplicates counter."""
        self.duplicates_total.labels(service=self.service_name).inc()
    
    def increment_notifications_total(self, status: str = "sent"):
        """Increment notifications counter."""
        self.notifications_total.labels(service=self.service_name, status=status).inc()
    
    def increment_matches_total(self, status: str = "created"):
        """Increment matches counter."""
        self.matches_total.labels(service=self.service_name, status=status).inc()
    
    def start_metrics_server(self, port: int = None):
        """Start Prometheus metrics HTTP server."""
        metrics_port = port or int(os.getenv("METRICS_PORT", "8001"))
        start_http_server(metrics_port, registry=self.registry)


class MetricsContext:
    """Context manager for measuring operation duration."""
    
    def __init__(self, collector: MetricsCollector, operation_type: str = "processing"):
        """
        Initialize metrics context.
        
        Args:
            collector: MetricsCollector instance
            operation_type: Type of operation for metric naming
        """
        self.collector = collector
        self.operation_type = operation_type
        self.start_time = None
        
    def __enter__(self):
        self.start_time = time.time()
        return self
        
    def __exit__(self, exc_type, exc_val, exc_tb):
        if self.start_time:
            duration = time.time() - self.start_time
            
            if self.operation_type == "processing":
                self.collector.record_processing_duration(duration)
            elif self.operation_type == "http_request":
                # This will be handled by the HTTP middleware
                pass
            
            # If there was an exception, increment error counter
            if exc_type is not None:
                self.collector.increment_error_counter(exc_type.__name__)


# Global metrics collector instance
_metrics_collector: Optional[MetricsCollector] = None


def get_metrics_collector() -> MetricsCollector:
    """Get or create the global metrics collector."""
    global _metrics_collector
    if _metrics_collector is None:
        _metrics_collector = MetricsCollector()
    return _metrics_collector


def initialize_metrics(service_name: str = None, start_server: bool = True, use_global_registry: bool = True):
    """
    Initialize metrics for the current service.
    
    Args:
        service_name: Name of the service
        start_server: Whether to start the metrics HTTP server
        use_global_registry: Whether to use the global Prometheus registry
    """
    global _metrics_collector
    _metrics_collector = MetricsCollector(service_name, use_global_registry=use_global_registry)
    
    if start_server and os.getenv("METRICS_ENABLED", "true").lower() == "true":
        _metrics_collector.start_metrics_server()
