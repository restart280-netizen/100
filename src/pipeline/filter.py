"""Vacancy filtering module for applying various filters to job postings."""

import re
from typing import List, Dict, Any, Optional, Set, Callable
from dataclasses import dataclass
from enum import Enum

from .parser import ParsedVacancy


class FilterType(Enum):
    """Types of filters available."""
    SALARY = "salary"
    LOCATION = "location"
    ROLE_CATEGORY = "role_category"
    EXPERIENCE_LEVEL = "experience_level"
    EMPLOYMENT_TYPE = "employment_type"
    COMPANY = "company"
    SKILLS = "skills"
    KEYWORDS = "keywords"
    SPAM = "spam"


@dataclass
class FilterCriteria:
    """Criteria for a single filter."""
    filter_type: FilterType
    operator: str  # 'equals', 'contains', 'greater_than', 'less_than', 'in', 'not_in'
    value: Any
    weight: float = 1.0  # Weight for scoring (0.0 to 1.0)
    required: bool = False  # If True, filter must pass


@dataclass
class FilterResult:
    """Result of applying filters to a vacancy."""
    passed: bool
    score: float  # 0.0 to 1.0
    passed_filters: List[str]
    failed_filters: List[str]
    details: Dict[str, Any]


@dataclass
class SpamRule:
    """Rule for detecting spam job postings."""
    name: str
    pattern: str
    is_regex: bool = False
    weight: float = 1.0
    action: str = "flag"  # "flag", "block", "demote"


