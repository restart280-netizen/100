"""Health check endpoints for service monitoring."""
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

from app.config import get_settings

router = APIRouter(tags=["health"])


class HealthResponse(BaseModel):
    """Health check response model."""

    status: Literal["ok", "healthy", "ready", "live"]
    timestamp: datetime
    version: str
    environment: str


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """
    General health check endpoint.
    Returns the service status and metadata.
    """
    settings = get_settings()
    return HealthResponse(
        status="ok",
        timestamp=datetime.now(timezone.utc),
        version=settings.app_version,
        environment=settings.environment,
    )


@router.get("/health/ready", response_model=HealthResponse)
async def readiness_check() -> HealthResponse:
    """
    Readiness probe endpoint for Kubernetes.
    Indicates whether the service is ready to accept traffic.
    """
    settings = get_settings()
    return HealthResponse(
        status="ready",
        timestamp=datetime.now(timezone.utc),
        version=settings.app_version,
        environment=settings.environment,
    )


@router.get("/health/live", response_model=HealthResponse)
async def liveness_check() -> HealthResponse:
    """
    Liveness probe endpoint for Kubernetes.
    Indicates whether the service is alive and running.
    """
    settings = get_settings()
    return HealthResponse(
        status="live",
        timestamp=datetime.now(timezone.utc),
        version=settings.app_version,
        environment=settings.environment,
    )
