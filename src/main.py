from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from src.database import engine, get_db
from src.models import Base
from src.admin_routes import router as admin_router
from src.auth import create_access_token
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Vacancy Ingest System",
    description="End-to-end vacancy ingestion and notification system",
    version="0.1.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include admin routes
app.include_router(admin_router)


@app.get("/")
def root():
    return {"message": "Vacancy Ingest System API"}


@app.get("/health")
def health():
    return {"status": "healthy", "service": "vacancy-ingest-system"}


@app.post("/auth/token")
def login():
    """Get access token for testing"""
    access_token = create_access_token(data={"sub": "test_user"})
    return {"access_token": access_token, "token_type": "bearer"}


@app.on_event("startup")
async def startup_event():
    logger.info("Vacancy Ingest System started up")


@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Vacancy Ingest System shutting down")