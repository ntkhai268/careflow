-- Flyway Migration V2: Sequence-backed EMR record numbers (race-free across concurrent calls and restarts)
CREATE SEQUENCE IF NOT EXISTS emr_record_number_seq START WITH 1 INCREMENT BY 1;

DO $$
DECLARE
    max_seq BIGINT;
BEGIN
    SELECT GREATEST(
        COALESCE((
            SELECT MAX(CAST(substring(record_number FROM '(\d+)$') AS BIGINT))
            FROM medical_records
            WHERE record_number ~ '\d+$'
        ), 0),
        COALESCE((SELECT COUNT(*) FROM medical_records), 0)
    ) INTO max_seq;

    IF max_seq > 0 THEN
        PERFORM setval('emr_record_number_seq', max_seq, true);
    END IF;
END $$;
