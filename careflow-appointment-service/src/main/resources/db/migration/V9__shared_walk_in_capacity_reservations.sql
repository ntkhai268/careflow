CREATE TABLE appointment_walk_in_reservations (
    reservation_id UUID PRIMARY KEY,
    created_by_user_id UUID NOT NULL,
    idempotency_key VARCHAR(128) NOT NULL,
    request_fingerprint VARCHAR(64) NOT NULL,
    department_id UUID NOT NULL,
    department_code VARCHAR(50) NOT NULL,
    patient_id UUID NOT NULL,
    service_code VARCHAR(50) NOT NULL,
    room_id VARCHAR(50) NOT NULL,
    room_display_name VARCHAR(150) NOT NULL,
    service_date DATE NOT NULL,
    time_slot VARCHAR(20) NOT NULL,
    scheduled_start_at TIMESTAMPTZ NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    status VARCHAR(20) NOT NULL,
    queue_entry_id UUID,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uq_walk_in_reservation_actor_key UNIQUE (created_by_user_id, idempotency_key),
    CONSTRAINT ck_walk_in_reservation_status CHECK (status IN ('HELD', 'COMMITTED', 'RELEASED')),
    CONSTRAINT ck_walk_in_reservation_slot CHECK (time_slot ~ '^([01][0-9]|2[0-3]):[0-5][0-9]-([01][0-9]|2[0-3]):[0-5][0-9]$'),
    CONSTRAINT ck_walk_in_reservation_expiry CHECK (expires_at >= scheduled_start_at)
);

CREATE INDEX idx_walk_in_reservation_capacity
    ON appointment_walk_in_reservations(room_id, service_date, time_slot, status, expires_at);

CREATE UNIQUE INDEX uq_walk_in_reservation_queue_entry
    ON appointment_walk_in_reservations(queue_entry_id)
    WHERE queue_entry_id IS NOT NULL;
