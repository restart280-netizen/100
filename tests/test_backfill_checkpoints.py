import pytest
import asyncio
from sqlalchemy.orm import Session
from src.ingest_service import IngestService
from src.repositories import IngestCheckpointRepository
from src.schemas import RawMessage, IngestCheckpointBase
from src.models import Channel
from tests.conftest import TestTimer


@pytest.mark.e2e
@pytest.mark.integration
class TestBackfillCheckpointLogic:
    """Test backfill checkpoint logic and restarted ingest service behavior."""
    
    def test_checkpoint_creation_and_retrieval(self, db_session, sample_channel, test_timer):
        """Test creating and retrieving checkpoints."""
        
        with TestTimer("checkpoint_operations"):
            ingest_service = IngestService(db_session)
            
            # Initially no checkpoint should exist
            checkpoint = ingest_service.get_checkpoint(sample_channel.id)
            assert checkpoint is None
            
            # Save a checkpoint
            test_checkpoint_data = '{"last_cursor": "msg-123", "timestamp": "2023-01-01T00:00:00Z"}'
            ingest_service.save_checkpoint(
                channel_id=sample_channel.id,
                last_processed_id="msg-123",
                checkpoint_data=test_checkpoint_data
            )
            
            # Retrieve the checkpoint
            retrieved_checkpoint = ingest_service.get_checkpoint(sample_channel.id)
            assert retrieved_checkpoint == "msg-123"
            
            # Verify checkpoint was saved in database
            checkpoint_repo = IngestCheckpointRepository(db_session)
            db_checkpoint = checkpoint_repo.get_by_channel(sample_channel.id)
            assert db_checkpoint is not None
            assert db_checkpoint.last_processed_id == "msg-123"
            assert db_checkpoint.checkpoint_data == test_checkpoint_data
    
    def test_checkpoint_upsert_behavior(self, db_session, sample_channel, test_timer):
        """Test that checkpoint upserts (updates existing records)."""
        
        with TestTimer("checkpoint_upsert"):
            ingest_service = IngestService(db_session)
            
            # Save initial checkpoint
            ingest_service.save_checkpoint(
                channel_id=sample_channel.id,
                last_processed_id="msg-001",
                checkpoint_data="initial_data"
            )
            
            # Update the checkpoint
            ingest_service.save_checkpoint(
                channel_id=sample_channel.id,
                last_processed_id="msg-002",
                checkpoint_data="updated_data"
            )
            
            # Verify only one checkpoint exists with updated data
            checkpoint_repo = IngestCheckpointRepository(db_session)
            checkpoints = checkpoint_repo.db.query(checkpoint_repo.model).filter(
                checkpoint_repo.model.channel_id == sample_channel.id
            ).all()
            
            assert len(checkpoints) == 1
            assert checkpoints[0].last_processed_id == "msg-002"
            assert checkpoints[0].checkpoint_data == "updated_data"
    
    def test_backfill_decision_logic(self, db_session, sample_channel, test_timer):
        """Test backfill decision logic based on checkpoint existence."""
        
        with TestTimer("backfill_logic"):
            ingest_service = IngestService(db_session)
            
            # Initially should backfill (no checkpoint)
            should_backfill = ingest_service.should_backfill(sample_channel.id)
            assert should_backfill is True
            
            # After saving checkpoint, should not backfill
            ingest_service.save_checkpoint(
                channel_id=sample_channel.id,
                last_processed_id="msg-001"
            )
            
            should_backfill = ingest_service.should_backfill(sample_channel.id)
            assert should_backfill is False
    
    def test_restarted_ingest_service_behavior(self, db_session, sample_channel, mock_raw_messages, test_timer):
        """Test behavior when ingest service is restarted with existing checkpoints."""
        
        with TestTimer("restart_simulation"):
            ingest_service = IngestService(db_session)
            
            # Simulate previous run: save checkpoint and process some messages
            initial_messages = mock_raw_messages[:1]  # Process first message
            processed_vacancies = ingest_service.process_raw_messages(initial_messages)
            assert len(processed_vacancies) == 1
            
            # Save checkpoint after processing
            ingest_service.save_checkpoint(
                channel_id=sample_channel.id,
                last_processed_id="msg-001",
                checkpoint_data="processed_first_message"
            )
            
            # Simulate service restart: create new ingest service instance
            restarted_service = IngestService(db_session)
            
            # Check that checkpoint is still available
            last_processed = restarted_service.get_checkpoint(sample_channel.id)
            assert last_processed == "msg-001"
            
            # Should not backfill since checkpoint exists
            should_backfill = restarted_service.should_backfill(sample_channel.id)
            assert should_backfill is False
            
            # Process new messages (should not duplicate existing ones)
            new_messages = mock_raw_messages  # All messages
            new_processed = restarted_service.process_raw_messages(new_messages)
            
            # Should only process the new message (not the duplicate)
            assert len(new_processed) == 1  # Only the second message is new
            
            # Verify total vacancies in database
            from src.repositories import VacancyRepository
            vacancy_repo = VacancyRepository(db_session)
            all_vacancies = vacancy_repo.list_by_channel(sample_channel.id)
            assert len(all_vacancies) == 2  # One from initial run, one from restart
    
    def test_checkpoint_with_multiple_channels(self, db_session, test_timer):
        """Test checkpoint handling with multiple channels."""
        
        with TestTimer("multi_channel_checkpoints"):
            from src.repositories import ChannelRepository
            from src.schemas import ChannelCreate
            
            # Create multiple channels
            channel_repo = ChannelRepository(db_session)
            channels = []
            
            for i in range(3):
                channel_data = ChannelCreate(name=f"checkpoint-test-channel-{i}")
                channel = channel_repo.create(channel_data)
                channels.append(channel)
            
            ingest_service = IngestService(db_session)
            
            # Save checkpoints for each channel
            for i, channel in enumerate(channels):
                ingest_service.save_checkpoint(
                    channel_id=channel.id,
                    last_processed_id=f"msg-{i:03d}",
                    checkpoint_data=f"checkpoint_data_{i}"
                )
            
            # Verify all checkpoints exist and are independent
            checkpoint_repo = IngestCheckpointRepository(db_session)
            
            for i, channel in enumerate(channels):
                checkpoint = checkpoint_repo.get_by_channel(channel.id)
                assert checkpoint is not None
                assert checkpoint.last_processed_id == f"msg-{i:03d}"
                assert checkpoint.checkpoint_data == f"checkpoint_data_{i}"
                
                # Test retrieval through ingest service
                retrieved = ingest_service.get_checkpoint(channel.id)
                assert retrieved == f"msg-{i:03d}"
    
    def test_checkpoint_recovery_after_failure(self, db_session, sample_channel, mock_raw_messages, test_timer):
        """Test checkpoint recovery after processing failure."""
        
        with TestTimer("failure_recovery"):
            ingest_service = IngestService(db_session)
            
            # Process some messages and save checkpoint
            initial_messages = mock_raw_messages[:1]
            processed_vacancies = ingest_service.process_raw_messages(initial_messages)
            assert len(processed_vacancies) == 1
            
            ingest_service.save_checkpoint(
                channel_id=sample_channel.id,
                last_processed_id="msg-001",
                checkpoint_data="before_failure"
            )
            
            # Simulate failure by processing messages that would cause duplicates
            # (in real scenario, this might be a network error, etc.)
            try:
                # Simulate some processing that might fail
                failing_messages = mock_raw_messages
                # In a real scenario, this might raise an exception
                # For this test, we'll just verify checkpoint is preserved
                ingest_service.process_raw_messages(failing_messages)
            except Exception:
                pass  # Simulated failure
            
            # Verify checkpoint is still intact
            checkpoint = ingest_service.get_checkpoint(sample_channel.id)
            assert checkpoint == "msg-001"
            
            # Recovery: continue processing from checkpoint
            recovery_service = IngestService(db_session)
            remaining_messages = mock_raw_messages[1:]  # Skip already processed
            recovered_vacancies = recovery_service.process_raw_messages(remaining_messages)
            
            # Should process remaining messages without issues
            assert len(recovered_vacancies) == 1
    
    def test_checkpoint_data_integrity(self, db_session, sample_channel, test_timer):
        """Test that checkpoint data maintains integrity."""
        
        with TestTimer("checkpoint_integrity"):
            ingest_service = IngestService(db_session)
            
            # Test with complex checkpoint data
            complex_checkpoint_data = {
                "last_cursor": "msg-123",
                "processed_at": "2023-01-01T12:00:00Z",
                "batch_size": 50,
                "metadata": {
                    "source": "api",
                    "version": "1.0",
                    "filters": ["active", "remote"]
                }
            }
            
            import json
            checkpoint_json = json.dumps(complex_checkpoint_data)
            
            ingest_service.save_checkpoint(
                channel_id=sample_channel.id,
                last_processed_id="msg-123",
                checkpoint_data=checkpoint_json
            )
            
            # Retrieve and verify data integrity
            checkpoint_repo = IngestCheckpointRepository(db_session)
            retrieved_checkpoint = checkpoint_repo.get_by_channel(sample_channel.id)
            
            assert retrieved_checkpoint is not None
            assert retrieved_checkpoint.last_processed_id == "msg-123"
            
            # Parse and verify complex data
            parsed_data = json.loads(retrieved_checkpoint.checkpoint_data)
            assert parsed_data["last_cursor"] == "msg-123"
            assert parsed_data["batch_size"] == 50
            assert "remote" in parsed_data["metadata"]["filters"]


