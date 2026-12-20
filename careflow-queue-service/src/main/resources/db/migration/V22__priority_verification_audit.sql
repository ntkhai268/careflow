CREATE TABLE queue.priority_verification_audit (
 id UUID PRIMARY KEY,
 entry_id UUID NOT NULL,
 actor_id UUID NOT NULL,
 old_reason VARCHAR(50),
 new_reason VARCHAR(50),
 created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_priority_verification_entry ON queue.priority_verification_audit(entry_id, created_at);
