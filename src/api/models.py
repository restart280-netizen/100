from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=1000)
    session_id: Optional[str] = None
    use_cache: bool = True


class QueryResponse(BaseModel):
    query: str
    response: str
    documents: List[Dict[str, Any]]
    session_id: Optional[str]
    cached: bool
    latency_ms: float


class SessionCreateRequest(BaseModel):
    user_name: str = Field(..., min_length=1, max_length=100)
    metadata: Optional[Dict[str, Any]] = None


class SessionResponse(BaseModel):
    session_id: str
    user_name: str
    created_at: float
    metadata: Optional[Dict[str, Any]] = None


class TelegramWebhookRequest(BaseModel):
    message: Dict[str, Any]
    chat_id: str


class HealthResponse(BaseModel):
    status: str
    redis_connected: bool
    cache_stats: Optional[Dict[str, Any]] = None


class MetricsResponse(BaseModel):
    total_requests: int
    cache_hit_rate: float
    avg_latency_ms: float
    p95_latency_ms: float
