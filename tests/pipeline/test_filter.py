"""Unit tests for vacancy filtering module."""

import pytest
from hypothesis import given, strategies as st
from src.pipeline.filter import (
    VacancyFilter, FilterCriteria, FilterResult, FilterType, SpamRule
)
from src.pipeline.parser import ParsedVacancy


class TestVacancyFilter:
    """Test cases for VacancyFilter class."""
    
    @pytest.fixture
    def filter(self):
        """Create a filter instance for testing."""
        return VacancyFilter()
    
    @pytest.fixture
    def sample_vacancies(self):
        """Sample vacancies for testing."""
        return {
            "senior_dev": ParsedVacancy(
                title="Senior Python Developer",
                company="Tech Corp",
                location="San Francisco, CA",
                description="Senior Python developer with 5+ years experience in Django and AWS.",
                salary_min=120000,
                salary_max=150000,
                salary_currency="USD",
                experience_level="Senior",
                employment_type="Full-time",
                role_category="Engineering",
                skills=["python", "django", "aws"]
            ),
            "junior_dev": ParsedVacancy(
                title="Junior Frontend Developer",
                company="StartupXYZ",
                location="Remote",
                description="Entry level React developer position. No experience required.",
                salary_min=60000,
                salary_max=80000,
                salary_currency="USD",
                experience_level="Entry Level",
                employment_type="Full-time",
                role_category="Engineering",
                skills=["react", "javascript"]
            ),
            "data_scientist": ParsedVacancy(
                title="Data Scientist",
                company="AI Innovations",
                location="New York, NY",
                description="ML engineer with TensorFlow and Python experience.",
                salary_min=130000,
                salary_max=160000,
                salary_currency="USD",
                experience_level="Mid Level",
                employment_type="Full-time",
                role_category="Data Science",
                skills=["python", "tensorflow", "ml"]
            ),
            "contract_dev": ParsedVacancy(
                title="Contract DevOps Engineer",
                company="Cloud Systems",
                location="London, UK",
                description="6-month contract for Kubernetes and Docker expert.",
                salary_min=100000,
                salary_max=120000,
                salary_currency="USD",
                experience_level="Senior",
                employment_type="Contract",
                role_category="Engineering",
                skills=["kubernetes", "docker", "aws"]
            ),
            "product_manager": ParsedVacancy(
                title="Product Manager",
                company="ProductCo",
                location="Hybrid - San Francisco",
                description="Agile product management with user research experience.",
                salary_min=110000,
                salary_max=140000,
                salary_currency="USD",
                experience_level="Mid Level",
                employment_type="Full-time",
                role_category="Product Management",
                skills=["agile", "user research", "roadmapping"]
            ),
            "no_salary": ParsedVacancy(
                title="Marketing Intern",
                company="Marketing Agency",
                location="Remote",
                description="Digital marketing internship for students.",
                salary_min=None,
                salary_max=None,
                salary_currency=None,
                experience_level="Intern",
                employment_type="Internship",
                role_category="Marketing",
                skills=["social media", "content creation"]
            ),
            "high_salary": ParsedVacancy(
                title="Principal Engineer",
                company="Big Tech",
                location="Seattle, WA",
                description="Principal engineer role with 10+ years experience.",
                salary_min=250000,
                salary_max=350000,
                salary_currency="USD",
                experience_level="Principal",
                employment_type="Full-time",
                role_category="Engineering",
                skills=["architecture", "leadership", "cloud"]
            )
        }
    
    def test_evaluate_salary_filter(self, filter, sample_vacancies):
        """Test salary-based filtering."""
        vacancy = sample_vacancies["senior_dev"]
        
        # Should pass with appropriate range
        assert filter.filter_by_salary(vacancy, min_salary=100000, max_salary=200000)
        
        # Should fail with too high minimum
        assert not filter.filter_by_salary(vacancy, min_salary=200000)
        
        # Should fail with too low maximum
        assert not filter.filter_by_salary(vacancy, max_salary=100000)
        
        # Should pass with experience level benchmark
        assert filter.filter_by_salary(vacancy, experience_level="Senior")
        
        # Should fail with wrong experience level benchmark
        assert not filter.filter_by_salary(vacancy, experience_level="Entry Level")
        
        # Test with no salary information
        no_salary_vacancy = sample_vacancies["no_salary"]
        assert filter.filter_by_salary(no_salary_vacancy)  # Should pass by default
    
    def test_evaluate_location_filter(self, filter, sample_vacancies):
        """Test location-based filtering."""
        vacancy = sample_vacancies["senior_dev"]
        
        # Should pass with matching location
        assert filter.filter_by_location(vacancy, ["San Francisco, CA"])
        
        # Should pass with remote allowed
        assert filter.filter_by_location(vacancy, ["New York"], allow_remote=False) is False
        assert filter.filter_by_location(vacancy, ["New York"], allow_remote=True) is False
        
        # Test remote vacancy
        remote_vacancy = sample_vacancies["junior_dev"]
        assert filter.filter_by_location(remote_vacancy, ["New York"], allow_remote=True)
        assert filter.filter_by_location(remote_vacancy, ["New York"], allow_remote=False) is False
        
        # Test location groups
        assert filter.filter_by_location(vacancy, ["US"])
        assert filter.filter_by_location(vacancy, ["Europe"]) is False
    
    def test_evaluate_skills_filter(self, filter, sample_vacancies):
        """Test skills-based filtering."""
        vacancy = sample_vacancies["senior_dev"]
        
        # Should pass with matching skills
        assert filter.filter_by_skills(vacancy, ["python", "django"])
        assert filter.filter_by_skills(vacancy, ["python"])
        
        # Should fail with non-matching skills
        assert not filter.filter_by_skills(vacancy, ["java", "spring"])
        
        # Test with minimum match count
        assert filter.filter_by_skills(vacancy, ["python", "java", "aws"], min_match_count=2)
        assert not filter.filter_by_skills(vacancy, ["python", "java", "spring"], min_match_count=2)
        
        # Test with no skills
        assert filter.filter_by_skills(vacancy, [])  # Empty list should pass
        assert filter.filter_by_skills(vacancy, ["nonexistent"], min_match_count=0)
    
    def test_evaluate_keywords_filter(self, filter, sample_vacancies):
        """Test keyword-based filtering."""
        vacancy = sample_vacancies["senior_dev"]
        
        # Should pass with required keywords
        assert filter.filter_by_keywords(vacancy, ["python", "developer"])
        assert filter.filter_by_keywords(vacancy, ["senior"])
        
        # Should fail with missing keywords
        assert not filter.filter_by_keywords(vacancy, ["java", "spring"])
        
        # Test with excluded keywords
        assert filter.filter_by_keywords(vacancy, ["python"], excluded_keywords=["intern"])
        assert not filter.filter_by_keywords(vacancy, ["python"], excluded_keywords=["senior"])
        
        # Test with empty requirements
        assert filter.filter_by_keywords(vacancy, [])
        assert filter.filter_by_keywords(vacancy, [], excluded_keywords=["random"])
    
    def test_evaluate_multiple_filters(self, filter, sample_vacancies):
        """Test evaluation of multiple filter criteria."""
        vacancy = sample_vacancies["senior_dev"]
        
        # Create filter criteria
        criteria = [
            FilterCriteria(
                filter_type=FilterType.SALARY,
                operator="greater_than",
                value=100000,
                weight=0.3
            ),
            FilterCriteria(
                filter_type=FilterType.ROLE_CATEGORY,
                operator="equals",
                value="Engineering",
                weight=0.3
            ),
            FilterCriteria(
                filter_type=FilterType.EXPERIENCE_LEVEL,
                operator="equals",
                value="Senior",
                weight=0.2
            ),
            FilterCriteria(
                filter_type=FilterType.SKILLS,
                operator="contains",
                value=["python"],
                weight=0.2
            )
        ]
        
        result = filter.evaluate_filters(vacancy, criteria)
        
        assert result.passed
        assert result.score > 0.8  # Should have high score
        assert len(result.passed_filters) == 4
        assert len(result.failed_filters) == 0
    
    def test_required_filter_failure(self, filter, sample_vacancies):
        """Test that required filters cause failure when not met."""
        vacancy = sample_vacancies["junior_dev"]
        
        criteria = [
            FilterCriteria(
                filter_type=FilterType.EXPERIENCE_LEVEL,
                operator="equals",
                value="Senior",
                weight=0.5,
                required=True  # This will fail
            ),
            FilterCriteria(
                filter_type=FilterType.SKILLS,
                operator="contains",
                value=["react"],
                weight=0.5
            )
        ]
        
        result = filter.evaluate_filters(vacancy, criteria)
        
        assert not result.passed
        assert result.score == 0.0
        assert "REQUIRED: experience_level" in result.failed_filters
    
    def test_partial_filter_match(self, filter, sample_vacancies):
        """Test partial filter matching with scoring."""
        vacancy = sample_vacancies["data_scientist"]
        
        criteria = [
            FilterCriteria(
                filter_type=FilterType.SALARY,
                operator="greater_than",
                value=200000,  # This will fail (salary is 130k-160k)
                weight=0.3
            ),
            FilterCriteria(
                filter_type=FilterType.ROLE_CATEGORY,
                operator="equals",
                value="Data Science",  # This will pass
                weight=0.4
            ),
            FilterCriteria(
                filter_type=FilterType.SKILLS,
                operator="contains",
                value=["python"],  # This will pass
                weight=0.3
            )
        ]
        
        result = filter.evaluate_filters(vacancy, criteria)
        
        assert result.passed  # Overall passes since no required filters failed
        assert result.score == 0.7  # 0.4 + 0.3 = 0.7
        assert len(result.passed_filters) == 2
        assert len(result.failed_filters) == 1
    
    def test_spam_detection(self, filter):
        """Test spam detection functionality."""
        # Test legitimate vacancy
        legitimate_text = "Senior Python Developer at Tech Corp. 5+ years experience required. Remote position available."
        legitimate_vacancy = ParsedVacancy(
            title="Senior Python Developer",
            company="Tech Corp",
            location="Remote",
            description="5+ years experience required",
            raw_text=legitimate_text
        )
        
        spam_result = filter.evaluate_spam_rules(legitimate_vacancy)
        
        assert spam_result["spam_score"] < 0.5
        assert spam_result["action"] == "pass"
        assert len(spam_result["triggered_rules"]) == 0
    
    def test_spam_detection_urgent(self, filter):
        """Test spam detection for urgent language."""
        spam_text = "URGENT! Senior Python Developer needed IMMEDIATELY! Limited time offer! ACT NOW!"
        spam_vacancy = ParsedVacancy(
            title="Senior Python Developer",
            company="Urgent Corp",
            location="Remote",
            description="Limited time offer",
            raw_text=spam_text
        )
        
        spam_result = filter.evaluate_spam_rules(spam_vacancy)
        
        assert spam_result["spam_score"] > 0.3
        assert "urgent_language" in spam_result["triggered_rules"]
    
    def test_spam_detection_suspicious(self, filter):
        """Test spam detection for suspicious offers."""
        spam_text = "Work from home! No experience needed! Earn $5000 per week! Easy money! Investment opportunity!"
        spam_vacancy = ParsedVacancy(
            title="Easy Money Job",
            company="Get Rich Quick",
            location="Work from home",
            description="No experience needed",
            raw_text=spam_text
        )
        
        spam_result = filter.evaluate_spam_rules(spam_vacancy)
        
        assert spam_result["spam_score"] > 0.5
        assert spam_result["action"] in ["flag", "block"]
    
    def test_spam_detection_payment_required(self, filter):
        """Test spam detection for payment requirements."""
        spam_text = "Job opportunity! Pay to work $500 recruitment fee. Investment required to start."
        spam_vacancy = ParsedVacancy(
            title="Premium Job",
            company="Payment Required Inc",
            location="Remote",
            description="Investment opportunity",
            raw_text=spam_text
        )
        
        spam_result = filter.evaluate_spam_rules(spam_vacancy)
        
        assert spam_result["spam_score"] > 0.8
        assert spam_result["action"] == "block"
        assert "payment_required" in spam_result["triggered_rules"]
    
    def test_employment_type_filtering(self, filter, sample_vacancies):
        """Test employment type filtering."""
        # Test full-time filtering
        full_time_criteria = FilterCriteria(
            filter_type=FilterType.EMPLOYMENT_TYPE,
            operator="equals",
            value="Full-time"
        )
        
        assert filter._apply_single_filter(sample_vacancies["senior_dev"], full_time_criteria)["passed"]
        assert filter._apply_single_filter(sample_vacancies["contract_dev"], full_time_criteria)["passed"] is False
        
        # Test contract filtering
        contract_criteria = FilterCriteria(
            filter_type=FilterType.EMPLOYMENT_TYPE,
            operator="equals",
            value="Contract"
        )
        
        assert filter._apply_single_filter(sample_vacancies["contract_dev"], contract_criteria)["passed"]
        assert filter._apply_single_filter(sample_vacancies["senior_dev"], contract_criteria)["passed"] is False
    
    def test_company_filtering(self, filter, sample_vacancies):
        """Test company-based filtering."""
        vacancy = sample_vacancies["senior_dev"]
        
        # Test company contains
        company_criteria = FilterCriteria(
            filter_type=FilterType.COMPANY,
            operator="contains",
            value="Tech"
        )
        
        assert filter._apply_single_filter(vacancy, company_criteria)["passed"]
        
        # Test company not in
        exclude_criteria = FilterCriteria(
            filter_type=FilterType.COMPANY,
            operator="not_in",
            value=["Spam Corp", "Scam Inc"]
        )
        
        assert filter._apply_single_filter(vacancy, exclude_criteria)["passed"]
    
    def test_role_category_filtering(self, filter, sample_vacancies):
        """Test role category filtering."""
        # Test single category
        engineering_criteria = FilterCriteria(
            filter_type=FilterType.ROLE_CATEGORY,
            operator="equals",
            value="Engineering"
        )
        
        assert filter._apply_single_filter(sample_vacancies["senior_dev"], engineering_criteria)["passed"]
        assert filter._apply_single_filter(sample_vacancies["data_scientist"], engineering_criteria)["passed"] is False
        
        # Test multiple categories
        tech_categories = FilterCriteria(
            filter_type=FilterType.ROLE_CATEGORY,
            operator="in",
            value=["Engineering", "Data Science"]
        )
        
        assert filter._apply_single_filter(sample_vacancies["senior_dev"], tech_categories)["passed"]
        assert filter._apply_single_filter(sample_vacancies["data_scientist"], tech_categories)["passed"]
        assert filter._apply_single_filter(sample_vacancies["product_manager"], tech_categories)["passed"] is False
    
    def test_salary_benchmarks(self, filter):
        """Test salary benchmark filtering."""
        # Create vacancies at different levels
        entry_level = ParsedVacancy(
            title="Junior Developer",
            salary_min=40000,
            salary_max=60000,
            experience_level="Entry Level"
        )
        
        senior = ParsedVacancy(
            title="Senior Developer", 
            salary_min=80000,
            salary_max=120000,
            experience_level="Senior"
        )
        
        lead = ParsedVacancy(
            title="Lead Developer",
            salary_min=110000,
            salary_max=150000,
            experience_level="Lead"
        )
        
        # Test entry level benchmarks
        assert filter.filter_by_salary(entry_level, experience_level="Entry Level")
        assert not filter.filter_by_salary(entry_level, experience_level="Senior")
        
        # Test senior benchmarks
        assert filter.filter_by_salary(senior, experience_level="Senior")
        assert not filter.filter_by_salary(senior, experience_level="Lead")
        
        # Test lead benchmarks
        assert filter.filter_by_salary(lead, experience_level="Lead")
        assert filter.filter_by_salary(lead, experience_level="Principal")
    
    def test_location_groups(self, filter, sample_vacancies):
        """Test location group filtering."""
        us_vacancy = sample_vacancies["senior_dev"]
        uk_vacancy = sample_vacancies["contract_dev"]
        remote_vacancy = sample_vacancies["junior_dev"]
        
        # Test US locations
        assert filter.filter_by_location(us_vacancy, ["US"])
        assert not filter.filter_by_location(uk_vacancy, ["US"])
        
        # Test Europe locations
        assert not filter.filter_by_location(us_vacancy, ["Europe"])
        assert filter.filter_by_location(uk_vacancy, ["Europe"])
        
        # Test with remote allowed
        assert filter.filter_by_location(remote_vacancy, ["US"], allow_remote=True)
        assert filter.filter_by_location(remote_vacancy, ["Europe"], allow_remote=True)
    
    def test_complex_filter_combinations(self, filter, sample_vacancies):
        """Test complex combinations of filters."""
        vacancy = sample_vacancies["senior_dev"]
        
        # Complex criteria: senior engineering role with python skills and good salary
        criteria = [
            FilterCriteria(
                filter_type=FilterType.EXPERIENCE_LEVEL,
                operator="in",
                value=["Senior", "Lead", "Principal"],
                weight=0.25,
                required=True
            ),
            FilterCriteria(
                filter_type=FilterType.ROLE_CATEGORY,
                operator="equals",
                value="Engineering",
                weight=0.25,
                required=True
            ),
            FilterCriteria(
                filter_type=FilterType.SKILLS,
                operator="contains",
                value=["python"],
                weight=0.2
            ),
            FilterCriteria(
                filter_type=FilterType.SALARY,
                operator="greater_than",
                value=100000,
                weight=0.15
            ),
            FilterCriteria(
                filter_type=FilterType.LOCATION,
                operator="contains",
                value=["San Francisco", "Remote"],
                weight=0.15
            )
        ]
        
        result = filter.evaluate_filters(vacancy, criteria)
        
        assert result.passed
        assert result.score > 0.8
        assert len(result.passed_filters) >= 4  # At least 4 should pass
    
    def test_filter_operators(self, filter, sample_vacancies):
        """Test different filter operators."""
        vacancy = sample_vacancies["senior_dev"]
        
        # Test greater_than
        gt_criteria = FilterCriteria(
            filter_type=FilterType.SALARY,
            operator="greater_than",
            value=100000
        )
        assert filter._apply_single_filter(vacancy, gt_criteria)["passed"]
        
        # Test less_than
        lt_criteria = FilterCriteria(
            filter_type=FilterType.SALARY,
            operator="less_than",
            value=200000
        )
        assert filter._apply_single_filter(vacancy, lt_criteria)["passed"]
        
        # Test equals
        eq_criteria = FilterCriteria(
            filter_type=FilterType.ROLE_CATEGORY,
            operator="equals",
            value="Engineering"
        )
        assert filter._apply_single_filter(vacancy, eq_criteria)["passed"]
        
        # Test in
        in_criteria = FilterCriteria(
            filter_type=FilterType.EXPERIENCE_LEVEL,
            operator="in",
            value=["Senior", "Lead"]
        )
        assert filter._apply_single_filter(vacancy, in_criteria)["passed"]
    
    def test_edge_cases(self, filter):
        """Test edge cases and boundary conditions."""
        # Empty vacancy
        empty_vacancy = ParsedVacancy(title="", company="", location="", description="")
        
        criteria = [
            FilterCriteria(
                filter_type=FilterType.TITLE,
                operator="contains",
                value="developer"
            )
        ]
        
        result = filter.evaluate_filters(empty_vacancy, criteria)
        assert result.score == 0.0
        
        # None values
        none_vacancy = ParsedVacancy(
            title=None,
            company=None,
            location=None,
            description=None
        )
        
        result = filter.evaluate_filters(none_vacancy, [])
        assert result.passed  # No criteria should pass
    
    def test_spam_rule_evaluation(self, filter):
        """Test individual spam rule evaluation."""
        # Test urgent language rule
        urgent_rule = SpamRule(
            name="test_urgent",
            pattern=r"\burgent\b",
            is_regex=True,
            weight=0.3
        )
        
        result = filter._evaluate_spam_rule("this is urgent", urgent_rule)
        assert result["triggered"]
        assert result["confidence"] > 0
        
        result = filter._evaluate_spam_rule("this is normal", urgent_rule)
        assert not result["triggered"]
        assert result["confidence"] == 0.0
    
    def test_keyword_analysis(self, filter):
        """Test spam keyword analysis."""
        high_priority_text = "URGENT! IMMEDIATE! ACT NOW! LIMITED TIME!"
        result = filter._analyze_spam_keywords(high_priority_text)
        
        assert result["score"] > 0.5
        assert len(result["found_keywords"]) > 0
        
        suspicious_text = "work from home no experience easy money get rich"
        result = filter._analyze_spam_keywords(suspicious_text)
        
        assert result["score"] > 0.3
        assert "easy money" in result["found_keywords"]
    
    def test_remote_location_detection(self, filter):
        """Test remote location detection."""
        remote_indicators = [
            "Remote position available",
            "Work from home",
            "WFH opportunity",
            "Telecommute role",
            "Anywhere in the world"
        ]
        
        for text in remote_indicators:
            assert filter._is_remote_location(text.lower())
        
        non_remote = [
            "Office position in San Francisco",
            "On-site role in New York",
            "London office position"
        ]
        
        for text in non_remote:
            assert not filter._is_remote_location(text.lower())
    
    @given(st.text(min_size=1, max_size=100))
    def test_fuzz_spam_detection(self, filter, random_text):
        """Test spam detection with random inputs using hypothesis."""
        try:
            vacancy = ParsedVacancy(
                title="Test Job",
                description=random_text,
                raw_text=random_text
            )
            
            spam_result = filter.evaluate_spam_rules(vacancy)
            
            # Should not crash
            assert isinstance(spam_result["spam_score"], float)
            assert 0.0 <= spam_result["spam_score"] <= 1.0
            assert spam_result["action"] in ["pass", "flag", "block"]
            
        except Exception as e:
            pytest.fail(f"Spam detection failed for input '{random_text}': {e}")
    
    def test_filter_result_details(self, filter, sample_vacancies):
        """Test detailed filter results."""
        vacancy = sample_vacancies["senior_dev"]
        
        criteria = [
            FilterCriteria(
                filter_type=FilterType.SALARY,
                operator="greater_than",
                value=100000,
                weight=0.4
            ),
            FilterCriteria(
                filter_type=FilterType.ROLE_CATEGORY,
                operator="equals",
                value="Marketing",  # This will fail
                weight=0.3
            ),
            FilterCriteria(
                filter_type=FilterType.SKILLS,
                operator="contains",
                value=["python"],
                weight=0.3
            )
        ]
        
        result = filter.evaluate_filters(vacancy, criteria)
        
        assert "salary" in result.details
        assert "role_category" in result.details
        assert "skills" in result.details
        
        # Check individual filter results
        assert result.details["salary"]["passed"]
        assert not result.details["role_category"]["passed"]
        assert result.details["skills"]["passed"]
    
    def test_weighted_scoring(self, filter, sample_vacancies):
        """Test weighted scoring mechanism."""
        vacancy = sample_vacancies["senior_dev"]
        
        # Test with different weights
        criteria = [
            FilterCriteria(
                filter_type=FilterType.SKILLS,
                operator="contains",
                value=["python"],
                weight=0.8  # High weight
            ),
            FilterCriteria(
                filter_type=FilterType.LOCATION,
                operator="contains",
                value=["Nonexistent"],  # Will fail
                weight=0.2  # Low weight
            )
        ]
        
        result = filter.evaluate_filters(vacancy, criteria)
        
        assert result.passed
        assert result.score == 0.8  # Only the high-weight filter passed
    
    def test_required_vs_optional_filters(self, filter, sample_vacancies):
        """Test difference between required and optional filters."""
        vacancy = sample_vacancies["senior_dev"]
        
        criteria = [
            FilterCriteria(
                filter_type=FilterType.SKILLS,
                operator="contains",
                value=["python"],
                weight=0.5,
                required=True
            ),
            FilterCriteria(
                filter_type=FilterType.LOCATION,
                operator="contains",
                value=["Nonexistent"],  # Will fail
                weight=0.5,
                required=False  # Optional, so overall should pass
            )
        ]
        
        result = filter.evaluate_filters(vacancy, criteria)
        
        assert result.passed
        assert result.score == 0.5
        assert len(result.passed_filters) == 1
        assert len(result.failed_filters) == 1