class VacancyFilter:
    """Filters vacancies based on various criteria."""
    
    def __init__(self):
        self.spam_rules = self._initialize_spam_rules()
        
        # Common spam indicators
        self.spam_keywords = {
            'high_priority': [
                'urgent', 'immediate', 'asap', 'limited time', 'act now',
                'only 3 spots left', 'closing soon', 'last chance'
            ],
            'suspicious': [
                'work from home', 'no experience needed', 'earn $', 'easy money',
                'get rich quick', 'investment opportunity', 'multi-level marketing',
                'pyramid scheme', 'recruitment fee', 'pay to work'
            ],
            'low_quality': [
                'click here', 'apply now', 'link in bio', 'dm for details',
                'comment below', 'tag a friend', 'share this post'
            ]
        }
        
        # Location groupings
        self.location_groups = {
            'Remote': ['remote', 'work from home', 'wfh', 'telecommute', 'anywhere'],
            'US': ['usa', 'united states', 'america', 'us', 'nyc', 'new york', 'san francisco', 'seattle', 'austin', 'boston'],
            'Europe': ['uk', 'london', 'germany', 'berlin', 'france', 'paris', 'netherlands', 'amsterdam'],
            'Asia': ['india', 'mumbai', 'bangalore', 'china', 'beijing', 'singapore', 'japan', 'tokyo'],
        }
        
        # Salary benchmarks (yearly in USD)
        self.salary_benchmarks = {
            'Entry Level': {'min': 30000, 'max': 70000},
            'Mid Level': {'min': 60000, 'max': 120000},
            'Senior': {'min': 90000, 'max': 180000},
            'Lead': {'min': 120000, 'max': 250000},
            'Principal': {'min': 150000, 'max': 350000}
        }
    
    def evaluate_filters(self, vacancy: ParsedVacancy, 
                        filter_criteria: List[FilterCriteria]) -> FilterResult:
        """
        Evaluate a vacancy against multiple filter criteria.
        
        Args:
            vacancy: Parsed vacancy to evaluate
            filter_criteria: List of filter criteria to apply
            
        Returns:
            FilterResult with evaluation details
        """
        passed_filters = []
        failed_filters = []
        total_weight = 0.0
        earned_weight = 0.0
        details = {}
        
        for criteria in filter_criteria:
            result = self._apply_single_filter(vacancy, criteria)
            details[criteria.filter_type.value] = result
            
            if result['passed']:
                passed_filters.append(criteria.filter_type.value)
                earned_weight += criteria.weight
            else:
                failed_filters.append(criteria.filter_type.value)
                
                # If required filter failed, overall evaluation fails
                if criteria.required:
                    return FilterResult(
                        passed=False,
                        score=0.0,
                        passed_filters=passed_filters,
                        failed_filters=failed_filters + [f"REQUIRED: {criteria.filter_type.value}"],
                        details=details
                    )
            
            total_weight += criteria.weight
        
        # Calculate overall score
        score = earned_weight / total_weight if total_weight > 0 else 0.0
        passed = len(failed_filters) == 0
        
        return FilterResult(
            passed=passed,
            score=score,
            passed_filters=passed_filters,
            failed_filters=failed_filters,
            details=details
        )
    
    def evaluate_spam_rules(self, vacancy: ParsedVacancy) -> Dict[str, Any]:
        """
        Evaluate vacancy against spam detection rules.
        
        Args:
            vacancy: Parsed vacancy to evaluate
            
        Returns:
            Dictionary with spam analysis results
        """
        text = f"{vacancy.title} {vacancy.description or ''} {vacancy.company or ''}".lower()
        
        spam_score = 0.0
        triggered_rules = []
        rule_details = {}
        
        for rule in self.spam_rules:
            rule_result = self._evaluate_spam_rule(text, rule)
            rule_details[rule.name] = rule_result
            
            if rule_result['triggered']:
                triggered_rules.append(rule.name)
                spam_score += rule.weight * rule_result['confidence']
        
        # Check spam keywords
        keyword_analysis = self._analyze_spam_keywords(text)
        spam_score += keyword_analysis['score']
        
        # Normalize score to 0-1 range
        spam_score = min(1.0, spam_score)
        
        # Determine action based on score
        if spam_score >= 0.8:
            action = "block"
        elif spam_score >= 0.5:
            action = "flag"
        else:
            action = "pass"
        
        return {
            'spam_score': spam_score,
            'action': action,
            'triggered_rules': triggered_rules,
            'rule_details': rule_details,
            'keyword_analysis': keyword_analysis
        }
    
    def filter_by_salary(self, vacancy: ParsedVacancy, 
                        min_salary: Optional[int] = None,
                        max_salary: Optional[int] = None,
                        experience_level: Optional[str] = None) -> bool:
        """
        Filter vacancy by salary range.
        
        Args:
            vacancy: Parsed vacancy to filter
            min_salary: Minimum acceptable salary
            max_salary: Maximum acceptable salary  
            experience_level: Experience level for benchmark comparison
            
        Returns:
            True if vacancy meets salary criteria
        """
        if not vacancy.salary_min and not vacancy.salary_max:
            # No salary information - decide based on other criteria
            return True
        
        # Use provided range or check against benchmarks
        if min_salary is None and experience_level:
            benchmark = self.salary_benchmarks.get(experience_level, {})
            min_salary = benchmark.get('min')
        
        if max_salary is None and experience_level:
            benchmark = self.salary_benchmarks.get(experience_level, {})
            max_salary = benchmark.get('max')
        
        # Check salary range
        vacancy_min = vacancy.salary_min or 0
        vacancy_max = vacancy.salary_max or float('inf')
        
        if min_salary and vacancy_max < min_salary:
            return False
        
        if max_salary and vacancy_min > max_salary:
            return False
        
        return True
    
    def filter_by_location(self, vacancy: ParsedVacancy, 
                          preferred_locations: List[str],
                          allow_remote: bool = True) -> bool:
        """
        Filter vacancy by location preferences.
        
        Args:
            vacancy: Parsed vacancy to filter
            preferred_locations: List of preferred location names/groups
            allow_remote: Whether to allow remote positions
            
        Returns:
            True if vacancy meets location criteria
        """
        if not vacancy.location:
            return False
        
        location_lower = vacancy.location.lower()
        
        # Check if remote and allowed
        if allow_remote and self._is_remote_location(location_lower):
            return True
        
        # Check against preferred locations
        for pref_location in preferred_locations:
            pref_lower = pref_location.lower()
            
            # Direct match
            if pref_lower in location_lower:
                return True
            
            # Check location groups
            for group_name, group_locations in self.location_groups.items():
                if pref_lower == group_name.lower():
                    if any(loc in location_lower for loc in group_locations):
                        return True
        
        return False
    
    def filter_by_skills(self, vacancy: ParsedVacancy, 
                        required_skills: List[str],
                        min_match_count: int = 1) -> bool:
        """
        Filter vacancy by required skills.
        
        Args:
            vacancy: Parsed vacancy to filter
            required_skills: List of required skills
            min_match_count: Minimum number of skills to match
            
        Returns:
            True if vacancy has sufficient required skills
        """
        if not vacancy.skills or not required_skills:
            return True
        
        vacancy_skills_lower = [skill.lower() for skill in vacancy.skills]
        required_skills_lower = [skill.lower() for skill in required_skills]
        
        match_count = sum(1 for skill in required_skills_lower 
                         if skill in vacancy_skills_lower)
        
        return match_count >= min_match_count
    
    def filter_by_keywords(self, vacancy: ParsedVacancy,
                           required_keywords: List[str],
                           excluded_keywords: List[str] = None) -> bool:
        """
        Filter vacancy by keyword presence/absence.
        
        Args:
            vacancy: Parsed vacancy to filter
            required_keywords: Keywords that must be present
            excluded_keywords: Keywords that must not be present
            
        Returns:
            True if vacancy meets keyword criteria
        """
        text = f"{vacancy.title} {vacancy.description or ''}".lower()
        
        # Check required keywords
        for keyword in required_keywords:
            if keyword.lower() not in text:
                return False
        
        # Check excluded keywords
        if excluded_keywords:
            for keyword in excluded_keywords:
                if keyword.lower() in text:
                    return False
        
        return True
    
    def _apply_single_filter(self, vacancy: ParsedVacancy, 
                            criteria: FilterCriteria) -> Dict[str, Any]:
        """Apply a single filter criteria to a vacancy."""
        filter_type = criteria.filter_type
        operator = criteria.operator
        value = criteria.value
        
        if filter_type == FilterType.SALARY:
            return self._filter_salary_operator(vacancy, operator, value)
        elif filter_type == FilterType.LOCATION:
            return self._filter_location_operator(vacancy, operator, value)
        elif filter_type == FilterType.ROLE_CATEGORY:
            return self._filter_role_category_operator(vacancy, operator, value)
        elif filter_type == FilterType.EXPERIENCE_LEVEL:
            return self._filter_experience_level_operator(vacancy, operator, value)
        elif filter_type == FilterType.EMPLOYMENT_TYPE:
            return self._filter_employment_type_operator(vacancy, operator, value)
        elif filter_type == FilterType.COMPANY:
            return self._filter_company_operator(vacancy, operator, value)
        elif filter_type == FilterType.SKILLS:
            return self._filter_skills_operator(vacancy, operator, value)
        elif filter_type == FilterType.KEYWORDS:
            return self._filter_keywords_operator(vacancy, operator, value)
        else:
            return {'passed': True, 'confidence': 1.0}
    
    def _filter_salary_operator(self, vacancy: ParsedVacancy, 
                               operator: str, value: Any) -> Dict[str, Any]:
        """Apply salary filter with operator."""
        salary = vacancy.salary_min or vacancy.salary_max
        
        if salary is None:
            return {'passed': False, 'confidence': 0.0}
        
        if operator == 'greater_than':
            passed = salary > value
        elif operator == 'less_than':
            passed = salary < value
        elif operator == 'equals':
            passed = salary == value
        elif operator == 'in':
            passed = value[0] <= salary <= value[1]
        else:
            passed = True
        
        return {'passed': passed, 'confidence': 1.0 if passed else 0.0}
    
    def _filter_location_operator(self, vacancy: ParsedVacancy,
                                 operator: str, value: Any) -> Dict[str, Any]:
        """Apply location filter with operator."""
        if not vacancy.location:
            return {'passed': False, 'confidence': 0.0}
        
        location_lower = vacancy.location.lower()
        
        if operator == 'contains':
            if isinstance(value, str):
                passed = value.lower() in location_lower
            else:
                passed = any(v.lower() in location_lower for v in value)
        elif operator == 'equals':
            passed = location_lower == value.lower()
        elif operator == 'in':
            passed = any(v.lower() in location_lower for v in value)
        else:
            passed = True
        
        return {'passed': passed, 'confidence': 1.0 if passed else 0.0}
    
    def _filter_role_category_operator(self, vacancy: ParsedVacancy,
                                      operator: str, value: Any) -> Dict[str, Any]:
        """Apply role category filter with operator."""
        if not vacancy.role_category:
            return {'passed': False, 'confidence': 0.0}
        
        if operator == 'equals':
            passed = vacancy.role_category == value
        elif operator == 'in':
            passed = vacancy.role_category in value
        else:
            passed = True
        
        return {'passed': passed, 'confidence': 1.0 if passed else 0.0}
    
    def _filter_experience_level_operator(self, vacancy: ParsedVacancy,
                                         operator: str, value: Any) -> Dict[str, Any]:
        """Apply experience level filter with operator."""
        if not vacancy.experience_level:
            return {'passed': False, 'confidence': 0.0}
        
        if operator == 'equals':
            passed = vacancy.experience_level == value
        elif operator == 'in':
            passed = vacancy.experience_level in value
        else:
            passed = True
        
        return {'passed': passed, 'confidence': 1.0 if passed else 0.0}
    
    def _filter_employment_type_operator(self, vacancy: ParsedVacancy,
                                         operator: str, value: Any) -> Dict[str, Any]:
        """Apply employment type filter with operator."""
        if not vacancy.employment_type:
            return {'passed': False, 'confidence': 0.0}
        
        if operator == 'equals':
            passed = vacancy.employment_type == value
        elif operator == 'in':
            passed = vacancy.employment_type in value
        else:
            passed = True
        
        return {'passed': passed, 'confidence': 1.0 if passed else 0.0}
    
    def _filter_company_operator(self, vacancy: ParsedVacancy,
                                operator: str, value: Any) -> Dict[str, Any]:
        """Apply company filter with operator."""
        if not vacancy.company:
            return {'passed': False, 'confidence': 0.0}
        
        company_lower = vacancy.company.lower()
        
        if operator == 'contains':
            if isinstance(value, str):
                passed = value.lower() in company_lower
            else:
                passed = any(v.lower() in company_lower for v in value)
        elif operator == 'equals':
            passed = company_lower == value.lower()
        elif operator == 'not_in':
            passed = not any(v.lower() in company_lower for v in value)
        else:
            passed = True
        
        return {'passed': passed, 'confidence': 1.0 if passed else 0.0}
    
    def _filter_skills_operator(self, vacancy: ParsedVacancy,
                               operator: str, value: Any) -> Dict[str, Any]:
        """Apply skills filter with operator."""
        if not vacancy.skills:
            return {'passed': False, 'confidence': 0.0}
        
        vacancy_skills_lower = [skill.lower() for skill in vacancy.skills]
        required_skills_lower = [skill.lower() for skill in value]
        
        if operator == 'contains':
            passed = any(skill in vacancy_skills_lower for skill in required_skills_lower)
        elif operator == 'contains_all':
            passed = all(skill in vacancy_skills_lower for skill in required_skills_lower)
        else:
            passed = True
        
        return {'passed': passed, 'confidence': 1.0 if passed else 0.0}
    
    def _filter_keywords_operator(self, vacancy: ParsedVacancy,
                                  operator: str, value: Any) -> Dict[str, Any]:
        """Apply keywords filter with operator."""
        text = f"{vacancy.title} {vacancy.description or ''}".lower()
        
        if operator == 'contains':
            if isinstance(value, str):
                passed = value.lower() in text
            else:
                passed = any(v.lower() in text for v in value)
        elif operator == 'not_contains':
            if isinstance(value, str):
                passed = value.lower() not in text
            else:
                passed = all(v.lower() not in text for v in value)
        else:
            passed = True
        
        return {'passed': passed, 'confidence': 1.0 if passed else 0.0}
    
    def _initialize_spam_rules(self) -> List[SpamRule]:
        """Initialize default spam detection rules."""
        return [
            SpamRule(
                name="urgent_language",
                pattern=r'\b(urgent|immediate|asap|limited time|act now)\b',
                is_regex=True,
                weight=0.3
            ),
            SpamRule(
                name="suspicious_offers",
                pattern=r'\b(work from home.*no experience|easy money|get rich|investment opportunity)\b',
                is_regex=True,
                weight=0.5
            ),
            SpamRule(
                name="payment_required",
                pattern=r'\b(pay to work|recruitment fee|payment required|buy now)\b',
                is_regex=True,
                weight=0.8
            ),
            SpamRule(
                name="mlm_indicators",
                pattern=r'\b(multi.level marketing|pyramid scheme|downline|upline)\b',
                is_regex=True,
                weight=0.9
            ),
            SpamRule(
                name="contact_info_only",
                pattern=r'^(dm|comment|tag|share|click|link)',
                is_regex=True,
                weight=0.2
            ),
            SpamRule(
                name="excessive_punctuation",
                pattern=r'[!]{3,}|[$]{2,}',
                is_regex=True,
                weight=0.1
            )
        ]
    
    def _evaluate_spam_rule(self, text: str, rule: SpamRule) -> Dict[str, Any]:
        """Evaluate a single spam rule."""
        if rule.is_regex:
            matches = re.findall(rule.pattern, text, re.IGNORECASE)
            triggered = len(matches) > 0
            confidence = min(1.0, len(matches) * 0.5) if triggered else 0.0
        else:
            triggered = rule.pattern.lower() in text
            confidence = 1.0 if triggered else 0.0
        
        return {
            'triggered': triggered,
            'confidence': confidence,
            'matches': matches if rule.is_regex else ([rule.pattern] if triggered else [])
        }
    
    def _analyze_spam_keywords(self, text: str) -> Dict[str, Any]:
        """Analyze spam keywords in text."""
        score = 0.0
        found_keywords = []
        
        for category, keywords in self.spam_keywords.items():
            category_score = 0.0
            category_keywords = []
            
            for keyword in keywords:
                if keyword in text:
                    category_keywords.append(keyword)
                    if category == 'high_priority':
                        category_score += 0.3
                    elif category == 'suspicious':
                        category_score += 0.5
                    elif category == 'low_quality':
                        category_score += 0.1
            
            score += category_score
            if category_keywords:
                found_keywords.extend(category_keywords)
        
        return {
            'score': min(1.0, score),
            'found_keywords': found_keywords
        }
    
    def _is_remote_location(self, location: str) -> bool:
        """Check if location indicates remote work."""
        remote_indicators = ['remote', 'work from home', 'wfh', 'telecommute', 'anywhere']
        return any(indicator in location for indicator in remote_indicators)