"""Data ingestion endpoints."""
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/ingestion", tags=["ingestion"])


class IngestionRequest(BaseModel):
    """Ingestion request model."""

    source: str
    content_type: str
    metadata: dict | None = None


class IngestionResponse(BaseModel):
    """Ingestion response model."""

    status: str
    document_id: str | None = None


@router.post("/", response_model=IngestionResponse)
async def ingest_data(request: IngestionRequest) -> IngestionResponse:
    """
    Data ingestion endpoint.
    Placeholder for future implementation.
    """
    return IngestionResponse(
        status="Ingestion functionality not yet implemented",
        document_id=None,
    )
