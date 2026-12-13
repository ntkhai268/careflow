-- V3 also supports databases created by the older AI schema. Fresh databases
-- need those legacy columns before V3 can relax their nullability.
ALTER TABLE ai_clinical_interactions ADD COLUMN IF NOT EXISTS doctor_id UUID;
ALTER TABLE ai_clinical_interactions ADD COLUMN IF NOT EXISTS user_question TEXT;
ALTER TABLE ai_clinical_interactions ADD COLUMN IF NOT EXISTS prompt_snapshot TEXT;
ALTER TABLE ai_clinical_interactions ADD COLUMN IF NOT EXISTS service_mode VARCHAR(50);
