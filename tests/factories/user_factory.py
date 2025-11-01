"""
Factory for creating User instances for testing.
"""

import factory
from factory import fuzzy

from tests.conftest import User


class UserFactory(factory.Factory):
    """Factory for creating User test data."""
    
    class Meta:
        model = User
    
    telegram_id = factory.Sequence(lambda n: 10000 + n)
    username = factory.Faker("user_name")
    first_name = factory.Faker("first_name")
    last_name = factory.Faker("last_name")
    is_active = fuzzy.FuzzyChoice([True, False])
    
    @classmethod
    def create_async(cls, session, **kwargs):
        """Create user in database session."""
        user = cls.build(**kwargs)
        session.add(user)
        return user
