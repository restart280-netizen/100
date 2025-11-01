"""Test fixtures for pipeline testing."""

import pytest
from typing import List, Dict, Any


@pytest.fixture
def telegram_message_fixtures() -> Dict[str, List[Dict[str, Any]]]:
    """Comprehensive Telegram message fixtures for testing."""
    return {
        "complete_vacancies": [
            {
                "text": """🔥 Senior Python Developer @ Google Cloud
We're looking for experienced Python developers to join our Cloud team!

📍 Location: Mountain View, CA / Remote
💰 Salary: $180k-$250k per year + equity
📋 Requirements: 5+ years Python, Django, FastAPI, AWS/GCP
🏢 Company: Google

Apply here: https://careers.google.com""",
                "expected": {
                    "title": "Senior Python Developer",
                    "company": "Google Cloud",
                    "salary_min": 180000,
                    "salary_max": 250000,
                    "currency": "USD",
                    "role_category": "Engineering",
                    "experience_level": "Senior",
                    "skills": ["python", "django", "fastapi", "aws", "gcp"],
                    "location": "Mountain View, CA / Remote"
                }
            },
            {
                "text": """Data Scientist - Machine Learning
AI Innovations seeks ML engineers for cutting-edge projects.

Skills: Python, TensorFlow, PyTorch, NLP
Experience: 2-5 years
Location: New York, NY
Salary: $130k-$160k
Visa sponsorship available

ML@aiinnovations.com""",
                "expected": {
                    "title": "Data Scientist - Machine Learning",
                    "company": "AI Innovations",
                    "salary_min": 130000,
                    "salary_max": 160000,
                    "currency": "USD",
                    "role_category": "Data Science",
                    "experience_level": "Mid Level",
                    "skills": ["python", "tensorflow", "pytorch", "nlp", "machine learning"],
                    "location": "New York, NY"
                }
            }
        ],
        "minimal_vacancies": [
            {
                "text": "Frontend Developer needed. React position available.",
                "expected": {
                    "title": "Frontend Developer needed",
                    "company": None,
                    "salary_min": None,
                    "salary_max": None,
                    "currency": None,
                    "role_category": "Engineering",
                    "experience_level": None,
                    "skills": ["react"],
                    "location": None
                }
            },
            {
                "text": "Junior Developer - Remote - $50k-$70k",
                "expected": {
                    "title": "Junior Developer - Remote - $50k-$70k",
                    "company": None,
                    "salary_min": 50000,
                    "salary_max": 70000,
                    "currency": "USD",
                    "role_category": "Engineering",
                    "experience_level": "Junior",
                    "skills": [],
                    "location": "Remote"
                }
            }
        ],
        "salary_variations": [
            {
                "text": "Salary: $50k-$80k per year",
                "expected": {"min": 50000, "max": 80000, "currency": "USD"}
            },
            {
                "text": "£60,000-£80,000 annually",
                "expected": {"min": 60000, "max": 80000, "currency": "GBP"}
            },
            {
                "text": "€70.000-€90.000 per jaar",
                "expected": {"min": 70000, "max": 90000, "currency": "EUR"}
            },
            {
                "text": "$5k-$6k per month",
                "expected": {"min": 60000, "max": 72000, "currency": "USD"}
            },
            {
                "text": "$50 per hour",
                "expected": {"min": 104000, "max": 104000, "currency": "USD"}
            },
            {
                "text": "Up to $100k",
                "expected": {"min": 100000, "max": 100000, "currency": "USD"}
            },
            {
                "text": "From $80k",
                "expected": {"min": 80000, "max": 80000, "currency": "USD"}
            }
        ],
        "spam_messages": [
            {
                "text": "URGENT! IMMEDIATE HIRING! ACT NOW! LIMITED TIME OFFER!",
                "expected_spam_score": 0.3,
                "expected_action": "flag",
                "expected_rules": ["urgent_language"]
            },
            {
                "text": "Work from home! No experience needed! Earn $5000 per week! Easy money!",
                "expected_spam_score": 0.8,
                "expected_action": "flag",
                "expected_rules": ["suspicious_offers"]
            },
            {
                "text": "Pay $500 to start working! Investment required! Recruitment fee!",
                "expected_spam_score": 0.8,
                "expected_action": "block",
                "expected_rules": ["payment_required"]
            },
            {
                "text": "Join our MLM team! Multi-level marketing opportunity!",
                "expected_spam_score": 0.9,
                "expected_action": "block",
                "expected_rules": ["mlm_indicators"]
            }
        ],
        "duplicate_variants": [
            {
                "group": "python_dev_senior",
                "messages": [
                    "Senior Python Developer @ TechCorp - 5+ years experience - $120k-$150k",
                    "Senior Python Developer at TechCorp with 5+ years experience. Salary $120k-$150k.",
                    "TechCorp seeks Senior Python Developer. Requirements: 5+ years experience. Compensation: $120k-$150k."
                ]
            },
            {
                "group": "frontend_react",
                "messages": [
                    "Frontend Developer - React - $80k-$100k",
                    "React Frontend Developer position available. Salary $80k-$100k.",
                    "Looking for Frontend Developer with React experience. Compensation: $80,000-$100,000."
                ]
            }
        ],
        "edge_cases": [
            {
                "text": "",
                "expected": {"title": "Unknown Position", "company": None, "location": None}
            },
            {
                "text": "!!! @@@ ### $$$",
                "expected": {"title": "Unknown Position", "company": None, "location": None}
            },
            {
                "text": "Job" * 100,  # Very long repetitive text
                "expected": {"title": "Unknown Position", "company": None, "location": None}
            },
            {
                "text": "Développeur Python @ Café Inc - Localisation: München",
                "expected": {"title": "Développeur Python", "company": "Café Inc", "location": "München"}
            }
        ],
        "international_formats": [
            {
                "text": "Senior Developer - London, UK - £60k-£80k",
                "expected": {"currency": "GBP", "location": "London, UK"}
            },
            {
                "text": "Desarrollador Senior - Barcelona, España - €50k-€70k",
                "expected": {"currency": "EUR", "location": "Barcelona, España"}
            },
            {
                "text": "開発者 - Tokyo, Japan - ¥10M-¥15M",
                "expected": {"currency": "JPY", "location": "Tokyo, Japan"}
            },
            {
                "text": "Разработчик - Moscow, Russia - ₽3M-₽5M",
                "expected": {"currency": "RUB", "location": "Moscow, Russia"}
            }
        ]
    }


