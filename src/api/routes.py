import time
import uuid
from typing import Dict, Any
from fastapi import APIRouter, HTTPException, Request
from src.api.models import (
    QueryRequest,
    QueryResponse,
    SessionCreateRequest,
    SessionResponse,
    TelegramWebhookRequest,
    HealthResponse,
    MetricsResponse
)
from src.cache import get_redis_cache
from src.rag import RAGEngine
from src.streaming import SSEHandler, TelegramHandler

router = APIRouter()

rag_engine: RAGEngine = None
request_metrics: Dict[str, Any] = {
    "total_requests": 0,
    "latencies": []
}


def set_rag_engine(engine: RAGEngine):
    global rag_engine
    rag_engine = engine


@router.post("/api/v1/query", response_model=QueryResponse)
async def query_rag(request: QueryRequest):
    global request_metrics
    
    if not rag_engine:
        raise HTTPException(status_code=503, detail="RAG engine not initialized")
    
    start_time = time.time()
    
    try:
        result = await rag_engine.query(
            query=request.query,
            session_id=request.session_id,
            use_cache=request.use_cache
        )
        
        request_metrics["total_requests"] += 1
        latency = (time.time() - start_time) * 1000
        request_metrics["latencies"].append(latency)
        
        if len(request_metrics["latencies"]) > 1000:
            request_metrics["latencies"] = request_metrics["latencies"][-1000:]
        
        return QueryResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/v1/stream")
async def stream_query(query: str, session_id: str = None):
    if not rag_engine:
        raise HTTPException(status_code=503, detail="RAG engine not initialized")
    
    try:
        data_generator = rag_engine.query_stream(query=query, session_id=session_id)
        return await SSEHandler.create_event_stream(data_generator)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/v1/session", response_model=SessionResponse)
async def create_session(request: SessionCreateRequest):
    cache = get_redis_cache()
    
    session_id = str(uuid.uuid4())
    session_data = {
        "user_name": request.user_name,
        "created_at": time.time(),
        "metadata": request.metadata or {}
    }
    
    await cache.set_session(session_id, session_data)
    
    return SessionResponse(session_id=session_id, **session_data)


@router.get("/api/v1/session/{session_id}")
async def get_session(session_id: str):
    cache = get_redis_cache()
    
    session_data = await cache.get_session(session_id)
    if not session_data:
        raise HTTPException(status_code=404, detail="Session not found")
    
    return {"session_id": session_id, **session_data}


@router.post("/api/v1/telegram/webhook")
async def telegram_webhook(request: TelegramWebhookRequest):
    if not rag_engine:
        raise HTTPException(status_code=503, detail="RAG engine not initialized")
    
    try:
        message_text = request.message.get("text", "")
        if not message_text:
            raise HTTPException(status_code=400, detail="No text in message")
        
        result = await rag_engine.query(
            query=message_text,
            session_id=request.chat_id,
            use_cache=True
        )
        
        telegram_handler = TelegramHandler()
        formatted_response = telegram_handler.format_response_with_metadata(
            result["response"],
            result,
            include_debug=False
        )
        
        chunks = telegram_handler.chunk_message(formatted_response)
        
        return {
            "status": "success",
            "chunks": chunks,
            "total_chunks": len(chunks),
            "cached": result["cached"],
            "latency_ms": result["latency_ms"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health", response_model=HealthResponse)
async def health_check():
    cache = get_redis_cache()
    
    try:
        stats = await cache.get_stats()
        redis_connected = True
    except Exception:
        redis_connected = False
        stats = None
    
    status = "healthy" if redis_connected else "degraded"
    
    return HealthResponse(
        status=status,
        redis_connected=redis_connected,
        cache_stats=stats
    )


@router.get("/metrics", response_model=MetricsResponse)
async def get_metrics():
    latencies = request_metrics.get("latencies", [])
    
    if not latencies:
        return MetricsResponse(
            total_requests=0,
            cache_hit_rate=0.0,
            avg_latency_ms=0.0,
            p95_latency_ms=0.0
        )
    
    cache = get_redis_cache()
    cache_stats = await cache.get_stats()
    
    sorted_latencies = sorted(latencies)
    p95_index = int(len(sorted_latencies) * 0.95)
    
    return MetricsResponse(
        total_requests=request_metrics["total_requests"],
        cache_hit_rate=cache_stats.get("hit_rate", 0.0),
        avg_latency_ms=sum(latencies) / len(latencies),
        p95_latency_ms=sorted_latencies[p95_index] if sorted_latencies else 0.0
    )
