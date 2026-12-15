CREATE INDEX IF NOT EXISTS idx_appointment_room_slot
    ON appointments (room_id, appointment_date, time_slot)
    WHERE status <> 'CANCELLED';

ALTER TABLE appointments
    ALTER COLUMN doctor_name TYPE VARCHAR(150),
    ALTER COLUMN patient_name TYPE VARCHAR(150);

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_indexes
        WHERE schemaname = current_schema()
          AND indexname = 'uq_appointment_patient_active_slot'
    ) THEN
        IF NOT EXISTS (
            SELECT 1
            FROM appointments
            WHERE status <> 'CANCELLED'
            GROUP BY patient_id, appointment_date, time_slot
            HAVING COUNT(*) > 1
        ) THEN
            CREATE UNIQUE INDEX uq_appointment_patient_active_slot
                ON appointments (patient_id, appointment_date, time_slot)
                WHERE status <> 'CANCELLED';
        ELSE
            RAISE NOTICE 'Skipped uq_appointment_patient_active_slot because duplicate active appointments already exist';
        END IF;
    END IF;
END $$;
