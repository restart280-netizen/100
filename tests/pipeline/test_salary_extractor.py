"""Unit tests for salary extraction module."""

import pytest
from hypothesis import given, strategies as st
from src.pipeline.salary_extractor import SalaryExtractor


class TestSalaryExtractor:
    """Test cases for SalaryExtractor class."""
    
    @pytest.fixture
    def extractor(self):
        """Create a salary extractor instance for testing."""
        return SalaryExtractor()
    
    @pytest.fixture
    def salary_samples(self):
        """Sample salary texts for testing."""
        return {
            "range_usd": "$50k-$80k per year",
            "range_eur": "€60.000-€80.000 annually", 
            "single_amount": "$120k yearly",
            "up_to_amount": "up to $100k",
            "from_amount": "from $70k",
            "monthly": "$5k-$6k per month",
            "hourly": "$50-$60 per hour",
            "complex": "Salary range: $85,000 - $115,000 USD per annum",
            "with_currency": "CAD 90k-110k",
            "no_salary": "No salary information provided",
            "unclear": "Good compensation package",
            "words": "50 thousand to 70 thousand",
            "mixed_format": "$70k-80k",
            "high_salary": "$250k-$300k",
            "low_salary": "$25k-$35k",
            "zero_salary": "$0-$0",
            "negative": "No salary - volunteer position"
        }
    
    def test_extract_range_salaries(self, extractor, salary_samples):
        """Test extraction of salary ranges."""
        test_cases = [
            (salary_samples["range_usd"], 50000, 80000, "USD", "yearly"),
            (salary_samples["range_eur"], 60000, 80000, "EUR", "yearly"),
            (salary_samples["complex"], 85000, 115000, "USD", "yearly"),
            (salary_samples["with_currency"], 90000, 110000, "CAD", "yearly"),
            (salary_samples["words"], 50000, 70000, None, "yearly"),
            (salary_samples["mixed_format"], 70000, 80000, "USD", "yearly")
        ]
        
        for text, expected_min, expected_max, expected_currency, expected_period in test_cases:
            result = extractor.extract_salary(text)
            
            assert result["raw_salary"] == text
            assert result["min_amount"] == expected_min
            assert result["max_amount"] == expected_max
            assert result["currency"] == expected_currency
            assert result["is_range"] is True
    
    def test_extract_single_salaries(self, extractor, salary_samples):
        """Test extraction of single salary amounts."""
        test_cases = [
            (salary_samples["single_amount"], 120000, 120000, "USD", "yearly"),
            (salary_samples["up_to_amount"], 100000, 100000, "USD", "yearly"),
            (salary_samples["from_amount"], 70000, 70000, "USD", "yearly"),
            (salary_samples["monthly"], 60000, 60000, "USD", "yearly"),  # Normalized to yearly
            (salary_samples["hourly"], 104000, 104000, "USD", "yearly")  # Normalized to yearly
        ]
        
        for text, expected_min, expected_max, expected_currency, expected_period in test_cases:
            result = extractor.extract_salary(text)
            
            assert result["raw_salary"] == text
            assert result["min_amount"] == expected_min
            assert result["max_amount"] == expected_max
            assert result["currency"] == expected_currency
            assert result["is_range"] is False
    
    def test_extract_no_salary(self, extractor, salary_samples):
        """Test handling of texts without salary information."""
        no_salary_texts = [
            salary_samples["no_salary"],
            salary_samples["unclear"],
            salary_samples["negative"],
            "",
            None
        ]
        
        for text in no_salary_texts:
            result = extractor.extract_salary(text)
            
            assert result["raw_salary"] is None
            assert result["min_amount"] is None
            assert result["max_amount"] is None
            assert result["currency"] is None
            assert result["is_range"] is False
    
    def test_currency_detection(self, extractor):
        """Test currency symbol and code detection."""
        test_cases = [
            ("$50k", "USD"),
            ("€60k", "EUR"),
            ("£70k", "GBP"),
            ("₹80k", "INR"),
            ("CAD 90k", "CAD"),
            ("AUD 100k", "AUD"),
            ("CHF 110k", "CHF")
        ]
        
        for text, expected_currency in test_cases:
            result = extractor.extract_salary(f"Salary: {text}")
            assert result["currency"] == expected_currency
    
    def test_period_detection(self, extractor):
        """Test payment period detection and normalization."""
        test_cases = [
            ("$5k per month", "monthly", 60000),  # 5k * 12 = 60k yearly
            ("$50 per hour", "hourly", 104000),  # 50 * 40 * 52 = 104k yearly
            ("$100k per year", "yearly", 100000),
            ("$80k annually", "yearly", 80000),
            ("$70k annum", "yearly", 70000)
        ]
        
        for text, expected_period, expected_yearly in test_cases:
            result = extractor.extract_salary(f"Salary: {text}")
            
            assert result["period"] == expected_period
            assert result["min_amount"] == expected_yearly
            assert result["max_amount"] == expected_yearly
    
    def test_find_salary_mentions(self, extractor):
        """Test finding multiple salary mentions in text."""
        text = "Salary $50k-$70k. Also competitive benefits. Up to $80k for senior roles."
        mentions = extractor._find_salary_mentions(text)
        
        assert len(mentions) >= 2
        assert "$50k-$70k" in mentions[0]
        assert "$80k" in mentions[1]
    
    def test_select_best_salary(self, extractor):
        """Test selecting the best salary from multiple mentions."""
        # Range should be preferred over single
        mentions = ["$60k", "$50k-$70k", "$80k"]
        best = extractor._select_best_salary(mentions)
        assert "$50k-$70k" in best
        
        # Currency symbols should be preferred
        mentions = ["50k-70k", "$50k-70k", "€50k-70k"]
        best = extractor._select_best_salary(mentions)
        assert "$" in best or "€" in best
    
    def test_is_likely_salary(self, extractor):
        """Test salary likelihood detection."""
        # Should detect as salary
        salary_texts = [
            "Salary: $50k-$70k per year",
            "Compensation: $80k annually",
            "$100k package",
            "60-80 thousand dollars"
        ]
        
        for text in salary_texts:
            context = f"Job posting. {text}. Apply now."
            assert extractor._is_likely_salary(text, context)
        
        # Should not detect as salary
        non_salary_texts = [
            "Phone: 555-1234",
            "Year: 2023",
            "Price: $50",
            "Age: 25-30"
        ]
        
        for text in non_salary_texts:
            context = f"Contact info. {text}. More details."
            assert not extractor._is_likely_salary(text, context)
    
    def test_extract_number(self, extractor):
        """Test number extraction from various formats."""
        test_cases = [
            ("$50k", 50000),
            ("€60.000", 60000),
            ("75,000", 75000),
            ("80 thousand", 80000),
            ("$90", 90),
            ("invalid", None),
            ("", None)
        ]
        
        for text, expected in test_cases:
            result = extractor._extract_number(text)
            assert result == expected, f"Failed for '{text}'"
    
    def test_normalize_amount(self, extractor):
        """Test amount normalization based on context."""
        test_cases = [
            (50000, "monthly", 600000),  # Monthly to yearly
            (50, "hourly", 104000),  # Hourly to yearly  
            (80000, "yearly", 80000),  # Yearly stays same
            (50000, None, 50000),  # No period stays same
        ]
        
        for amount, context, expected in test_cases:
            result = extractor._normalize_amount(amount, context)
            assert result == expected
    
    def test_edge_cases(self, extractor):
        """Test edge cases and boundary conditions."""
        # Very high salary
        result = extractor.extract_salary("$1000k")
        assert result["min_amount"] == 1000000
        
        # Very low salary
        result = extractor.extract_salary("$10k")
        assert result["min_amount"] == 10000
        
        # Zero salary
        result = extractor.extract_salary("$0")
        assert result["min_amount"] == 0
        
        # Malformed range
        result = extractor.extract_salary("$50k-")
        assert result["min_amount"] == 50000
        assert result["max_amount"] is None
    
    def test_salary_boundaries(self, extractor):
        """Test salary boundary detection."""
        # Within reasonable range
        result = extractor.extract_salary("Salary $50k-$80k")
        assert result["min_amount"] == 50000
        
        # Outside reasonable range (should still work but might not be detected as salary)
        result = extractor.extract_salary("Price $5")
        assert result["raw_salary"] is None  # Not detected as salary
    
    def test_complex_salary_text(self, extractor):
        """Test complex real-world salary texts."""
        complex_texts = [
            "We offer a competitive salary range of $85,000 - $115,000 USD per annum, plus bonuses and equity.",
            "Compensation: $90k-$120k base salary + performance bonus + stock options",
            "Salary: CAD 75k-95k per year based on experience",
            "Up to $130k for senior candidates, $80k-$100k for mid-level"
        ]
        
        for text in complex_texts:
            result = extractor.extract_salary(text)
            
            # Should extract some meaningful salary information
            assert result["raw_salary"] is not None
            assert result["min_amount"] is not None
            assert result["max_amount"] is not None
    
    def test_international_formats(self, extractor):
        """Test international salary formats."""
        international_texts = [
            "€60.000-€80.000 per jaar",  # Dutch
            "£50k-£70k per annum",  # British
            "₹15,00,000-₹20,00,000 annually",  # Indian
            "CHF 100k-120k pro Jahr"  # Swiss/German
        ]
        
        for text in international_texts:
            result = extractor.extract_salary(text)
            
            # Should handle international formats
            if result["raw_salary"] is not None:
                assert result["min_amount"] is not None
                assert result["currency"] is not None
    
    @given(st.text(min_size=1, max_size=100))
    def test_fuzz_salary_extraction(self, extractor, random_text):
        """Test salary extraction with random inputs using hypothesis."""
        try:
            result = extractor.extract_salary(random_text)
            
            # Should not crash
            assert isinstance(result, dict)
            assert "raw_salary" in result
            assert "min_amount" in result
            assert "max_amount" in result
            
            # If salary found, amounts should be reasonable
            if result["raw_salary"] is not None:
                assert isinstance(result["min_amount"], (int, type(None)))
                assert isinstance(result["max_amount"], (int, type(None)))
                
        except Exception as e:
            pytest.fail(f"Salary extraction failed for input '{random_text}': {e}")
    
    def test_is_salary_mention(self, extractor):
        """Test salary mention detection."""
        salary_mentions = [
            "$50k-$70k",
            "Salary: $80k",
            "Compensation package",
            "60-80 thousand"
        ]
        
        non_salary_mentions = [
            "Contact us",
            "Apply now",
            "Job description",
            "Company info"
        ]
        
        for text in salary_mentions:
            assert extractor.is_salary_mention(text), f"Should detect salary: '{text}'"
        
        for text in non_salary_mentions:
            assert not extractor.is_salary_mention(text), f"Should not detect salary: '{text}'"
    
    def test_salary_context_analysis(self, extractor):
        """Test salary detection in different contexts."""
        contexts = [
            ("$50k salary", True),
            ("$50k price", False),
            ("Salary $50k", True),
            ("Cost $50k", False),
            ("Earn $50k", True),
            ("Pay $50k", True)
        ]
        
        for text, expected in contexts:
            result = extractor.extract_salary(text)
            has_salary = result["raw_salary"] is not None
            assert has_salary == expected, f"Context test failed for '{text}'"
    
    def test_multiple_currencies(self, extractor):
        """Test handling multiple currencies in same text."""
        text = "Salary $80k-$100k USD or €70k-€90k EUR"
        result = extractor.extract_salary(text)
        
        # Should extract the first/primary salary
        assert result["currency"] in ["USD", "EUR"]
        assert result["min_amount"] is not None
    
    def test_mixed_format_ranges(self, extractor):
        """Test mixed format salary ranges."""
        mixed_formats = [
            "$50k-80k",  # Missing second currency symbol
            "€60k-€70,000",  # Mixed k and full format
            "$75,000-$90k",  # Mixed full and k format
        ]
        
        for text in mixed_formats:
            result = extractor.extract_salary(text)
            
            assert result["raw_salary"] is not None
            assert result["min_amount"] is not None
            assert result["max_amount"] is not None
            assert result["is_range"] is True