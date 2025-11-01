"""
Factory for creating Channel instances for testing.
"""

import factory
from factory import fuzzy

from tests.conftest import Channel


class ChannelFactory(factory.Factory):
    """Factory for creating Channel test data."""
    
    class Meta:
        model = Channel
    
    telegram_id = factory.Sequence(lambda n: 20000 + n)
    title = factory.Faker("sentence", nb_words=3)
    username = factory.Faker("user_name")
    type = fuzzy.FuzzyChoice(["channel", "group", "supergroup"])
    is_active = fuzzy.FuzzyChoice([True, False])
    
    @classmethod
    def create_async(cls, session, **kwargs):
        """Create channel in database session."""
        channel = cls.build(**kwargs)
        session.add(channel)
        return channel
