"""Vacancy parsing module for extracting structured data from Telegram messages."""

import re
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from urllib.parse import unquote

from .salary_extractor import SalaryExtractor
from .keyword_classifier import KeywordClassifier


@dataclass
class ParsedVacancy:
    """Structured representation of a parsed vacancy."""
    title: str
    company: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    salary: Optional[str] = None
    salary_min: Optional[int] = None
    salary_max: Optional[int] = None
    salary_currency: Optional[str] = None
    role_category: Optional[str] = None
    experience_level: Optional[str] = None
    employment_type: Optional[str] = None
    skills: List[str] = None
    raw_text: str = ""
    
    def __post_init__(self):
        if self.skills is None:
            self.skills = []


class VacancyParser:
    """Parser for extracting vacancy information from Telegram messages."""
    
    def __init__(self):
        self.salary_extractor = SalaryExtractor()
        self.keyword_classifier = KeywordClassifier()
        
        # Common patterns for vacancy parsing
        self.title_patterns = [
            r'(?i)^(?:vacancy|job|position|role):\s*(.+?)(?:\n|$)',
            r'(?i)^(?:we are hiring|looking for|seeking):\s*(.+?)(?:\n|$)',
            r'(?i)^(?:senior|junior|lead|principal|staff|intern):\s*(.+?)(?:\n|$)',
            r'(?i)^[^\w]*([A-Za-z0-9\s&]+?)\s*@\s*([A-Za-z0-9\s&]+?)(?:\n|$)',  # Title @ Company format
        ]
        
        self.company_patterns = [
            r'(?i)(?:company|at|@)\s*([A-Za-z0-9\s&]+?)(?:\n|$|\.|,)',
            r'(?i)^([A-Za-z0-9\s&]+?)(?:\s+is\s+looking|\s+is\s+hiring)',
            r'(?i)#([A-Za-z0-9_]+)',
        ]
        
        self.location_patterns = [
            r'(?i)(?:location|office|based\s+in)[:\s]*\s*([A-Za-z\s,]+?)(?:\n|$|\.|,)',
            r'(?i)(?:remote|hybrid|on-site|onsite)',
            r'(?i)([A-Za-z\s]+?),\s*[A-Z]{2,}',  # City, Country pattern
        ]
        
        self.employment_patterns = [
            r'(?i)(?:full-time|part-time|contract|freelance|internship|temporary)',
            r'(?i)(?:permanent|temporary|seasonal)',
        ]
        
        self.experience_patterns = [
            r'(?i)(?:senior|junior|lead|principal|staff|intern|entry-level|mid-level)',
            r'(?i)(\d+)\+?\s*(?:years?|yrs?)\s*(?:of\s+)?experience',
        ]
        
        self.contact_patterns = [
            r'[\w\.-]+@[\w\.-]+\.\w+',  # Email
            r'(?:https?://)?(?:www\.)?(?:telegram|t\.me|whatsapp|linkedin)[/\w\.-]+',  # Social
            r'\+?\d{10,15}',  # Phone
        ]
    
    def parse_telegram_message(self, raw_message: str, channel_name: str = "") -> ParsedVacancy:
        """
        Parse a Telegram message to extract vacancy information.
        
        Args:
            raw_message: Raw text from Telegram message
            channel_name: Name of the channel for context
            
        Returns:
            ParsedVacancy with extracted information
        """
        # Clean and normalize the text
        cleaned_text = self._clean_text(raw_message)
        
        # Extract basic information
        title = self._extract_title(cleaned_text)
        company = self._extract_company(cleaned_text)
        location = self._extract_location(cleaned_text)
        description = self._extract_description(cleaned_text)
        employment_type = self._extract_employment_type(cleaned_text)
        experience_level = self._extract_experience_level(cleaned_text)
        
        # Extract salary information
        salary_info = self.salary_extractor.extract_salary(cleaned_text)
        
        # Classify role and extract skills
        role_category = self.keyword_classifier.classify_role(title, description)
        skills = self.keyword_classifier.extract_skills(title + " " + description)
        
        return ParsedVacancy(
            title=title,
            company=company,
            location=location,
            description=description,
            salary=salary_info.get("raw_salary"),
            salary_min=salary_info.get("min_amount"),
            salary_max=salary_info.get("max_amount"),
            salary_currency=salary_info.get("currency"),
            role_category=role_category,
            experience_level=experience_level,
            employment_type=employment_type,
            skills=skills,
            raw_text=cleaned_text
        )
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text for parsing."""
        if not text:
            return ""
        
        # Decode HTML entities
        text = unquote(text)
        
        # Remove excessive whitespace
        text = re.sub(r'\s+', ' ', text)
        
        # Remove common Telegram formatting
        text = re.sub(r'[*_`~]', '', text)  # Remove markdown
        text = re.sub(r'@\w+', '', text)  # Remove mentions (except for company names)
        
        # Normalize line endings
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        
        return text.strip()
    
    def _extract_title(self, text: str) -> str:
        """Extract job title from text."""
        # Try specific patterns first on original text
        for i, pattern in enumerate(self.title_patterns):
            match = re.search(pattern, text, re.MULTILINE)
            if match:
                if i >= 3:  # Title @ Company patterns
                    title = match.group(1).strip()
                else:  # Other patterns
                    title = match.group(1).strip()
                
                title = title.strip()
                if len(title) > 5 and len(title) < 100:  # Reasonable title length
                    return title
        
        # Fallback: first line that looks like a title
        lines = text.split('\n')
        for line in lines[:3]:  # Check first 3 lines
            line = line.strip()
            # Remove emojis and special characters for evaluation
            clean_line = re.sub(r'[^\w\s]', '', line)
            if (len(clean_line) > 5 and len(clean_line) < 100 and 
                not line.lower().startswith(('http', 'www', '#'))):
                return line
        
        return "Unknown Position"
    
    def _extract_company(self, text: str) -> Optional[str]:
        """Extract company name from text."""
        # First check for Title @ Company format
        title_at_company_pattern = r'([A-Za-z0-9\s&]+?)\s*@\s*([A-Za-z0-9\s&]+?)(?:\n|$)'
        match = re.search(title_at_company_pattern, text)
        if match:
            company = match.group(2).strip()
            if len(company) > 2 and len(company) < 50:
                company = re.sub(r'[^\w\s&]', '', company).strip()
                if company:
                    return company
        
        # Check other patterns
        for pattern in self.company_patterns:
            matches = re.findall(pattern, text)
            for match in matches:
                company = match.strip()
                if len(company) > 2 and len(company) < 50:
                    # Clean up company name
                    company = re.sub(r'[^\w\s&]', '', company).strip()
                    if company:
                        return company
        return None
    
    def _extract_location(self, text: str) -> Optional[str]:
        """Extract location information from text."""
        # Check for remote/hybrid indicators
        remote_match = re.search(r'(?i)(remote|hybrid|on-site|onsite)', text)
        if remote_match:
            location_type = remote_match.group(1).lower()
            # Try to get specific location
            city_match = re.search(r'([A-Za-z\s]+?),\s*[A-Z]{2,}', text)
            if city_match:
                return f"{location_type} - {city_match.group(1).strip()}"
            return location_type.title()
        
        # Try location patterns
        for pattern in self.location_patterns:
            match = re.search(pattern, text)
            if match:
                location = match.group(1).strip()
                if len(location) > 2 and len(location) < 50:
                    return location
        
        return None
    
    def _extract_description(self, text: str) -> Optional[str]:
        """Extract job description from text."""
        # Remove title, company, location lines
        lines = text.split('\n')
        description_lines = []
        
        for line in lines:
            line = line.strip()
            # Skip lines that are likely title/company/location
            if (len(line) < 10 or 
                line.lower().startswith(('vacancy', 'job', 'position', 'company', 'location')) or
                re.match(r'^[A-Z]{2,}$', line)):  # Skip country codes
                continue
            
            # Skip contact information
            if re.search(self.contact_patterns[0] + '|' + self.contact_patterns[1], line):
                continue
            
            description_lines.append(line)
        
        description = ' '.join(description_lines[:5])  # First 5 meaningful lines
        return description if len(description) > 20 else None
    
    def _extract_employment_type(self, text: str) -> Optional[str]:
        """Extract employment type from text."""
        for pattern in self.employment_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).lower()
        return None
    
    def _extract_experience_level(self, text: str) -> Optional[str]:
        """Extract experience level from text."""
        # Check for explicit level keywords
        level_keywords = {
            'senior': 'Senior',
            'junior': 'Junior', 
            'lead': 'Lead',
            'principal': 'Principal',
            'staff': 'Staff',
            'intern': 'Intern',
            'entry-level': 'Entry Level',
            'mid-level': 'Mid Level'
        }
        
        for keyword, level in level_keywords.items():
            if re.search(rf'\b{keyword}\b', text, re.IGNORECASE):
                return level
        
        # Check for years of experience
        years_match = re.search(r'(\d+)\+?\s*(?:years?|yrs?)\s*(?:of\s+)?experience', text, re.IGNORECASE)
        if years_match:
            years = int(years_match.group(1))
            if years >= 7:
                return 'Senior'
            elif years >= 3:
                return 'Mid Level'
            elif years >= 1:
                return 'Junior'
            else:
                return 'Entry Level'
        
        return None
    
    def is_vacancy_message(self, text: str) -> bool:
        """
        Determine if a message is likely a job vacancy.
        
        Args:
            text: Message text to analyze
            
        Returns:
            True if the message appears to be a job vacancy
        """
        vacancy_keywords = [
            'hiring', 'vacancy', 'position', 'job', 'role', 'career',
            'looking for', 'seeking', 'we are hiring', 'join our team',
            'developer', 'engineer', 'manager', 'analyst', 'designer'
        ]
        
        text_lower = text.lower()
        keyword_count = sum(1 for keyword in vacancy_keywords if keyword in text_lower)
        
        # Also check for common job titles
        job_titles = [
            'developer', 'engineer', 'manager', 'analyst', 'designer',
            'specialist', 'coordinator', 'assistant', 'director', 'consultant'
        ]
        
        title_count = sum(1 for title in job_titles if title in text_lower)
        
        # Consider it a vacancy if it has multiple indicators
        return keyword_count >= 2 or (keyword_count >= 1 and title_count >= 1)