@pytest.mark.e2e
@pytest.mark.slow
class TestBackfillPerformance:
    """Test performance of backfill operations."""
    
    def test_large_checkpoint_handling(self, db_session, sample_channel, test_timer):
        """Test handling of large checkpoint data."""
        
        with TestTimer("large_checkpoint"):
            ingest_service = IngestService(db_session)
            
            # Create large checkpoint data
            large_data = "x" * 10000  # 10KB of data
            ingest_service.save_checkpoint(
                channel_id=sample_channel.id,
                last_processed_id="large-msg",
                checkpoint_data=large_data
            )
            
            # Retrieve and verify
            retrieved = ingest_service.get_checkpoint(sample_channel.id)
            assert retrieved == "large-msg"
            
            checkpoint_repo = IngestCheckpointRepository(db_session)
            checkpoint = checkpoint_repo.get_by_channel(sample_channel.id)
            assert checkpoint.checkpoint_data == large_data
    
    def test_checkpoint_throughput(self, db_session, test_timer):
        """Test checkpoint creation throughput."""
        
        with TestTimer("checkpoint_throughput"):
            from src.repositories import ChannelRepository
            from src.schemas import ChannelCreate
            
            # Create multiple channels
            channel_repo = ChannelRepository(db_session)
            channels = []
            
            for i in range(10):
                channel_data = ChannelCreate(name=f"throughput-channel-{i}")
                channel = channel_repo.create(channel_data)
                channels.append(channel)
            
            ingest_service = IngestService(db_session)
            
            # Create checkpoints for all channels
            for i, channel in enumerate(channels):
                ingest_service.save_checkpoint(
                    channel_id=channel.id,
                    last_processed_id=f"throughput-msg-{i}",
                    checkpoint_data=f"throughput_data_{i}"
                )
            
            # Verify all checkpoints were created
            checkpoint_repo = IngestCheckpointRepository(db_session)
            all_checkpoints = checkpoint_repo.db.query(checkpoint_repo.model).all()
            assert len(all_checkpoints) == len(channels)
        
        # Performance assertion
        if hasattr(TestTimer, 'timings'):
            throughput_time = TestTimer.timings.get("checkpoint_throughput", 0)
            assert throughput_time < 2.0, f"Checkpoint throughput too slow: {throughput_time:.3f}s"