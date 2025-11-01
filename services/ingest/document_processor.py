"""Document ingestion pipeline for legal documents."""

import logging
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

from shared.models import (
    LegalDocument,
    DocumentMetadata,
    License,
    Provenance,
    DocumentType,
    Jurisdiction,
    LicenseType,
    IngestionResult,
)
from shared.utils import (
    LicenseVerifier,
    DocumentProcessor,
    calculate_checksum,
    generate_document_id,
    validate_metadata_completeness,
)
from shared.database import DatabaseManager


logger = logging.getLogger(__name__)


class LegalDocumentIngestor:
    """Main class for ingesting legal documents."""
    
    def __init__(self, database_manager: DatabaseManager):
        self.db_manager = database_manager
        self.license_verifier = LicenseVerifier()
        self.doc_processor = DocumentProcessor()
    
    async def ingest_from_file(
        self,
        file_path: Path,
        source_name: str,
        source_url: Optional[str] = None,
    ) -> IngestionResult:
        """Ingest a document from a file."""
        try:
            # Read file content
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            return await self._process_document(
                content=content,
                source_name=source_name,
                source_url=source_url,
                file_path=file_path,
            )
            
        except Exception as e:
            logger.error(f"Error ingesting file {file_path}: {str(e)}")
            return IngestionResult(
                success=False,
                errors=[f"File processing error: {str(e)}"],
                processing_time_ms=0,
            )
    
    async def ingest_from_text(
        self,
        content: str,
        source_name: str,
        source_url: Optional[str] = None,
        title: Optional[str] = None,
    ) -> IngestionResult:
        """Inest a document from text content."""
        try:
            return await self._process_document(
                content=content,
                source_name=source_name,
                source_url=source_url,
                title=title,
            )
            
        except Exception as e:
            logger.error(f"Error ingesting text content: {str(e)}")
            return IngestionResult(
                success=False,
                errors=[f"Text processing error: {str(e)}"],
                processing_time_ms=0,
            )
    
    async def _process_document(
        self,
        content: str,
        source_name: str,
        source_url: Optional[str] = None,
        file_path: Optional[Path] = None,
        title: Optional[str] = None,
    ) -> IngestionResult:
        """Process document content and store in database."""
        start_time = datetime.now()
        errors = []
        warnings = []
        
        try:
            # Extract title if not provided
            if not title:
                title = self._extract_title(content)
            
            # Detect document type
            document_type = self.doc_processor.detect_document_type(content, title)
            
            # Detect license type
            license_type = self.license_verifier.detect_license_type(content, source_name)
            
            # Extract parties
            parties = self.doc_processor.extract_parties(content)
            
            # Extract dates
            dates = self.doc_processor.extract_dates(content)
            
            # Extract keywords
            keywords = self.doc_processor.extract_keywords(content, title)
            
            # Create metadata
            metadata = DocumentMetadata(
                title=title,
                document_type=document_type,
                jurisdiction=Jurisdiction.RUSSIA,  # Default to Russian jurisdiction
                language="ru",
                creation_date=dates.get("creation_date"),
                effective_date=dates.get("effective_date"),
                expiration_date=dates.get("expiration_date"),
                parties=parties,
                keywords=keywords,
                tags=[document_type.value],  # Add document type as tag
            )
            
            # Create license information
            license_info = License(
                license_type=license_type,
                attribution_required=license_type in [LicenseType.CC_BY, LicenseType.CC_BY_SA],
                commercial_use_allowed=True,
                modifications_allowed=True,
            )
            
            # Add license URL for common licenses
            if license_type == LicenseType.CC0:
                license_info.license_url = "https://creativecommons.org/publicdomain/zero/1.0/"
            elif license_type == LicenseType.CC_BY:
                license_info.license_url = "https://creativecommons.org/licenses/by/4.0/"
            elif license_type == LicenseType.CC_BY_SA:
                license_info.license_url = "https://creativecommons.org/licenses/by-sa/4.0/"
            
            # Verify license completeness
            license_errors = self.license_verifier.verify_license_completeness(license_info)
            if license_errors:
                warnings.extend(license_errors)
            
            # Calculate checksum
            checksum = calculate_checksum(content)
            
            # Generate document ID
            doc_id = generate_document_id(title, source_name, checksum)
            
            # Create provenance
            provenance = Provenance(
                source_url=source_url,
                source_name=source_name,
                retrieval_date=datetime.now(),
                checksum=checksum,
                format="text/markdown" if file_path and file_path.suffix == ".md" else "text/plain",
                size_bytes=len(content.encode('utf-8')),
            )
            
            # Create legal document
            document = LegalDocument(
                id=doc_id,
                content=content,
                metadata=metadata,
                license=license_info,
                provenance=provenance,
            )
            
            # Store in database
            result = await self.db_manager.store_document(document)
            
            if not result.success:
                errors.extend(result.errors)
                return result
            
            # Calculate processing time
            processing_time = int((datetime.now() - start_time).total_seconds() * 1000)
            
            logger.info(f"Successfully ingested document: {doc_id}")
            
            return IngestionResult(
                success=True,
                document_id=doc_id,
                warnings=warnings,
                processing_time_ms=processing_time,
            )
            
        except Exception as e:
            logger.error(f"Error processing document: {str(e)}")
            return IngestionResult(
                success=False,
                errors=[f"Processing error: {str(e)}"],
                processing_time_ms=int((datetime.now() - start_time).total_seconds() * 1000),
            )
    
    def _extract_title(self, content: str) -> str:
        """Extract title from document content."""
        lines = content.strip().split('\n')
        
        # Look for markdown headers or first non-empty line
        for line in lines[:10]:  # Check first 10 lines
            line = line.strip()
            if line:
                # Remove markdown header markers
                if line.startswith('#'):
                    line = line.lstrip('#').strip()
                # If line is too long, truncate it
                if len(line) > 100:
                    line = line[:100] + "..."
                return line
        
        return "Без названия"  # "Untitled" in Russian
    
    async def ingest_directory(
        self,
        directory_path: Path,
        source_name: str,
        file_pattern: str = "*.md",
    ) -> List[IngestionResult]:
        """Ingest all documents from a directory."""
        results = []
        
        if not directory_path.exists():
            logger.error(f"Directory not found: {directory_path}")
            return [IngestionResult(success=False, errors=[f"Directory not found: {directory_path}"])]
        
        for file_path in directory_path.glob(file_pattern):
            if file_path.is_file():
                logger.info(f"Ingesting file: {file_path}")
                result = await self.ingest_from_file(
                    file_path=file_path,
                    source_name=source_name,
                    source_url=f"file://{file_path}",
                )
                results.append(result)
        
        return results
    
    async def validate_ingested_documents(self) -> Dict[str, Any]:
        """Validate that all ingested documents have required metadata."""
        try:
            # Get all documents (this would need to be implemented in DatabaseManager)
            documents = await self.db_manager.search_documents("", limit=1000)
            
            validation_results = {
                "total_documents": len(documents),
                "valid_documents": 0,
                "invalid_documents": 0,
                "errors": [],
                "missing_licenses": 0,
                "missing_metadata": 0,
            }
            
            for doc in documents:
                doc_errors = []
                
                # Check license information
                if not doc.license.license_type:
                    doc_errors.append("Missing license type")
                    validation_results["missing_licenses"] += 1
                
                # Check required metadata
                metadata_dict = {
                    "title": doc.metadata.title,
                    "document_type": doc.metadata.document_type,
                    "jurisdiction": doc.metadata.jurisdiction,
                    "license": doc.license.license_type,
                }
                
                metadata_errors = validate_metadata_completeness(metadata_dict)
                if metadata_errors:
                    doc_errors.extend(metadata_errors)
                    validation_results["missing_metadata"] += 1
                
                if doc_errors:
                    validation_results["invalid_documents"] += 1
                    validation_results["errors"].append({
                        "document_id": doc.id,
                        "title": doc.metadata.title,
                        "errors": doc_errors,
                    })
                else:
                    validation_results["valid_documents"] += 1
            
            return validation_results
            
        except Exception as e:
            logger.error(f"Error validating documents: {str(e)}")
            return {
                "total_documents": 0,
                "valid_documents": 0,
                "invalid_documents": 0,
                "errors": [f"Validation error: {str(e)}"],
                "missing_licenses": 0,
                "missing_metadata": 0,
            }