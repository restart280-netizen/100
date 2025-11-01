#!/usr/bin/env python3
"""Script to refresh the legal corpus with new documents."""

import asyncio
import logging
import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from shared.database import DatabaseManager
from services.ingest.document_processor import LegalDocumentIngestor


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


async def refresh_corpus(
    database_url: str = "sqlite+aiosqlite:///./legal_corpus.db",
    source_path: str = "data/sample_documents",
    source_name: str = "refreshed_corpus",
) -> None:
    """Refresh the legal corpus with new documents."""
    logger = logging.getLogger(__name__)
    
    logger.info("Starting corpus refresh...")
    
    # Initialize database and ingestor
    database_manager = DatabaseManager(database_url)
    ingestor = LegalDocumentIngestor(database_manager)
    
    try:
        # Setup database
        await database_manager.create_tables()
        logger.info("Database tables created/updated")
        
        # Ingest documents
        source_dir = Path(source_path)
        if not source_dir.exists():
            logger.error(f"Source directory not found: {source_path}")
            return
        
        logger.info(f"Ingesting documents from: {source_path}")
        results = await ingestor.ingest_directory(source_dir, source_name)
        
        successful = sum(1 for r in results if r.success)
        failed = len(results) - successful
        
        logger.info(f"Refresh completed: {successful} successful, {failed} failed")
        
        # Validate ingested documents
        logger.info("Validating refreshed corpus...")
        validation_results = await ingestor.validate_ingested_documents()
        
        logger.info(f"Validation results:")
        logger.info(f"  Total documents: {validation_results['total_documents']}")
        logger.info(f"  Valid documents: {validation_results['valid_documents']}")
        logger.info(f"  Invalid documents: {validation_results['invalid_documents']}")
        
        if validation_results['errors']:
            logger.warning("Validation errors found:")
            for error in validation_results['errors'][:5]:
                logger.warning(f"  - {error}")
        
        logger.info("Corpus refresh completed successfully")
        
    except Exception as e:
        logger.error(f"Error during corpus refresh: {str(e)}")
        raise


async def main() -> None:
    """Main entry point."""
    setup_logging()
    logger = logging.getLogger(__name__)
    
    if len(sys.argv) > 1:
        source_path = sys.argv[1]
    else:
        source_path = "data/sample_documents"
    
    if len(sys.argv) > 2:
        source_name = sys.argv[2]
    else:
        source_name = "refreshed_corpus"
    
    logger.info(f"Refreshing corpus from: {source_path}")
    logger.info(f"Source name: {source_name}")
    
    await refresh_corpus(source_path=source_path, source_name=source_name)


if __name__ == "__main__":
    asyncio.run(main())