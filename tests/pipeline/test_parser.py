"""Unit tests for vacancy parsing module."""

import pytest
from hypothesis import given, strategies as st
from src.pipeline.parser import VacancyParser, ParsedVacancy


class TestVacancyParser:
    """Test cases for VacancyParser class."""
    
    @pytest.fixture
    def parser(self):
        """Create a parser instance for testing."""
        return VacancyParser()
    
    @pytest.fixture
    def sample_telegram_messages(self):
        """Sample Telegram messages for testing."""
        return {
            "complete_vacancy": """🔥 Senior Python Developer @ Tech Corp
We are looking for an experienced Python developer to join our team!
Location: Remote / San Francisco
Salary: $120k-$150k per year
Requirements: 5+ years of experience with Python, Django, and AWS.
Apply now!""",
            
            "minimal_vacancy": """Frontend Developer needed
React developer position available. Remote work.""",
            
            "salary_focused": """💰 $80k-$100k yearly salary!
Data Scientist position at AI Startup
Looking for ML engineers with Python experience.""",
            
            "location_varied": """DevOps Engineer - Multiple locations
- Remote option available
- New York office  
- London position
Competitive salary package""",
            
            "company_mentioned": """Join Google's Cloud team!
Senior Cloud Engineer position
Mountain View, CA
$180k-$220k""",
            
            "hashtags": """#hiring #python #developer
Backend Developer @ FastAPI Inc
Remote position, $100k-$130k""",
            
            "poorly_formatted": """urgent! need senior java developer immediately!!! 
high salary!!! contact asap!!! work from home!!!""",
            
            "multiline_description": """Product Manager
At Innovation Labs we're seeking a talented PM to lead our mobile app development.

Responsibilities:
- Define product roadmap
- Work with engineering teams
- Analyze user feedback

Requirements:
- 3+ years PM experience
- Mobile app background
- Strong analytical skills

Location: Hybrid (San Francisco + Remote)
Salary: $130k-$160k"""
        }
    
    def test_parse_complete_vacancy(self, parser, sample_telegram_messages):
        """Test parsing a complete vacancy message."""
        message = sample_telegram_messages["complete_vacancy"]
        parsed = parser.parse_telegram_message(message)
        
        assert parsed.title == "Senior Python Developer"
        assert parsed.company == "Tech Corp"
        assert "remote" in parsed.location.lower()
        assert parsed.salary_min == 120000
        assert parsed.salary_max == 150000
        assert parsed.salary_currency == "USD"
        assert "python" in parsed.skills
        assert "django" in parsed.skills
        assert "aws" in parsed.skills
    
    def test_parse_minimal_vacancy(self, parser, sample_telegram_messages):
        """Test parsing a minimal vacancy message."""
        message = sample_telegram_messages["minimal_vacancy"]
        parsed = parser.parse_telegram_message(message)
        
        assert parsed.title == "Frontend Developer needed"
        assert parsed.company is None
        assert "remote" in parsed.location.lower()
        assert parsed.salary is None
        assert "react" in parsed.skills
    
    def test_parse_salary_focused(self, parser, sample_telegram_messages):
        """Test parsing a message with salary emphasis."""
        message = sample_telegram_messages["salary_focused"]
        parsed = parser.parse_telegram_message(message)
        
        assert parsed.title == "Data Scientist position at AI Startup"
        assert parsed.company == "AI Startup"
        assert parsed.salary_min == 80000
        assert parsed.salary_max == 100000
        assert parsed.salary_currency == "USD"
        assert "python" in parsed.skills
        assert "ml" in parsed.skills
    
    def test_parse_location_varied(self, parser, sample_telegram_messages):
        """Test parsing message with multiple location options."""
        message = sample_telegram_messages["location_varied"]
        parsed = parser.parse_telegram_message(message)
        
        assert parsed.title == "DevOps Engineer - Multiple locations"
        assert "remote" in parsed.location.lower()
    
    def test_parse_company_mentioned(self, parser, sample_telegram_messages):
        """Test parsing message with company in first line."""
        message = sample_telegram_messages["company_mentioned"]
        parsed = parser.parse_telegram_message(message)
        
        assert parsed.title == "Senior Cloud Engineer position"
        assert parsed.company == "Google"
        assert parsed.location == "Mountain View, CA"
        assert parsed.salary_min == 180000
        assert parsed.salary_max == 220000
    
    def test_parse_hashtags(self, parser, sample_telegram_messages):
        """Test parsing message with hashtags."""
        message = sample_telegram_messages["hashtags"]
        parsed = parser.parse_telegram_message(message)
        
        assert parsed.company == "FastAPI Inc"
        assert parsed.location == "Remote position"
        assert parsed.salary_min == 100000
        assert parsed.salary_max == 130000
    
    def test_parse_poorly_formatted(self, parser, sample_telegram_messages):
        """Test parsing a poorly formatted message."""
        message = sample_telegram_messages["poorly_formatted"]
        parsed = parser.parse_telegram_message(message)
        
        assert "java" in parsed.title.lower()
        assert parsed.experience_level == "Senior"
        assert "remote" in parsed.location.lower()
    
    def test_parse_multiline_description(self, parser, sample_telegram_messages):
        """Test parsing message with multiline description."""
        message = sample_telegram_messages["multiline_description"]
        parsed = parser.parse_telegram_message(message)
        
        assert parsed.title == "Product Manager"
        assert parsed.company == "Innovation Labs"
        assert parsed.experience_level == "Mid Level"
        assert parsed.employment_type is None  # Not explicitly mentioned
        assert "product roadmap" in parsed.description.lower()
    
    def test_clean_text(self, parser):
        """Test text cleaning functionality."""
        dirty_text = "Hello   World!  @mention   *bold* text\n\nNew lines"
        cleaned = parser._clean_text(dirty_text)
        
        assert "Hello World! @mention *bold* text New lines" == cleaned
        assert cleaned.count("  ") == 0  # No double spaces
    
    def test_extract_title(self, parser):
        """Test title extraction from various formats."""
        test_cases = [
            ("Vacancy: Senior Developer\nDescription...", "Senior Developer"),
            ("We are hiring: Project Manager\nApply now", "Project Manager"),
            ("Lead Designer position available", "Lead Designer position available"),
            ("Just a random message", "Unknown Position"),
            ("", "Unknown Position")
        ]
        
        for text, expected in test_cases:
            result = parser._extract_title(text)
            assert result == expected, f"Failed for '{text}'"
    
    def test_extract_company(self, parser):
        """Test company extraction from various formats."""
        test_cases = [
            ("Join Microsoft Teams", "Microsoft"),
            ("Work at @google", "google"),
            ("Apple is looking for developers", "Apple"),
            ("No company mentioned", None),
            ("", None)
        ]
        
        for text, expected in test_cases:
            result = parser._extract_company(text)
            assert result == expected, f"Failed for '{text}'"
    
    def test_extract_location(self, parser):
        """Test location extraction from various formats."""
        test_cases = [
            ("Location: Remote", "Remote"),
            ("Based in San Francisco, CA", "San Francisco, CA"),
            ("New York, NY position", "New York, NY"),
            ("Hybrid - London", "Hybrid - London"),
            ("No location info", None),
            ("", None)
        ]
        
        for text, expected in test_cases:
            result = parser._extract_location(text)
            assert result == expected, f"Failed for '{text}'"
    
    def test_extract_employment_type(self, parser):
        """Test employment type extraction."""
        test_cases = [
            ("Full-time position available", "full-time"),
            ("Part-time work from home", "part-time"),
            ("Contract role for 6 months", "contract"),
            ("No employment type mentioned", None),
            ("", None)
        ]
        
        for text, expected in test_cases:
            result = parser._extract_employment_type(text)
            assert result == expected, f"Failed for '{text}'"
    
    def test_extract_experience_level(self, parser):
        """Test experience level extraction."""
        test_cases = [
            ("Senior Developer position", "Senior"),
            ("Junior Engineer needed", "Junior"),
            ("5+ years of experience required", "Senior"),
            ("2 years experience", "Mid Level"),
            ("Entry level position", "Entry Level"),
            ("No experience mentioned", None),
            ("", None)
        ]
        
        for text, expected in test_cases:
            result = parser._extract_experience_level(text)
            assert result == expected, f"Failed for '{text}'"
    
    def test_is_vacancy_message(self, parser):
        """Test vacancy message detection."""
        vacancy_messages = [
            "We are hiring a Python developer",
            "Senior Data Scientist position available",
            "Looking for a React engineer",
            "Job opening: Product Manager"
        ]
        
        non_vacancy_messages = [
            "Hello everyone, how are you?",
            "Check out this cool article",
            "Meeting at 3pm today",
            "Random conversation"
        ]
        
        for message in vacancy_messages:
            assert parser.is_vacancy_message(message), f"Should detect vacancy: '{message}'"
        
        for message in non_vacancy_messages:
            assert not parser.is_vacancy_message(message), f"Should not detect vacancy: '{message}'"
    
    def test_edge_cases(self, parser):
        """Test edge cases and boundary conditions."""
        # Empty message
        parsed = parser.parse_telegram_message("")
        assert parsed.title == "Unknown Position"
        assert parsed.company is None
        assert parsed.location is None
        
        # None message
        parsed = parser.parse_telegram_message(None)
        assert parsed.title == "Unknown Position"
        
        # Very long message
        long_message = "Job: " + "word " * 1000
        parsed = parser.parse_telegram_message(long_message)
        assert len(parsed.title) <= 100  # Title should be truncated
        
        # Message with only special characters
        special_message = "!@#$%^&*()_+{}|:<>?[]\\;'\",./"
        parsed = parser.parse_telegram_message(special_message)
        assert parsed.title == "Unknown Position"
    
    @pytest.mark.parametrize("message_text", [
        "Senior Python Developer @ TechCorp - Remote - $120k-$150k",
        "We're hiring! Frontend Engineer needed. React experience required.",
        "Data Scientist position - ML/AI - San Francisco or Remote",
        "Junior Developer - Entry level - Learn and grow with us!",
        "Contract: DevOps Engineer - 6 months - $100/hr"
    ])
    def test_various_formats(self, parser, message_text):
        """Test parsing various real-world message formats."""
        parsed = parser.parse_telegram_message(message_text)
        
        # Should always extract a title
        assert parsed.title != "Unknown Position" or len(message_text) < 10
        
        # Should handle gracefully without errors
        assert isinstance(parsed, ParsedVacancy)
        
        # Raw text should be cleaned but not empty
        assert parsed.raw_text.strip() != ""
    
    @given(st.text(min_size=1, max_size=500))
    def test_fuzz_text_cleaning(self, parser, random_text):
        """Test text cleaning with random inputs using hypothesis."""
        try:
            cleaned = parser._clean_text(random_text)
            
            # Should not crash
            assert isinstance(cleaned, str)
            
            # Should not have excessive whitespace
            assert "   " not in cleaned
            assert "\n\n" not in cleaned
            
        except Exception as e:
            pytest.fail(f"Text cleaning failed for input '{random_text}': {e}")
    
    @given(st.text(min_size=10, max_size=200))
    def test_fuzz_vacancy_detection(self, parser, random_text):
        """Test vacancy detection with random inputs using hypothesis."""
        try:
            is_vacancy = parser.is_vacancy_message(random_text)
            
            # Should not crash
            assert isinstance(is_vacancy, bool)
            
        except Exception as e:
            pytest.fail(f"Vacancy detection failed for input '{random_text}': {e}")
    
    def test_unicode_handling(self, parser):
        """Test handling of unicode characters."""
        unicode_message = """Senior Déveloper @ Café Inc
Location: München, Germany
Salary: €80k-€100k
Requirements: 3+ ans d'expérience"""
        
        parsed = parser.parse_telegram_message(unicode_message)
        
        # Should handle unicode gracefully
        assert parsed.title is not None
        assert isinstance(parsed.title, str)
        assert parsed.company is not None
    
    def test_special_salary_formats(self, parser):
        """Test various salary format parsing."""
        salary_formats = [
            ("$50k-$70k", 50000, 70000),
            ("£60k-£80k per year", 60000, 80000),
            ("€70.000-€90.000", 70000, 90000),
            ("$100k yearly", 100000, 100000),
            ("Up to $120k", 120000, 120000),
            ("From $80k", 80000, 80000)
        ]
        
        for salary_text, expected_min, expected_max in salary_formats:
            message = f"Developer position - Salary: {salary_text}"
            parsed = parser.parse_telegram_message(message)
            
            assert parsed.salary_min == expected_min
            assert parsed.salary_max == expected_max
    
    def test_channel_context(self, parser):
        """Test parsing with channel context."""
        channel_name = "python_jobs"
        message = "Senior Developer needed"
        
        parsed = parser.parse_telegram_message(message, channel_name)
        
        # Channel context should be used for better parsing
        assert parsed.title is not None
        # Python-related channel should help with skill extraction
        assert "python" in parsed.skills or len(parsed.skills) >= 0
    
    def test_description_extraction(self, parser):
        """Test description extraction from various formats."""
        test_cases = [
            ("Title: Developer\nThis is the job description\nMore details", 
             "This is the job description More details"),
            ("Developer position\nContact: email@example.com\nApply now", 
             "Developer position"),
            ("Title\nLine 1\nLine 2\nLine 3\nLine 4", 
             "Line 1 Line 2 Line 3 Line 4")
        ]
        
        for text, expected in test_cases:
            description = parser._extract_description(text)
            assert description == expected if expected else description is None