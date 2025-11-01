"""Unit tests for legal corpus ingestion and validation."""

import pytest
from datetime import datetime
from pathlib import Path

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
from services.ingest.document_processor import LegalDocumentIngestor


class TestLicenseVerifier:
    """Test license verification functionality."""
    
    def test_detect_public_domain_license(self):
        """Test detection of public domain license."""
        content = "Этот документ является общественным достоянием"
        license_type = LicenseVerifier.detect_license_type(content)
        assert license_type == LicenseType.PUBLIC_DOMAIN
    
    def test_detect_government_license(self):
        """Test detection of government license."""
        content = "Официальный документ Министерства юстиции"
        source_name = "Правительство Российской Федерации"
        license_type = LicenseVerifier.detect_license_type(content, source_name)
        assert license_type == LicenseType.GOVERNMENT_LICENSE
    
    def test_detect_cc0_license(self):
        """Test detection of CC0 license."""
        content = "This document is released under CC0"
        license_type = LicenseVerifier.detect_license_type(content)
        assert license_type == LicenseType.CC0
    
    def test_detect_custom_license(self):
        """Test detection of custom license."""
        content = "Договор поставки оборудования"
        license_type = LicenseVerifier.detect_license_type(content)
        assert license_type == LicenseType.CUSTOM_LICENSE
    
    def test_verify_license_completeness(self):
        """Test license completeness verification."""
        # Valid license
        license_info = License(license_type=LicenseType.PUBLIC_DOMAIN)
        errors = LicenseVerifier.verify_license_completeness(license_info)
        assert len(errors) == 0
        
        # Custom license without text
        license_info = License(license_type=LicenseType.CUSTOM_LICENSE)
        errors = LicenseVerifier.verify_license_completeness(license_info)
        assert len(errors) == 1
        assert "license text" in errors[0].lower()


class TestDocumentProcessor:
    """Test document processing functionality."""
    
    def test_detect_contract_type(self):
        """Test detection of contract document type."""
        content = "Договор поставки строительных материалов"
        doc_type = DocumentProcessor.detect_document_type(content)
        assert doc_type == DocumentType.CONTRACT
    
    def test_detect_agreement_type(self):
        """Test detection of agreement document type."""
        content = "Соглашение о сотрудничестве"
        doc_type = DocumentProcessor.detect_document_type(content)
        assert doc_type == DocumentType.AGREEMENT
    
    def test_detect_power_of_attorney_type(self):
        """Test detection of power of attorney document type."""
        content = "Доверенность на представление интересов"
        doc_type = DocumentProcessor.detect_document_type(content)
        assert doc_type == DocumentType.POWER_OF_ATTORNEY
    
    def test_detect_act_type(self):
        """Test detection of act document type."""
        content = "Акт выполненных работ"
        doc_type = DocumentProcessor.detect_document_type(content)
        assert doc_type == DocumentType.ACT
    
    def test_extract_parties(self):
        """Test extraction of parties from document."""
        content = """
        Договор между ООО "ТехноСтрой" и АО "СтройРесурс"
        Исполнитель: Иванов И.И.
        Заказчик: Петров П.П.
        """
        parties = DocumentProcessor.extract_parties(content)
        assert len(parties) >= 2
        assert any("ТехноСтрой" in party for party in parties)
        assert any("СтройРесурс" in party for party in parties)
    
    def test_extract_dates(self):
        """Test extraction of dates from document."""
        content = """
        Договор от 15.10.2024
        Вступает в силу с 01.11.2024
        Действует до 31.12.2025
        """
        dates = DocumentProcessor.extract_dates(content)
        assert dates.get("creation_date") is not None
        assert dates.get("effective_date") is not None
        assert dates.get("expiration_date") is not None
    
    def test_extract_keywords(self):
        """Test extraction of keywords from document."""
        content = """
        Договор поставки с обязательствами по оплате
        Ответственность сторон и штрафы за нарушение
        """
        keywords = DocumentProcessor.extract_keywords(content)
        assert len(keywords) > 0
        assert "договор" in keywords
        assert "поставки" in keywords
        assert "обязательства" in keywords


