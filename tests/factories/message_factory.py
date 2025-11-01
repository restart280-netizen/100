"""
Factory for creating RawMessage instances for testing.
"""

import factory
from datetime import datetime, timezone

from tests.conftest import RawMessage


class RawMessageFactory(factory.Factory):
    """Factory for creating RawMessage test data."""
    
    class Meta:
        model = RawMessage
    
    telegram_id = factory.Sequence(lambda n: 30000 + n)
    channel_id = factory.LazyAttribute(lambda obj: obj.channel.telegram_id if hasattr(obj, 'channel') else 20000)
    sender_id = factory.Sequence(lambda n: 10000 + n)
    text = factory.Faker("text", max_nb_chars=200)
    date = factory.LazyFunction(lambda: datetime.now(timezone.utc))
    
    @classmethod
    def create_async(cls, session, **kwargs):
        """Create message in database session."""
        message = cls.build(**kwargs)
        session.add(message)
        return message
