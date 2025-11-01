#!/usr/bin/env python3
"""Script to generate statistics about the legal corpus."""

import asyncio
import logging
import sys
from pathlib import Path
from collections import Counter

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from shared.database import DatabaseManager
from shared.models import DocumentType, LicenseType, Jurisdiction


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


async def generate_corpus_stats(
    database_url: str = "sqlite+aiosqlite:///./legal_corpus.db",
) -> None:
    """Generate and display corpus statistics."""
    logger = logging.getLogger(__name__)
    
    logger.info("Generating corpus statistics...")
    
    # Initialize database
    database_manager = DatabaseManager(database_url)
    
    try:
        # Get all documents
        documents = await database_manager.search_documents("", limit=1000)
        
        if not documents:
            logger.info("No documents found in corpus")
            return
        
        # Basic statistics
        total_docs = len(documents)
        total_size = sum(doc.provenance.size_bytes for doc in documents)
        
        # Document types
        doc_types = Counter(doc.metadata.document_type for doc in documents)
        
        # License types
        license_types = Counter(doc.license.license_type for doc in documents)
        
        # Jurisdictions
        jurisdictions = Counter(doc.metadata.jurisdiction for doc in documents)
        
        # Sources
        sources = Counter(doc.provenance.source_name for doc in documents)
        
        # Languages
        languages = Counter(doc.metadata.language for doc in documents)
        
        # Documents with parties
        docs_with_parties = sum(1 for doc in documents if doc.metadata.parties)
        
        # Documents with dates
        docs_with_creation_date = sum(1 for doc in documents if doc.metadata.creation_date)
        docs_with_effective_date = sum(1 for doc in documents if doc.metadata.effective_date)
        
        # Display statistics
        print("\n" + "="*50)
        print("LEGAL CORPUS STATISTICS")
        print("="*50)
        
        print(f"\n📊 OVERVIEW:")
        print(f"  Total documents: {total_docs}")
        print(f"  Total size: {total_size:,} bytes ({total_size/1024/1024:.2f} MB)")
        print(f"  Average size: {total_size/total_docs:,.0f} bytes")
        
        print(f"\n📄 DOCUMENT TYPES:")
        for doc_type, count in doc_types.most_common():
            print(f"  {doc_type}: {count} ({count/total_docs*100:.1f}%)")
        
        print(f"\n📜 LICENSE TYPES:")
        for license_type, count in license_types.most_common():
            print(f"  {license_type}: {count} ({count/total_docs*100:.1f}%)")
        
        print(f"\n🌍 JURISDICTIONS:")
        for jurisdiction, count in jurisdictions.most_common():
            print(f"  {jurisdiction}: {count} ({count/total_docs*100:.1f}%)")
        
        print(f"\n📂 SOURCES:")
        for source, count in sources.most_common(10):
            print(f"  {source}: {count} ({count/total_docs*100:.1f}%)")
        
        print(f"\n🗣️ LANGUAGES:")
        for language, count in languages.most_common():
            print(f"  {language}: {count} ({count/total_docs*100:.1f}%)")
        
        print(f"\n📅 DATES:")
        print(f"  With creation date: {docs_with_creation_date} ({docs_with_creation_date/total_docs*100:.1f}%)")
        print(f"  With effective date: {docs_with_effective_date} ({docs_with_effective_date/total_docs*100:.1f}%)")
        
        print(f"\n👥 PARTIES:")
        print(f"  With parties: {docs_with_parties} ({docs_with_parties/total_docs*100:.1f}%)")
        avg_parties = sum(len(doc.metadata.parties) for doc in documents) / total_docs
        print(f"  Average parties per doc: {avg_parties:.1f}")
        
        # Recent documents
        print(f"\n📝 RECENT DOCUMENTS:")
        recent_docs = sorted(documents, key=lambda x: x.provenance.retrieval_date, reverse=True)[:5]
        for doc in recent_docs:
            print(f"  - {doc.metadata.title[:50]}...")
            print(f"    Type: {doc.metadata.document_type}, Source: {doc.provenance.source_name}")
        
        print("\n" + "="*50)
        
    except Exception as e:
        logger.error(f"Error generating statistics: {str(e)}")
        raise


async def main() -> None:
    """Main entry point."""
    setup_logging()
    
    await generate_corpus_stats()


if __name__ == "__main__":
    asyncio.run(main())