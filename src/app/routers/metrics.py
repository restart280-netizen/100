"""Metrics and monitoring endpoints."""
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/metrics", tags=["metrics"])


class MetricsResponse(BaseModel):
    """Metrics response model."""

    total_requests: int
    active_sessions: int
    uptime_seconds: float


@router.get("/", response_model=MetricsResponse)
async def get_metrics() -> MetricsResponse:
    """
    Metrics endpoint.
    Placeholder for future implementation.
    """
    return MetricsResponse(
        total_requests=0,
        active_sessions=0,
        uptime_seconds=0.0,
    )
