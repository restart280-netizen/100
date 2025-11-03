from fastapi import APIRouter
from app.observability import get_logger

logger = get_logger(__name__)
router = APIRouter()


@router.get("/health")
async def health_check():
    logger.info("Health check requested")
    return {"status": "healthy", "service": "observability-demo"}


@router.get("/ready")
async def readiness_check():
    logger.info("Readiness check requested")
    return {"status": "ready"}
