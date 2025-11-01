"""FastAPI application entry point with comprehensive security."""
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware

from app.config import get_settings
from app.logging_config import get_logger, setup_logging
from app.routers import chat, health, ingestion, metrics, rag
from app.security import (
    secrets_manager, audit_logger, user_manager, clamav_scanner,
    create_security_rate_limit_middleware, audit_middleware
)
from app.security.auth import auth_manager, SecurityHeaders
from app.security.audit import AuditEventType


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager with security initialization."""
    logger = get_logger()
    settings = get_settings()
    
    logger.info(f"Starting {settings.app_name} v{settings.app_version}")
    logger.info(f"Environment: {settings.environment}")
    
    # Initialize security components
    try:
        if settings.enable_security:
            logger.info("Initializing security components...")
            
            # Initialize authentication
            await user_manager.initialize()
            
            # Initialize audit logging
            if settings.enable_audit_logging:
                await audit_logger.initialize()
                audit_logger.log_event(
                    timestamp=datetime.utcnow(),
                    event_type=AuditEventType.SYSTEM_STARTUP,
                    details={"version": settings.app_version, "environment": settings.environment}
                )
            
            # Initialize antivirus scanner
            if settings.enable_antivirus:
                await clamav_scanner.initialize()
            
            logger.info("Security components initialized successfully")
        else:
            logger.warning("Security features are disabled")
            
    except Exception as e:
        logger.error(f"Failed to initialize security components: {e}")
        raise
    
    yield
    
    # Cleanup
    logger.info("Shutting down application")
    if settings.enable_audit_logging:
        audit_logger.log_event(
            timestamp=datetime.utcnow(),
            event_type=AuditEventType.SYSTEM_SHUTDOWN,
            details={"version": settings.app_version}
        )


def create_app() -> FastAPI:
    """Create and configure FastAPI application with security."""
    # Setup logging first
    setup_logging()
    logger = get_logger()
    
    settings = get_settings()
    
    # Create FastAPI app
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Secure FastAPI core service with comprehensive security features",
        lifespan=lifespan,
        debug=settings.debug,
    )

    # Add security middleware
    if settings.enable_security:
        # Trusted hosts middleware
        if settings.environment == "production":
            app.add_middleware(
                TrustedHostMiddleware,
                allowed_hosts=["yourdomain.com", "*.yourdomain.com"]
            )
        
        # CORS middleware with restrictive settings
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_credentials=True,
            allow_methods=["GET", "POST", "PUT", "DELETE"],
            allow_headers=["Content-Type", "Authorization", "X-API-Key"],
        )
        
        # Rate limiting middleware
        if settings.enable_rate_limiting:
            create_security_rate_limit_middleware(app)
        
        # Audit logging middleware
        if settings.enable_audit_logging:
            app.middleware("http")(audit_middleware)
        
        # Security headers middleware
        if settings.enable_security_headers:
            @app.middleware("http")
            async def add_security_headers(request: Request, call_next):
                response = await call_next(request)
                headers = SecurityHeaders.get_security_headers()
                for header, value in headers.items():
                    response.headers[header] = value
                return response
    else:
        # Basic CORS for development without security
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    # Include routers
    app.include_router(health.router)
    app.include_router(chat.router, prefix=settings.api_v1_prefix)
    app.include_router(rag.router, prefix=settings.api_v1_prefix)
    app.include_router(ingestion.router, prefix=settings.api_v1_prefix)
    app.include_router(metrics.router, prefix=settings.api_v1_prefix)

    logger.info("Application initialized successfully with security features")
    
    return app


app = create_app()
