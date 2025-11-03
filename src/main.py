import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from src.config import settings
from src.cache import init_redis, close_redis
from src.rag import RAGEngine
from src.api.routes import router, set_rag_engine
from src.api.middleware import TimeoutMiddleware, PerformanceMiddleware

logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting application...")
    
    await init_redis()
    logger.info("Redis initialized")
    
    rag_engine = RAGEngine()
    await rag_engine.initialize()
    set_rag_engine(rag_engine)
    logger.info("RAG engine initialized")
    
    yield
    
    logger.info("Shutting down application...")
    await close_redis()
    logger.info("Redis connection closed")


app = FastAPI(
    title="Performance-Optimized RAG API",
    description="RAG API with Redis caching, SSE streaming, and Telegram integration",
    version="1.0.0",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(PerformanceMiddleware)
app.add_middleware(TimeoutMiddleware)

app.include_router(router)


@app.get("/")
async def root():
    return {
        "message": "Performance-Optimized RAG API",
        "version": "1.0.0",
        "endpoints": {
            "query": "/api/v1/query",
            "stream": "/api/v1/stream",
            "session": "/api/v1/session",
            "telegram": "/api/v1/telegram/webhook",
            "health": "/health",
            "metrics": "/metrics"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug
    )
