"""Database configuration and utilities for legal document storage."""

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional, List

from sqlalchemy import (
    create_engine,
    select,
    update,
    delete,
    JSON,
    DateTime,
    String,
    Text,
    Boolean,
    Integer,
    Float,
)
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.sql import func

from .models import LegalDocument, DocumentMetadata, License, Provenance, IngestionResult


class Base(DeclarativeBase):
    """Base class for database models."""
    pass


class LegalDocumentTable(Base):
    """Database table for legal documents."""
    __tablename__ = "legal_documents"
    
    id: Mapped[str] = mapped_column(String, primary_key=True)
    content: Mapped[str] = mapped_column(Text)
    title: Mapped[str] = mapped_column(String)
    document_type: Mapped[str] = mapped_column(String)
    jurisdiction: Mapped[str] = mapped_column(String)
    language: Mapped[str] = mapped_column(String, default="ru")
    creation_date: Mapped[Optional[DateTime]] = mapped_column(DateTime, nullable=True)
    effective_date: Mapped[Optional[DateTime]] = mapped_column(DateTime, nullable=True)
    expiration_date: Mapped[Optional[DateTime]] = mapped_column(DateTime, nullable=True)
    parties: Mapped[dict] = mapped_column(JSON, default=dict)
    tags: Mapped[dict] = mapped_column(JSON, default=dict)
    keywords: Mapped[dict] = mapped_column(JSON, default=dict)
    custom_fields: Mapped[dict] = mapped_column(JSON, default=dict)
    
    license_type: Mapped[str] = mapped_column(String)
    license_text: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    license_url: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    attribution_required: Mapped[bool] = mapped_column(Boolean, default=False)
    commercial_use_allowed: Mapped[bool] = mapped_column(Boolean, default=True)
    modifications_allowed: Mapped[bool] = mapped_column(Boolean, default=True)
    
    source_url: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    source_name: Mapped[str] = mapped_column(String)
    retrieval_date: Mapped[DateTime] = mapped_column(DateTime)
    last_modified: Mapped[Optional[DateTime]] = mapped_column(DateTime, nullable=True)
    checksum: Mapped[str] = mapped_column(String)
    format: Mapped[str] = mapped_column(String, default="text/plain")
    size_bytes: Mapped[int] = mapped_column(Integer)
    
    embedding: Mapped[Optional[list[float]]] = mapped_column(JSON, nullable=True)
    indexed_at: Mapped[Optional[DateTime]] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[DateTime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())


