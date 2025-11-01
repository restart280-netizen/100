# Legal Document Corpus System

A comprehensive system for ingesting, storing, and querying Russian legal documents with proper licensing, metadata, and provenance tracking.

## Overview

This system provides:
- **Document Ingestion**: Automated processing of Russian legal documents
- **License Verification**: Automatic detection and validation of document licenses
- **Metadata Extraction**: Rich metadata including document types, parties, dates, and keywords
- **Provenance Tracking**: Complete audit trail of document sources and modifications
- **RAG Query Interface**: REST API for document retrieval and search
- **Automated Validation**: Ensures metadata completeness and license compliance

## Quick Start

### 1. Set up the environment

```bash
# Install dependencies
poetry install

# Create environment file
cp .env.example .env
```

### 2. Ingest sample documents

```bash
# Set up database and ingest sample documents
poetry run ingest --action ingest

# Or ingest from a custom directory
poetry run ingest --action ingest --source-path /path/to/documents --source-name "my_corpus"
```

### 3. Start the API service

```bash
# Start API for RAG queries
poetry run api

# API will be available at http://localhost:8000
```

### 4. Query documents

```bash
# Search for documents
curl "http://localhost:8000/search?q=договор"

# Get document by ID
curl "http://localhost:8000/documents/{document_id}"

# Get corpus statistics
curl "http://localhost:8000/stats"
```

## Document Structure

### Sample Documents

The system includes sample Russian legal documents in `data/sample_documents/`:

1. **Contract Supply** (`contract_supply.md`)
   - Договор поставки строительных материалов
   - Contract for supply of construction materials
   - Parties: ООО "ТехноСтрой" and АО "СтройРесурс"

2. **Act Completion** (`act_completion.md`)
   - Акт выполненных работ
   - Act of completed works
   - Engineering project completion documentation

3. **Power of Attorney** (`power_of_attorney.md`)
   - Доверенность на представление интересов
   - Power of attorney for representation
   - Notarized legal authorization

4. **Government Regulation** (`government_regulation.md`)
   - Постановление Правительства РФ
   - Government regulation
   - Official government document with public domain status

## Supported Document Types

The system automatically detects and categorizes Russian legal documents:

- **CONTRACT** (`договор`, `контракт`)
- **AGREEMENT** (`соглашение`)
- **POWER_OF_ATTORNEY** (`доверенность`)
- **INVOICE** (`счет`, `инвойс`)
- **ACT** (`акт`)
- **PROTOCOL** (`протокол`)
- **STATUTE** (`устав`, `положение`)
- **REGULATION** (`регламент`, `инструкция`)
- **COURT_DECISION** (`решение суда`, `определение суда`)
- **OTHER**

## License Types

The system supports multiple license types with automatic detection:

- **PUBLIC_DOMAIN**: Общественное достояние
- **GOVERNMENT_LICENSE**: Official government documents
- **CC0**: Creative Commons Zero
- **CC_BY**: Creative Commons Attribution
- **CC_BY_SA**: Creative Commons Attribution ShareAlike
- **CUSTOM_LICENSE**: Custom legal document licenses

## Metadata Schema

Each document includes comprehensive metadata:

```python
{
    "title": "Document title",
    "document_type": "contract|agreement|act|...",
    "jurisdiction": "RU|BY|KZ|INT",
    "language": "ru",
    "creation_date": "2024-10-15T00:00:00",
    "effective_date": "2024-11-01T00:00:00",
    "expiration_date": "2025-10-31T00:00:00",
    "parties": ["ООО 'Компания'", "АО 'Партнер'"],
    "tags": ["поставка", "оборудование"],
    "keywords": ["договор", "поставки", "обязательства"],
    "custom_fields": {}
}
```

## API Endpoints

### Search Documents
```http
GET /search?q={query}&limit={limit}&document_type={type}&jurisdiction={jur}
```

### Get Document
```http
GET /documents/{document_id}
```

### List Documents
```http
GET /documents?limit={limit}&offset={offset}&document_type={type}&jurisdiction={jur}
```

### Health Check
```http
GET /health
```

### Statistics
```http
GET /stats
```

## Command Line Tools

### Ingest Service

```bash
# Setup database
poetry run ingest --action setup

# Ingest documents
poetry run ingest --action ingest --source-path data/sample_documents

# Validate corpus
poetry run ingest --action validate

# Search documents
poetry run ingest --action search --query "договор"
```

