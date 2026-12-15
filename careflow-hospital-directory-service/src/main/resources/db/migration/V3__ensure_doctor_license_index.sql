-- On a fresh database Flyway runs before Hibernate creates doctor_profiles.
CREATE TABLE IF NOT EXISTS doctor_profiles (
    id uuid PRIMARY KEY,
    user_id uuid NOT NULL,
    full_name varchar(150) NOT NULL,
    title varchar(50),
    department_code varchar(50),
    assigned_room_id varchar(50),
    specialization varchar(100),
    license_number varchar(50),
    is_active boolean NOT NULL DEFAULT true,
    primary_for_booking boolean,
    created_at timestamptz NOT NULL,
    updated_at timestamptz NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS uk_doctor_user_id ON doctor_profiles (user_id);
CREATE INDEX IF NOT EXISTS idx_doctor_department ON doctor_profiles (department_code);

-- Existing duplicates must be reconciled before this migration can succeed.
CREATE UNIQUE INDEX IF NOT EXISTS uq_doctor_license_number
    ON doctor_profiles (btrim(license_number))
    WHERE license_number IS NOT NULL AND btrim(license_number) <> '';
