"""Admin API FastAPI application."""

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from shared.logging import configure_logging, get_logger
from shared.metrics import get_metrics_collector, initialize_metrics, MetricsContext
from shared.health import get_health_manager, initialize_health, RedisHealthCheck

from .core.config import settings
from .core.auth import verify_admin_token
from .core.redis import redis_client
from .models.database import init_db
from .routers import channels, filters, health, metrics


# Configure logging
configure_logging(
    level=settings.log_level,
    json_format=settings.log_json,
    service_name=settings.service_name
)
logger = get_logger(__name__)

# Initialize observability
initialize_metrics(
    settings.service_name,
    start_server=settings.metrics_enabled,
    use_global_registry=settings.metrics_enabled
)
initialize_health(settings.service_name, enable_heartbeat=True)

# Get global instances
metrics = get_metrics_collector()
health_manager = get_health_manager()

# Add Redis health check
health_manager.add_checker(RedisHealthCheck(redis_url=settings.redis_url))


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    logger.info("Starting Admin API service", version=settings.service_version)
    
    try:
        # Initialize database
        await init_db()
        logger.info("Database initialized successfully")
        
        # Connect to Redis
        await redis_client.connect()
        logger.info("Redis connected successfully")
        
        # Update metrics on startup
        metrics.update_heartbeat()
        
        # Start heartbeat task
        heartbeat_task = asyncio.create_task(heartbeat_loop())
        
        logger.info("Admin API service started successfully")
        
        yield
        
    except Exception as e:
        logger.error("Failed to start Admin API service", error=str(e))
        raise
    finally:
        # Cleanup
        if 'heartbeat_task' in locals():
            heartbeat_task.cancel()
            try:
                await heartbeat_task
            except asyncio.CancelledError:
                pass
        
        await redis_client.disconnect()
        logger.info("Admin API service shut down")


# Create FastAPI app
app = FastAPI(
    title="Admin API",
    description="Admin API for managing channels and filter templates",
    version=settings.service_version,
    lifespan=lifespan,
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=settings.cors_allow_credentials,
    allow_methods=settings.cors_allow_methods,
    allow_headers=settings.cors_allow_headers,
)


@app.middleware("http")
async def observability_middleware(request: Request, call_next):
    """Middleware to add observability to HTTP requests."""
    import time
    
    start_time = time.time()
    
    # Extract request details
    method = request.method
    path = request.url.path
    
    # Skip health checks from detailed logging
    is_health_check = path.startswith("/health")
    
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
        
        # Log request (with reduced verbosity for health checks)
        if is_health_check:
            logger.debug(
                "Health check completed",
                method=method,
                path=path,
                status_code=status_code,
                duration_ms=round(duration * 1000, 2)
            )
        else:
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


# Exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTP exceptions with consistent error response."""
    logger.warning(
        "HTTP exception occurred",
        status_code=exc.status_code,
        detail=exc.detail,
        path=request.url.path
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.status_code,
                "message": exc.detail,
                "type": "http_error"
            }
        }
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle general exceptions with consistent error response."""
    logger.error(
        "Unhandled exception occurred",
        error=str(exc),
        error_type=type(exc).__name__,
        path=request.url.path
    )
    
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": 500,
                "message": "Internal server error",
                "type": "internal_error"
            }
        }
    )


# Include routers
app.include_router(health.router)
app.include_router(channels.router, prefix=settings.api_prefix)
app.include_router(filters.router, prefix=settings.api_prefix)
app.include_router(metrics.router, prefix=f"{settings.api_prefix}/metrics", tags=["metrics"])


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "service": settings.service_name,
        "version": settings.service_version,
        "environment": settings.environment,
        "endpoints": {
            "health": "/health",
            "docs": "/docs" if settings.debug else "disabled",
            "channels": f"{settings.api_prefix}/channels",
            "filter_templates": f"{settings.api_prefix}/filters/templates",
            "metrics_summary": f"{settings.api_prefix}/metrics/summary",
            "metrics_export": f"{settings.api_prefix}/metrics/export",
            "metrics_prometheus": f"{settings.api_prefix}/metrics/prometheus"
        }
    }


@app.get(f"{settings.api_prefix}/info")
async def api_info():
    """API information endpoint."""
    return {
        "api": "admin-api",
        "version": settings.service_version,
        "environment": settings.environment,
        "debug": settings.debug,
        "features": {
            "channels_crud": True,
            "filter_templates_crud": True,
            "ingest_signaling": True,
            "authentication": True,
            "observability": True,
            "metrics_export": True,
            "csv_streaming": True,
            "prometheus_integration": settings.metrics_enabled
        }
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "services.api.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
