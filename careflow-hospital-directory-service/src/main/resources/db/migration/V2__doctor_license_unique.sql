-- Chuẩn hóa uniqueness cho số chứng chỉ hành nghề khi bảng doctor_profiles đã tồn tại
DO $$
BEGIN
    IF to_regclass('doctor_profiles') IS NOT NULL OR EXISTS (
        SELECT 1 FROM information_schema.tables
        WHERE table_schema = current_schema() AND table_name = 'doctor_profiles'
    ) THEN
        UPDATE doctor_profiles
        SET license_number = 'CCHN-006789/HCM'
        WHERE id = 'd0000006-0000-0000-0000-000000000006'
          AND license_number = 'CCHN-005678/HCM';

        IF NOT EXISTS (
            SELECT 1 FROM doctor_profiles
            WHERE license_number IS NOT NULL AND btrim(license_number) <> ''
            GROUP BY btrim(license_number)
            HAVING count(*) > 1
        ) THEN
            CREATE UNIQUE INDEX IF NOT EXISTS uq_doctor_license_number
                ON doctor_profiles (btrim(license_number))
                WHERE license_number IS NOT NULL AND btrim(license_number) <> '';
        END IF;
    END IF;
END $$;
