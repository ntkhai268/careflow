ALTER TABLE queue.queue_entries
    ADD COLUMN late_check_in boolean NOT NULL DEFAULT false;
