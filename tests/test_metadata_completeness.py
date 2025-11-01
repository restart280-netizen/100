"""Tests specifically for metadata completeness validation."""

import pytest
from datetime import datetime

from shared.models import (
    LegalDocument,
    DocumentMetadata,
    License,
    Provenance,
    DocumentType,
    Jurisdiction,
    LicenseType,
)
from shared.utils import validate_metadata_completeness
from shared.database import DatabaseManager
from services.ingest.document_processor import LegalDocumentIngestor


@pytest.mark.asyncio
class TestMetadataCompleteness:
    """Test metadata completeness requirements."""
    
    async def test_complete_metadata_validation(self):
        """Test validation of documents with complete metadata."""
        # Create test database
        db_manager = DatabaseManager("sqlite+aiosqlite:///:memory:")
        await db_manager.create_tables()
        
        # Create ingestor
        ingestor = LegalDocumentIngestor(db_manager)
        
        # Create document with complete metadata
        metadata = DocumentMetadata(
            title="Полный договор поставки",
            document_type=DocumentType.CONTRACT,
            jurisdiction=Jurisdiction.RUSSIA,
            language="ru",
            creation_date=datetime(2024, 10, 15),
            effective_date=datetime(2024, 11, 1),
            expiration_date=datetime(2025, 10, 31),
            parties=["ООО 'Поставщик'", "АО 'Покупатель'"],
            tags=["поставка", "оборудование"],
            keywords=["договор", "поставка", "обязательства"],
        )
        
        license_info = License(
            license_type=LicenseType.CUSTOM_LICENSE,
            license_text="Стандартный лицензионный текст для юридических документов",
            attribution_required=False,
            commercial_use_allowed=True,
            modifications_allowed=True,
        )
        
        provenance = Provenance(
            source_url="https://example.com/contract123",
            source_name="Юридическая база данных",
            retrieval_date=datetime.now(),
            last_modified=datetime(2024, 10, 15),
            checksum="abc123def456",
            format="text/markdown",
            size_bytes=2048,
        )
        
        document = LegalDocument(
            id="complete_doc_001",
            content="Содержание полного договора...",
            metadata=metadata,
            license=license_info,
            provenance=provenance,
        )
        
        # Store document
        result = await db_manager.store_document(document)
        assert result.success is True
        
        # Validate completeness
        validation_results = await ingestor.validate_ingested_documents()
        
        assert validation_results["total_documents"] == 1
        assert validation_results["valid_documents"] == 1
        assert validation_results["invalid_documents"] == 0
        assert validation_results["missing_licenses"] == 0
        assert validation_results["missing_metadata"] == 0
    
    async def test_incomplete_license_metadata(self):
        """Test validation of documents with incomplete license metadata."""
        # Create test database
        db_manager = DatabaseManager("sqlite+aiosqlite:///:memory:")
        await db_manager.create_tables()
        
        # Create ingestor
        ingestor = LegalDocumentIngestor(db_manager)
        
        # Create document with incomplete license
        metadata = DocumentMetadata(
            title="Договор без лицензии",
            document_type=DocumentType.CONTRACT,
            jurisdiction=Jurisdiction.RUSSIA,
        )
        
        # License with missing required fields
        license_info = License(
            license_type=LicenseType.CUSTOM_LICENSE,
            # Missing license_text which is required for custom licenses
            license_text=None,
            attribution_required=True,  # Requires attribution but no license_url
            license_url=None,
        )
        
        provenance = Provenance(
            source_name="Тестовый источник",
            retrieval_date=datetime.now(),
            checksum="incomplete_license",
            size_bytes=1024,
        )
        
        document = LegalDocument(
            id="incomplete_license_doc",
            content="Содержание договора...",
            metadata=metadata,
            license=license_info,
            provenance=provenance,
        )
        
        # Store document
        result = await db_manager.store_document(document)
        assert result.success is True
        
        # Validate completeness
        validation_results = await ingestor.validate_ingested_documents()
        
        assert validation_results["total_documents"] == 1
        # Document should be marked as invalid due to missing license text
        assert validation_results["invalid_documents"] == 1
        assert len(validation_results["errors"]) == 1
        assert any("license text" in error["errors"][0].lower() 
                  for error in validation_results["errors"])
    
    async def test_missing_required_metadata_fields(self):
        """Test validation of documents missing required metadata fields."""
        # Test metadata validation function directly
        # Missing title
        metadata = {
            "document_type": "contract",
            "jurisdiction": "RU",
            "license": "public_domain",
        }
        errors = validate_metadata_completeness(metadata)
        assert len(errors) == 1
        assert "title" in errors[0]
        
        # Missing document type
        metadata = {
            "title": "Test Document",
            "jurisdiction": "RU",
            "license": "public_domain",
        }
        errors = validate_metadata_completeness(metadata)
        assert len(errors) == 1
        assert "document_type" in errors[0]
        
        # Missing jurisdiction
        metadata = {
            "title": "Test Document",
            "document_type": "contract",
            "license": "public_domain",
        }
        errors = validate_metadata_completeness(metadata)
        assert len(errors) == 1
        assert "jurisdiction" in errors[0]
        
        # Missing license
        metadata = {
            "title": "Test Document",
            "document_type": "contract",
            "jurisdiction": "RU",
        }
        errors = validate_metadata_completeness(metadata)
        assert len(errors) == 1
        assert "license" in errors[0]
        
        # All required fields missing
        metadata = {}
        errors = validate_metadata_completeness(metadata)
        assert len(errors) == 4
    
    async def test_invalid_metadata_values(self):
        """Test validation of documents with invalid metadata values."""
        # Invalid document type
        metadata = {
            "title": "Test Document",
            "document_type": "invalid_document_type",
            "jurisdiction": "RU",
            "license": "public_domain",
        }
        errors = validate_metadata_completeness(metadata)
        assert len(errors) == 1
        assert "document type" in errors[0].lower()
        
        # Invalid jurisdiction
        metadata = {
            "title": "Test Document",
            "document_type": "contract",
            "jurisdiction": "INVALID",
            "license": "public_domain",
        }
        errors = validate_metadata_completeness(metadata)
        assert len(errors) == 1
        assert "jurisdiction" in errors[0].lower()
    
    async def test_batch_metadata_validation(self):
        """Test validation of multiple documents with varying metadata completeness."""
        # Create test database
        db_manager = DatabaseManager("sqlite+aiosqlite:///:memory:")
        await db_manager.create_tables()
        
        # Create ingestor
        ingestor = LegalDocumentIngestor(db_manager)
        
        # Create documents with different metadata completeness levels
        documents_data = [
            # Complete document
            {
                "id": "complete_doc",
                "title": "Полный документ",
                "document_type": DocumentType.CONTRACT,
                "jurisdiction": Jurisdiction.RUSSIA,
                "license_type": LicenseType.PUBLIC_DOMAIN,
                "should_be_valid": True,
            },
            # Missing title
            {
                "id": "no_title_doc",
                "title": "",
                "document_type": DocumentType.AGREEMENT,
                "jurisdiction": Jurisdiction.RUSSIA,
                "license_type": LicenseType.PUBLIC_DOMAIN,
                "should_be_valid": False,
            },
            # Missing license info
            {
                "id": "no_license_doc",
                "title": "Документ без лицензии",
                "document_type": DocumentType.ACT,
                "jurisdiction": Jurisdiction.RUSSIA,
                "license_type": None,
                "should_be_valid": False,
            },
            # Valid government document
            {
                "id": "gov_doc",
                "title": "Постановление Правительства",
                "document_type": DocumentType.REGULATION,
                "jurisdiction": Jurisdiction.RUSSIA,
                "license_type": LicenseType.GOVERNMENT_LICENSE,
                "should_be_valid": True,
            },
        ]
        
        # Store documents
        for doc_data in documents_data:
            metadata = DocumentMetadata(
                title=doc_data["title"],
                document_type=doc_data["document_type"],
                jurisdiction=doc_data["jurisdiction"],
            )
            
            license_info = License(license_type=doc_data["license_type"]) if doc_data["license_type"] else None
            
            provenance = Provenance(
                source_name="Batch test source",
                retrieval_date=datetime.now(),
                checksum=f"checksum_{doc_data['id']}",
                size_bytes=1024,
            )
            
            document = LegalDocument(
                id=doc_data["id"],
                content=f"Content for {doc_data['id']}",
                metadata=metadata,
                license=license_info,
                provenance=provenance,
            )
            
            if license_info:  # Only store if license is provided
                result = await db_manager.store_document(document)
                assert result.success is True
        
        # Validate all documents
        validation_results = await ingestor.validate_ingested_documents()
        
        # Should have 3 valid documents (complete_doc, gov_doc, and one more)
        # and 1 invalid document (no_license_doc - no_title_doc won't be stored)
        assert validation_results["total_documents"] == 3
        assert validation_results["valid_documents"] >= 2
        assert validation_results["missing_metadata"] >= 1
    
    async def test_automated_license_field_check(self):
        """Test automated check for license field presence."""
        # Create test database
        db_manager = DatabaseManager("sqlite+aiosqlite:///:memory:")
        await db_manager.create_tables()
        
        # Create ingestor
        ingestor = LegalDocumentIngestor(db_manager)
        
        # Create documents with different license scenarios
        test_cases = [
            {
                "content": "Договор поставки оборудования",
                "title": "Договор №123",
                "expected_license": LicenseType.CUSTOM_LICENSE,
                "should_have_license": True,
            },
            {
                "content": "Этот документ является общественным достоянием",
                "title": "Публичный документ",
                "expected_license": LicenseType.PUBLIC_DOMAIN,
                "should_have_license": True,
            },
            {
                "content": "Официальный документ Министерства юстиции",
                "title": "Постановление",
                "source_name": "Правительство Российской Федерации",
                "expected_license": LicenseType.GOVERNMENT_LICENSE,
                "should_have_license": True,
            },
        ]
        
        for i, test_case in enumerate(test_cases):
            result = await ingestor.ingest_from_text(
                content=test_case["content"],
                source_name=test_case.get("source_name", "test_source"),
                title=test_case["title"],
            )
            
            assert result.success is True
            assert result.document_id is not None
            
            # Retrieve and verify document
            doc = await db_manager.get_document(result.document_id)
            assert doc is not None
            assert doc.license is not None
            assert doc.license.license_type == test_case["expected_license"]
        
        # Validate all documents have license information
        validation_results = await ingestor.validate_ingested_documents()
        
        assert validation_results["total_documents"] == len(test_cases)
        assert validation_results["missing_licenses"] == 0
        
        # All documents should be valid
        assert validation_results["valid_documents"] == len(test_cases)
        assert validation_results["invalid_documents"] == 0