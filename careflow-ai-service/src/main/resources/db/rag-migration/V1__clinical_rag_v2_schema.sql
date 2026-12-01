-- =============================================================================
-- CareFlow Clinical RAG v2 — Schema Migration (PostgreSQL 16 + pgvector 0.8.7)
-- Target DB: careflow_ai (port 5433)
-- Layer 1: clinical_guideline_documents, clinical_guideline_chunks (1024d BGE-M3, Parent-Child)
-- Layer 2: clinical_ddi_rules, clinical_allergy_groups, clinical_icd10_dictionary
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS unaccent;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

-- Immutable unaccent wrapper for GENERATED columns and functional GIN indexes
CREATE OR REPLACE FUNCTION public.immutable_unaccent(text)
RETURNS text
LANGUAGE sql IMMUTABLE PARALLEL SAFE STRICT AS
$func$
    SELECT public.unaccent('public.unaccent'::regdictionary, $1)
$func$;

-- =============================================================================
-- LAYER 1A: CLINICAL GUIDELINE DOCUMENTS (12 Standard Protocols)
-- =============================================================================
CREATE TABLE IF NOT EXISTS public.clinical_guideline_documents (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    code varchar(100) UNIQUE NOT NULL,
    title varchar(500) NOT NULL,
    issuer varchar(255) NOT NULL DEFAULT 'Bộ Y Tế Việt Nam',
    published_year integer NOT NULL,
    specialty varchar(100) NOT NULL,
    source_url varchar(1000),
    is_active boolean NOT NULL DEFAULT true,
    created_at timestamp without time zone DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_clinical_docs_specialty
    ON public.clinical_guideline_documents USING btree (specialty);

CREATE INDEX IF NOT EXISTS idx_clinical_docs_active
    ON public.clinical_guideline_documents USING btree (is_active);

-- =============================================================================
-- LAYER 1B: CLINICAL GUIDELINE CHUNKS (Reset V0 -> V2 Parent-Child + 1024d HNSW)
-- =============================================================================
DROP TABLE IF EXISTS public.clinical_guideline_chunks CASCADE;

CREATE TABLE public.clinical_guideline_chunks (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id uuid NOT NULL REFERENCES public.clinical_guideline_documents(id) ON DELETE CASCADE,
    parent_chunk_id uuid NOT NULL,
    section_title varchar(500),
    content text NOT NULL,
    parent_content text NOT NULL,
    embedding_content text NOT NULL,
    content_unaccent text NOT NULL,
    metadata jsonb NOT NULL DEFAULT '{}'::jsonb,
    embedding public.vector(1024) NOT NULL,
    tsv_content tsvector GENERATED ALWAYS AS (
        setweight(
            to_tsvector(
                'simple'::regconfig,
                coalesce(section_title, '') || ' ' || public.immutable_unaccent(lower(coalesce(section_title, '')))
            ),
            'A'
        ) ||
        setweight(to_tsvector('simple'::regconfig, coalesce(embedding_content, '')), 'B') ||
        setweight(to_tsvector('simple'::regconfig, coalesce(content_unaccent, '')), 'C')
    ) STORED,
    created_at timestamp without time zone DEFAULT now()
);

CREATE INDEX idx_clinical_chunks_doc
    ON public.clinical_guideline_chunks USING btree (document_id);

CREATE INDEX idx_clinical_chunks_parent
    ON public.clinical_guideline_chunks USING btree (parent_chunk_id);

CREATE INDEX idx_clinical_chunks_hnsw
    ON public.clinical_guideline_chunks USING hnsw (embedding public.vector_cosine_ops)
    WITH (m = 16, ef_construction = 128);

CREATE INDEX idx_clinical_chunks_tsv
    ON public.clinical_guideline_chunks USING gin (tsv_content);

CREATE INDEX idx_clinical_chunks_trgm
    ON public.clinical_guideline_chunks USING gin (content_unaccent public.gin_trgm_ops);

CREATE INDEX idx_clinical_chunks_meta
    ON public.clinical_guideline_chunks USING gin (metadata);

-- =============================================================================
-- LAYER 2A: DETERMINISTIC DDI CONTRAINDICATED RULES (5948/QĐ-BYT — 701 pairs)
-- =============================================================================
DROP TABLE IF EXISTS public.clinical_ddi_rules CASCADE;

CREATE TABLE public.clinical_ddi_rules (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    stt integer NOT NULL,
    table_type text NOT NULL,
    drug_1_raw text NOT NULL,
    drug_2_raw text NOT NULL,
    drug_1_norm text NOT NULL,
    drug_2_norm text NOT NULL,
    drug_1_aliases jsonb NOT NULL DEFAULT '[]'::jsonb,
    drug_2_aliases jsonb NOT NULL DEFAULT '[]'::jsonb,
    severity varchar(50) NOT NULL DEFAULT 'CONTRAINDICATED',
    mechanism text,
    consequence text NOT NULL,
    management text NOT NULL,
    source_code varchar(80) NOT NULL DEFAULT '5948/QĐ-BYT',
    created_at timestamp without time zone DEFAULT now(),
    CONSTRAINT uq_clinical_ddi_stt_pair UNIQUE (stt, drug_1_norm, drug_2_norm)
);

CREATE INDEX idx_clinical_ddi_pair_fwd
    ON public.clinical_ddi_rules USING btree (drug_1_norm, drug_2_norm);

CREATE INDEX idx_clinical_ddi_pair_rev
    ON public.clinical_ddi_rules USING btree (drug_2_norm, drug_1_norm);

CREATE INDEX idx_clinical_ddi_drug1_trgm
    ON public.clinical_ddi_rules USING gin (drug_1_norm public.gin_trgm_ops);

CREATE INDEX idx_clinical_ddi_drug2_trgm
    ON public.clinical_ddi_rules USING gin (drug_2_norm public.gin_trgm_ops);

CREATE INDEX idx_clinical_ddi_aliases1_gin
    ON public.clinical_ddi_rules USING gin (drug_1_aliases);

CREATE INDEX idx_clinical_ddi_aliases2_gin
    ON public.clinical_ddi_rules USING gin (drug_2_aliases);

-- =============================================================================
-- LAYER 2B: CROSS-REACTIVITY ALLERGY GROUPS (6 Groups + VN/EN Active Aliases)
-- =============================================================================
DROP TABLE IF EXISTS public.clinical_allergy_groups CASCADE;

CREATE TABLE public.clinical_allergy_groups (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    group_code varchar(80) UNIQUE NOT NULL,
    group_name text NOT NULL,
    source_reference text NOT NULL,
    cross_reactivity_severity varchar(80) NOT NULL,
    allergy_triggers jsonb NOT NULL DEFAULT '[]'::jsonb,
    direct_contraindicated_drugs jsonb NOT NULL DEFAULT '[]'::jsonb,
    cross_reactive_drugs jsonb NOT NULL DEFAULT '[]'::jsonb,
    safe_alternatives jsonb NOT NULL DEFAULT '[]'::jsonb,
    vn_en_aliases jsonb NOT NULL DEFAULT '{}'::jsonb,
    clinical_guidance text NOT NULL,
    triggers_search_text text NOT NULL,
    created_at timestamp without time zone DEFAULT now()
);

CREATE INDEX idx_clinical_allergy_triggers_gin
    ON public.clinical_allergy_groups USING gin (allergy_triggers);

CREATE INDEX idx_clinical_allergy_direct_gin
    ON public.clinical_allergy_groups USING gin (direct_contraindicated_drugs);

CREATE INDEX idx_clinical_allergy_cross_gin
    ON public.clinical_allergy_groups USING gin (cross_reactive_drugs);

CREATE INDEX idx_clinical_allergy_search_trgm
    ON public.clinical_allergy_groups USING gin (triggers_search_text public.gin_trgm_ops);

-- =============================================================================
-- LAYER 2C: ICD-10 DICTIONARY (15,844 Ministry of Health Disease Codes)
-- =============================================================================
DROP TABLE IF EXISTS public.clinical_icd10_dictionary CASCADE;

CREATE TABLE public.clinical_icd10_dictionary (
    icd10_code varchar(20) PRIMARY KEY,
    disease_name_vi text NOT NULL,
    disease_name_vi_unaccent text NOT NULL,
    disease_name_en text,
    chapter text,
    block text,
    search_text text NOT NULL,
    created_at timestamp without time zone DEFAULT now()
);

CREATE INDEX idx_clinical_icd10_code_lower
    ON public.clinical_icd10_dictionary USING btree (lower(icd10_code));

CREATE INDEX idx_clinical_icd10_vi_trgm
    ON public.clinical_icd10_dictionary USING gin (disease_name_vi_unaccent public.gin_trgm_ops);

CREATE INDEX idx_clinical_icd10_search_trgm
    ON public.clinical_icd10_dictionary USING gin (search_text public.gin_trgm_ops);

CREATE INDEX idx_clinical_icd10_tsv
    ON public.clinical_icd10_dictionary USING gin (to_tsvector('simple'::regconfig, search_text));
