ALTER TABLE queue.queue_entries
    ADD COLUMN early_invitation_status VARCHAR(20) NOT NULL DEFAULT 'NOT_OFFERED',
    ADD COLUMN early_invitation_sent_at TIMESTAMPTZ,
    ADD COLUMN early_invitation_by_user_id UUID,
    ADD COLUMN early_invitation_expires_at TIMESTAMPTZ,
    ADD COLUMN early_invitation_responded_at TIMESTAMPTZ;

ALTER TABLE queue.queue_entries
    ADD CONSTRAINT ck_queue_early_invitation_status
        CHECK (early_invitation_status IN ('NOT_OFFERED', 'PENDING', 'ACCEPTED', 'DECLINED', 'EXPIRED'));

CREATE INDEX idx_queue_early_invitation_expiration
    ON queue.queue_entries (early_invitation_status, early_invitation_expires_at);
