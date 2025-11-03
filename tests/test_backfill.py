import pytest
from datetime import datetime, timedelta
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

from shared.db.models import Channel, ChannelState, RawMessage, Base
from shared.db.repositories.channel import ChannelRepository
from shared.db.repositories.channel_state import ChannelStateRepository
from services.ingest.backfill import BackfillService
from services.ingest.message_fetcher import MockMessageFetcher
from shared.config.backfill import BackfillConfig


@pytest.fixture
async def test_engine():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
async def test_session(test_engine):
    async_session = sessionmaker(
        test_engine, class_=AsyncSession, expire_on_commit=False
    )
    async with async_session() as session:
        yield session


@pytest.fixture
async def test_channel(test_session):
    channel = Channel(
        id=1,
        telegram_id=12345,
        username="test_channel",
        title="Test Channel",
        is_active=True,
        is_monitored=True,
    )
    test_session.add(channel)
    await test_session.commit()
    await test_session.refresh(channel)
    return channel


@pytest.fixture
def backfill_config():
    return BackfillConfig(
        enabled=True,
        backfill_depth=10,
        concurrency=2,
        rate_limit_messages_per_second=100.0,
        rate_limit_channels_per_minute=100,
        checkpoint_batch_size=5,
        gap_detection_window=2,
    )


class TestBackfillConfig:
    def test_from_env_defaults(self):
        config = BackfillConfig()
        assert config.enabled is True
        assert config.backfill_depth == 100
        assert config.concurrency == 5

    def test_custom_config(self):
        config = BackfillConfig(
            enabled=False,
            backfill_depth=50,
            concurrency=10,
        )
        assert config.enabled is False
        assert config.backfill_depth == 50
        assert config.concurrency == 10

    def test_validation(self):
        with pytest.raises(ValueError):
            BackfillConfig(backfill_depth=0)
        
        with pytest.raises(ValueError):
            BackfillConfig(concurrency=0)


class TestChannelStateRepository:
    @pytest.mark.asyncio
    async def test_create_channel_state(self, test_session, test_channel):
        repo = ChannelStateRepository(test_session)
        state = await repo.create_or_update(
            channel_id=test_channel.id,
            backfill_depth=100,
        )
        
        assert state.channel_id == test_channel.id
        assert state.backfill_depth == 100
        assert state.backfill_failure_count == 0

    @pytest.mark.asyncio
    async def test_update_checkpoint(self, test_session, test_channel):
        repo = ChannelStateRepository(test_session)
        
        state = await repo.update_checkpoint(
            channel_id=test_channel.id,
            last_message_id=123,
            last_message_timestamp=datetime.utcnow(),
            increment_backfilled=10,
        )
        
        assert state.last_message_id == 123
        assert state.total_messages_backfilled == 10

        state = await repo.update_checkpoint(
            channel_id=test_channel.id,
            last_message_id=124,
            increment_backfilled=5,
        )
        
        assert state.last_message_id == 124
        assert state.total_messages_backfilled == 15

    @pytest.mark.asyncio
    async def test_record_backfill_success(self, test_session, test_channel):
        repo = ChannelStateRepository(test_session)
        
        await repo.create_or_update(
            channel_id=test_channel.id,
            backfill_failure_count=3,
            last_backfill_error="Some error",
        )
        
        state = await repo.record_backfill_success(test_channel.id)
        
        assert state.backfill_failure_count == 0
        assert state.last_backfill_error is None
        assert state.last_backfill_run is not None

    @pytest.mark.asyncio
    async def test_record_backfill_failure(self, test_session, test_channel):
        repo = ChannelStateRepository(test_session)
        
        state = await repo.record_backfill_failure(
            test_channel.id, "Test error message"
        )
        
        assert state.backfill_failure_count == 1
        assert state.last_backfill_error == "Test error message"
        
        state = await repo.record_backfill_failure(
            test_channel.id, "Another error"
        )
        
        assert state.backfill_failure_count == 2
        assert state.last_backfill_error == "Another error"