class TestUtilityFunctions:
    """Test utility functions."""
    
    def test_calculate_checksum(self):
        """Test checksum calculation."""
        content = "Test document content"
        checksum1 = calculate_checksum(content)
        checksum2 = calculate_checksum(content)
        assert checksum1 == checksum2
        assert len(checksum1) == 64  # SHA-256 hex length
    
    def test_generate_document_id(self):
        """Test document ID generation."""
        title = "Test Document"
        source_name = "Test Source"
        checksum = "a" * 64
        
        doc_id1 = generate_document_id(title, source_name, checksum)
        doc_id2 = generate_document_id(title, source_name, checksum)
        
        assert doc_id1 == doc_id2
        assert len(doc_id1) == 16
        
        # Different content should generate different IDs
        doc_id3 = generate_document_id("Different Title", source_name, checksum)
        assert doc_id1 != doc_id3
    
    def test_validate_metadata_completeness(self):
        """Test metadata completeness validation."""
        # Valid metadata
        metadata = {
            "title": "Test Document",
            "document_type": "contract",
            "jurisdiction": "RU",
            "license": "public_domain",
        }
        errors = validate_metadata_completeness(metadata)
        assert len(errors) == 0
        
        # Missing required field
        metadata = {
            "title": "Test Document",
            "document_type": "contract",
            "jurisdiction": "RU",
        }
        errors = validate_metadata_completeness(metadata)
        assert len(errors) == 1
        assert "license" in errors[0]
        
        # Invalid document type
        metadata = {
            "title": "Test Document",
            "document_type": "invalid_type",
            "jurisdiction": "RU",
            "license": "public_domain",
        }
        errors = validate_metadata_completeness(metadata)
        assert len(errors) == 1
        assert "document type" in errors[0].lower()


@pytest.mark.asyncio
class TestLegalDocumentIngestor:
    """Test legal document ingestor."""
    
    async def test_ingest_from_text(self):
        """Test ingestion from text content."""
        # Create test database
        db_manager = DatabaseManager("sqlite+aiosqlite:///:memory:")
        await db_manager.create_tables()
        
        # Create ingestor
        ingestor = LegalDocumentIngestor(db_manager)
        
        # Test content
        content = """
        # Договор поставки №123
        
        г. Москва
        15 октября 2024 года
        
        ООО "ТехноСтрой" и АО "СтройРесурс" заключили договор поставки.
        """
        
        # Ingest document
        result = await ingestor.ingest_from_text(
            content=content,
            source_name="test_source",
            title="Договор поставки №123",
        )
        
        # Verify result
        assert result.success is True
        assert result.document_id is not None
        assert len(result.errors) == 0
        
        # Verify document was stored
        doc = await db_manager.get_document(result.document_id)
        assert doc is not None
        assert doc.metadata.title == "Договор поставки №123"
        assert doc.metadata.document_type == DocumentType.CONTRACT
        assert doc.metadata.jurisdiction == Jurisdiction.RUSSIA
        assert doc.provenance.source_name == "test_source"
    
    async def test_validate_ingested_documents(self):
        """Test validation of ingested documents."""
        # Create test database
        db_manager = DatabaseManager("sqlite+aiosqlite:///:memory:")
        await db_manager.create_tables()
        
        # Create ingestor
        ingestor = LegalDocumentIngestor(db_manager)
        
        # Ingest a test document
        content = "Тестовый документ"
        await ingestor.ingest_from_text(
            content=content,
            source_name="test_source",
            title="Тестовый документ",
        )
        
        # Validate documents
        validation_results = await ingestor.validate_ingested_documents()
        
        assert validation_results["total_documents"] == 1
        assert validation_results["valid_documents"] == 1
        assert validation_results["invalid_documents"] == 0
        assert validation_results["missing_licenses"] == 0
        assert validation_results["missing_metadata"] == 0


