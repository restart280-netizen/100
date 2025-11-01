"""Test configuration for pipeline tests."""

import pytest


@pytest.fixture
def sample_telegram_messages():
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