@pytest.fixture
def parameterized_test_data():
    """Parameterized test data for comprehensive testing."""
    return [
        {
            "name": "senior_python_dev",
            "input": {
                "title": "Senior Python Developer",
                "company": "TechCorp",
                "location": "San Francisco, CA",
                "description": "5+ years Python, Django, AWS experience",
                "salary_min": 120000,
                "salary_max": 150000,
                "experience_level": "Senior",
                "employment_type": "Full-time",
                "role_category": "Engineering",
                "skills": ["python", "django", "aws"]
            },
            "filters": {
                "salary_range": (100000, 200000),
                "locations": ["San Francisco", "Remote"],
                "role_categories": ["Engineering", "Data Science"],
                "experience_levels": ["Senior", "Lead"],
                "required_skills": ["python"],
                "min_skill_matches": 1
            },
            "expected_results": {
                "salary_filter": True,
                "location_filter": True,
                "role_filter": True,
                "experience_filter": True,
                "skills_filter": True,
                "overall_match": True
            }
        },
        {
            "name": "junior_frontend_dev",
            "input": {
                "title": "Junior Frontend Developer",
                "company": "StartupXYZ",
                "location": "Remote",
                "description": "React and TypeScript experience",
                "salary_min": 60000,
                "salary_max": 80000,
                "experience_level": "Entry Level",
                "employment_type": "Full-time",
                "role_category": "Engineering",
                "skills": ["react", "typescript"]
            },
            "filters": {
                "salary_range": (50000, 100000),
                "locations": ["Remote", "New York"],
                "role_categories": ["Engineering"],
                "experience_levels": ["Entry Level", "Junior"],
                "required_skills": ["react"],
                "min_skill_matches": 1
            },
            "expected_results": {
                "salary_filter": True,
                "location_filter": True,
                "role_filter": True,
                "experience_filter": True,
                "skills_filter": True,
                "overall_match": True
            }
        },
        {
            "name": "data_scientist_mid",
            "input": {
                "title": "Data Scientist",
                "company": "AI Innovations",
                "location": "New York, NY",
                "description": "Machine Learning with TensorFlow and PyTorch",
                "salary_min": 130000,
                "salary_max": 160000,
                "experience_level": "Mid Level",
                "employment_type": "Full-time",
                "role_category": "Data Science",
                "skills": ["tensorflow", "pytorch", "ml"]
            },
            "filters": {
                "salary_range": (120000, 180000),
                "locations": ["New York", "San Francisco"],
                "role_categories": ["Data Science", "Engineering"],
                "experience_levels": ["Mid Level", "Senior"],
                "required_skills": ["python", "tensorflow"],
                "min_skill_matches": 1
            },
            "expected_results": {
                "salary_filter": True,
                "location_filter": True,
                "role_filter": True,
                "experience_filter": True,
                "skills_filter": True,
                "overall_match": True
            }
        }
    ]


@pytest.fixture
def boundary_test_cases():
    """Boundary value test cases."""
    return {
        "salary_boundaries": [
            {"text": "$10k", "min": 10000, "max": 10000},
            {"text": "$1000k", "min": 1000000, "max": 1000000},
            {"text": "$0", "min": 0, "max": 0},
            {"text": "$50k-$51k", "min": 50000, "max": 51000},
            {"text": "$50k-$500k", "min": 50000, "max": 500000}
        ],
        "experience_boundaries": [
            {"text": "0-1 year experience", "level": "Entry Level"},
            {"text": "1-2 years experience", "level": "Junior"},
            {"text": "2-5 years experience", "level": "Mid Level"},
            {"text": "5+ years experience", "level": "Senior"},
            {"text": "10+ years experience", "level": "Senior"},
            {"text": "15+ years experience", "level": "Senior"}
        ],
        "similarity_boundaries": [
            {"text1": "Senior Python Developer", "text2": "Senior Python Developer", "expected": 1.0},
            {"text1": "Python Developer", "text2": "Python Developer", "expected": 1.0},
            {"text1": "Senior Python Developer", "text2": "Python Developer", "expected": 0.8},
            {"text1": "Python Developer", "text2": "Java Developer", "expected": 0.6},
            {"text1": "Software Engineer", "text2": "Marketing Manager", "expected": 0.2}
        ]
    }