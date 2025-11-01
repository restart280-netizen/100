"""Vacancy deduplication module for detecting and handling duplicate job postings."""

import hashlib
import re
from typing import List, Dict, Optional, Set, Tuple
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from Levenshtein import distance as levenshtein_distance

from .parser import ParsedVacancy


@dataclass
class VacancySignature:
    """Signature for vacancy deduplication."""
    title_hash: str
    company_hash: str
    content_hash: str
    salary_hash: str
    location_hash: str
    combined_hash: str
    normalized_title: str
    normalized_company: str
    salary_range: Optional[Tuple[int, int]] = None
    location_tokens: Set[str] = field(default_factory=set)


@dataclass
class DuplicateMatch:
    """Information about a duplicate match."""
    vacancy_id: str
    similarity_score: float
    match_type: str  # 'exact', 'high', 'medium', 'low'
    matched_fields: List[str]
    signature_diff: Dict[str, bool] = field(default_factory=dict)


class VacancyDeduplicator:
    """Detects and handles duplicate job postings."""
    
    def __init__(self, 
                 high_similarity_threshold: float = 0.85,
                 medium_similarity_threshold: float = 0.70,
                 low_similarity_threshold: float = 0.50):
        """
        Initialize deduplicator with similarity thresholds.
        
        Args:
            high_similarity_threshold: Threshold for high similarity matches
            medium_similarity_threshold: Threshold for medium similarity matches  
            low_similarity_threshold: Threshold for low similarity matches
        """
        self.high_threshold = high_similarity_threshold
        self.medium_threshold = medium_similarity_threshold
        self.low_threshold = low_similarity_threshold
        
        # Store signatures of processed vacancies
        self.signatures: Dict[str, VacancySignature] = {}
        
        # Common stop words for text normalization
        self.stop_words = {
            'the', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for', 'of',
            'with', 'by', 'is', 'are', 'was', 'were', 'be', 'been', 'have',
            'has', 'had', 'do', 'does', 'did', 'will', 'would', 'could',
            'should', 'may', 'might', 'can', 'must', 'shall', 'a', 'an',
            'this', 'that', 'these', 'those', 'job', 'position', 'role',
            'opportunity', 'opening', 'vacancy', 'career', 'work', 'employment'
        }
        
        # Company name variations to normalize
        self.company_variations = {
            'inc': ['inc.', 'incorporated'],
            'llc': ['llc.', 'limited liability company'],
            'corp': ['corp.', 'corporation'],
            'ltd': ['ltd.', 'limited'],
            'co': ['co.', 'company'],
            'tech': ['technology', 'technologies'],
            'sys': ['systems', 'system'],
            'sol': ['solutions', 'solution']
        }
        
        # Location normalization
        self.location_variations = {
            'remote': ['remote', 'work from home', 'wfh', 'telecommute'],
            'hybrid': ['hybrid', 'flexible', 'partially remote'],
            'onsite': ['onsite', 'on-site', 'office', 'in-office']
        }
    
    def create_signature(self, vacancy: ParsedVacancy, external_id: str) -> VacancySignature:
        """
        Create a signature for a vacancy for deduplication.
        
        Args:
            vacancy: Parsed vacancy data
            external_id: External ID of the vacancy
            
        Returns:
            VacancySignature for the vacancy
        """
        # Normalize title
        normalized_title = self._normalize_text(vacancy.title, remove_stop_words=True)
        title_hash = self._create_hash(normalized_title)
        
        # Normalize company
        normalized_company = self._normalize_company(vacancy.company or "")
        company_hash = self._create_hash(normalized_company)
        
        # Create content hash from title + description
        content_text = f"{vacancy.title} {vacancy.description or ''}"
        normalized_content = self._normalize_text(content_text, remove_stop_words=True)
        content_hash = self._create_hash(normalized_content)
        
        # Create salary hash
        salary_range = None
        if vacancy.salary_min and vacancy.salary_max:
            salary_range = (vacancy.salary_min, vacancy.salary_max)
        salary_text = f"{vacancy.salary_min}-{vacancy.salary_max}-{vacancy.salary_currency}"
        salary_hash = self._create_hash(salary_text)
        
        # Create location hash
        normalized_location = self._normalize_location(vacancy.location or "")
        location_hash = self._create_hash(normalized_location)
        location_tokens = set(normalized_location.split())
        
        # Combined hash
        combined_text = f"{normalized_title} {normalized_company} {normalized_content}"
        combined_hash = self._create_hash(combined_text)
        
        signature = VacancySignature(
            title_hash=title_hash,
            company_hash=company_hash,
            content_hash=content_hash,
            salary_hash=salary_hash,
            location_hash=location_hash,
            combined_hash=combined_hash,
            normalized_title=normalized_title,
            normalized_company=normalized_company,
            salary_range=salary_range,
            location_tokens=location_tokens
        )
        
        # Store signature
        self.signatures[external_id] = signature
        
        return signature
    
    def find_duplicates(self, vacancy: ParsedVacancy, external_id: str) -> List[DuplicateMatch]:
        """
        Find duplicates for a vacancy among processed signatures.
        
        Args:
            vacancy: New vacancy to check for duplicates
            external_id: External ID of the new vacancy
            
        Returns:
            List of duplicate matches
        """
        if not self.signatures:
            return []
        
        # Create signature for new vacancy
        new_signature = self.create_signature(vacancy, external_id)
        
        duplicates = []
        
        for existing_id, existing_signature in self.signatures.items():
            if existing_id == external_id:
                continue  # Skip self
            
            # Calculate similarity scores
            similarity_info = self._calculate_similarity(new_signature, existing_signature)
            
            # Determine if it's a duplicate based on thresholds
            if similarity_info['overall_score'] >= self.low_threshold:
                match_type = self._determine_match_type(similarity_info['overall_score'])
                
                duplicate_match = DuplicateMatch(
                    vacancy_id=existing_id,
                    similarity_score=similarity_info['overall_score'],
                    match_type=match_type,
                    matched_fields=similarity_info['matched_fields'],
                    signature_diff=similarity_info['field_diffs']
                )
                
                duplicates.append(duplicate_match)
        
        # Sort by similarity score (highest first)
        duplicates.sort(key=lambda x: x.similarity_score, reverse=True)
        
        return duplicates
    
    def is_duplicate(self, vacancy: ParsedVacancy, external_id: str) -> bool:
        """
        Check if a vacancy is a duplicate.
        
        Args:
            vacancy: Vacancy to check
            external_id: External ID of the vacancy
            
        Returns:
            True if duplicate is found above medium threshold
        """
        duplicates = self.find_duplicates(vacancy, external_id)
        return any(dup.similarity_score >= self.medium_threshold for dup in duplicates)
    
    def get_best_duplicate_match(self, vacancy: ParsedVacancy, external_id: str) -> Optional[DuplicateMatch]:
        """
        Get the best duplicate match for a vacancy.
        
        Args:
            vacancy: Vacancy to check
            external_id: External ID of the vacancy
            
        Returns:
            Best duplicate match or None
        """
        duplicates = self.find_duplicates(vacancy, external_id)
        return duplicates[0] if duplicates else None
    
    def _calculate_similarity(self, sig1: VacancySignature, sig2: VacancySignature) -> Dict:
        """Calculate similarity between two signatures."""
        scores = {}
        matched_fields = []
        
        # Title similarity (most important)
        title_sim = self._text_similarity(sig1.normalized_title, sig2.normalized_title)
        scores['title'] = title_sim
        if title_sim > 0.7:
            matched_fields.append('title')
        
        # Company similarity
        company_sim = self._text_similarity(sig1.normalized_company, sig2.normalized_company)
        scores['company'] = company_sim
        if company_sim > 0.8:
            matched_fields.append('company')
        
        # Content similarity
        content_sim = self._text_similarity(sig1.content_hash, sig2.content_hash, use_hash=True)
        scores['content'] = content_sim
        if content_sim > 0.6:
            matched_fields.append('content')
        
        # Salary similarity
        salary_sim = self._salary_similarity(sig1.salary_range, sig2.salary_range)
        scores['salary'] = salary_sim
        if salary_sim > 0.8:
            matched_fields.append('salary')
        
        # Location similarity
        location_sim = self._location_similarity(sig1.location_tokens, sig2.location_tokens)
        scores['location'] = location_sim
        if location_sim > 0.6:
            matched_fields.append('location')
        
        # Weighted overall score
        weights = {
            'title': 0.3,
            'company': 0.2,
            'content': 0.25,
            'salary': 0.15,
            'location': 0.1
        }
        
        overall_score = sum(scores[field] * weight for field, weight in weights.items())
        
        # Field differences
        field_diffs = {
            'title': sig1.title_hash == sig2.title_hash,
            'company': sig1.company_hash == sig2.company_hash,
            'content': sig1.content_hash == sig2.content_hash,
            'salary': sig1.salary_hash == sig2.salary_hash,
            'location': sig1.location_hash == sig2.location_hash
        }
        
        return {
            'overall_score': overall_score,
            'field_scores': scores,
            'matched_fields': matched_fields,
            'field_diffs': field_diffs
        }
    
    def _text_similarity(self, text1: str, text2: str, use_hash: bool = False) -> float:
        """Calculate similarity between two texts."""
        if use_hash:
            # For hash comparison, use exact match
            return 1.0 if text1 == text2 else 0.0
        
        if not text1 or not text2:
            return 0.0
        
        # Use multiple similarity measures
        # 1. Sequence matcher (good for word order)
        seq_sim = SequenceMatcher(None, text1, text2).ratio()
        
        # 2. Levenshtein distance (good for character-level differences)
        max_len = max(len(text1), len(text2))
        lev_sim = 1 - (levenshtein_distance(text1, text2) / max_len) if max_len > 0 else 1.0
        
        # 3. Jaccard similarity on word sets
        words1 = set(text1.split())
        words2 = set(text2.split())
        intersection = words1.intersection(words2)
        union = words1.union(words2)
        jaccard_sim = len(intersection) / len(union) if union else 0.0
        
        # Weighted average
        return (seq_sim * 0.4 + lev_sim * 0.3 + jaccard_sim * 0.3)
    
    def _salary_similarity(self, range1: Optional[Tuple[int, int]], 
                          range2: Optional[Tuple[int, int]]) -> float:
        """Calculate similarity between salary ranges."""
        if not range1 or not range2:
            return 1.0 if range1 == range2 else 0.0
        
        # Check for overlap
        min1, max1 = range1
        min2, max2 = range2
        
        # Calculate overlap percentage
        overlap_start = max(min1, min2)
        overlap_end = min(max1, max2)
        
        if overlap_start <= overlap_end:
            # There is overlap
            overlap_length = overlap_end - overlap_start
            total_length = max(max1, max2) - min(min1, min2)
            return overlap_length / total_length if total_length > 0 else 1.0
        else:
            # No overlap - calculate how close they are
            gap = min(min1, min2) - max(max1, max2)
            avg_salary = (min1 + max1 + min2 + max2) / 4
            return max(0, 1 - (gap / avg_salary)) if avg_salary > 0 else 0.0
    
    def _location_similarity(self, tokens1: Set[str], tokens2: Set[str]) -> float:
        """Calculate similarity between location token sets."""
        if not tokens1 or not tokens2:
            return 1.0 if tokens1 == tokens2 else 0.0
        
        intersection = tokens1.intersection(tokens2)
        union = tokens1.union(tokens2)
        
        return len(intersection) / len(union) if union else 0.0
    
    def _determine_match_type(self, similarity_score: float) -> str:
        """Determine match type based on similarity score."""
        if similarity_score >= self.high_threshold:
            return 'high'
        elif similarity_score >= self.medium_threshold:
            return 'medium'
        elif similarity_score >= self.low_threshold:
            return 'low'
        else:
            return 'none'
    
    def _normalize_text(self, text: str, remove_stop_words: bool = True) -> str:
        """Normalize text for comparison."""
        if not text:
            return ""
        
        # Convert to lowercase and remove punctuation
        text = re.sub(r'[^\w\s]', ' ', text.lower())
        
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        
        if remove_stop_words:
            # Remove stop words
            words = text.split()
            words = [word for word in words if word not in self.stop_words]
            text = ' '.join(words)
        
        return text
    
    def _normalize_company(self, company: str) -> str:
        """Normalize company name for comparison."""
        if not company:
            return ""
        
        # Convert to lowercase and remove punctuation
        company = re.sub(r'[^\w\s]', ' ', company.lower())
        company = re.sub(r'\s+', ' ', company).strip()
        
        # Replace common variations
        for standard, variations in self.company_variations.items():
            for variation in variations:
                company = company.replace(variation, standard)
        
        return company
    
    def _normalize_location(self, location: str) -> str:
        """Normalize location for comparison."""
        if not location:
            return ""
        
        # Convert to lowercase and remove punctuation
        location = re.sub(r'[^\w\s]', ' ', location.lower())
        location = re.sub(r'\s+', ' ', location).strip()
        
        # Replace common variations
        for standard, variations in self.location_variations.items():
            for variation in variations:
                location = location.replace(variation, standard)
        
        return location
    
    def _create_hash(self, text: str) -> str:
        """Create a hash for text comparison."""
        return hashlib.md5(text.encode()).hexdigest()
    
    def clear_signatures(self) -> None:
        """Clear all stored signatures."""
        self.signatures.clear()
    
    def get_signature_count(self) -> int:
        """Get the number of stored signatures."""
        return len(self.signatures)
    
    def remove_signature(self, external_id: str) -> bool:
        """Remove a signature by external ID."""
        if external_id in self.signatures:
            del self.signatures[external_id]
            return True
        return False