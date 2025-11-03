import time
import os
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.observability import (
    setup_logging,
    setup_tracing,
    instrument_fastapi,
    get_logger,
    metrics_collector,
    slo_tracker,
    S3Exporter,
    LogEntry,
    MetricEntry
)
from app.routes import health_router, ingestion_router, bot_router, metrics_router

setup_logging(level=os.getenv("LOG_LEVEL", "INFO"))
logger = get_logger(__name__)

setup_tracing(
    service_name="observability-demo",
    service_version="1.0.0",
    otlp_endpoint=os.getenv("OTLP_ENDPOINT")
)

s3_exporter = None


def init_s3_exporter():
    global s3_exporter
    if os.getenv("S3_EXPORT_ENABLED", "true").lower() == "true":
        try:
            s3_exporter = S3Exporter(
                bucket_name=os.getenv("S3_BUCKET", "observability-data"),
                prefix=os.getenv("S3_PREFIX", "observability"),
                batch_size=int(os.getenv("S3_BATCH_SIZE", "100")),
                flush_interval=int(os.getenv("S3_FLUSH_INTERVAL", "60")),
                endpoint_url=os.getenv("S3_ENDPOINT_URL")
            )
            logger.info("S3 exporter initialized successfully")
        except Exception as e:
            logger.warning(f"Failed to initialize S3 exporter: {e}. Continuing without S3 export.")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Application starting up")
    init_s3_exporter()
    yield
    logger.info("Application shutting down")
    if s3_exporter:
        s3_exporter.shutdown()


app = FastAPI(
    title="Observability Demo API",
    description="FastAPI application with comprehensive observability",
    version="1.0.0",
    lifespan=lifespan
)

instrument_fastapi(app)


@app.middleware("http")
async def observability_middleware(request: Request, call_next):
    start_time = time.time()
    metrics_collector.increment_active_requests()
    
    try:
        response = await call_next(request)
        
        duration = time.time() - start_time
        
        success = 200 <= response.status_code < 400
        slo_tracker.record_request(success, duration)
        
        metrics_collector.record_http_request(
            method=request.method,
            endpoint=request.url.path,
            status=response.status_code,
            duration=duration
        )
        
        logger.info(
            "Request completed",
            extra={
                "method": request.method,
                "path": request.url.path,
                "status_code": response.status_code,
                "duration": duration
            }
        )
        
        if s3_exporter:
            log_entry = LogEntry(
                timestamp=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                level="INFO",
                message="Request completed",
                metadata={
                    "method": request.method,
                    "path": request.url.path,
                    "status_code": response.status_code,
                    "duration": duration
                }
            )
            s3_exporter.add_log(log_entry)
            
            metric_entry = MetricEntry(
                timestamp=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                name="http_request_duration",
                value=duration,
                labels={
                    "method": request.method,
                    "endpoint": request.url.path,
                    "status": str(response.status_code)
                },
                type="histogram"
            )
            s3_exporter.add_metric(metric_entry)
        
        return response
    
    except Exception as e:
        duration = time.time() - start_time
        slo_tracker.record_request(False, duration)
        
        logger.error(
            "Request failed",
            extra={
                "method": request.method,
                "path": request.url.path,
                "error": str(e),
                "duration": duration
            }
        )
        
        metrics_collector.record_http_request(
            method=request.method,
            endpoint=request.url.path,
            status=500,
            duration=duration
        )
        
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"}
        )
    
    finally:
        metrics_collector.decrement_active_requests()


app.include_router(health_router)
app.include_router(ingestion_router)
app.include_router(bot_router)
app.include_router(metrics_router)


@app.get("/")
async def root():
    return {
        "message": "Observability Demo API",
        "version": "1.0.0",
        "docs": "/docs",
        "metrics": "/metrics/prometheus",
        "slo": "/metrics/slo"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
