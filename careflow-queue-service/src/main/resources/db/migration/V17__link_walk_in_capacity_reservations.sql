ALTER TABLE queue.queue_entries
    ADD COLUMN capacity_reservation_id UUID;

CREATE UNIQUE INDEX uq_queue_entry_capacity_reservation
    ON queue.queue_entries(capacity_reservation_id)
    WHERE capacity_reservation_id IS NOT NULL;
