"""Utility functions for legal document processing and license verification."""

import hashlib
import re
from datetime import datetime
from pathlib import Path
from typing import List, Optional, Dict, Any

from .models import License, LicenseType, DocumentType, Jurisdiction


class LicenseVerifier:
    """Utility class for verifying document licenses."""
    
    # Common public domain license keywords
    PUBLIC_DOMAIN_KEYWORDS = [
        "общественное достояние",
        "public domain",
        "не является объектом авторского права",
        "срок действия авторских прав истек",
    ]
    
    # Government license keywords
    GOVERNMENT_LICENSE_KEYWORDS = [
        "официальный документ",
        "государственный орган",
        "правительство",
        "министерство",
        "федеральный закон",
        "постановление правительства",
        "указ президента",
    ]
    
    @classmethod
    def detect_license_type(cls, content: str, source_name: str = "") -> LicenseType:
        """Detect license type based on content and source."""
        content_lower = content.lower()
        source_lower = source_name.lower()
        
        # Check for government sources
        if any(keyword in source_lower for keyword in cls.GOVERNMENT_LICENSE_KEYWORDS):
            return LicenseType.GOVERNMENT_LICENSE
        
        # Check for public domain indicators
        if any(keyword in content_lower for keyword in cls.PUBLIC_DOMAIN_KEYWORDS):
            return LicenseType.PUBLIC_DOMAIN
        
        # Check for Creative Commons
        if "cc0" in content_lower or "creative commons zero" in content_lower:
            return LicenseType.CC0
        elif "cc by" in content_lower:
            return LicenseType.CC_BY
        elif "cc by-sa" in content_lower:
            return LicenseType.CC_BY_SA
        
        # Default to custom license for legal documents
        return LicenseType.CUSTOM_LICENSE
    
    @classmethod
    def verify_license_completeness(cls, license_info: License) -> List[str]:
        """Verify that license information is complete."""
        errors = []
        
        if license_info.license_type == LicenseType.CUSTOM_LICENSE:
            if not license_info.license_text:
                errors.append("Custom license requires license text")
        
        if license_info.attribution_required and not license_info.license_url:
            errors.append("Attribution required but no license URL provided")
        
        return errors