@pytest.mark.asyncio
class TestDatabaseManager:
    """Test database manager functionality."""
    
    async def test_store_and_retrieve_document(self):
        """Test storing and retrieving documents."""
        # Create test database
        db_manager = DatabaseManager("sqlite+aiosqlite:///:memory:")
        await db_manager.create_tables()
        
        # Create test document
        metadata = DocumentMetadata(
            title="Test Document",
            document_type=DocumentType.CONTRACT,
            jurisdiction=Jurisdiction.RUSSIA,
        )
        
        license_info = License(license_type=LicenseType.PUBLIC_DOMAIN)
        
        provenance = Provenance(
            source_name="test_source",
            retrieval_date=datetime.now(),
            checksum="test_checksum",
            size_bytes=100,
        )
        
        document = LegalDocument(
            id="test_id",
            content="Test content",
            metadata=metadata,
            license=license_info,
            provenance=provenance,
        )
        
        # Store document
        result = await db_manager.store_document(document)
        assert result.success is True
        assert result.document_id == "test_id"
        
        # Retrieve document
        retrieved_doc = await db_manager.get_document("test_id")
        assert retrieved_doc is not None
        assert retrieved_doc.id == "test_id"
        assert retrieved_doc.metadata.title == "Test Document"
        assert retrieved_doc.content == "Test content"
    
    async def test_search_documents(self):
        """Test document search functionality."""
        # Create test database
        db_manager = DatabaseManager("sqlite+aiosqlite:///:memory:")
        await db_manager.create_tables()
        
        # Create and store test documents
        for i in range(3):
            metadata = DocumentMetadata(
                title=f"Document {i}",
                document_type=DocumentType.CONTRACT,
                jurisdiction=Jurisdiction.RUSSIA,
            )
            
            license_info = License(license_type=LicenseType.PUBLIC_DOMAIN)
            
            provenance = Provenance(
                source_name="test_source",
                retrieval_date=datetime.now(),
                checksum=f"checksum_{i}",
                size_bytes=100,
            )
            
            document = LegalDocument(
                id=f"doc_{i}",
                content=f"Content about contracts and agreements {i}",
                metadata=metadata,
                license=license_info,
                provenance=provenance,
            )
            
            await db_manager.store_document(document)
        
        # Search for documents
        results = await db_manager.search_documents("contracts")
        assert len(results) == 3
        
        results = await db_manager.search_documents("Document 1")
        assert len(results) == 1
        assert results[0].metadata.title == "Document 1"
    
    async def test_delete_document(self):
        """Test document deletion."""
        # Create test database
        db_manager = DatabaseManager("sqlite+aiosqlite:///:memory:")
        await db_manager.create_tables()
        
        # Create and store test document
        metadata = DocumentMetadata(
            title="Test Document",
            document_type=DocumentType.CONTRACT,
            jurisdiction=Jurisdiction.RUSSIA,
        )
        
        license_info = License(license_type=LicenseType.PUBLIC_DOMAIN)
        
        provenance = Provenance(
            source_name="test_source",
            retrieval_date=datetime.now(),
            checksum="test_checksum",
            size_bytes=100,
        )
        
        document = LegalDocument(
            id="test_id",
            content="Test content",
            metadata=metadata,
            license=license_info,
            provenance=provenance,
        )
        
        await db_manager.store_document(document)
        
        # Verify document exists
        doc = await db_manager.get_document("test_id")
        assert doc is not None
        
        # Delete document
        result = await db_manager.delete_document("test_id")
        assert result is True
        
        # Verify document is gone
        doc = await db_manager.get_document("test_id")
        assert doc is None


class TestIntegration:
    """Integration tests for the complete system."""
    
    @pytest.mark.asyncio
    async def test_complete_ingestion_pipeline(self):
        """Test the complete ingestion pipeline."""
        # Create test database
        db_manager = DatabaseManager("sqlite+aiosqlite:///:memory:")
        await db_manager.create_tables()
        
        # Create ingestor
        ingestor = LegalDocumentIngestor(db_manager)
        
        # Test with a realistic Russian legal document
        content = """
        # Договор аренды №45/2024
        
        г. Санкт-Петербург
        01 ноября 2024 года
        
        ООО "Бизнес-Центр", именуемое "Арендодатель", в лице директора Смирнова И.П.,
        и ИП Петров А.В., именуемый "Арендатор", заключили настоящий договор:
        
        1. Предмет договора
        1.1. Арендодатель предоставляет Арендатору во временное пользование
        нежилое помещение площадью 100 кв.м по адресу: г. Санкт-Петербург, ул. Невский, д. 50.
        
        2. Срок аренды
        2.1. Настоящий договор заключен на срок 12 месяцев с 01.12.2024 по 30.11.2025.
        
        3. Арендная плата
        3.1. Арендная плата составляет 50 000 рублей в месяц.
        
        4. Ответственность сторон
        4.1. За просрочку арендной платы взимается пеня в размере 0.1% за каждый день просрочки.
        """
        
        # Ingest document
        result = await ingestor.ingest_from_text(
            content=content,
            source_name="integration_test",
            title="Договор аренды №45/2024",
        )
        
        # Verify ingestion
        assert result.success is True
        assert result.document_id is not None
        
        # Retrieve and verify document
        doc = await db_manager.get_document(result.document_id)
        assert doc is not None
        assert doc.metadata.document_type == DocumentType.CONTRACT
        assert doc.metadata.jurisdiction == Jurisdiction.RUSSIA
        assert len(doc.metadata.parties) >= 1
        assert doc.metadata.effective_date is not None
        assert doc.license.license_type == LicenseType.CUSTOM_LICENSE
        
        # Test search functionality
        search_results = await db_manager.search_documents("аренды")
        assert len(search_results) >= 1
        assert search_results[0].id == result.document_id
        
        # Test validation
        validation_results = await ingestor.validate_ingested_documents()
        assert validation_results["total_documents"] == 1
        assert validation_results["valid_documents"] == 1
        assert validation_results["missing_licenses"] == 0
        assert validation_results["missing_metadata"] == 0