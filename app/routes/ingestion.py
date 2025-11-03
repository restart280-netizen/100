from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, List
from app.services import ingestion_service
from app.observability import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/ingestion", tags=["ingestion"])


class IngestionRequest(BaseModel):
    job_id: str
    records: List[Dict[str, Any]]


@router.post("/jobs")
async def create_ingestion_job(request: IngestionRequest):
    try:
        logger.info(
            "Received ingestion job request",
            extra={"job_id": request.job_id, "record_count": len(request.records)}
        )
        
        result = await ingestion_service.process_job(
            job_id=request.job_id,
            data={"records": request.records}
        )
        
        return result
    
    except Exception as e:
        logger.error(
            "Failed to process ingestion job",
            extra={"job_id": request.job_id, "error": str(e)}
        )
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/jobs/{job_id}")
async def get_job_status(job_id: str):
    logger.info("Job status requested", extra={"job_id": job_id})
    return {
        "job_id": job_id,
        "status": "completed",
        "message": "Job status retrieval not fully implemented"
    }
