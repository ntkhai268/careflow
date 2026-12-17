ALTER TABLE queue.queue_configs
    ADD COLUMN avg_result_review_minutes integer NOT NULL DEFAULT 5,
    ADD CONSTRAINT ck_queue_avg_result_review_minutes
        CHECK (avg_result_review_minutes BETWEEN 1 AND 240);
