"""Unit tests for keyword classification module."""

import pytest
from hypothesis import given, strategies as st
from src.pipeline.keyword_classifier import KeywordClassifier


class TestKeywordClassifier:
    """Test cases for KeywordClassifier class."""
    
    @pytest.fixture
    def classifier(self):
        """Create a keyword classifier instance for testing."""
        return KeywordClassifier()
    
    @pytest.fixture
    def job_samples(self):
        """Sample job descriptions for testing."""
        return {
            "python_dev": {
                "title": "Senior Python Developer",
                "description": "Looking for experienced Python developer with Django, Flask, and AWS experience. Must know SQL and NoSQL databases."
            },
            "data_scientist": {
                "title": "Data Scientist - Machine Learning",
                "description": "ML position requiring Python, TensorFlow, and data analysis skills. Experience with statistics and research required."
            },
            "product_manager": {
                "title": "Product Manager",
                "description": "Agile product management role. Experience with roadmapping, user research, and stakeholder management needed."
            },
            "frontend_dev": {
                "title": "Frontend Developer",
                "description": "React, TypeScript, and Vue.js developer. HTML, CSS, and JavaScript expertise required."
            },
            "devops": {
                "title": "DevOps Engineer",
                "description": "Kubernetes, Docker, and AWS cloud infrastructure. CI/CD pipeline experience with Jenkins and GitLab."
            },
            "ux_designer": {
                "title": "UX Designer",
                "description": "User experience design using Figma and Sketch. Prototyping and usability testing experience required."
            },
            "sales": {
                "title": "Sales Representative",
                "description": "B2B sales with CRM experience. Salesforce knowledge and account management skills required."
            },
            "hr": {
                "title": "HR Coordinator",
                "description": "Human resources role involving recruiting, onboarding, and performance management."
            },
            "finance": {
                "title": "Financial Analyst",
                "description": "Financial analysis and modeling using Excel. Accounting and budgeting experience required."
            },
            "marketing": {
                "title": "Digital Marketing Manager",
                "description": "SEO, SEM, and content marketing. Google Analytics and social media marketing experience."
            }
        }
    
    def test_classify_engineering_roles(self, classifier, job_samples):
        """Test classification of engineering roles."""
        engineering_jobs = ["python_dev", "frontend_dev", "devops"]
        
        for job_key in engineering_jobs:
            job = job_samples[job_key]
            category = classifier.classify_role(job["title"], job["description"])
            assert category == "Engineering", f"Failed for {job['title']}"
    
    def test_classify_data_science_roles(self, classifier, job_samples):
        """Test classification of data science roles."""
        job = job_samples["data_scientist"]
        category = classifier.classify_role(job["title"], job["description"])
        assert category == "Data Science"
    
    def test_classify_product_management(self, classifier, job_samples):
        """Test classification of product management roles."""
        job = job_samples["product_manager"]
        category = classifier.classify_role(job["title"], job["description"])
        assert category == "Product Management"
    
    def test_classify_design_roles(self, classifier, job_samples):
        """Test classification of design roles."""
        job = job_samples["ux_designer"]
        category = classifier.classify_role(job["title"], job["description"])
        assert category == "Design"
    
    def test_classify_sales_roles(self, classifier, job_samples):
        """Test classification of sales roles."""
        job = job_samples["sales"]
        category = classifier.classify_role(job["title"], job["description"])
        assert category == "Sales"
    
    def test_classify_operations_roles(self, classifier, job_samples):
        """Test classification of operations roles."""
        job = job_samples["hr"]
        category = classifier.classify_role(job["title"], job["description"])
        assert category == "Operations"
    
    def test_classify_finance_roles(self, classifier, job_samples):
        """Test classification of finance roles."""
        job = job_samples["finance"]
        category = classifier.classify_role(job["title"], job["description"])
        assert category == "Finance"
    
    def test_classify_marketing_roles(self, classifier, job_samples):
        """Test classification of marketing roles."""
        job = job_samples["marketing"]
        category = classifier.classify_role(job["title"], job["description"])
        assert category == "Marketing"
    
    def test_extract_technical_skills(self, classifier, job_samples):
        """Test extraction of technical skills."""
        job = job_samples["python_dev"]
        skills = classifier.extract_skills(job["title"] + " " + job["description"])
        
        expected_skills = ["python", "django", "flask", "aws", "sql", "nosql"]
        for skill in expected_skills:
            assert skill in skills, f"Missing skill: {skill}"
        
        # Should be sorted
        assert skills == sorted(skills)
    
    def test_extract_data_science_skills(self, classifier, job_samples):
        """Test extraction of data science skills."""
        job = job_samples["data_scientist"]
        skills = classifier.extract_skills(job["title"] + " " + job["description"])
        
        expected_skills = ["python", "tensorflow", "statistics", "research", "machine learning", "ml"]
        for skill in expected_skills:
            assert skill in skills, f"Missing skill: {skill}"
    
    def test_extract_frontend_skills(self, classifier, job_samples):
        """Test extraction of frontend skills."""
        job = job_samples["frontend_dev"]
        skills = classifier.extract_skills(job["title"] + " " + job["description"])
        
        expected_skills = ["react", "typescript", "vue", "html", "css", "javascript"]
        for skill in expected_skills:
            assert skill in skills, f"Missing skill: {skill}"
    
    def test_extract_devops_skills(self, classifier, job_samples):
        """Test extraction of DevOps skills."""
        job = job_samples["devops"]
        skills = classifier.extract_skills(job["title"] + " " + job["description"])
        
        expected_skills = ["kubernetes", "docker", "aws", "ci/cd", "jenkins", "gitlab"]
        for skill in expected_skills:
            assert skill in skills, f"Missing skill: {skill}"
    
    def test_classify_experience_levels(self, classifier):
        """Test experience level classification."""
        test_cases = [
            ("Senior Developer", "Senior"),
            ("Junior Engineer", "Junior"),
            ("Lead Architect", "Lead"),
            ("Principal Scientist", "Principal"),
            ("Intern position", "Intern"),
            ("Entry level role", "Entry Level"),
            ("5+ years of experience required", "Senior"),
            ("2-3 years experience", "Mid Level"),
            ("No experience necessary", "Entry Level"),
            ("Staff Engineer", "Staff"),
            ("Mid-level position", "Mid Level")
        ]
        
        for text, expected in test_cases:
            result = classifier.classify_experience_level(text)
            assert result == expected, f"Failed for '{text}'"
    
    def test_classify_employment_types(self, classifier):
        """Test employment type classification."""
        test_cases = [
            ("Full-time position", "Full-time"),
            ("Part-time work", "Part-time"),
            ("Contract role for 6 months", "Contract"),
            ("Internship opportunity", "Internship"),
            ("Permanent position", "Full-time"),
            ("Temporary assignment", "Contract"),
            ("Direct hire", "Full-time"),
            ("Freelance project", "Contract")
        ]
        
        for text, expected in test_cases:
            result = classifier.classify_employment_type(text)
            assert result == expected, f"Failed for '{text}'"
    
    def test_get_skill_categories(self, classifier):
        """Test skill categorization."""
        skills = ["python", "react", "communication", "aws", "leadership", "sql"]
        categorized = classifier.get_skill_categories(skills)
        
        assert "Technical" in categorized
        assert "Soft Skills" in categorized
        assert "Uncategorized" in categorized
        
        assert "python" in categorized["Technical"]
        assert "react" in categorized["Technical"]
        assert "aws" in categorized["Technical"]
        assert "sql" in categorized["Technical"]
        
        assert "communication" in categorized["Soft Skills"]
        assert "leadership" in categorized["Soft Skills"]
    
    def test_extract_keywords(self, classifier):
        """Test keyword extraction from text."""
        text = "Senior Python developer with Django and Flask experience. AWS cloud infrastructure knowledge."
        keywords = classifier.extract_keywords(text, top_n=5)
        
        assert isinstance(keywords, list)
        assert len(keywords) <= 5
        
        # Should contain relevant keywords
        assert "senior" in keywords or "python" in keywords or "django" in keywords
        
        # Should be sorted by frequency (most important first)
        if len(keywords) > 1:
            # This is more of a smoke test since exact order depends on algorithm
            assert isinstance(keywords[0], str)
    
    def test_edge_cases(self, classifier):
        """Test edge cases and boundary conditions."""
        # Empty text
        category = classifier.classify_role("", "")
        assert category is None
        
        skills = classifier.extract_skills("")
        assert skills == []
        
        # None input
        category = classifier.classify_role(None, None)
        assert category is None
        
        skills = classifier.extract_skills(None)
        assert skills == []
        
        # Very short text
        category = classifier.classify_role("Job", "")
        assert category is None
        
        # Very long text
        long_text = "python " * 1000
        skills = classifier.extract_skills(long_text)
        assert "python" in skills
    
    def test_unknown_role_classification(self, classifier):
        """Test classification of unknown/unclear roles."""
        unknown_roles = [
            ("General Worker", "Some general work description"),
            ("Position Available", "Looking for someone"),
            ("Help Wanted", "Need assistance"),
            ("Team Member", "Join our team")
        ]
        
        for title, description in unknown_roles:
            category = classifier.classify_role(title, description)
            # Should return None for unclear roles
            assert category is None or category in classifier.role_categories.keys()
    
    def test_partial_skill_matching(self, classifier):
        """Test partial skill matching and variations."""
        text = "Experience with JavaScript, NodeJS, and PostgreSQL databases"
        skills = classifier.extract_skills(text)
        
        assert "javascript" in skills
        assert "node" in skills or "node.js" in skills
        assert "postgresql" in skills
    
    def test_compound_terms(self, classifier):
        """Test extraction of compound terms."""
        text = "ML engineer with AI and machine learning experience"
        skills = classifier.extract_skills(text)
        
        assert "machine learning" in skills
        assert "artificial intelligence" in skills or "ai" in skills
    
    def test_role_category_scoring(self, classifier):
        """Test role category scoring mechanism."""
        # High confidence engineering role
        high_confidence = classifier.classify_role(
            "Senior Software Engineer", 
            "Python, Java, JavaScript development experience"
        )
        assert high_confidence == "Engineering"
        
        # Lower confidence but still engineering
        lower_confidence = classifier.classify_role(
            "Developer",
            "Some coding experience"
        )
        assert lower_confidence == "Engineering"
    
    def test_skill_extraction_variations(self, classifier):
        """Test skill extraction with various formats."""
        test_cases = [
            ("Python, Django, and AWS", ["python", "django", "aws"]),
            ("Experience with React.js & TypeScript", ["react", "typescript"]),
            ("Knowledge of SQL/NoSQL databases", ["sql", "nosql"]),
            ("Docker and Kubernetes containerization", ["docker", "kubernetes"]),
            ("CI/CD pipelines with Jenkins", ["ci/cd", "jenkins"])
        ]
        
        for text, expected_skills in test_cases:
            skills = classifier.extract_skills(text)
            for skill in expected_skills:
                assert skill in skills, f"Missing '{skill}' from '{text}'"
    
    def test_experience_level_edge_cases(self, classifier):
        """Test experience level edge cases."""
        edge_cases = [
            ("10+ years experience", "Senior"),
            ("15 years of experience", "Senior"),
            ("0-1 year experience", "Entry Level"),
            ("Recent graduate", "Entry Level"),
            ("Expert level", "Senior"),
            ("Master degree + 5 years", "Senior"),
            ("PhD preferred", "Senior")
        ]
        
        for text, expected in edge_cases:
            result = classifier.classify_experience_level(text)
            assert result == expected, f"Failed for '{text}'"
    
    def test_employment_type_variations(self, classifier):
        """Test employment type with various phrasings."""
        variations = [
            ("Full time position", "Full-time"),
            ("Full-time job", "Full-time"),
            ("Part-time work available", "Part-time"),
            ("Contract to hire", "Contract"),
            ("Temporary contract", "Contract"),
            ("Paid internship", "Internship"),
            ("Unpaid internship", "Internship")
        ]
        
        for text, expected in variations:
            result = classifier.classify_employment_type(text)
            assert result == expected, f"Failed for '{text}'"
    
    @given(st.text(min_size=1, max_size=200))
    def test_fuzz_role_classification(self, classifier, random_text):
        """Test role classification with random inputs using hypothesis."""
        try:
            category = classifier.classify_role(random_text, "")
            
            # Should not crash
            assert category is None or category in classifier.role_categories.keys()
            
        except Exception as e:
            pytest.fail(f"Role classification failed for input '{random_text}': {e}")
    
    @given(st.text(min_size=1, max_size=300))
    def test_fuzz_skill_extraction(self, classifier, random_text):
        """Test skill extraction with random inputs using hypothesis."""
        try:
            skills = classifier.extract_skills(random_text)
            
            # Should not crash
            assert isinstance(skills, list)
            assert all(isinstance(skill, str) for skill in skills)
            
        except Exception as e:
            pytest.fail(f"Skill extraction failed for input '{random_text}': {e}")
    
    def test_case_insensitivity(self, classifier):
        """Test case insensitivity of classification."""
        test_cases = [
            ("PYTHON DEVELOPER", "Engineering"),
            ("python developer", "Engineering"),
            ("Python Developer", "Engineering"),
            ("Data Scientist", "Data Science"),
            ("data scientist", "Data Science"),
            ("DATA SCIENTIST", "Data Science")
        ]
        
        for title, expected_category in test_cases:
            category = classifier.classify_role(title, "")
            assert category == expected_category
    
    def test_skill_overlap_handling(self, classifier):
        """Test handling of overlapping skills."""
        text = "JavaScript developer with Node.js and React experience"
        skills = classifier.extract_skills(text)
        
        # Should extract all relevant skills
        assert "javascript" in skills
        assert "node" in skills or "node.js" in skills
        assert "react" in skills
        
        # Should not have duplicates
        assert len(skills) == len(set(skills))
    
    def test_role_keyword_priority(self, classifier):
        """Test that title keywords have higher priority."""
        # Title should strongly influence classification
        category1 = classifier.classify_role("Software Engineer", "marketing and sales experience")
        assert category1 == "Engineering"
        
        # Description should still work for unclear titles
        category2 = classifier.classify_role("Position", "python development and coding")
        assert category2 == "Engineering"
    
    def test_multilingual_terms(self, classifier):
        """Test handling of multilingual or mixed terms."""
        text = "Experience with AI/ML and cloud computing"
        skills = classifier.extract_skills(text)
        
        # Should handle common abbreviations
        assert "ai" in skills or "artificial intelligence" in skills
        assert "ml" in skills or "machine learning" in skills
    
    def test_industry_specific_terms(self, classifier):
        """Test industry-specific terminology."""
        test_cases = [
            ("SRE position with Kubernetes and monitoring", "Engineering"),
            ("Full-stack developer with MERN stack", "Engineering"),
            ("BI Analyst with Tableau and Power BI", "Data Science"),
            ("Growth Hacker with SEO and SEM", "Marketing")
        ]
        
        for title, expected_category in test_cases:
            category = classifier.classify_role(title, "")
            assert category == expected_category