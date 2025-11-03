import time
import statistics
from collections import deque
from typing import Dict, List, Optional
from dataclasses import dataclass
from threading import Lock
from app.observability.logging import get_logger

logger = get_logger(__name__)


@dataclass
class SLOConfig:
    availability_target: float = 99.9
    latency_p95_target: float = 0.5
    latency_p99_target: float = 1.0
    window_size: int = 1000


class SLOTracker:
    def __init__(self, config: Optional[SLOConfig] = None):
        self.config = config or SLOConfig()
        self.request_outcomes = deque(maxlen=self.config.window_size)
        self.request_latencies = deque(maxlen=self.config.window_size)
        self.lock = Lock()
        
        self.total_requests = 0
        self.successful_requests = 0
        self.failed_requests = 0
    
    def record_request(self, success: bool, latency: float):
        with self.lock:
            self.request_outcomes.append(success)
            self.request_latencies.append(latency)
            self.total_requests += 1
            
            if success:
                self.successful_requests += 1
            else:
                self.failed_requests += 1
    
    def calculate_availability(self) -> float:
        with self.lock:
            if not self.request_outcomes:
                return 100.0
            
            successful = sum(1 for outcome in self.request_outcomes if outcome)
            total = len(self.request_outcomes)
            return (successful / total) * 100.0 if total > 0 else 100.0
    
    def calculate_latency_percentile(self, percentile: float) -> Optional[float]:
        with self.lock:
            if not self.request_latencies:
                return None
            
            sorted_latencies = sorted(self.request_latencies)
            index = int(len(sorted_latencies) * percentile / 100.0)
            index = min(index, len(sorted_latencies) - 1)
            return sorted_latencies[index]
    
    def calculate_slo_metrics(self) -> Dict[str, float]:
        availability = self.calculate_availability()
        latency_p95 = self.calculate_latency_percentile(95) or 0.0
        latency_p99 = self.calculate_latency_percentile(99) or 0.0
        
        metrics = {
            "availability": availability,
            "latency_p95": latency_p95,
            "latency_p99": latency_p99,
            "availability_target": self.config.availability_target,
            "latency_p95_target": self.config.latency_p95_target,
            "latency_p99_target": self.config.latency_p99_target,
            "availability_met": availability >= self.config.availability_target,
            "latency_p95_met": latency_p95 <= self.config.latency_p95_target,
            "latency_p99_met": latency_p99 <= self.config.latency_p99_target,
        }
        
        return metrics
    
    def log_slo_metrics(self):
        metrics = self.calculate_slo_metrics()
        
        logger.info(
            "SLO metrics calculated",
            extra={
                "slo_availability": metrics["availability"],
                "slo_availability_target": metrics["availability_target"],
                "slo_availability_met": metrics["availability_met"],
                "slo_latency_p95": metrics["latency_p95"],
                "slo_latency_p95_target": metrics["latency_p95_target"],
                "slo_latency_p95_met": metrics["latency_p95_met"],
                "slo_latency_p99": metrics["latency_p99"],
                "slo_latency_p99_target": metrics["latency_p99_target"],
                "slo_latency_p99_met": metrics["latency_p99_met"],
                "total_requests": self.total_requests,
                "successful_requests": self.successful_requests,
                "failed_requests": self.failed_requests
            }
        )
        
        return metrics
    
    def get_stats(self) -> Dict[str, any]:
        with self.lock:
            return {
                "total_requests": self.total_requests,
                "successful_requests": self.successful_requests,
                "failed_requests": self.failed_requests,
                "window_size": len(self.request_outcomes)
            }


slo_tracker = SLOTracker()
