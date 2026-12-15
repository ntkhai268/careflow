-- Bổ sung index truy vấn lâm sàng, đồng bộ độ rộng patient_name và ràng buộc sinh hiệu hợp lý
ALTER TABLE consultation_handovers ALTER COLUMN patient_name TYPE VARCHAR(150);

CREATE INDEX IF NOT EXISTS idx_consultation_patient ON consultations(patient_id);
CREATE INDEX IF NOT EXISTS idx_consultation_doctor ON consultations(doctor_id);
CREATE INDEX IF NOT EXISTS idx_consultation_appointment ON consultations(appointment_id);
CREATE INDEX IF NOT EXISTS idx_consultation_status ON consultations(status);
CREATE INDEX IF NOT EXISTS idx_consultation_doctor_status ON consultations(doctor_id, status);

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'consultations'::regclass AND conname = 'ck_consultation_temperature'
    ) THEN
        ALTER TABLE consultations
            ADD CONSTRAINT ck_consultation_temperature
            CHECK (temperature IS NULL OR (temperature >= 30.0 AND temperature <= 45.0)) NOT VALID;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'consultations'::regclass AND conname = 'ck_consultation_heart_rate'
    ) THEN
        ALTER TABLE consultations
            ADD CONSTRAINT ck_consultation_heart_rate
            CHECK (heart_rate IS NULL OR (heart_rate >= 20 AND heart_rate <= 300)) NOT VALID;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'consultations'::regclass AND conname = 'ck_consultation_spo2'
    ) THEN
        ALTER TABLE consultations
            ADD CONSTRAINT ck_consultation_spo2
            CHECK (spo2 IS NULL OR (spo2 >= 0 AND spo2 <= 100)) NOT VALID;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'consultations'::regclass AND conname = 'ck_consultation_height'
    ) THEN
        ALTER TABLE consultations
            ADD CONSTRAINT ck_consultation_height
            CHECK (height IS NULL OR (height >= 30.0 AND height <= 250.0)) NOT VALID;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'consultations'::regclass AND conname = 'ck_consultation_weight'
    ) THEN
        ALTER TABLE consultations
            ADD CONSTRAINT ck_consultation_weight
            CHECK (weight IS NULL OR (weight >= 1.0 AND weight <= 400.0)) NOT VALID;
    END IF;
END $$;
