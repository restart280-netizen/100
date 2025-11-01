"""Unit tests for vacancy deduplication module."""

import pytest
from hypothesis import given, strategies as st, assume
from src.pipeline.deduplicator import VacancyDeduplicator, VacancySignature, DuplicateMatch
from src.pipeline.parser import ParsedVacancy


class TestVacancyDeduplicator:
    """Test cases for VacancyDeduplicator class."""
    
    @pytest.fixture
    def deduplicator(self):
        """Create a deduplicator instance for testing."""
        return VacancyDeduplicator()
    
    @pytest.fixture
    def sample_vacancies(self):
        """Sample vacancies for testing deduplication."""
        return {
            "original": ParsedVacancy(
                title="Senior Python Developer",
                company="Tech Corp",
                location="San Francisco, CA",
                description="Looking for experienced Python developer with Django and AWS experience.",
                salary_min=120000,
                salary_max=150000,
                salary_currency="USD",
                skills=["python", "django", "aws"]
            ),
            "duplicate": ParsedVacancy(
                title="Senior Python Developer",
                company="Tech Corp",
                location="San Francisco, CA",
                description="Experienced Python developer needed. Django and AWS required.",
                salary_min=120000,
                salary_max=150000,
                salary_currency="USD",
                skills=["python", "django", "aws"]
            ),
            "similar": ParsedVacancy(
                title="Python Developer",
                company="Tech Corp",
                location="Remote",
                description="Python developer position with Django experience.",
                salary_min=110000,
                salary_max=140000,
                salary_currency="USD",
                skills=["python", "django"]
            ),
            "different": ParsedVacancy(
                title="Frontend Developer",
                company="Design Studio",
                location="New York, NY",
                description="React developer needed for frontend projects.",
                salary_min=100000,
                salary_max=130000,
                salary_currency="USD",
                skills=["react", "javascript"]
            ),
            "same_title_diff_company": ParsedVacancy(
                title="Senior Python Developer",
                company="StartupXYZ",
                location="Remote",
                description="Senior Python role with cloud experience.",
                salary_min=130000,
                salary_max=160000,
                salary_currency="USD",
                skills=["python", "cloud"]
            ),
            "salary_variant": ParsedVacancy(
                title="Senior Python Developer",
                company="Tech Corp",
                location="San Francisco, CA",
                description="Python developer with Django and AWS.",
                salary_min=125000,
                salary_max=155000,
                salary_currency="USD",
                skills=["python", "django", "aws"]
            ),
            "location_variant": ParsedVacancy(
                title="Senior Python Developer",
                company="Tech Corp", 
                location="Remote - San Francisco",
                description="Python developer with Django and AWS experience.",
                salary_min=120000,
                salary_max=150000,
                salary_currency="USD",
                skills=["python", "django", "aws"]
            )
        }
    
    def test_create_signature(self, deduplicator, sample_vacancies):
        """Test creation of vacancy signatures."""
        vacancy = sample_vacancies["original"]
        signature = deduplicator.create_signature(vacancy, "vac-001")
        
        assert isinstance(signature, VacancySignature)
        assert signature.title_hash is not None
        assert signature.company_hash is not None
        assert signature.content_hash is not None
        assert signature.salary_hash is not None
        assert signature.location_hash is not None
        assert signature.combined_hash is not None
        
        assert signature.normalized_title == "senior python developer"
        assert signature.normalized_company == "tech corp"
        assert signature.salary_range == (120000, 150000)
        assert "san" in signature.location_tokens
        assert "francisco" in signature.location_tokens
        
        # Signature should be stored
        assert "vac-001" in deduplicator.signatures
        assert deduplicator.signatures["vac-001"] == signature
    
    def test_exact_duplicate_detection(self, deduplicator, sample_vacancies):
        """Test detection of exact duplicates."""
        # Add original vacancy
        original = sample_vacancies["original"]
        deduplicator.create_signature(original, "vac-001")
        
        # Check for exact duplicate
        duplicate = sample_vacancies["duplicate"]
        duplicates = deduplicator.find_duplicates(duplicate, "vac-002")
        
        assert len(duplicates) == 1
        assert duplicates[0].vacancy_id == "vac-001"
        assert duplicates[0].similarity_score > 0.9
        assert duplicates[0].match_type == "high"
        assert "title" in duplicates[0].matched_fields
        assert "company" in duplicates[0].matched_fields
    
    def test_similar_vacancy_detection(self, deduplicator, sample_vacancies):
        """Test detection of similar vacancies."""
        # Add original vacancy
        original = sample_vacancies["original"]
        deduplicator.create_signature(original, "vac-001")
        
        # Check for similar vacancy
        similar = sample_vacancies["similar"]
        duplicates = deduplicator.find_duplicates(similar, "vac-002")
        
        assert len(duplicates) == 1
        assert duplicates[0].vacancy_id == "vac-001"
        assert duplicates[0].similarity_score > 0.7  # Should be medium similarity
        assert duplicates[0].match_type in ["medium", "high"]
        assert "company" in duplicates[0].matched_fields
    
    def test_different_vacancy_no_duplicate(self, deduplicator, sample_vacancies):
        """Test that different vacancies are not detected as duplicates."""
        # Add original vacancy
        original = sample_vacancies["original"]
        deduplicator.create_signature(original, "vac-001")
        
        # Check different vacancy
        different = sample_vacancies["different"]
        duplicates = deduplicator.find_duplicates(different, "vac-002")
        
        # Should have no duplicates above threshold
        assert len(duplicates) == 0 or duplicates[0].similarity_score < 0.5
    
    def test_same_title_different_company(self, deduplicator, sample_vacancies):
        """Test vacancies with same title but different companies."""
        # Add original vacancy
        original = sample_vacancies["original"]
        deduplicator.create_signature(original, "vac-001")
        
        # Check same title, different company
        same_title = sample_vacancies["same_title_diff_company"]
        duplicates = deduplicator.find_duplicates(same_title, "vac-002")
        
        assert len(duplicates) == 1
        assert duplicates[0].similarity_score > 0.5  # Some similarity due to title
        assert "title" in duplicates[0].matched_fields
        assert "company" not in duplicates[0].matched_fields
    
    def test_salary_variant_detection(self, deduplicator, sample_vacancies):
        """Test detection with salary variations."""
        # Add original vacancy
        original = sample_vacancies["original"]
        deduplicator.create_signature(original, "vac-001")
        
        # Check salary variant
        salary_variant = sample_vacancies["salary_variant"]
        duplicates = deduplicator.find_duplicates(salary_variant, "vac-002")
        
        assert len(duplicates) == 1
        assert duplicates[0].similarity_score > 0.8  # High similarity despite salary difference
        assert duplicates[0].match_type == "high"
    
    def test_location_variant_detection(self, deduplicator, sample_vacancies):
        """Test detection with location variations."""
        # Add original vacancy
        original = sample_vacancies["original"]
        deduplicator.create_signature(original, "vac-001")
        
        # Check location variant
        location_variant = sample_vacancies["location_variant"]
        duplicates = deduplicator.find_duplicates(location_variant, "vac-002")
        
        assert len(duplicates) == 1
        assert duplicates[0].similarity_score > 0.8  # High similarity despite location difference
        assert "location" in duplicates[0].matched_fields
    
    def test_is_duplicate_method(self, deduplicator, sample_vacancies):
        """Test the is_duplicate convenience method."""
        # Add original vacancy
        original = sample_vacancies["original"]
        deduplicator.create_signature(original, "vac-001")
        
        # Test with duplicate
        duplicate = sample_vacancies["duplicate"]
        assert deduplicator.is_duplicate(duplicate, "vac-002")
        
        # Test with different vacancy
        different = sample_vacancies["different"]
        assert not deduplicator.is_duplicate(different, "vac-003")
    
    def test_get_best_duplicate_match(self, deduplicator, sample_vacancies):
        """Test getting the best duplicate match."""
        # Add multiple similar vacancies
        original = sample_vacancies["original"]
        similar = sample_vacancies["similar"]
        
        deduplicator.create_signature(original, "vac-001")
        deduplicator.create_signature(similar, "vac-002")
        
        # Check for best match
        duplicate = sample_vacancies["duplicate"]
        best_match = deduplicator.get_best_duplicate_match(duplicate, "vac-003")
        
        assert best_match is not None
        assert best_match.vacancy_id in ["vac-001", "vac-002"]
        assert best_match.similarity_score > 0.7
    
    def test_multiple_duplicates(self, deduplicator, sample_vacancies):
        """Test handling multiple potential duplicates."""
        # Add multiple vacancies
        original = sample_vacancies["original"]
        similar = sample_vacancies["similar"]
        same_title = sample_vacancies["same_title_diff_company"]
        
        deduplicator.create_signature(original, "vac-001")
        deduplicator.create_signature(similar, "vac-002")
        deduplicator.create_signature(same_title, "vac-003")
        
        # Check for all duplicates
        duplicate = sample_vacancies["duplicate"]
        duplicates = deduplicator.find_duplicates(duplicate, "vac-004")
        
        assert len(duplicates) >= 2
        
        # Should be sorted by similarity (highest first)
        assert duplicates[0].similarity_score >= duplicates[1].similarity_score
    
    def test_signature_management(self, deduplicator, sample_vacancies):
        """Test signature management methods."""
        vacancy = sample_vacancies["original"]
        
        # Create signature
        signature = deduplicator.create_signature(vacancy, "vac-001")
        assert deduplicator.get_signature_count() == 1
        
        # Remove signature
        removed = deduplicator.remove_signature("vac-001")
        assert removed is True
        assert deduplicator.get_signature_count() == 0
        
        # Try to remove non-existent signature
        removed = deduplicator.remove_signature("vac-999")
        assert removed is False
        
        # Clear all signatures
        deduplicator.create_signature(vacancy, "vac-001")
        deduplicator.create_signature(vacancy, "vac-002")
        assert deduplicator.get_signature_count() == 2
        
        deduplicator.clear_signatures()
        assert deduplicator.get_signature_count() == 0
    
    def test_text_similarity_calculation(self, deduplicator):
        """Test text similarity calculation."""
        # Exact match
        similarity = deduplicator._text_similarity("hello world", "hello world")
        assert similarity == 1.0
        
        # Completely different
        similarity = deduplicator._text_similarity("hello", "world")
        assert similarity < 0.5
        
        # Some similarity
        similarity = deduplicator._text_similarity("hello world", "hello there")
        assert similarity > 0.5
        
        # Empty strings
        similarity = deduplicator._text_similarity("", "")
        assert similarity == 0.0
        
        similarity = deduplicator._text_similarity("hello", "")
        assert similarity == 0.0
    
    def test_salary_similarity_calculation(self, deduplicator):
        """Test salary similarity calculation."""
        # Identical ranges
        similarity = deduplicator._salary_similarity((100000, 120000), (100000, 120000))
        assert similarity == 1.0
        
        # Overlapping ranges
        similarity = deduplicator._salary_similarity((100000, 120000), (110000, 130000))
        assert similarity > 0.5
        
        # No overlap
        similarity = deduplicator._salary_similarity((80000, 90000), (100000, 110000))
        assert similarity == 0.0
        
        # One side None
        similarity = deduplicator._salary_similarity(None, (100000, 120000))
        assert similarity == 0.0
        
        similarity = deduplicator._salary_similarity((100000, 120000), None)
        assert similarity == 0.0
    
    def test_location_similarity_calculation(self, deduplicator):
        """Test location similarity calculation."""
        # Identical locations
        similarity = deduplicator._location_similarity({"san", "francisco"}, {"san", "francisco"})
        assert similarity == 1.0
        
        # Partial overlap
        similarity = deduplicator._location_similarity({"san", "francisco"}, {"san", "jose"})
        assert similarity == 0.5
        
        # No overlap
        similarity = deduplicator._location_similarity({"san", "francisco"}, {"new", "york"})
        assert similarity == 0.0
        
        # Empty sets
        similarity = deduplicator._location_similarity(set(), set())
        assert similarity == 1.0  # Both empty considered identical
        
        similarity = deduplicator._location_similarity({"san"}, set())
        assert similarity == 0.0
    
    def test_text_normalization(self, deduplicator):
        """Test text normalization for comparison."""
        test_cases = [
            ("Hello World!", "hello world"),
            ("The Quick Brown Fox", "quick brown fox"),  # Stop words removed
            ("Python Developer", "python developer"),
            ("Company, Inc.", "company inc"),
            ("Multiple   spaces", "multiple spaces"),
            ("UPPERCASE", "uppercase")
        ]
        
        for input_text, expected in test_cases:
            normalized = deduplicator._normalize_text(input_text, remove_stop_words=False)
            assert normalized == expected, f"Failed for '{input_text}'"
        
        # With stop words removal
        normalized_with_stop = deduplicator._normalize_text("The quick brown fox", remove_stop_words=True)
        assert "quick" in normalized_with_stop
        assert "brown" in normalized_with_stop
        assert "fox" in normalized_with_stop
        assert "the" not in normalized_with_stop
    
    def test_company_normalization(self, deduplicator):
        """Test company name normalization."""
        test_cases = [
            ("Tech Corp", "tech corp"),
            ("Company, Inc.", "company inc"),
            ("Systems LLC", "systems llc"),
            ("Technology Solutions", "tech solutions"),
            ("Cloud Systems, Inc.", "cloud sys inc")
        ]
        
        for input_text, expected in test_cases:
            normalized = deduplicator._normalize_company(input_text)
            assert normalized == expected, f"Failed for '{input_text}'"
    
    def test_location_normalization(self, deduplicator):
        """Test location normalization."""
        test_cases = [
            ("Remote", "remote"),
            ("Work from home", "remote"),
            ("San Francisco, CA", "san francisco ca"),
            ("Hybrid position", "hybrid"),
            ("On-site office", "onsite")
        ]
        
        for input_text, expected in test_cases:
            normalized = deduplicator._normalize_location(input_text)
            assert normalized == expected, f"Failed for '{input_text}'"
    
    def test_hash_creation(self, deduplicator):
        """Test hash creation for signatures."""
        # Same text should produce same hash
        text = "test text"
        hash1 = deduplicator._create_hash(text)
        hash2 = deduplicator._create_hash(text)
        assert hash1 == hash2
        
        # Different text should produce different hash
        hash3 = deduplicator._create_hash("different text")
        assert hash1 != hash3
        
        # Hash should be consistent
        assert len(hash1) == 32  # MD5 hash length
    
    def test_threshold_behavior(self, deduplicator, sample_vacancies):
        """Test behavior with different similarity thresholds."""
        # Create custom deduplicator with different thresholds
        high_threshold_dedup = VacancyDeduplicator(
            high_similarity_threshold=0.95,
            medium_similarity_threshold=0.80,
            low_similarity_threshold=0.60
        )
        
        # Add original vacancy
        original = sample_vacancies["original"]
        high_threshold_dedup.create_signature(original, "vac-001")
        
        # Test with similar vacancy (should not be duplicate at high threshold)
        similar = sample_vacancies["similar"]
        is_duplicate = high_threshold_dedup.is_duplicate(similar, "vac-002")
        assert not is_duplicate  # Should not be duplicate at 95% threshold
        
        # But should find some matches
        duplicates = high_threshold_dedup.find_duplicates(similar, "vac-002")
        assert len(duplicates) > 0
        assert duplicates[0].similarity_score < 0.95
    
    def test_edge_cases(self, deduplicator):
        """Test edge cases and boundary conditions."""
        # Empty vacancy
        empty_vacancy = ParsedVacancy(title="", company="", location="", description="")
        signature = deduplicator.create_signature(empty_vacancy, "empty-001")
        
        assert signature.normalized_title == ""
        assert signature.normalized_company == ""
        assert signature.location_tokens == set()
        
        # Vacancy with minimal data
        minimal_vacancy = ParsedVacancy(title="Job")
        signature = deduplicator.create_signature(minimal_vacancy, "minimal-001")
        
        assert signature.normalized_title == "job"
        
        # Test with None values
        none_vacancy = ParsedVacancy(
            title=None,
            company=None,
            location=None,
            description=None
        )
        signature = deduplicator.create_signature(none_vacancy, "none-001")
        assert signature.normalized_title == ""
    
    def test_self_duplicate_detection(self, deduplicator, sample_vacancies):
        """Test that a vacancy is not detected as duplicate of itself."""
        vacancy = sample_vacancies["original"]
        deduplicator.create_signature(vacancy, "vac-001")
        
        # Check for duplicates with same ID
        duplicates = deduplicator.find_duplicates(vacancy, "vac-001")
        assert len(duplicates) == 0  # Should not detect self as duplicate
    
    @given(st.text(min_size=1, max_size=100))
    def test_fuzz_text_normalization(self, deduplicator, random_text):
        """Test text normalization with random inputs using hypothesis."""
        try:
            normalized = deduplicator._normalize_text(random_text)
            
            # Should not crash
            assert isinstance(normalized, str)
            
            # Should not have excessive whitespace
            assert "   " not in normalized
            
        except Exception as e:
            pytest.fail(f"Text normalization failed for input '{random_text}': {e}")
    
    @given(st.text(min_size=5, max_size=50), st.text(min_size=5, max_size=50))
    def test_fuzz_similarity_calculation(self, deduplicator, text1, text2):
        """Test similarity calculation with random inputs using hypothesis."""
        try:
            similarity = deduplicator._text_similarity(text1, text2)
            
            # Should not crash
            assert isinstance(similarity, float)
            assert 0.0 <= similarity <= 1.0
            
        except Exception as e:
            pytest.fail(f"Similarity calculation failed for inputs '{text1}' and '{text2}': {e}")
    
    def test_large_scale_deduplication(self, deduplicator):
        """Test deduplication performance with many signatures."""
        # Create many similar vacancies
        base_vacancy = ParsedVacancy(
            title="Software Developer",
            company="Tech Company",
            location="Remote",
            description="Developer position"
        )
        
        # Add many signatures
        for i in range(100):
            deduplicator.create_signature(base_vacancy, f"vac-{i}")
        
        # Test finding duplicates
        test_vacancy = ParsedVacancy(
            title="Software Developer",
            company="Tech Company", 
            location="Remote",
            description="Developer position needed"
        )
        
        duplicates = deduplicator.find_duplicates(test_vacancy, "test-vac")
        
        # Should find many duplicates
        assert len(duplicates) > 0
        assert all(dup.similarity_score > 0.7 for dup in duplicates[:10])  # Top 10 should be high similarity
    
    def test_unicode_handling(self, deduplicator):
        """Test handling of unicode characters in signatures."""
        unicode_vacancy = ParsedVacancy(
            title="Développeur Python",
            company="Société Tech",
            location="München, Germany",
            description="Développeur Python avec expérience Django"
        )
        
        signature = deduplicator.create_signature(unicode_vacancy, "unicode-001")
        
        # Should handle unicode gracefully
        assert isinstance(signature.title_hash, str)
        assert isinstance(signature.company_hash, str)
        assert len(signature.title_hash) == 32
        assert len(signature.company_hash) == 32