### Scripts

```bash
# Refresh corpus with new documents
python scripts/refresh_corpus.py /path/to/documents source_name

# Generate corpus statistics
python scripts/corpus_stats.py
```

## Validation Rules

The system enforces strict validation:

### Required Fields
- `title`: Document title
- `document_type`: Legal document type
- `jurisdiction`: Legal jurisdiction
- `license`: License information

### License Completeness
- Custom licenses require license text
- Attribution requirements need license URLs
- Commercial use permissions must be specified

### Metadata Quality
- Party names extracted from document content
- Dates parsed from Russian formats (DD.MM.YYYY, DD Month YYYY)
- Keywords extracted from legal terminology
- Document type automatically detected

## Testing

Run the comprehensive test suite:

```bash
# Run all tests
poetry run pytest

# Run with coverage
poetry run pytest --cov

# Run specific test modules
poetry run pytest tests/test_legal_corpus.py
poetry run pytest tests/test_metadata_completeness.py
```

### Test Coverage

- **License Verification**: Automatic license detection and validation
- **Document Processing**: Type detection, party extraction, date parsing
- **Database Operations**: CRUD operations, search functionality
- **Metadata Validation**: Completeness checks, field validation
- **Integration Tests**: End-to-end ingestion pipeline
- **API Tests**: Search, retrieval, and statistics endpoints

## Database Schema

The system uses SQLAlchemy with async support:

```sql
legal_documents (
    id VARCHAR PRIMARY KEY,
    content TEXT,
    title VARCHAR,
    document_type VARCHAR,
    jurisdiction VARCHAR,
    language VARCHAR DEFAULT 'ru',
    creation_date DATETIME,
    effective_date DATETIME,
    expiration_date DATETIME,
    parties JSON,
    tags JSON,
    keywords JSON,
    custom_fields JSON,
    license_type VARCHAR,
    license_text TEXT,
    license_url VARCHAR,
    attribution_required BOOLEAN,
    commercial_use_allowed BOOLEAN,
    modifications_allowed BOOLEAN,
    source_url VARCHAR,
    source_name VARCHAR,
    retrieval_date DATETIME,
    last_modified DATETIME,
    checksum VARCHAR,
    format VARCHAR DEFAULT 'text/plain',
    size_bytes INTEGER,
    embedding JSON,
    indexed_at DATETIME,
    created_at DATETIME,
    updated_at DATETIME
)
```

## Configuration

### Environment Variables

```env
DATABASE_URL=sqlite+aiosqlite:///./legal_corpus.db
ENVIRONMENT=development
LOG_LEVEL=INFO
```

### Database Options

- **SQLite**: Default for development
- **PostgreSQL**: Recommended for production
- **MySQL**: Supported alternative

## Performance Considerations

- **Indexing**: Full-text search on content and title
- **Pagination**: Efficient document listing with offsets
- **Caching**: In-memory document caching for frequent queries
- **Async Operations**: Non-blocking I/O for better throughput

## Security

- **Input Validation**: All inputs validated with Pydantic models
- **SQL Injection Prevention**: SQLAlchemy ORM usage
- **CORS**: Configurable cross-origin resource sharing
- **Error Handling**: Comprehensive error responses

## Extending the System

### Adding New Document Types

1. Update `DocumentType` enum in `shared/models.py`
2. Add detection patterns in `shared/utils.py`
3. Update tests accordingly

### Adding New License Types

1. Update `LicenseType` enum in `shared/models.py`
2. Add detection logic in `LicenseVerifier`
3. Update validation rules

### Custom Document Processing

1. Extend `DocumentProcessor` class
2. Add custom extraction logic
3. Update ingestion pipeline

## Troubleshooting

### Common Issues

1. **Database Connection Errors**
   - Check DATABASE_URL configuration
   - Ensure database file permissions

2. **License Detection Issues**
   - Verify document content format
   - Check source name for government documents

3. **Metadata Extraction Problems**
   - Ensure documents are in Russian
   - Check document formatting and structure

### Debug Mode

```bash
# Enable debug logging
poetry run ingest --log-level DEBUG

# Run API with debug
poetry run api --log-level DEBUG
```

## Contributing

1. Follow existing code style (Black + Ruff)
2. Add tests for new functionality
3. Update documentation
4. Ensure all tests pass before submission

## License

This project is licensed under the MIT License. See LICENSE file for details.