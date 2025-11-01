"""Data models for legal documents and metadata."""

from datetime import datetime
from enum import Enum
from typing import Optional, Dict, Any

from pydantic import BaseModel, Field


class DocumentType(str, Enum):
    """Types of legal documents."""
    CONTRACT = "contract"
    AGREEMENT = "agreement"
    POWER_OF_ATTORNEY = "power_of_attorney"
    INVOICE = "invoice"
    ACT = "act"
    PROTOCOL = "protocol"
    STATUTE = "statute"
    REGULATION = "regulation"
    COURT_DECISION = "court_decision"
    OTHER = "other"


class LicenseType(str, Enum):
    """License types for legal documents."""
    PUBLIC_DOMAIN = "public_domain"
    CC0 = "cc0"
    CC_BY = "cc_by"
    CC_BY_SA = "cc_by_sa"
    MIT = "mit"
    APACHE = "apache"
    GOVERNMENT_LICENSE = "government_license"
    CUSTOM_LICENSE = "custom_license"


class Jurisdiction(str, Enum):
    """Legal jurisdictions."""
    RUSSIA = "RU"
    BELARUS = "BY"
    KAZAKHSTAN = "KZ"
    INTERNATIONAL = "INT"


class Provenance(BaseModel):
    """Provenance information for document tracking."""
    source_url: Optional[str] = None
    source_name: str
    retrieval_date: datetime
    last_modified: Optional[datetime] = None
    checksum: str
    format: str = "text/plain"
    size_bytes: int


class License(BaseModel):
    """License information for legal documents."""
    license_type: LicenseType
    license_text: Optional[str] = None
    license_url: Optional[str] = None
    attribution_required: bool = False
    commercial_use_allowed: bool = True
    modifications_allowed: bool = True


class DocumentMetadata(BaseModel):
    """Metadata for legal documents."""
    title: str
    document_type: DocumentType
    jurisdiction: Jurisdiction
    language: str = "ru"
    creation_date: Optional[datetime] = None
    effective_date: Optional[datetime] = None
    expiration_date: Optional[datetime] = None
    parties: list[str] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    keywords: list[str] = Field(default_factory=list)
    custom_fields: Dict[str, Any] = Field(default_factory=dict)


class LegalDocument(BaseModel):
    """Complete legal document with content and metadata."""
    id: Optional[str] = None
    content: str
    metadata: DocumentMetadata
    license: License
    provenance: Provenance
    embedding: Optional[list[float]] = None  # For RAG queries
    indexed_at: Optional[datetime] = None
    
    def get_searchable_text(self) -> str:
        """Get text suitable for search indexing."""
        return f"{self.metadata.title} {self.content} {' '.join(self.metadata.tags)} {' '.join(self.metadata.keywords)}"


class IngestionResult(BaseModel):
    """Result of document ingestion process."""
    success: bool
    document_id: Optional[str] = None
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    processing_time_ms: int