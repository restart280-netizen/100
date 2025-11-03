from typing import List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from shared.db.models import Filter
from shared.db.repositories.filter import FilterRepository


def get_default_templates() -> List[Dict[str, Any]]:
    templates = [
        {
            "name": "IT: Python Developer",
            "keywords": [
                "python", "django", "flask", "fastapi", "asyncio",
                "sqlalchemy", "pytest", "backend", "api"
            ],
            "category_tags": ["it", "software", "backend", "python"],
            "seniority_levels": ["middle", "senior", "lead"],
            "work_formats": ["remote", "hybrid"],
            "employment_types": ["full_time"],
            "is_template": True,
            "is_active": True,
        },
        {
            "name": "IT: Frontend Developer",
            "keywords": [
                "react", "vue", "angular", "javascript", "typescript",
                "frontend", "html", "css", "ui", "ux"
            ],
            "category_tags": ["it", "software", "frontend", "javascript"],
            "seniority_levels": ["middle", "senior", "lead"],
            "work_formats": ["remote", "hybrid"],
            "employment_types": ["full_time"],
            "is_template": True,
            "is_active": True,
        },
        {
            "name": "IT: Full Stack Developer",
            "keywords": [
                "full stack", "fullstack", "react", "node", "python",
                "javascript", "typescript", "backend", "frontend"
            ],
            "category_tags": ["it", "software", "fullstack"],
            "seniority_levels": ["middle", "senior", "lead"],
            "work_formats": ["remote", "hybrid"],
            "employment_types": ["full_time"],
            "is_template": True,
            "is_active": True,
        },
        {
            "name": "IT: DevOps Engineer",
            "keywords": [
                "devops", "kubernetes", "docker", "ci/cd", "terraform",
                "aws", "azure", "gcp", "jenkins", "gitlab"
            ],
            "category_tags": ["it", "devops", "infrastructure"],
            "seniority_levels": ["middle", "senior", "lead"],
            "work_formats": ["remote", "hybrid"],
            "employment_types": ["full_time"],
            "is_template": True,
            "is_active": True,
        },
        {
            "name": "IT: Data Scientist",
            "keywords": [
                "data science", "machine learning", "ml", "ai",
                "python", "pandas", "numpy", "tensorflow", "pytorch"
            ],
            "category_tags": ["it", "data", "ml", "ai"],
            "seniority_levels": ["middle", "senior", "lead"],
            "work_formats": ["remote", "hybrid"],
            "employment_types": ["full_time"],
            "is_template": True,
            "is_active": True,
        },
        {
            "name": "IT: QA Engineer",
            "keywords": [
                "qa", "testing", "automation", "selenium", "pytest",
                "quality assurance", "test", "bug"
            ],
            "category_tags": ["it", "qa", "testing"],
            "seniority_levels": ["middle", "senior", "lead"],
            "work_formats": ["remote", "hybrid"],
            "employment_types": ["full_time"],
            "is_template": True,
            "is_active": True,
        },
        {
            "name": "Management: Engineering Manager",
            "keywords": [
                "engineering manager", "team lead", "technical lead",
                "manager", "leadership", "team management"
            ],
            "category_tags": ["management", "leadership", "it"],
            "seniority_levels": ["lead", "principal"],
            "work_formats": ["remote", "hybrid", "office"],
            "employment_types": ["full_time"],
            "is_template": True,
            "is_active": True,
        },
        {
            "name": "Management: Product Manager",
            "keywords": [
                "product manager", "pm", "product owner", "po",
                "product management", "roadmap", "stakeholder"
            ],
            "category_tags": ["management", "product"],
            "seniority_levels": ["middle", "senior", "lead"],
            "work_formats": ["remote", "hybrid", "office"],
            "employment_types": ["full_time"],
            "is_template": True,
            "is_active": True,
        },
        {
            "name": "Management: Project Manager",
            "keywords": [
                "project manager", "project management", "pmp", "agile",
                "scrum master", "scrum", "kanban"
            ],
            "category_tags": ["management", "project"],
            "seniority_levels": ["middle", "senior", "lead"],
            "work_formats": ["remote", "hybrid", "office"],
            "employment_types": ["full_time"],
            "is_template": True,
            "is_active": True,
        },
        {
            "name": "Management: CTO",
            "keywords": [
                "cto", "chief technology officer", "vp engineering",
                "head of engineering", "technical director"
            ],
            "category_tags": ["management", "leadership", "executive", "it"],
            "seniority_levels": ["lead", "principal"],
            "work_formats": ["office", "hybrid"],
            "employment_types": ["full_time"],
            "is_template": True,
            "is_active": True,
        },
        {
            "name": "Management: Director",
            "keywords": [
                "director", "head of", "chief", "vp", "vice president",
                "executive", "senior management"
            ],
            "category_tags": ["management", "leadership", "executive"],
            "seniority_levels": ["lead", "principal"],
            "work_formats": ["office", "hybrid"],
            "employment_types": ["full_time"],
            "is_template": True,
            "is_active": True,
        },
        {
            "name": "IT: Mobile Developer",
            "keywords": [
                "mobile", "ios", "android", "react native", "flutter",
                "swift", "kotlin", "mobile app"
            ],
            "category_tags": ["it", "mobile", "software"],
            "seniority_levels": ["middle", "senior", "lead"],
            "work_formats": ["remote", "hybrid"],
            "employment_types": ["full_time"],
            "is_template": True,
            "is_active": True,
        },
        {
            "name": "IT: Security Engineer",
            "keywords": [
                "security", "cybersecurity", "infosec", "penetration testing",
                "vulnerability", "security engineer"
            ],
            "category_tags": ["it", "security", "cybersecurity"],
            "seniority_levels": ["middle", "senior", "lead"],
            "work_formats": ["remote", "hybrid", "office"],
            "employment_types": ["full_time"],
            "is_template": True,
            "is_active": True,
        },
        {
            "name": "IT: Database Administrator",
            "keywords": [
                "dba", "database", "postgresql", "mysql", "mongodb",
                "database administrator", "sql", "nosql"
            ],
            "category_tags": ["it", "database", "infrastructure"],
            "seniority_levels": ["middle", "senior", "lead"],
            "work_formats": ["remote", "hybrid"],
            "employment_types": ["full_time"],
            "is_template": True,
            "is_active": True,
        },
        {
            "name": "IT: System Architect",
            "keywords": [
                "architect", "system architect", "solution architect",
                "software architect", "architecture", "design"
            ],
            "category_tags": ["it", "architecture", "design"],
            "seniority_levels": ["senior", "lead", "principal"],
            "work_formats": ["remote", "hybrid", "office"],
            "employment_types": ["full_time"],
            "is_template": True,
            "is_active": True,
        },
    ]
    return templates


async def seed_default_templates(session: AsyncSession) -> List[Filter]:
    repository = FilterRepository(session)
    templates_data = get_default_templates()
    
    existing_templates = await repository.get_templates(limit=1000)
    existing_names = {t.name for t in existing_templates}
    
    created_templates = []
    for template_data in templates_data:
        if template_data["name"] not in existing_names:
            template = Filter(**template_data)
            created_template = await repository.create(template)
            created_templates.append(created_template)
    
    await session.flush()
    return created_templates


async def get_default_template_ids_for_onboarding(session: AsyncSession) -> List[int]:
    repository = FilterRepository(session)
    templates = await repository.get_templates(limit=1000)
    
    onboarding_templates = [
        "IT: Python Developer",
        "IT: Frontend Developer",
        "IT: Full Stack Developer",
        "Management: Engineering Manager",
        "Management: Director",
    ]
    
    template_ids = []
    for template in templates:
        if template.name in onboarding_templates:
            template_ids.append(template.id)
    
    return template_ids
