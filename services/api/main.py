"""API service for legal document RAG queries."""

import argparse
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

from shared.database import DatabaseManager


def setup_logging(log_level: str = "INFO") -> None:
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Legal Document API Service")
    parser.add_argument(
        "--env-file",
        type=str,
        default=".env",
        help="Path to environment file (default: .env)",
    )
    parser.add_argument(
        "--log-level",
        type=str,
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"],
        help="Logging level (default: INFO)",
    )
    parser.add_argument(
        "--host",
        type=str,
        default="0.0.0.0",
        help="Host to bind (default: 0.0.0.0)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8000,
        help="Port to bind (default: 8000)",
    )
    parser.add_argument(
        "--database-url",
        type=str,
        default="sqlite+aiosqlite:///./legal_corpus.db",
        help="Database URL (default: sqlite+aiosqlite:///./legal_corpus.db)",
    )
    return parser.parse_args()


# Pydantic models for API responses
class DocumentResponse(BaseModel):
    id: str
    title: str
    content: str
    document_type: str
    jurisdiction: str
    language: str
    creation_date: str | None = None
    effective_date: str | None = None
    expiration_date: str | None = None
    parties: list[str]
    tags: list[str]
    keywords: list[str]
    license_type: str
    license_url: str | None = None
    source_name: str
    source_url: str | None = None
    retrieval_date: str
    indexed_at: str | None = None


class SearchResponse(BaseModel):
    total: int
    documents: list[DocumentResponse]


class DocumentListResponse(BaseModel):
    total: int
    documents: list[DocumentResponse]


class HealthResponse(BaseModel):
    status: str
    database_connected: bool
    total_documents: int


