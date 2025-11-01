"""FastAPI service with observability features."""

import os
import time
import asyncio
from typing import Dict, Any
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from shared.logging import configure_logging, get_logger
from shared.metrics import get_metrics_collector, initialize_metrics, MetricsContext
from shared.health import get_health_manager, initialize_health, RedisHealthCheck


# Configure logging and metrics
configure_logging()
logger = get_logger(__name__)

# Initialize observability
metrics_enabled = os.getenv("METRICS_ENABLED", "true").lower() == "true"
initialize_metrics("api", start_server=metrics_enabled, use_global_registry=metrics_enabled)
initialize_health("api", enable_heartbeat=True)

# Get global instances
metrics = get_metrics_collector()
health_manager = get_health_manager()

# Add Redis health check if available
health_manager.add_checker(RedisHealthCheck())


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    logger.info("Starting API service")
    
    # Update metrics on startup
    metrics.update_heartbeat()
    
    # Start heartbeat task
    heartbeat_task = asyncio.create_task(heartbeat_loop())
    
    yield
    
    # Cleanup
    heartbeat_task.cancel()
    logger.info("Shutting down API service")


# Create FastAPI app
app = FastAPI(
    title="Observable API Service",
    description="API service with observability features",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def observability_middleware(request: Request, call_next):
    """Middleware to add observability to HTTP requests."""
    start_time = time.time()
    
    # Extract request details
    method = request.method
    path = request.url.path
    
    # Increment active connections
    metrics.set_active_connections(1)
    
    try:
        response = await call_next(request)
        
        # Calculate request duration
        duration = time.time() - start_time
        
        # Record metrics
        status_code = str(response.status_code)
        metrics.increment_http_requests(method, path, status_code)
        metrics.record_http_request_duration(duration, method, path)
        
        # Log request
        logger.info(
            "HTTP request completed",
            method=method,
            path=path,
            status_code=status_code,
            duration_ms=round(duration * 1000, 2)
        )
        
        return response
        
    except Exception as e:
        # Calculate duration for failed requests
        duration = time.time() - start_time
        
        # Record error metrics
        metrics.increment_http_requests(method, path, "500")
        metrics.record_http_request_duration(duration, method, path)
        metrics.increment_error_counter(type(e).__name__)
        
        # Log error
        logger.error(
            "HTTP request failed",
            method=method,
            path=path,
            error=str(e),
            duration_ms=round(duration * 1000, 2)
        )
        
        raise
        
    finally:
        # Decrement active connections
        metrics.set_active_connections(-1)


async def heartbeat_loop():
    """Background task to update heartbeats."""
    while True:
        try:
            metrics.update_heartbeat()
            await asyncio.sleep(30)  # Update every 30 seconds
        except asyncio.CancelledError:
            break
        except Exception as e:
            logger.error("Heartbeat update failed", error=str(e))
            await asyncio.sleep(30)


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    health_status = await health_manager.check_health()
    
    # Return appropriate HTTP status based on health
    status_code = 200 if health_status["status"] == "healthy" else 503
    
    return Response(
        content=str(health_status),
        status_code=status_code,
        media_type="application/json"
    )


@app.get("/health/services")
async def services_health():
    """Get health status of all services."""
    services_status = await health_manager.get_service_health()
    return services_status


@app.get("/metrics")
async def metrics_endpoint():
    """
    Metrics endpoint - this is handled by the Prometheus metrics server.
    This endpoint is just for documentation purposes.
    """
    return {"message": "Metrics available at /metrics on metrics port"}


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": "api",
        "message": "Observable API Service",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "services_health": "/health/services",
            "metrics": "/metrics"
        }
    }


@app.get("/api/test")
async def test_endpoint():
    """Test endpoint for demonstration."""
    with MetricsContext(metrics, "processing"):
        logger.info("Processing test request")
        
        # Simulate some work
        await asyncio.sleep(0.1)
        
        metrics.increment_message_counter("success")
        
        return {
            "message": "Test endpoint successful",
            "timestamp": time.time()
        }


@app.get("/api/error")
async def error_endpoint():
    """Error endpoint for testing error handling."""
    try:
        # Simulate an error
        raise ValueError("This is a test error")
    except ValueError as e:
        metrics.increment_error_counter("ValueError")
        logger.error("Test error occurred", error=str(e))
        raise


if __name__ == "__main__":
    import uvicorn
    
    port = int(os.getenv("API_PORT", "8000"))
    uvicorn.run(
        "services.api:app",
        host="0.0.0.0",
        port=port,
        reload=True
    )