class DatabaseManager:
    """Database manager for legal document storage."""
    
    def __init__(self, database_url: str):
        self.engine = create_async_engine(database_url, echo=False)
        self.session_factory = async_sessionmaker(bind=self.engine, class_=AsyncSession)
    
    async def create_tables(self) -> None:
        """Create database tables."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    
    async def drop_tables(self) -> None:
        """Drop all tables."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
    
    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[AsyncSession, None]:
        """Get database session."""
        async with self.session_factory() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()
    
    async def store_document(self, document: LegalDocument) -> IngestionResult:
        """Store a legal document in the database."""
        try:
            async with self.get_session() as session:
                # Check if document already exists
                existing = await session.get(LegalDocumentTable, document.id)
                
                if existing:
                    # Update existing document
                    stmt = (
                        update(LegalDocumentTable)
                        .where(LegalDocumentTable.id == document.id)
                        .values(
                            content=document.content,
                            title=document.metadata.title,
                            document_type=document.metadata.document_type.value,
                            jurisdiction=document.metadata.jurisdiction.value,
                            language=document.metadata.language,
                            creation_date=document.metadata.creation_date,
                            effective_date=document.metadata.effective_date,
                            expiration_date=document.metadata.expiration_date,
                            parties=document.metadata.parties,
                            tags=document.metadata.tags,
                            keywords=document.metadata.keywords,
                            custom_fields=document.metadata.custom_fields,
                            license_type=document.license.license_type.value,
                            license_text=document.license.license_text,
                            license_url=document.license.license_url,
                            attribution_required=document.license.attribution_required,
                            commercial_use_allowed=document.license.commercial_use_allowed,
                            modifications_allowed=document.license.modifications_allowed,
                            source_url=document.provenance.source_url,
                            source_name=document.provenance.source_name,
                            retrieval_date=document.provenance.retrieval_date,
                            last_modified=document.provenance.last_modified,
                            checksum=document.provenance.checksum,
                            format=document.provenance.format,
                            size_bytes=document.provenance.size_bytes,
                            embedding=document.embedding,
                            indexed_at=document.indexed_at,
                        )
                    )
                    await session.execute(stmt)
                else:
                    # Insert new document
                    db_doc = LegalDocumentTable(
                        id=document.id,
                        content=document.content,
                        title=document.metadata.title,
                        document_type=document.metadata.document_type.value,
                        jurisdiction=document.metadata.jurisdiction.value,
                        language=document.metadata.language,
                        creation_date=document.metadata.creation_date,
                        effective_date=document.metadata.effective_date,
                        expiration_date=document.metadata.expiration_date,
                        parties=document.metadata.parties,
                        tags=document.metadata.tags,
                        keywords=document.metadata.keywords,
                        custom_fields=document.metadata.custom_fields,
                        license_type=document.license.license_type.value,
                        license_text=document.license.license_text,
                        license_url=document.license.license_url,
                        attribution_required=document.license.attribution_required,
                        commercial_use_allowed=document.license.commercial_use_allowed,
                        modifications_allowed=document.license.modifications_allowed,
                        source_url=document.provenance.source_url,
                        source_name=document.provenance.source_name,
                        retrieval_date=document.provenance.retrieval_date,
                        last_modified=document.provenance.last_modified,
                        checksum=document.provenance.checksum,
                        format=document.provenance.format,
                        size_bytes=document.provenance.size_bytes,
                        embedding=document.embedding,
                        indexed_at=document.indexed_at,
                    )
                    session.add(db_doc)
                
                return IngestionResult(success=True, document_id=document.id, processing_time_ms=0)
                
        except Exception as e:
            return IngestionResult(
                success=False,
                errors=[f"Database error: {str(e)}"],
                processing_time_ms=0,
            )
    
    async def get_document(self, document_id: str) -> Optional[LegalDocument]:
        """Retrieve a document by ID."""
        async with self.get_session() as session:
            result = await session.get(LegalDocumentTable, document_id)
            if not result:
                return None
            
            # Convert to LegalDocument model
            metadata = DocumentMetadata(
                title=result.title,
                document_type=result.document_type,
                jurisdiction=result.jurisdiction,
                language=result.language,
                creation_date=result.creation_date,
                effective_date=result.effective_date,
                expiration_date=result.expiration_date,
                parties=result.parties,
                tags=result.tags,
                keywords=result.keywords,
                custom_fields=result.custom_fields,
            )
            
            license_info = License(
                license_type=result.license_type,
                license_text=result.license_text,
                license_url=result.license_url,
                attribution_required=result.attribution_required,
                commercial_use_allowed=result.commercial_use_allowed,
                modifications_allowed=result.modifications_allowed,
            )
            
            provenance = Provenance(
                source_url=result.source_url,
                source_name=result.source_name,
                retrieval_date=result.retrieval_date,
                last_modified=result.last_modified,
                checksum=result.checksum,
                format=result.format,
                size_bytes=result.size_bytes,
            )
            
            return LegalDocument(
                id=result.id,
                content=result.content,
                metadata=metadata,
                license=license_info,
                provenance=provenance,
                embedding=result.embedding,
                indexed_at=result.indexed_at,
            )
    
    async def search_documents(self, query: str, limit: int = 10) -> List[LegalDocument]:
        """Simple text search in documents."""
        async with self.get_session() as session:
            stmt = (
                select(LegalDocumentTable)
                .where(
                    LegalDocumentTable.content.contains(query) |
                    LegalDocumentTable.title.contains(query) |
                    LegalDocumentTable.tags.contains([query])
                )
                .limit(limit)
            )
            result = await session.execute(stmt)
            documents = []
            
            for row in result.scalars():
                # Convert to LegalDocument model (similar to get_document)
                metadata = DocumentMetadata(
                    title=row.title,
                    document_type=row.document_type,
                    jurisdiction=row.jurisdiction,
                    language=row.language,
                    creation_date=row.creation_date,
                    effective_date=row.effective_date,
                    expiration_date=row.expiration_date,
                    parties=row.parties,
                    tags=row.tags,
                    keywords=row.keywords,
                    custom_fields=row.custom_fields,
                )
                
                license_info = License(
                    license_type=row.license_type,
                    license_text=row.license_text,
                    license_url=row.license_url,
                    attribution_required=row.attribution_required,
                    commercial_use_allowed=row.commercial_use_allowed,
                    modifications_allowed=row.modifications_allowed,
                )
                
                provenance = Provenance(
                    source_url=row.source_url,
                    source_name=row.source_name,
                    retrieval_date=row.retrieval_date,
                    last_modified=row.last_modified,
                    checksum=row.checksum,
                    format=row.format,
                    size_bytes=row.size_bytes,
                )
                
                documents.append(LegalDocument(
                    id=row.id,
                    content=row.content,
                    metadata=metadata,
                    license=license_info,
                    provenance=provenance,
                    embedding=row.embedding,
                    indexed_at=row.indexed_at,
                ))
            
            return documents
    
    async def delete_document(self, document_id: str) -> bool:
        """Delete a document by ID."""
        async with self.get_session() as session:
            stmt = delete(LegalDocumentTable).where(LegalDocumentTable.id == document_id)
            result = await session.execute(stmt)
            return result.rowcount > 0