ALTER TABLE queue.queue_entries
    ADD COLUMN away_since timestamptz,
    ADD COLUMN requeued_at timestamptz;
