from fastapi import APIRouter, Response
from app.observability import metrics_collector, slo_tracker
from app.observability import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/metrics", tags=["metrics"])


@router.get("/prometheus")
async def prometheus_metrics():
    logger.debug("Prometheus metrics requested")
    metrics_data = metrics_collector.get_metrics()
    return Response(
        content=metrics_data,
        media_type=metrics_collector.get_content_type()
    )


@router.get("/slo")
async def slo_metrics():
    logger.info("SLO metrics requested")
    metrics = slo_tracker.log_slo_metrics()
    
    metrics_collector.update_slo_metrics(
        metrics["availability"],
        metrics["latency_p95"],
        metrics["latency_p99"]
    )
    
    return metrics
