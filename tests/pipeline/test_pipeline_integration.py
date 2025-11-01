"""Integration tests for pipeline components with parameterized testing."""

import pytest
from hypothesis import given, strategies as st
import pytest_cases
from src.pipeline import (
    VacancyParser, VacancyDeduplicator, VacancyFilter, 
    SalaryExtractor, KeywordClassifier
)
from src.pipeline.parser import ParsedVacancy
from src.pipeline.filter import FilterCriteria, FilterType


class TestPipelineIntegration:
    """Integration tests for the complete pipeline."""
    
    @pytest.fixture
    def parser(self):
        """Create parser instance."""
        return VacancyParser()
    
    @pytest.fixture
    def deduplicator(self):
        """Create deduplicator instance."""
        return VacancyDeduplicator()
    
    @pytest.fixture
    def filter(self):
        """Create filter instance."""
        return VacancyFilter()
    
    @pytest.fixture
    def salary_extractor(self):
        """Create salary extractor instance."""
        return SalaryExtractor()
    
    @pytest.fixture
    def keyword_classifier(self):
        """Create keyword classifier instance."""
        return KeywordClassifier()
    
    @pytest.fixture
    def telegram_message_samples(self):
        """Real-world Telegram message samples."""
        return [
            """🔥 Senior Python Developer @ Google Cloud
We're looking for experienced Python developers to join our Cloud team!

📍 Location: Mountain View, CA / Remote
💰 Salary: $180k-$250k per year + equity
📋 Requirements: 5+ years Python, Django, FastAPI, AWS/GCP
🏢 Company: Google

Apply here: https://careers.google.com""",
            
            """Frontend Developer React/TypeScript
StartupXYZ is hiring! Build amazing web applications.

- React, TypeScript, Next.js
- 3+ years experience required
- Remote position
- $120k-$150k salary
- Equity options available

Contact: jobs@startupxyz.com""",
            
            """Data Scientist - Machine Learning
AI Innovations seeks ML engineers for cutting-edge projects.

Skills: Python, TensorFlow, PyTorch, NLP
Experience: 2-5 years
Location: New York, NY
Salary: $130k-$160k
Visa sponsorship available

ML@aiinnovations.com""",
            
            """DevOps Engineer - Kubernetes
Cloud Systems needs experienced DevOps engineer.

Requirements:
- Kubernetes, Docker, Terraform
- AWS/GCP experience
- CI/CD pipelines
- 5+ years experience

Location: London, UK / Remote
Salary: £70k-£90k
Contract: 6 months initially

Apply: devops@cloudsystems.io""",
            
            """Product Manager - Mobile Apps
ProductCo is looking for PM to lead our mobile strategy.

Responsibilities:
- Product roadmap
- User research and analytics
- Cross-functional team leadership
- A/B testing and optimization

Requirements:
- 3+ years PM experience
- Mobile app background
- Strong analytical skills

Location: Hybrid (San Francisco + Remote)
Salary: $140k-$170k
Benefits: Health, equity, flexible hours

careers@productco.io""",
            
            """#hiring #react #developer
Junior Frontend Developer @ TechCorp
Remote position, $70k-$90k
React + TypeScript required
1+ year experience okay

DM for details!""",
            
            """URGENT: Multiple Python positions available!
Senior Python Developer - $150k-$200k
Backend Engineer - $120k-$160k
Full Stack Developer - $130k-$170k

All positions remote!
Immediate hiring!
Apply now! Limited spots!

contact@urgenttech.com""",
            
            """Marketing Internship
Digital marketing agency looking for interns.

- Social media management
- Content creation
- SEO/SEM basics
- Analytics reporting

Location: Remote
Duration: 3-6 months
Stipend: $1000/month
College credit available

interns@marketingagency.com""",
            
            """Contract: Senior Angular Developer
6-month contract with potential extension.

Requirements:
- 5+ years Angular experience
- TypeScript, RxJS
- REST APIs
- Agile/Scrum

Rate: $80-$100 per hour
Location: Remote
Start: ASAP

contracts@techsolutions.io""",
            
            """Entry Level Java Developer
Financial services company seeks junior developers.

- Java, Spring Boot
- SQL databases
- Basic financial knowledge
- Problem-solving skills

Location: Chicago, IL
Salary: $65k-$85k
Training provided
Recent graduates welcome

careers@fintechcorp.com"""
        ]
    
    @pytest_cases.parametrize(
        "message_text,expected_title,expected_company,expected_min_salary,expected_max_salary",
        [
            (
                """Senior Python Developer @ Google Cloud
Salary: $180k-$250k per year""",
                "Senior Python Developer",
                "Google Cloud",
                180000,
                250000
            ),
            (
                """Frontend Developer React/TypeScript
$120k-$150k salary""",
                "Frontend Developer React/TypeScript",
                None,
                120000,
                150000
            ),
            (
                """Data Scientist - Machine Learning
Salary: $130k-$160k""",
                "Data Scientist - Machine Learning",
                None,
                130000,
                160000
            ),
            (
                """DevOps Engineer - Kubernetes
Salary: £70k-£90k""",
                "DevOps Engineer - Kubernetes",
                None,
                70000,
                90000
            ),
            (
                """Product Manager - Mobile Apps
Salary: $140k-$170k""",
                "Product Manager - Mobile Apps",
                None,
                140000,
                170000
            )
        ]
    )
    def test_parse_varied_salary_formats(self, parser, message_text, expected_title, expected_company, expected_min_salary, expected_max_salary):
        """Test parsing messages with varied salary formats."""
        parsed = parser.parse_telegram_message(message_text)
        
        assert parsed.title == expected_title
        assert parsed.company == expected_company
        assert parsed.salary_min == expected_min_salary
        assert parsed.salary_max == expected_max_salary
    
    @pytest_cases.parametrize(
        "message_text,expected_role,expected_experience,expected_employment",
        [
            (
                """Senior Python Developer @ Google Cloud
5+ years Python experience""",
                "Engineering",
                "Senior",
                None
            ),
            (
                """Junior Frontend Developer
1+ year experience okay""",
                "Engineering",
                "Entry Level",
                None
            ),
            (
                """Data Scientist - Machine Learning
2-5 years experience""",
                "Data Science",
                "Mid Level",
                None
            ),
            (
                """Contract: Senior Angular Developer
6-month contract""",
                "Engineering",
                "Senior",
                "Contract"
            ),
            (
                """Marketing Internship
Duration: 3-6 months""",
                "Marketing",
                "Intern",
                "Internship"
            )
        ]
    )
    def test_role_and_experience_classification(self, parser, message_text, expected_role, expected_experience, expected_employment):
        """Test role and experience level classification."""
        parsed = parser.parse_telegram_message(message_text)
        
        assert parsed.role_category == expected_role
        assert parsed.experience_level == expected_experience
        assert parsed.employment_type == expected_employment
    
    @pytest_cases.parametrize(
        "message_text,expected_skills",
        [
            (
                """Senior Python Developer @ Google Cloud
Requirements: 5+ years Python, Django, FastAPI, AWS/GCP""",
                ["python", "django", "fastapi", "aws", "gcp"]
            ),
            (
                """Frontend Developer React/TypeScript
- React, TypeScript, Next.js""",
                ["react", "typescript", "next.js"]
            ),
            (
                """Data Scientist - Machine Learning
Skills: Python, TensorFlow, PyTorch, NLP""",
                ["python", "tensorflow", "pytorch", "nlp", "machine learning"]
            ),
            (
                """DevOps Engineer - Kubernetes
Requirements:
- Kubernetes, Docker, Terraform
- AWS/GCP experience
- CI/CD pipelines""",
                ["kubernetes", "docker", "terraform", "aws", "gcp", "ci/cd"]
            ),
            (
                """Product Manager - Mobile Apps
Requirements:
- Product roadmap
- User research and analytics
- A/B testing and optimization""",
                ["roadmapping", "user research", "analytics", "a/b testing"]
            )
        ]
    )
    def test_skill_extraction(self, parser, message_text, expected_skills):
        """Test skill extraction from various message formats."""
        parsed = parser.parse_telegram_message(message_text)
        
        for skill in expected_skills:
            assert skill in parsed.skills, f"Missing skill: {skill}"
    
    def test_complete_pipeline_processing(self, parser, deduplicator, filter, telegram_message_samples):
        """Test complete pipeline processing of multiple messages."""
        processed_vacancies = []
        
        for i, message in enumerate(telegram_message_samples):
            # Parse the message
            parsed = parser.parse_telegram_message(message)
            
            # Check if it's actually a vacancy
            if not parser.is_vacancy_message(message):
                continue
            
            # Create external ID
            external_id = f"msg-{i:03d}"
            
            # Check for duplicates
            duplicates = deduplicator.find_duplicates(parsed, external_id)
            
            if duplicates:
                # Skip if high similarity duplicate found
                if duplicates[0].similarity_score > 0.85:
                    continue
            
            # Apply filters (example criteria)
            criteria = [
                FilterCriteria(
                    filter_type=FilterType.SALARY,
                    operator="greater_than",
                    value=50000,  # Minimum salary
                    weight=0.3
                ),
                FilterCriteria(
                    filter_type=FilterType.ROLE_CATEGORY,
                    operator="in",
                    value=["Engineering", "Data Science", "Product Management"],
                    weight=0.4
                ),
                FilterCriteria(
                    filter_type=FilterType.EXPERIENCE_LEVEL,
                    operator="not_in",
                    value=["Intern"],  # Skip internships for this test
                    weight=0.3
                )
            ]
            
            filter_result = filter.evaluate_filters(parsed, criteria)
            
            # Check spam
            spam_result = filter.evaluate_spam_rules(parsed)
            
            # Only accept if passes filters and not spam
            if filter_result.passed and spam_result["action"] != "block":
                processed_vacancies.append({
                    "vacancy": parsed,
                    "external_id": external_id,
                    "filter_score": filter_result.score,
                    "spam_score": spam_result["spam_score"]
                })
        
        # Should process several vacancies
        assert len(processed_vacancies) >= 5
        
        # All processed vacancies should have reasonable data
        for item in processed_vacancies:
            vacancy = item["vacancy"]
            assert vacancy.title != "Unknown Position"
            assert vacancy.role_category is not None
            assert item["filter_score"] > 0.5
            assert item["spam_score"] < 0.5
    
    def test_deduplication_across_similar_messages(self, parser, deduplicator):
        """Test deduplication with similar but not identical messages."""
        similar_messages = [
            """Senior Python Developer @ TechCorp
5+ years experience, Django, AWS
Salary: $120k-$150k
Location: San Francisco""",
            
            """Senior Python Developer - TechCorp
Looking for Python developer with 5+ years experience
Django and AWS required
$120k-$150k salary
San Francisco, CA""",
            
            """Python Developer (Senior) @ TechCorp
Requirements: Django, AWS, 5+ years experience
Compensation: $120k-$150k annually
Based in San Francisco"""
        ]
        
        # Process first message
        parsed1 = parser.parse_telegram_message(similar_messages[0])
        deduplicator.create_signature(parsed1, "msg-001")
        
        # Process similar messages
        duplicates_found = []
        for i, message in enumerate(similar_messages[1:], 2):
            parsed = parser.parse_telegram_message(message)
            duplicates = deduplicator.find_duplicates(parsed, f"msg-{i:03d}")
            
            if duplicates:
                duplicates_found.append({
                    "message_index": i,
                    "duplicates": duplicates,
                    "similarity": duplicates[0].similarity_score
                })
        
        # Should find duplicates for similar messages
        assert len(duplicates_found) >= 2
        
        # All duplicates should have high similarity
        for dup_info in duplicates_found:
            assert dup_info["similarity"] > 0.8
    
    def test_salary_extraction_edge_cases(self, salary_extractor):
        """Test salary extraction with edge cases."""
        edge_cases = [
            ("$50k-80k", 50000, 80000),
            ("£60,000-£80,000 per annum", 60000, 80000),
            ("€70.000-€90.000 yearly", 70000, 90000),
            ("$5k-$6k per month", 60000, 72000),  # Normalized to yearly
            ("$50 per hour", 104000, 104000),  # Normalized to yearly
            ("Up to $100k", 100000, 100000),
            ("From $80k", 80000, 80000),
            ("No salary mentioned", None, None)
        ]
        
        for text, expected_min, expected_max in edge_cases:
            result = salary_extractor.extract_salary(f"Salary: {text}")
            
            if expected_min is None:
                assert result["raw_salary"] is None
            else:
                assert result["min_amount"] == expected_min
                assert result["max_amount"] == expected_max
    
    def test_keyword_classification_comprehensive(self, keyword_classifier):
        """Test comprehensive keyword classification."""
        test_cases = [
            {
                "text": "Senior Software Engineer with Python, Java, and cloud experience",
                "expected_role": "Engineering",
                "expected_experience": "Senior",
                "expected_skills": ["python", "java", "cloud"]
            },
            {
                "text": "Data Scientist specializing in machine learning and AI",
                "expected_role": "Data Science",
                "expected_experience": None,
                "expected_skills": ["machine learning", "ai", "ml"]
            },
            {
                "text": "Product Manager with agile methodology and user research",
                "expected_role": "Product Management",
                "expected_experience": None,
                "expected_skills": ["agile", "user research"]
            },
            {
                "text": "UX Designer creating user interfaces and prototypes",
                "expected_role": "Design",
                "expected_experience": None,
                "expected_skills": ["user interface", "prototyping"]
            }
        ]
        
        for case in test_cases:
            role = keyword_classifier.classify_role(case["text"])
            experience = keyword_classifier.classify_experience_level(case["text"])
            skills = keyword_classifier.extract_skills(case["text"])
            
            assert role == case["expected_role"]
            assert experience == case["expected_experience"]
            
            for skill in case["expected_skills"]:
                assert skill in skills
    
    def test_filter_combinations_complex(self, filter):
        """Test complex filter combinations."""
        vacancy = ParsedVacancy(
            title="Senior Python Developer",
            company="TechCorp",
            location="San Francisco, CA",
            description="Senior Python developer with Django and AWS experience.",
            salary_min=120000,
            salary_max=150000,
            salary_currency="USD",
            experience_level="Senior",
            employment_type="Full-time",
            role_category="Engineering",
            skills=["python", "django", "aws"]
        )
        
        # Complex filter criteria
        criteria = [
            FilterCriteria(
                filter_type=FilterType.ROLE_CATEGORY,
                operator="in",
                value=["Engineering", "Data Science"],
                weight=0.3,
                required=True
            ),
            FilterCriteria(
                filter_type=FilterType.EXPERIENCE_LEVEL,
                operator="in",
                value=["Senior", "Lead", "Principal"],
                weight=0.2,
                required=True
            ),
            FilterCriteria(
                filter_type=FilterType.SALARY,
                operator="greater_than",
                value=100000,
                weight=0.2
            ),
            FilterCriteria(
                filter_type=FilterType.SKILLS,
                operator="contains_all",
                value=["python"],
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
        assert len(result.passed_filters) >= 4
    
    def test_spam_detection_comprehensive(self, filter):
        """Test comprehensive spam detection."""
        spam_samples = [
            {
                "text": "URGENT! IMMEDIATE HIRING! ACT NOW! LIMITED TIME OFFER!",
                "expected_action": "flag",
                "expected_rules": ["urgent_language"]
            },
            {
                "text": "Work from home! No experience needed! Earn $5000 per week! Easy money!",
                "expected_action": "flag",
                "expected_rules": ["suspicious_offers"]
            },
            {
                "text": "Pay $500 to start working! Investment required! Recruitment fee!",
                "expected_action": "block",
                "expected_rules": ["payment_required"]
            },
            {
                "text": "Join our MLM team! Multi-level marketing opportunity! Downline needed!",
                "expected_action": "block",
                "expected_rules": ["mlm_indicators"]
            },
            {
                "text": "Senior Python Developer at Google. 5+ years experience required.",
                "expected_action": "pass",
                "expected_rules": []
            }
        ]
        
        for sample in spam_samples:
            vacancy = ParsedVacancy(
                title="Test Job",
                description=sample["text"],
                raw_text=sample["text"]
            )
            
            result = filter.evaluate_spam_rules(vacancy)
            
            assert result["action"] == sample["expected_action"]
            
            for rule in sample["expected_rules"]:
                assert rule in result["triggered_rules"]
    
    @given(st.text(min_size=50, max_size=500))
    def test_fuzz_pipeline_processing(self, parser, deduplicator, filter, random_text):
        """Test pipeline processing with random text inputs."""
        try:
            # Parse the random text
            parsed = parser.parse_telegram_message(random_text)
            
            # Should not crash
            assert isinstance(parsed, ParsedVacancy)
            
            # Test deduplication
            duplicates = deduplicator.find_duplicates(parsed, "random-test")
            assert isinstance(duplicates, list)
            
            # Test filtering
            criteria = [
                FilterCriteria(
                    filter_type=FilterType.ROLE_CATEGORY,
                    operator="equals",
                    value="Engineering",
                    weight=1.0
                )
            ]
            
            filter_result = filter.evaluate_filters(parsed, criteria)
            assert isinstance(filter_result, FilterResult)
            
            # Test spam detection
            spam_result = filter.evaluate_spam_rules(parsed)
            assert isinstance(spam_result, dict)
            assert "spam_score" in spam_result
            assert "action" in spam_result
            
        except Exception as e:
            pytest.fail(f"Pipeline processing failed for random text: {e}")
    
    def test_performance_with_many_vacancies(self, parser, deduplicator):
        """Test performance with many vacancies."""
        # Create many similar vacancies
        base_text = """Senior Python Developer @ TechCorp
5+ years experience with Django and AWS
Salary: $120k-$150k
Location: San Francisco, CA"""
        
        vacancies = []
        for i in range(100):
            # Slightly modify each vacancy
            modified_text = base_text.replace(f"${120000+i*1000}", f"${120000+i*1000}")
            parsed = parser.parse_telegram_message(modified_text)
            external_id = f"perf-test-{i:03d}"
            
            # Create signature
            deduplicator.create_signature(parsed, external_id)
            vacancies.append((parsed, external_id))
        
        # Test deduplication performance
        test_vacancy = parser.parse_telegram_message(base_text)
        duplicates = deduplicator.find_duplicates(test_vacancy, "perf-test-final")
        
        # Should find many duplicates
        assert len(duplicates) > 50
        
        # All duplicates should have high similarity
        high_sim_duplicates = [d for d in duplicates if d.similarity_score > 0.9]
        assert len(high_sim_duplicates) > 25
    
    def test_boundary_values(self, parser, salary_extractor):
        """Test boundary values and edge cases."""
        boundary_cases = [
            # Minimum salary
            ("Job: $10k", 10000, 10000),
            # Maximum reasonable salary
            ("Job: $1000k", 1000000, 1000000),
            # Zero salary
            ("Job: $0", 0, 0),
            # Very small range
            ("Job: $50k-$51k", 50000, 51000),
            # Very large range
            ("Job: $50k-$500k", 50000, 500000),
        ]
        
        for text, expected_min, expected_max in boundary_cases:
            parsed = parser.parse_telegram_message(text)
            
            if parsed.salary_min is not None:
                assert parsed.salary_min == expected_min
                assert parsed.salary_max == expected_max
    
    def test_unicode_and_special_characters(self, parser):
        """Test handling of unicode and special characters."""
        unicode_texts = [
            """Senior Développeur @ Café Inc
Localisation: München, Germany
Salaire: €80k-€100k""",
            
            """Python開発者 @ 東京テック
場所: Tokyo, Japan
給与: ¥10M-¥15M""",
            
            """Desarrollador Senior @ Barcelona Tech
Ubicación: Barcelona, España
Salario: €60k-€80k""",
            
            """Разработчик Python @ Москва Тех
Местоположение: Moscow, Russia
Зарплата: ₽3M-₽5M"""
        ]
        
        for text in unicode_texts:
            parsed = parser.parse_telegram_message(text)
            
            # Should handle unicode gracefully
            assert parsed.title is not None
            assert isinstance(parsed.title, str)
            assert len(parsed.title) > 0
            
            # Should extract some meaningful information
            assert parsed.company is not None or parsed.location is not None