"""FastAPI application entry point."""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from loguru import logger

from .config import settings
from .logging_config import setup_logging
from .routers import health, chat, rag, ingestion, metrics


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events."""
    logger.info("Starting up FastAPI application...")
    yield
    logger.info("Shutting down FastAPI application...")


def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    setup_logging()
    
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="FastAPI core service with async orchestration",
        lifespan=lifespan,
    )
    
    # Include routers
    app.include_router(health.router, prefix="/health", tags=["health"])
    app.include_router(chat.router, prefix=settings.api_v1_prefix, tags=["chat"])
    app.include_router(rag.router, prefix=settings.api_v1_prefix, tags=["rag"])
    app.include_router(ingestion.router, prefix=settings.api_v1_prefix, tags=["ingestion"])
    app.include_router(metrics.router, prefix=settings.api_v1_prefix, tags=["metrics"])
    
    logger.info("FastAPI application created successfully")
    return app


app = create_app()