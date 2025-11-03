-- Migration: Add channel_states table for backfill checkpoints
-- Version: 001
-- Description: Creates channel_states table to persist ingestion checkpoints

CREATE TABLE IF NOT EXISTS channel_states (
    id BIGSERIAL PRIMARY KEY,
    channel_id BIGINT NOT NULL UNIQUE REFERENCES channels(id) ON DELETE CASCADE,
    last_message_id BIGINT,
    last_message_timestamp TIMESTAMP,
    last_backfill_run TIMESTAMP,
    backfill_depth INTEGER NOT NULL DEFAULT 100,
    backfill_failure_count INTEGER NOT NULL DEFAULT 0,
    last_backfill_error TEXT,
    total_messages_backfilled BIGINT NOT NULL DEFAULT 0,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_channel_states_channel_id ON channel_states(channel_id);
CREATE INDEX IF NOT EXISTS ix_channel_states_last_backfill_run ON channel_states(last_backfill_run);

-- Add comment for documentation
COMMENT ON TABLE channel_states IS 'Stores backfill checkpoint state for each monitored channel';
COMMENT ON COLUMN channel_states.last_message_id IS 'ID of the last processed message for this channel';
COMMENT ON COLUMN channel_states.last_message_timestamp IS 'Timestamp of the last processed message';
COMMENT ON COLUMN channel_states.last_backfill_run IS 'When the last backfill was executed';
COMMENT ON COLUMN channel_states.backfill_depth IS 'Number of historical messages to fetch';
COMMENT ON COLUMN channel_states.backfill_failure_count IS 'Consecutive failures counter';
COMMENT ON COLUMN channel_states.last_backfill_error IS 'Last error message if backfill failed';
COMMENT ON COLUMN channel_states.total_messages_backfilled IS 'Total count of messages backfilled';