class TestBackfillService:
    @pytest.mark.asyncio
    async def test_backfill_channel_success(
        self, test_session, test_channel, backfill_config
    ):
        fetcher = MockMessageFetcher()
        service = BackfillService(test_session, fetcher, backfill_config)
        
        success = await service.backfill_channel(test_channel)
        
        assert success is True
        
        state_repo = ChannelStateRepository(test_session)
        state = await state_repo.get_by_channel_id(test_channel.id)
        
        assert state is not None
        assert state.backfill_failure_count == 0
        assert state.last_backfill_run is not None
        
        metrics = service.metrics.get_channel_metrics(test_channel.id)
        assert metrics["success_count"] == 1
        assert metrics["messages_backfilled"] > 0

    @pytest.mark.asyncio
    async def test_backfill_channel_idempotent(
        self, test_session, test_channel, backfill_config
    ):
        fetcher = MockMessageFetcher()
        service = BackfillService(test_session, fetcher, backfill_config)
        
        await service.backfill_channel(test_channel)
        
        initial_metrics = service.metrics.get_channel_metrics(test_channel.id)
        
        await service.backfill_channel(test_channel)
        
        final_metrics = service.metrics.get_channel_metrics(test_channel.id)
        
        assert final_metrics["success_count"] == initial_metrics["success_count"] + 1

    @pytest.mark.asyncio
    async def test_backfill_channel_with_checkpoint(
        self, test_session, test_channel, backfill_config
    ):
        state_repo = ChannelStateRepository(test_session)
        await state_repo.create_or_update(
            channel_id=test_channel.id,
            last_message_id=500,
            last_message_timestamp=datetime.utcnow() - timedelta(hours=1),
        )
        await test_session.commit()
        
        fetcher = MockMessageFetcher()
        service = BackfillService(test_session, fetcher, backfill_config)
        
        success = await service.backfill_channel(test_channel)
        
        assert success is True

    @pytest.mark.asyncio
    async def test_backfill_handles_failure(
        self, test_session, test_channel, backfill_config
    ):
        fetcher = AsyncMock()
        fetcher.fetch_messages.side_effect = Exception("API Error")
        
        service = BackfillService(test_session, fetcher, backfill_config)
        
        success = await service.backfill_channel(test_channel)
        
        assert success is False
        
        state_repo = ChannelStateRepository(test_session)
        state = await state_repo.get_by_channel_id(test_channel.id)
        
        assert state is not None
        assert state.backfill_failure_count == 1
        assert "API Error" in state.last_backfill_error
        
        metrics = service.metrics.get_channel_metrics(test_channel.id)
        assert metrics["error_count"] == 1

    @pytest.mark.asyncio
    async def test_backfill_all_channels(
        self, test_session, test_channel, backfill_config
    ):
        channel2 = Channel(
            id=2,
            telegram_id=67890,
            username="test_channel_2",
            title="Test Channel 2",
            is_active=True,
            is_monitored=True,
        )
        test_session.add(channel2)
        await test_session.commit()
        
        fetcher = MockMessageFetcher()
        service = BackfillService(test_session, fetcher, backfill_config)
        
        await service.backfill_all_channels()
        
        metrics = service.metrics.get_all_metrics()
        assert metrics["total_channels"] == 2
        assert metrics["total_successes"] == 2
        assert metrics["total_errors"] == 0

    @pytest.mark.asyncio
    async def test_resume_from_checkpoint(
        self, test_session, test_channel, backfill_config
    ):
        state_repo = ChannelStateRepository(test_session)
        await state_repo.create_or_update(
            channel_id=test_channel.id,
            last_message_id=100,
        )
        await test_session.commit()
        
        fetcher = MockMessageFetcher()
        service = BackfillService(test_session, fetcher, backfill_config)
        
        success = await service.resume_from_checkpoint(test_channel.id)
        
        assert success is True


class TestRateLimiter:
    @pytest.mark.asyncio
    async def test_rate_limiter(self):
        from services.ingest.rate_limiter import RateLimiter
        import time
        
        limiter = RateLimiter(rate=10.0, burst=10)
        
        start = time.monotonic()
        
        for _ in range(5):
            await limiter.acquire()
        
        elapsed = time.monotonic() - start
        
        assert elapsed < 1.0

    @pytest.mark.asyncio
    async def test_rate_limiter_blocks(self):
        from services.ingest.rate_limiter import RateLimiter
        import time
        
        limiter = RateLimiter(rate=5.0, burst=5)
        
        for _ in range(5):
            await limiter.acquire()
        
        start = time.monotonic()
        await limiter.acquire()
        elapsed = time.monotonic() - start
        
        assert elapsed >= 0.15


class TestBackfillMetrics:
    def test_record_success(self):
        from services.ingest.metrics import BackfillMetrics
        
        metrics = BackfillMetrics()
        metrics.record_backfill_success(1, 100)
        metrics.record_backfill_success(1, 50)
        
        channel_metrics = metrics.get_channel_metrics(1)
        assert channel_metrics["success_count"] == 2
        assert channel_metrics["messages_backfilled"] == 150
        assert channel_metrics["error_count"] == 0

    def test_record_error(self):
        from services.ingest.metrics import BackfillMetrics
        
        metrics = BackfillMetrics()
        metrics.record_backfill_error(1, "Test error")
        metrics.record_backfill_error(1, "Another error")
        
        channel_metrics = metrics.get_channel_metrics(1)
        assert channel_metrics["error_count"] == 2
        assert channel_metrics["last_error"] == "Another error"

    def test_get_all_metrics(self):
        from services.ingest.metrics import BackfillMetrics
        
        metrics = BackfillMetrics()
        metrics.record_backfill_success(1, 100)
        metrics.record_backfill_success(2, 50)
        metrics.record_backfill_error(3, "Error")
        
        all_metrics = metrics.get_all_metrics()
        assert all_metrics["total_channels"] == 3
        assert all_metrics["total_successes"] == 2
        assert all_metrics["total_errors"] == 1
        assert all_metrics["total_messages_backfilled"] == 150