# Create FastAPI app
app = FastAPI(
    title="Legal Document API",
    description="API for querying Russian legal documents corpus",
    version="1.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global database manager
db_manager: DatabaseManager | None = None


@app.on_event("startup")
async def startup_event():
    """Initialize database connection on startup."""
    global db_manager
    logger = logging.getLogger(__name__)
    
    database_url = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./legal_corpus.db")
    db_manager = DatabaseManager(database_url)
    
    # Test database connection
    try:
        await db_manager.create_tables()
        logger.info("Database connection established")
    except Exception as e:
        logger.error(f"Failed to connect to database: {str(e)}")
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """Clean up on shutdown."""
    logger = logging.getLogger(__name__)
    logger.info("API service shutting down")


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    if db_manager is None:
        raise HTTPException(status_code=503, detail="Database not initialized")
    
    try:
        # Test database connection with a simple query
        documents = await db_manager.search_documents("", limit=1)
        db_connected = True
        total_docs = len(documents)
    except Exception:
        db_connected = False
        total_docs = 0
    
    return HealthResponse(
        status="healthy" if db_connected else "unhealthy",
        database_connected=db_connected,
        total_documents=total_docs,
    )


@app.get("/search", response_model=SearchResponse)
async def search_documents(
    q: str = Query(..., description="Search query"),
    limit: int = Query(10, ge=1, le=100, description="Maximum number of results"),
    document_type: str | None = Query(None, description="Filter by document type"),
    jurisdiction: str | None = Query(None, description="Filter by jurisdiction"),
):
    """Search documents by query text."""
    if db_manager is None:
        raise HTTPException(status_code=503, detail="Database not available")
    
    try:
        documents = await db_manager.search_documents(q, limit=limit)
        
        # Apply filters if specified
        if document_type:
            documents = [doc for doc in documents if doc.metadata.document_type.value == document_type]
        
        if jurisdiction:
            documents = [doc for doc in documents if doc.metadata.jurisdiction.value == jurisdiction]
        
        # Convert to response format
        response_docs = []
        for doc in documents:
            response_docs.append(DocumentResponse(
                id=doc.id,
                title=doc.metadata.title,
                content=doc.content,
                document_type=doc.metadata.document_type.value,
                jurisdiction=doc.metadata.jurisdiction.value,
                language=doc.metadata.language,
                creation_date=doc.metadata.creation_date.isoformat() if doc.metadata.creation_date else None,
                effective_date=doc.metadata.effective_date.isoformat() if doc.metadata.effective_date else None,
                expiration_date=doc.metadata.expiration_date.isoformat() if doc.metadata.expiration_date else None,
                parties=doc.metadata.parties,
                tags=doc.metadata.tags,
                keywords=doc.metadata.keywords,
                license_type=doc.license.license_type.value,
                license_url=doc.license.license_url,
                source_name=doc.provenance.source_name,
                source_url=doc.provenance.source_url,
                retrieval_date=doc.provenance.retrieval_date.isoformat(),
                indexed_at=doc.indexed_at.isoformat() if doc.indexed_at else None,
            ))
        
        return SearchResponse(
            total=len(response_docs),
            documents=response_docs,
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Search error: {str(e)}")


@app.get("/documents/{document_id}", response_model=DocumentResponse)
async def get_document(document_id: str):
    """Get a specific document by ID."""
    if db_manager is None:
        raise HTTPException(status_code=503, detail="Database not available")
    
    try:
        doc = await db_manager.get_document(document_id)
        
        if doc is None:
            raise HTTPException(status_code=404, detail="Document not found")
        
        return DocumentResponse(
            id=doc.id,
            title=doc.metadata.title,
            content=doc.content,
            document_type=doc.metadata.document_type.value,
            jurisdiction=doc.metadata.jurisdiction.value,
            language=doc.metadata.language,
            creation_date=doc.metadata.creation_date.isoformat() if doc.metadata.creation_date else None,
            effective_date=doc.metadata.effective_date.isoformat() if doc.metadata.effective_date else None,
            expiration_date=doc.metadata.expiration_date.isoformat() if doc.metadata.expiration_date else None,
            parties=doc.metadata.parties,
            tags=doc.metadata.tags,
            keywords=doc.metadata.keywords,
            license_type=doc.license.license_type.value,
            license_url=doc.license.license_url,
            source_name=doc.provenance.source_name,
            source_url=doc.provenance.source_url,
            retrieval_date=doc.provenance.retrieval_date.isoformat(),
            indexed_at=doc.indexed_at.isoformat() if doc.indexed_at else None,
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error retrieving document: {str(e)}")


@app.get("/documents", response_model=DocumentListResponse)
async def list_documents(
    limit: int = Query(20, ge=1, le=100, description="Maximum number of results"),
    offset: int = Query(0, ge=0, description="Number of results to skip"),
    document_type: str | None = Query(None, description="Filter by document type"),
    jurisdiction: str | None = Query(None, description="Filter by jurisdiction"),
):
    """List all documents with optional filtering."""
    if db_manager is None:
        raise HTTPException(status_code=503, detail="Database not available")
    
    try:
        # Get all documents (simple implementation)
        all_documents = await db_manager.search_documents("", limit=1000)
        
        # Apply filters
        filtered_docs = all_documents
        if document_type:
            filtered_docs = [doc for doc in filtered_docs if doc.metadata.document_type.value == document_type]
        
        if jurisdiction:
            filtered_docs = [doc for doc in filtered_docs if doc.metadata.jurisdiction.value == jurisdiction]
        
        # Apply pagination
        total = len(filtered_docs)
        paginated_docs = filtered_docs[offset:offset + limit]
        
        # Convert to response format
        response_docs = []
        for doc in paginated_docs:
            response_docs.append(DocumentResponse(
                id=doc.id,
                title=doc.metadata.title,
                content=doc.content,
                document_type=doc.metadata.document_type.value,
                jurisdiction=doc.metadata.jurisdiction.value,
                language=doc.metadata.language,
                creation_date=doc.metadata.creation_date.isoformat() if doc.metadata.creation_date else None,
                effective_date=doc.metadata.effective_date.isoformat() if doc.metadata.effective_date else None,
                expiration_date=doc.metadata.expiration_date.isoformat() if doc.metadata.expiration_date else None,
                parties=doc.metadata.parties,
                tags=doc.metadata.tags,
                keywords=doc.metadata.keywords,
                license_type=doc.license.license_type.value,
                license_url=doc.license.license_url,
                source_name=doc.provenance.source_name,
                source_url=doc.provenance.source_url,
                retrieval_date=doc.provenance.retrieval_date.isoformat(),
                indexed_at=doc.indexed_at.isoformat() if doc.indexed_at else None,
            ))
        
        return DocumentListResponse(
            total=total,
            documents=response_docs,
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error listing documents: {str(e)}")


@app.get("/stats")
async def get_corpus_stats():
    """Get corpus statistics."""
    if db_manager is None:
        raise HTTPException(status_code=503, detail="Database not available")
    
    try:
        all_documents = await db_manager.search_documents("", limit=1000)
        
        # Calculate statistics
        total_docs = len(all_documents)
        doc_types = {}
        jurisdictions = {}
        license_types = {}
        sources = {}
        
        for doc in all_documents:
            # Document types
            doc_type = doc.metadata.document_type.value
            doc_types[doc_type] = doc_types.get(doc_type, 0) + 1
            
            # Jurisdictions
            jurisdiction = doc.metadata.jurisdiction.value
            jurisdictions[jurisdiction] = jurisdictions.get(jurisdiction, 0) + 1
            
            # License types
            license_type = doc.license.license_type.value
            license_types[license_type] = license_types.get(license_type, 0) + 1
            
            # Sources
            source = doc.provenance.source_name
            sources[source] = sources.get(source, 0) + 1
        
        return {
            "total_documents": total_docs,
            "document_types": doc_types,
            "jurisdictions": jurisdictions,
            "license_types": license_types,
            "sources": sources,
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating statistics: {str(e)}")


def main() -> None:
    args = parse_args()
    
    env_file = Path(args.env_file)
    if env_file.exists():
        load_dotenv(env_file)
    
    setup_logging(args.log_level)
    logger = logging.getLogger(__name__)
    
    # Set database URL in environment for API service
    os.environ["DATABASE_URL"] = args.database_url
    
    logger.info("Starting Legal Document API Service...")
    logger.info(f"Environment: {os.getenv('ENVIRONMENT', 'development')}")
    logger.info(f"Host: {args.host}")
    logger.info(f"Port: {args.port}")
    
    uvicorn.run(
        "services.api.main:app",
        host=args.host,
        port=args.port,
        reload=False,
        log_level=args.log_level.lower(),
    )


if __name__ == "__main__":
    main()