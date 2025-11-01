"""Health check endpoints."""

from datetime import datetime
from fastapi import APIRouter, HTTPException
from loguru import logger

from ..config import settings

router = APIRouter()


@router.get("")
async def health_check():
    """General health check endpoint."""
    logger.debug("Health check requested")
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": settings.app_version,
        "environment": settings.environment,
    }


@router.get("/ready")
async def readiness_check():
    """Readiness probe for Kubernetes."""
    logger.debug("Readiness check requested")
    return {
        "status": "ready",
        "timestamp": datetime.utcnow().isoformat(),
        "checks": {
            "database": "ok",  # Placeholder for actual DB check
            "external_apis": "ok",  # Placeholder for external API checks
        },
    }


@router.get("/live")
async def liveness_check():
    """Liveness probe for Kubernetes."""
    logger.debug("Liveness check requested")
    return {
        "status": "alive",
        "timestamp": datetime.utcnow().isoformat(),
        "uptime": "0s",  # Placeholder for actual uptime
    }