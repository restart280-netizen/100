from prometheus_client import Counter, Histogram, Gauge, generate_latest, CONTENT_TYPE_LATEST
from typing import Dict
import time


class MetricsCollector:
    def __init__(self):
        self.http_requests_total = Counter(
            'http_requests_total',
            'Total HTTP requests',
            ['method', 'endpoint', 'status']
        )
        
        self.http_request_duration_seconds = Histogram(
            'http_request_duration_seconds',
            'HTTP request duration in seconds',
            ['method', 'endpoint'],
            buckets=(0.005, 0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 0.75, 1.0, 2.5, 5.0, 7.5, 10.0)
        )
        
        self.ingestion_jobs_total = Counter(
            'ingestion_jobs_total',
            'Total ingestion jobs processed',
            ['status']
        )
        
        self.ingestion_job_duration_seconds = Histogram(
            'ingestion_job_duration_seconds',
            'Ingestion job duration in seconds',
            buckets=(0.1, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0, 60.0, 120.0)
        )
        
        self.bot_interactions_total = Counter(
            'bot_interactions_total',
            'Total bot interactions',
            ['interaction_type', 'status']
        )
        
        self.bot_response_duration_seconds = Histogram(
            'bot_response_duration_seconds',
            'Bot response duration in seconds',
            buckets=(0.1, 0.5, 1.0, 2.0, 5.0, 10.0)
        )
        
        self.active_requests = Gauge(
            'active_requests',
            'Number of active requests'
        )
        
        self.slo_availability = Gauge(
            'slo_availability',
            'Service availability SLO (percentage)'
        )
        
        self.slo_latency_p95 = Gauge(
            'slo_latency_p95',
            'P95 latency SLO (seconds)'
        )
        
        self.slo_latency_p99 = Gauge(
            'slo_latency_p99',
            'P99 latency SLO (seconds)'
        )
    
    def record_http_request(self, method: str, endpoint: str, status: int, duration: float):
        self.http_requests_total.labels(method=method, endpoint=endpoint, status=status).inc()
        self.http_request_duration_seconds.labels(method=method, endpoint=endpoint).observe(duration)
    
    def record_ingestion_job(self, status: str, duration: float):
        self.ingestion_jobs_total.labels(status=status).inc()
        self.ingestion_job_duration_seconds.observe(duration)
    
    def record_bot_interaction(self, interaction_type: str, status: str, duration: float):
        self.bot_interactions_total.labels(interaction_type=interaction_type, status=status).inc()
        self.bot_response_duration_seconds.observe(duration)
    
    def increment_active_requests(self):
        self.active_requests.inc()
    
    def decrement_active_requests(self):
        self.active_requests.dec()
    
    def update_slo_metrics(self, availability: float, latency_p95: float, latency_p99: float):
        self.slo_availability.set(availability)
        self.slo_latency_p95.set(latency_p95)
        self.slo_latency_p99.set(latency_p99)
    
    def get_metrics(self) -> bytes:
        return generate_latest()
    
    def get_content_type(self) -> str:
        return CONTENT_TYPE_LATEST


metrics_collector = MetricsCollector()
