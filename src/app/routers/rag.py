"""RAG (Retrieval-Augmented Generation) endpoints."""
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/rag", tags=["rag"])


class RAGQuery(BaseModel):
    """RAG query model."""

    query: str
    top_k: int = 5


class RAGResponse(BaseModel):
    """RAG response model."""

    answer: str
    sources: list[str]


@router.post("/query", response_model=RAGResponse)
async def rag_query(query: RAGQuery) -> RAGResponse:
    """
    RAG query endpoint.
    Placeholder for future implementation.
    """
    return RAGResponse(
        answer="RAG functionality not yet implemented",
        sources=[],
    )
