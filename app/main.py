from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Header, HTTPException
from aiogram import Bot, Dispatcher
from aiogram.types import Update
from datetime import datetime
import logging

from app.config import settings
from app.bot.handlers import register_handlers

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

bot = Bot(token=settings.bot_token)
dp = Dispatcher()

register_handlers(dp)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting FastAPI webhook service")
    yield
    await bot.session.close()
    logger.info("Shutdown complete")


app = FastAPI(title="Telegram Bot Webhook Service", lifespan=lifespan)


@app.post("/webhook")
async def webhook_handler(
    request: Request,
    x_telegram_bot_api_secret_token: str = Header(None)
):
    if x_telegram_bot_api_secret_token != settings.webhook_secret:
        logger.warning("Invalid webhook secret")
        raise HTTPException(status_code=403, detail="Invalid secret token")
    
    try:
        data = await request.json()
        logger.info(f"Received update: {data}")
        
        update = Update(**data)
        await dp.feed_update(bot=bot, update=update)
        
        return {"status": "ok"}
    except Exception as e:
        logger.error(f"Error processing update: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    """General health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": getattr(settings, 'app_version', '0.1.0'),
        "environment": getattr(settings, 'environment', 'development'),
    }


@app.get("/health/ready")
async def readiness_check():
    """Readiness probe for Kubernetes."""
    return {
        "status": "ready",
        "timestamp": datetime.utcnow().isoformat(),
        "checks": {
            "database": "ok",  # Placeholder for actual DB check
            "external_apis": "ok",  # Placeholder for external API checks
        },
    }


@app.get("/health/live")
async def liveness_check():
    """Liveness probe for Kubernetes."""
    return {
        "status": "alive",
        "timestamp": datetime.utcnow().isoformat(),
        "uptime": "0s",  # Placeholder for actual uptime
    }


# API v1 endpoints for testing
@app.post("/api/v1/chat")
async def chat_endpoint(request_data: dict):
    """Chat orchestration endpoint."""
    return {
        "response": f"Received your message: {request_data.get('message', '')}",
        "session_id": request_data.get('session_id', 'default'),
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post("/api/v1/rag/query")
async def rag_query_endpoint(request_data: dict):
    """RAG query endpoint."""
    query = request_data.get('query', '')
    top_k = request_data.get('top_k', 5)
    
    # Mock sources
    sources = [
        {
            "content": f"Mock content for query: {query}",
            "metadata": {"source": "test", "page": 1},
            "score": 0.95
        }
    ]
    
    return {
        "answer": f"Mock answer for: {query}",
        "sources": sources,
        "query_time_ms": 150.0
    }


@app.post("/api/v1/rag/ingest")
async def rag_ingest_endpoint():
    """RAG document ingestion endpoint."""
    return {"status": "ingested", "documents_count": 1}


@app.post("/api/v1/ingestion")
async def ingest_documents(request_data: dict):
    """Ingest documents endpoint."""
    documents = request_data.get('documents', [])
    return {
        "status": "completed",
        "processed_count": len(documents),
        "errors": []
    }


@app.post("/api/v1/ingestion/upload")
async def upload_file():
    """Upload and ingest file endpoint."""
    return {
        "status": "completed",
        "processed_count": 1,
        "errors": []
    }


@app.get("/api/v1/metrics")
async def get_metrics():
    """Get application metrics."""
    mock_metrics = [
        {
            "name": "http_requests_total",
            "value": 100.0,
            "timestamp": datetime.utcnow().isoformat(),
            "labels": {"method": "GET", "endpoint": "/health"}
        },
        {
            "name": "response_time_ms",
            "value": 150.5,
            "timestamp": datetime.utcnow().isoformat(),
            "labels": {"endpoint": "/api/v1/chat"}
        }
    ]
    
    return {
        "metrics": mock_metrics,
        "total_count": len(mock_metrics)
    }


@app.get("/api/v1/metrics/summary")
async def get_metrics_summary():
    """Get metrics summary."""
    return {
        "total_requests": 1000.0,
        "avg_response_time": 200.5,
        "error_rate": 0.02,
        "uptime_hours": 24.0
    }
