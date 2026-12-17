ALTER TABLE queue.queue_configs
    ADD COLUMN dynamic_weights_enabled boolean NOT NULL DEFAULT false,
    ADD COLUMN priority_wait_threshold_minutes integer NOT NULL DEFAULT 15,
    ADD COLUMN normal_wait_threshold_minutes integer NOT NULL DEFAULT 45,
    ADD COLUMN result_wait_threshold_minutes integer NOT NULL DEFAULT 20,
    ADD COLUMN scheduler_cycle_plan varchar(4) NOT NULL DEFAULT '',
    ADD COLUMN scheduler_cycle_cursor integer NOT NULL DEFAULT 0,
    ADD COLUMN scheduler_cycle_consumed_mask integer NOT NULL DEFAULT 0,
    ADD COLUMN scheduler_cycle_policy_version bigint NOT NULL DEFAULT 0,
    ADD COLUMN scheduler_cycle_reason varchar(60) NOT NULL DEFAULT 'BASE_1_1_1',
    ADD COLUMN scheduler_cycle_dynamic_enabled boolean NOT NULL DEFAULT false,
    ADD COLUMN scheduler_cycle_priority_wait_ratio double precision NOT NULL DEFAULT 0,
    ADD COLUMN scheduler_cycle_normal_wait_ratio double precision NOT NULL DEFAULT 0,
    ADD COLUMN scheduler_cycle_result_wait_ratio double precision NOT NULL DEFAULT 0,
    ADD COLUMN last_priority_called_at timestamptz,
    ADD COLUMN last_normal_called_at timestamptz,
    ADD COLUMN last_result_review_called_at timestamptz;

ALTER TABLE queue.queue_configs
    ALTER COLUMN priority_ratio_n SET DEFAULT 1,
    ALTER COLUMN normal_ratio_m SET DEFAULT 1,
    ADD CONSTRAINT ck_queue_priority_wait_threshold
        CHECK (priority_wait_threshold_minutes BETWEEN 1 AND 240),
    ADD CONSTRAINT ck_queue_normal_wait_threshold
        CHECK (normal_wait_threshold_minutes BETWEEN 1 AND 240),
    ADD CONSTRAINT ck_queue_result_wait_threshold
        CHECK (result_wait_threshold_minutes BETWEEN 1 AND 240),
    ADD CONSTRAINT ck_queue_scheduler_cycle_plan
        CHECK (scheduler_cycle_plan IN ('', 'PNR', 'PPNR', 'PNNR', 'PNRR')),
    ADD CONSTRAINT ck_queue_scheduler_cycle_cursor
        CHECK (scheduler_cycle_cursor BETWEEN 0 AND 4),
    ADD CONSTRAINT ck_queue_scheduler_cycle_mask
        CHECK (scheduler_cycle_consumed_mask BETWEEN 0 AND 15);

UPDATE queue.queue_configs
SET priority_ratio_n = 1,
    normal_ratio_m = 1;
