"""Chat orchestration endpoints."""
from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/chat", tags=["chat"])


class ChatRequest(BaseModel):
    """Chat request model."""

    message: str
    session_id: str | None = None


class ChatResponse(BaseModel):
    """Chat response model."""

    response: str
    session_id: str


@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest) -> ChatResponse:
    """
    Chat orchestration endpoint.
    Placeholder for future implementation.
    """
    return ChatResponse(
        response="Chat orchestration not yet implemented",
        session_id=request.session_id or "default",
    )
