"""Ingest service entrypoint for legal document corpus."""

import argparse
import asyncio
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

from shared.database import DatabaseManager
from services.ingest.document_processor import LegalDocumentIngestor


def setup_logging(log_level: str = "INFO") -> None:
    logging.basicConfig(
        level=getattr(logging, log_level.upper()),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Legal Document Ingest Service")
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
        "--database-url",
        type=str,
        default="sqlite+aiosqlite:///./legal_corpus.db",
        help="Database URL (default: sqlite+aiosqlite:///./legal_corpus.db)",
    )
    parser.add_argument(
        "--action",
        type=str,
        choices=["ingest", "validate", "setup", "search"],
        default="ingest",
        help="Action to perform (default: ingest)",
    )
    parser.add_argument(
        "--source-path",
        type=str,
        default="data/sample_documents",
        help="Path to documents directory (default: data/sample_documents)",
    )
    parser.add_argument(
        "--source-name",
        type=str,
        default="sample_corpus",
        help="Source name for documents (default: sample_corpus)",
    )
    parser.add_argument(
        "--query",
        type=str,
        help="Search query for search action",
    )
    return parser.parse_args()


async def setup_database(database_manager: DatabaseManager) -> None:
    """Set up database tables."""
    logger = logging.getLogger(__name__)
    logger.info("Setting up database tables...")
    await database_manager.create_tables()
    logger.info("Database setup completed")


async def ingest_documents(
    ingestor: LegalDocumentIngestor,
    source_path: str,
    source_name: str,
) -> None:
    """Ingest documents from source path."""
    logger = logging.getLogger(__name__)
    
    source_dir = Path(source_path)
    if not source_dir.exists():
        logger.error(f"Source directory not found: {source_path}")
        return
    
    logger.info(f"Ingesting documents from: {source_path}")
    
    results = await ingestor.ingest_directory(source_dir, source_name)
    
    successful = sum(1 for r in results if r.success)
    failed = len(results) - successful
    
    logger.info(f"Ingestion completed: {successful} successful, {failed} failed")
    
    if failed > 0:
        logger.warning("Failed ingestions:")
        for result in results:
            if not result.success:
                logger.warning(f"  - {result.errors}")


async def validate_documents(ingestor: LegalDocumentIngestor) -> None:
    """Validate ingested documents."""
    logger = logging.getLogger(__name__)
    
    logger.info("Validating ingested documents...")
    
    validation_results = await ingestor.validate_ingested_documents()
    
    logger.info(f"Validation results:")
    logger.info(f"  Total documents: {validation_results['total_documents']}")
    logger.info(f"  Valid documents: {validation_results['valid_documents']}")
    logger.info(f"  Invalid documents: {validation_results['invalid_documents']}")
    logger.info(f"  Missing licenses: {validation_results['missing_licenses']}")
    logger.info(f"  Missing metadata: {validation_results['missing_metadata']}")
    
    if validation_results['errors']:
        logger.warning("Validation errors:")
        for error in validation_results['errors'][:10]:  # Show first 10 errors
            logger.warning(f"  - {error}")


async def search_documents(
    database_manager: DatabaseManager,
    query: str,
) -> None:
    """Search documents."""
    logger = logging.getLogger(__name__)
    
    logger.info(f"Searching for: {query}")
    
    documents = await database_manager.search_documents(query, limit=10)
    
    logger.info(f"Found {len(documents)} documents:")
    
    for doc in documents:
        logger.info(f"  - {doc.metadata.title}")
        logger.info(f"    ID: {doc.id}")
        logger.info(f"    Type: {doc.metadata.document_type}")
        logger.info(f"    License: {doc.license.license_type}")
        logger.info(f"    Source: {doc.provenance.source_name}")


async def main() -> None:
    args = parse_args()
    
    env_file = Path(args.env_file)
    if env_file.exists():
        load_dotenv(env_file)
    
    setup_logging(args.log_level)
    logger = logging.getLogger(__name__)
    
    logger.info("Starting Legal Document Ingest Service...")
    logger.info(f"Environment: {os.getenv('ENVIRONMENT', 'development')}")
    logger.info(f"Action: {args.action}")
    
    # Initialize database
    database_manager = DatabaseManager(args.database_url)
    
    # Initialize ingestor
    ingestor = LegalDocumentIngestor(database_manager)
    
    try:
        if args.action == "setup":
            await setup_database(database_manager)
            
        elif args.action == "ingest":
            await setup_database(database_manager)
            await ingest_documents(ingestor, args.source_path, args.source_name)
            
        elif args.action == "validate":
            await validate_documents(ingestor)
            
        elif args.action == "search":
            if not args.query:
                logger.error("Search query required for search action")
                sys.exit(1)
            await search_documents(database_manager, args.query)
            
        logger.info("Action completed successfully")
        
    except Exception as e:
        logger.error(f"Error during execution: {str(e)}")
        sys.exit(1)


def cli_main() -> None:
    """Entry point for poetry script."""
    asyncio.run(main())


if __name__ == "__main__":
    cli_main()