class DocumentProcessor:
    """Utility class for processing legal documents."""
    
    # Russian document type patterns
    DOCUMENT_TYPE_PATTERNS = {
        DocumentType.CONTRACT: [
            r"договор",
            r"контракт",
            r"соглашение.*о.*поставке",
            r"соглашение.*о.*оказании",
        ],
        DocumentType.AGREEMENT: [
            r"соглашение",
            r"дополнительное соглашение",
        ],
        DocumentType.POWER_OF_ATTORNEY: [
            r"доверенность",
            r"доверенност",
        ],
        DocumentType.INVOICE: [
            r"счет.*на.*оплату",
            r"инвойс",
            r"счет-фактура",
        ],
        DocumentType.ACT: [
            r"акт.*выполненных",
            r"акт.*приема-передачи",
            r"акт.*сверки",
        ],
        DocumentType.PROTOCOL: [
            r"протокол",
            r"протокол.*собрания",
            r"протокол.*совещания",
        ],
        DocumentType.STATUTE: [
            r"устав",
            r"положение",
        ],
        DocumentType.REGULATION: [
            r"регламент",
            r"инструкция",
            r"правила",
        ],
        DocumentType.COURT_DECISION: [
            r"определение.*суда",
            r"решение.*суда",
            r"постановление.*суда",
        ],
    }
    
    @classmethod
    def detect_document_type(cls, content: str, title: str = "") -> DocumentType:
        """Detect document type based on content and title."""
        content_lower = content.lower()
        title_lower = title.lower()
        text_to_analyze = f"{title_lower} {content_lower}"
        
        for doc_type, patterns in cls.DOCUMENT_TYPE_PATTERNS.items():
            for pattern in patterns:
                if re.search(pattern, text_to_analyze, re.IGNORECASE):
                    return doc_type
        
        return DocumentType.OTHER
    
    @classmethod
    def extract_parties(cls, content: str) -> List[str]:
        """Extract party names from document content."""
        parties = []
        
        # Common patterns for Russian legal entities
        patterns = [
            r"([А-Я][а-яё]+.*?(?:ООО|АО|ПАО|ЗАО|ИП|ГУП|МУП|ФГУП).*?)[,;\n]",
            r"(?:Исполнитель|Заказчик|Подрядчик):\s*([А-Я][а-яё\s]+.*?)[,;\n]",
            r"([А-ЯЁ][а-яё\s]+.*?Ltd\.|Inc\.|LLC|Corp\.)",
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            for match in matches:
                cleaned = match.strip()
                if len(cleaned) > 3 and cleaned not in parties:
                    parties.append(cleaned)
        
        return parties[:10]  # Limit to first 10 parties
    
    @classmethod
    def extract_dates(cls, content: str) -> Dict[str, Optional[datetime]]:
        """Extract dates from document content."""
        dates = {}
        
        # Russian date patterns
        date_patterns = [
            (r"(\d{2})\.(\d{2})\.(\d{4})", "%d.%m.%Y"),  # DD.MM.YYYY
            (r"(\d{4})\.(\d{2})\.(\d{2})", "%Y.%m.%d"),  # YYYY.MM.DD
            (r"(\d{1,2})\s+(января|февраля|марта|апреля|мая|июня|июля|августа|сентября|октября|ноября|декабря)\s+(\d{4})", "%d %B %Y"),
        ]
        
        # Context patterns for different date types
        context_patterns = {
            "creation_date": [
                r"дата.*составления[:\s]*(\d{2}\.\d{2}\.\d{4})",
                r"составлен.*(\d{2}\.\d{2}\.\d{4})",
                r"г\.\s*[\w\s]*?(\d{2}\.\d{2}\.\d{4})",
            ],
            "effective_date": [
                r"вступает.*в.*силу.*(\d{2}\.\d{2}\.\d{4})",
                r"действует.*с.*(\d{2}\.\d{2}\.\d{4})",
                r"начало.*действия[:\s]*(\d{2}\.\d{2}\.\d{4})",
            ],
            "expiration_date": [
                r"действует.*до.*(\d{2}\.\d{2}\.\d{4})",
                r"окончание.*действия[:\s]*(\d{2}\.\d{2}\.\d{4})",
                r"прекращает.*действие.*(\d{2}\.\d{2}\.\d{4})",
            ],
        }
        
        for date_type, patterns in context_patterns.items():
            for pattern in patterns:
                match = re.search(pattern, content, re.IGNORECASE)
                if match:
                    date_str = match.group(1)
                    for date_pattern, date_format in date_patterns:
                        try:
                            dates[date_type] = datetime.strptime(date_str, date_format)
                            break
                        except ValueError:
                            continue
                    if date_type in dates:
                        break
        
        return dates
    
    @classmethod
    def extract_keywords(cls, content: str, title: str = "") -> List[str]:
        """Extract keywords from document content."""
        keywords = set()
        
        # Common legal terms in Russian
        legal_terms = [
            "договор", "соглашение", "контракт", "сделка", "обязательства",
            "ответственность", "штраф", "неустойка", "пени", "санкции",
            "поставка", "оказание услуг", "выполнение работ", "оплата",
            "аренда", "продажа", "покупка", "лизинг", "залог", "поручительство",
            "конфиденциальность", "разрешение споров", "форс-мажор",
            "срок действия", "порядок расчетов", "права и обязанности",
        ]
        
        content_lower = content.lower()
        title_lower = title.lower()
        text_to_analyze = f"{title_lower} {content_lower}"
        
        for term in legal_terms:
            if term in text_to_analyze:
                keywords.add(term)
        
        # Extract capitalized words that might be important terms
        capitalized_words = re.findall(r"[А-ЯЁ][а-яё]{3,}", content)
        for word in capitalized_words:
            if len(word) > 4 and word.lower() not in legal_terms:
                keywords.add(word)
        
        return list(keywords)[:20]  # Limit to 20 keywords


def calculate_checksum(content: str) -> str:
    """Calculate SHA-256 checksum of document content."""
    return hashlib.sha256(content.encode('utf-8')).hexdigest()


def generate_document_id(title: str, source_name: str, checksum: str) -> str:
    """Generate unique document ID."""
    # Create a short hash from title, source, and checksum
    combined = f"{title}_{source_name}_{checksum}"
    return hashlib.sha256(combined.encode('utf-8')).hexdigest()[:16]


def validate_metadata_completeness(metadata: Dict[str, Any]) -> List[str]:
    """Validate that required metadata fields are present."""
    errors = []
    
    required_fields = ["title", "document_type", "jurisdiction", "license"]
    for field in required_fields:
        if field not in metadata or not metadata[field]:
            errors.append(f"Missing required field: {field}")
    
    # Validate document type
    if "document_type" in metadata:
        try:
            DocumentType(metadata["document_type"])
        except ValueError:
            errors.append(f"Invalid document type: {metadata['document_type']}")
    
    # Validate jurisdiction
    if "jurisdiction" in metadata:
        try:
            Jurisdiction(metadata["jurisdiction"])
        except ValueError:
            errors.append(f"Invalid jurisdiction: {metadata['jurisdiction']}")
    
    return errors