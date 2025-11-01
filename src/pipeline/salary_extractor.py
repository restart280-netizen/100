"""Salary extraction module for parsing salary information from job postings."""

import re
from typing import Dict, Optional, Tuple, List
from dataclasses import dataclass


@dataclass
class SalaryInfo:
    """Structured salary information."""
    raw_salary: str
    min_amount: Optional[int] = None
    max_amount: Optional[int] = None
    currency: Optional[str] = None
    period: Optional[str] = None
    is_range: bool = False


class SalaryExtractor:
    """Extracts salary information from job posting text."""
    
    def __init__(self):
        # Currency symbols and codes
        self.currencies = {
            '$': 'USD',
            '€': 'EUR', 
            '£': 'GBP',
            '₹': 'INR',
            'CAD': 'CAD',
            'AUD': 'AUD',
            'CHF': 'CHF',
            'SEK': 'SEK',
            'NOK': 'NOK',
            'DKK': 'DKK',
            'SGD': 'SGD',
            'HKD': 'HKD',
            'CNY': 'CNY',
            'JPY': 'JPY',
        }
        
        # Salary patterns
        self.salary_patterns = [
            # Range patterns: $50k-$80k, 50-80k, $50k-80k
            r'([\$€£₹]?\s*\d{1,3}(?:[,\.]?\d{3})*\s*[kK]?)\s*[-–—]\s*([\$€£₹]?\s*\d{1,3}(?:[,\.]?\d{3})*\s*[kK]?)',
            # Single amount with "up to", "from", etc.
            r'(?:up\s+to|from|starting\s+at)\s+([\$€£₹]?\s*\d{1,3}(?:[,\.]?\d{3})*\s*[kK]?)',
            # Simple salary: $50k, 80000
            r'([\$€£₹]?\s*\d{1,3}(?:[,\.]?\d{3})*\s*[kK]?)\s*(?:per\s+)?(year|annum|month|hour|hr|pa|p\.a\.)?',
            # Salary in words: 50 thousand, 80 thousand
            r'(\d+)\s*(?:thousand|k)\s*(?:[-–—]\s*(\d+)\s*(?:thousand|k))?',
        ]
        
        # Period indicators
        self.periods = {
            'year': 'yearly',
            'annum': 'yearly', 
            'pa': 'yearly',
            'p.a.': 'yearly',
            'month': 'monthly',
            'hour': 'hourly',
            'hr': 'hourly',
        }
        
        # Keywords that indicate salary context
        self.salary_keywords = [
            'salary', 'compensation', 'pay', 'remuneration',
            'earning', 'income', 'wage', 'stipend'
        ]
    
    def extract_salary(self, text: str) -> Dict[str, Optional[any]]:
        """
        Extract salary information from text.
        
        Args:
            text: Text to extract salary from
            
        Returns:
            Dictionary with salary information
        """
        if not text:
            return {"raw_salary": None}
        
        # Find all salary mentions
        salary_mentions = self._find_salary_mentions(text)
        
        if not salary_mentions:
            return {"raw_salary": None}
        
        # Choose the best salary mention (usually the first complete one)
        best_salary = self._select_best_salary(salary_mentions)
        
        if not best_salary:
            return {"raw_salary": None}
        
        # Parse the salary information
        parsed = self._parse_salary_amount(best_salary)
        
        return {
            "raw_salary": best_salary,
            "min_amount": parsed.min_amount,
            "max_amount": parsed.max_amount,
            "currency": parsed.currency,
            "period": parsed.period,
            "is_range": parsed.is_range
        }
    
    def _find_salary_mentions(self, text: str) -> List[str]:
        """Find all potential salary mentions in text."""
        mentions = []
        
        for pattern in self.salary_patterns:
            matches = re.finditer(pattern, text, re.IGNORECASE)
            for match in matches:
                mention = match.group(0).strip()
                # Validate that this looks like a salary
                if self._is_likely_salary(mention, text):
                    mentions.append(mention)
        
        return mentions
    
    def _is_likely_salary(self, mention: str, context: str) -> bool:
        """Check if a mention is likely a salary vs other numbers."""
        # Must contain a number with appropriate range
        if not re.search(r'\d{2,}', mention):
            return False
        
        # Check if near salary keywords
        context_lower = context.lower()
        mention_start = context_lower.find(mention.lower())
        
        # Look for salary keywords within 50 characters
        start_pos = max(0, mention_start - 50)
        end_pos = min(len(context), mention_start + len(mention) + 50)
        nearby_text = context_lower[start_pos:end_pos]
        
        has_salary_keyword = any(keyword in nearby_text for keyword in self.salary_keywords)
        
        # Also consider it a salary if it has currency symbols
        has_currency = any(symbol in mention for symbol in self.currencies.keys())
        
        # Or if it's in a reasonable range for salaries
        amount = self._extract_number(mention)
        is_salary_range = amount and 10000 <= amount <= 1000000
        
        return has_salary_keyword or has_currency or is_salary_range
    
    def _select_best_salary(self, mentions: List[str]) -> Optional[str]:
        """Select the best salary mention from multiple candidates."""
        if not mentions:
            return None
        
        # Prioritize ranges over single amounts
        range_mentions = [m for m in mentions if '-' in m or '–' in m or '—' in m]
        if range_mentions:
            return range_mentions[0]
        
        # Prefer mentions with currency symbols
        currency_mentions = [m for m in mentions if any(c in m for c in self.currencies.keys())]
        if currency_mentions:
            return currency_mentions[0]
        
        # Take the first one
        return mentions[0]
    
    def _parse_salary_amount(self, salary_text: str) -> SalaryInfo:
        """Parse salary text into structured information."""
        # Extract currency
        currency = self._extract_currency(salary_text)
        
        # Extract period
        period = self._extract_period(salary_text)
        
        # Check if it's a range
        is_range = self._is_range(salary_text)
        
        if is_range:
            min_amount, max_amount = self._extract_range(salary_text)
        else:
            amount = self._extract_number(salary_text)
            min_amount = max_amount = amount
        
        # Normalize amounts (handle 'k' suffix)
        if min_amount:
            min_amount = self._normalize_amount(min_amount, salary_text)
        if max_amount:
            max_amount = self._normalize_amount(max_amount, salary_text)
        
        return SalaryInfo(
            raw_salary=salary_text,
            min_amount=min_amount,
            max_amount=max_amount,
            currency=currency,
            period=period,
            is_range=is_range
        )
    
    def _extract_currency(self, text: str) -> Optional[str]:
        """Extract currency from salary text."""
        for symbol, code in self.currencies.items():
            if symbol in text:
                return code
        
        # Check for 3-letter currency codes
        currency_codes = [code for code in self.currencies.values() if len(code) == 3]
        for code in currency_codes:
            if re.search(r'\b' + code + r'\b', text, re.IGNORECASE):
                return code
        
        return None
    
    def _extract_period(self, text: str) -> Optional[str]:
        """Extract payment period from salary text."""
        text_lower = text.lower()
        for period_key, period_value in self.periods.items():
            if period_key in text_lower:
                return period_value
        return None
    
    def _is_range(self, text: str) -> bool:
        """Check if salary text represents a range."""
        return bool(re.search(r'[-–—]\s*[\d\$€£₹]', text))
    
    def _extract_range(self, text: str) -> Tuple[Optional[int], Optional[int]]:
        """Extract min and max amounts from a range."""
        # Split on various dash characters
        parts = re.split(r'[-–—]\s*', text)
        if len(parts) >= 2:
            min_amount = self._extract_number(parts[0])
            max_amount = self._extract_number(parts[1])
            return min_amount, max_amount
        return None, None
    
    def _extract_number(self, text: str) -> Optional[int]:
        """Extract numeric value from salary text."""
        # Remove currency symbols and 'k' suffix
        cleaned = re.sub(r'[^\d.,]', '', text)
        
        # Handle 'k' suffix (thousands)
        if re.search(r'\d+[kK]', text):
            cleaned = re.sub(r'[kK]', '', cleaned)
            number = float(cleaned.replace(',', ''))
            return int(number * 1000)
        
        # Handle commas and decimals
        if cleaned:
            try:
                number = float(cleaned.replace(',', ''))
                return int(number)
            except ValueError:
                pass
        
        return None
    
    def _normalize_amount(self, amount: int, context: str) -> int:
        """Normalize salary amount to yearly if needed."""
        if not amount:
            return amount
        
        period = self._extract_period(context)
        
        if period == 'monthly':
            return amount * 12
        elif period == 'hourly':
            # Assume 40 hours/week, 52 weeks/year
            return amount * 40 * 52
        
        return amount
    
    def is_salary_mention(self, text: str) -> bool:
        """
        Determine if text contains salary information.
        
        Args:
            text: Text to analyze
            
        Returns:
            True if salary information is likely present
        """
        return bool(self._find_salary_mentions(text))