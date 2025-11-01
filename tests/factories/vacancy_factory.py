"""
Factory for creating Vacancy instances for testing.
"""

import factory
from factory import fuzzy

from tests.conftest import Vacancy


class VacancyFactory(factory.Factory):
    """Factory for creating Vacancy test data."""
    
    class Meta:
        model = Vacancy
    
    message_id = factory.Sequence(lambda n: 30000 + n)
    title = factory.Faker("job")
    description = factory.Faker("text", max_nb_chars=500)
    company = factory.Faker("company")
    salary = fuzzy.FuzzyChoice([
        "$50k-$70k",
        "$70k-$90k", 
        "$90k-$120k",
        "$120k-$150k",
        "$150k+",
        "Competitive",
        "DOE"
    ])
    location = factory.Faker("city")
    is_active = fuzzy.FuzzyChoice([True, False])
    
    @classmethod
    def create_async(cls, session, **kwargs):
        """Create vacancy in database session."""
        vacancy = cls.build(**kwargs)
        session.add(vacancy)
        return vacancy
