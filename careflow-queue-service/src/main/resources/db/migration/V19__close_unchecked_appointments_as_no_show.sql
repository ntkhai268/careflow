ALTER TABLE queue.queue_entries
    ADD COLUMN no_show_at TIMESTAMPTZ;

ALTER TABLE queue.queue_entries
    DROP CONSTRAINT IF EXISTS ck_queue_entry_status;

ALTER TABLE queue.queue_entries
    ADD CONSTRAINT ck_queue_entry_status
        CHECK (status IN ('WAITING','QUEUED','CHECKED_IN','CALLED','IN_PROGRESS','COMPLETED','MISSED','CANCELLED','NO_SHOW'));
