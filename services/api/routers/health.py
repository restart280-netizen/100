"""Health check router."""

from fastapi import APIRouter, Depends, Response
from shared.health import get_health_manager
from shared.logging import get_logger

logger = get_logger(__name__)
router = APIRouter(
    prefix="/health",
    tags=["health"],
    responses={404: {"description": "Not found"}},
)


@router.get("/")
async def health_check() -> dict:
    """Health check endpoint."""
    health_manager = get_health_manager()
    health_status = await health_manager.check_health()
    
    # Return appropriate HTTP status based on health
    status_code = 200 if health_status["status"] == "healthy" else 503
    
    return Response(
        content=str(health_status),
        status_code=status_code,
        media_type="application/json"
    )


@router.get("/services")
async def services_health() -> dict:
    """Get health status of all services."""
    health_manager = get_health_manager()
    services_status = await health_manager.get_service_health()
    return services_status
