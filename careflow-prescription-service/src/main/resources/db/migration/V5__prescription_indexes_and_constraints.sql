CREATE INDEX IF NOT EXISTS idx_item_prescription
    ON prescription_items (prescription_id);

CREATE INDEX IF NOT EXISTS idx_prescription_doctor
    ON prescriptions (doctor_id);

CREATE INDEX IF NOT EXISTS idx_prescription_status
    ON prescriptions (status);

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'ck_prescription_item_duration_positive'
          AND conrelid = 'prescription_items'::regclass
    ) THEN
        ALTER TABLE prescription_items
            ADD CONSTRAINT ck_prescription_item_duration_positive
            CHECK (duration IS NULL OR duration > 0) NOT VALID;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'ck_prescription_item_quantity_positive'
          AND conrelid = 'prescription_items'::regclass
    ) THEN
        ALTER TABLE prescription_items
            ADD CONSTRAINT ck_prescription_item_quantity_positive
            CHECK (quantity IS NULL OR quantity > 0) NOT VALID;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conname = 'ck_prescription_status'
          AND conrelid = 'prescriptions'::regclass
    ) THEN
        ALTER TABLE prescriptions
            ADD CONSTRAINT ck_prescription_status
            CHECK (status IN ('DRAFT', 'CONFIRMED', 'DISPENSED', 'CANCELLED', 'CANCELLED_BY_AMENDMENT')) NOT VALID;
    END IF;
END $$;
