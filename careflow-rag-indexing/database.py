"""Layer-2 structured loaders, PostgreSQL bulk writer, and 12-check post-ingest auditor."""

from __future__ import annotations

import csv
import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

import numpy as np

from parser import unaccent_lower
from registry import (
    ALLERGY_JSON_PATH,
    AUDIT_REPORT_PATH,
    CAREFLOW_NAMESPACE,
    DDI_CSV_PATH,
    EMBED_DIMENSION,
    EMBED_MODEL_NAME,
    ICD10_CSV_PATH,
    PROTOCOL_REGISTRY,
    SCHEMA_SQL_PATH,
    ChildChunkRecord,
)


def _build_alias_map(raw_aliases: Dict[str, str]) -> Dict[str, List[str]]:
    adj: Dict[str, set[str]] = {}
    for key, val in raw_aliases.items():
        kn = unaccent_lower(key)
        vn = unaccent_lower(val)
        adj.setdefault(kn, {kn, vn}).add(vn)
        adj.setdefault(vn, {kn, vn}).add(kn)
    return {k: sorted(vals) for k, vals in adj.items()}


def _canonicalize_drug(raw_name: str, raw_aliases: Dict[str, str], bi_map: Dict[str, List[str]]) -> Tuple[str, List[str]]:
    norm = unaccent_lower(raw_name)
    canonical = unaccent_lower(raw_aliases.get(norm, norm))
    aliases = set(bi_map.get(norm, [norm])) | set(bi_map.get(canonical, [canonical])) | {norm, canonical}
    return canonical, sorted(aliases)


def load_layer2_data() -> Tuple[List[Tuple[Any, ...]], List[Tuple[Any, ...]], List[Tuple[Any, ...]]]:
    allergy_doc = json.loads(ALLERGY_JSON_PATH.read_text(encoding="utf-8"))
    vn_en_aliases: Dict[str, str] = allergy_doc.get("vn_en_active_ingredient_aliases", {})
    bi_map = _build_alias_map(vn_en_aliases)

    ddi_rows: List[Tuple[Any, ...]] = []
    with DDI_CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f_ddi:
        for row in csv.DictReader(f_ddi):
            stt = int(row["stt"])
            d1_raw, d2_raw = row["drug_1"].strip(), row["drug_2"].strip()
            d1_norm, d1_aliases = _canonicalize_drug(d1_raw, vn_en_aliases, bi_map)
            d2_norm, d2_aliases = _canonicalize_drug(d2_raw, vn_en_aliases, bi_map)
            row_id = uuid.uuid5(CAREFLOW_NAMESPACE, f"ddi:5948:{stt}:{d1_norm}:{d2_norm}")
            ddi_rows.append(
                (
                    str(row_id), stt, row["table_type"].strip(), d1_raw, d2_raw, d1_norm, d2_norm,
                    json.dumps(d1_aliases, ensure_ascii=False), json.dumps(d2_aliases, ensure_ascii=False),
                    "CONTRAINDICATED", (row.get("mechanism") or "").strip(),
                    row["consequence"].strip(), row["management"].strip(), "5948/QĐ-BYT",
                )
            )

    allergy_rows: List[Tuple[Any, ...]] = []
    for grp in allergy_doc.get("allergy_groups", []):
        gcode = grp["group_code"].strip()
        gid = uuid.uuid5(CAREFLOW_NAMESPACE, f"allergy_group:{gcode}")
        triggers = [unaccent_lower(x) for x in grp.get("allergy_triggers", [])]
        direct = [unaccent_lower(x) for x in grp.get("direct_contraindicated_drugs", [])]
        cross = [unaccent_lower(x) for x in grp.get("cross_reactive_drugs", [])]
        safe = [unaccent_lower(x) for x in grp.get("safe_alternatives", [])]
        allergy_rows.append(
            (
                str(gid), gcode, grp["group_name"].strip(), grp["source_reference"].strip(),
                grp["cross_reactivity_severity"].strip(),
                json.dumps(triggers, ensure_ascii=False), json.dumps(direct, ensure_ascii=False),
                json.dumps(cross, ensure_ascii=False), json.dumps(safe, ensure_ascii=False),
                json.dumps(vn_en_aliases, ensure_ascii=False), grp["clinical_guidance"].strip(),
                " ".join(sorted(set(triggers + direct + cross))),
            )
        )

    icd10_rows: List[Tuple[Any, ...]] = []
    with ICD10_CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f_icd:
        for row in csv.DictReader(f_icd):
            code = row["icd10_code"].strip()
            vi = row["disease_name_vi"].strip()
            vi_unaccent = unaccent_lower(vi)
            en = (row.get("disease_name_en") or "").strip()
            icd10_rows.append(
                (
                    code, vi, vi_unaccent, en,
                    (row.get("chapter") or "").strip(),
                    (row.get("block") or "").strip(),
                    f"{code.lower()} {vi.lower()} {vi_unaccent} {en.lower()}".strip(),
                )
            )

    return ddi_rows, allergy_rows, icd10_rows


def _vec_literal(vec: np.ndarray) -> str:
    return "[" + ",".join(f"{float(x):.6f}" for x in vec) + "]"


def _insert_layer2_rows(
    cur,
    ddi_rows: List[Tuple[Any, ...]],
    allergy_rows: List[Tuple[Any, ...]],
    icd10_rows: List[Tuple[Any, ...]],
) -> None:
    import psycopg2.extras

    psycopg2.extras.execute_values(
        cur,
        """
        INSERT INTO public.clinical_ddi_rules
            (id, stt, table_type, drug_1_raw, drug_2_raw, drug_1_norm, drug_2_norm,
             drug_1_aliases, drug_2_aliases, severity, mechanism, consequence, management, source_code)
        VALUES %s
        """,
        ddi_rows,
        page_size=500,
    )
    psycopg2.extras.execute_values(
        cur,
        """
        INSERT INTO public.clinical_allergy_groups
            (id, group_code, group_name, source_reference, cross_reactivity_severity,
             allergy_triggers, direct_contraindicated_drugs, cross_reactive_drugs,
             safe_alternatives, vn_en_aliases, clinical_guidance, triggers_search_text)
        VALUES %s
        """,
        allergy_rows,
    )
    psycopg2.extras.execute_values(
        cur,
        """
        INSERT INTO public.clinical_icd10_dictionary
            (icd10_code, disease_name_vi, disease_name_vi_unaccent, disease_name_en,
             chapter, block, search_text)
        VALUES %s
        """,
        icd10_rows,
        page_size=1000,
    )


def sync_layer2_tables(
    conn,
    ddi_rows: List[Tuple[Any, ...]],
    allergy_rows: List[Tuple[Any, ...]],
    icd10_rows: List[Tuple[Any, ...]],
) -> None:
    conn.autocommit = False
    with conn.cursor() as cur:
        cur.execute(
            "TRUNCATE TABLE public.clinical_ddi_rules, public.clinical_allergy_groups, public.clinical_icd10_dictionary;"
        )
        _insert_layer2_rows(cur, ddi_rows, allergy_rows, icd10_rows)
    conn.commit()
    conn.autocommit = True
    with conn.cursor() as cur:
        for tbl in ("clinical_ddi_rules", "clinical_allergy_groups", "clinical_icd10_dictionary"):
            cur.execute(f"ANALYZE public.{tbl};")


def apply_schema_and_ingest_all(
    conn,
    all_chunks: List[ChildChunkRecord],
    embeddings: List[np.ndarray],
    ddi_rows: List[Tuple[Any, ...]],
    allergy_rows: List[Tuple[Any, ...]],
    icd10_rows: List[Tuple[Any, ...]],
) -> None:
    import psycopg2.extras

    conn.autocommit = False
    with conn.cursor() as cur:
        print(f"[DB] Applying schema migration {SCHEMA_SQL_PATH.name} ...")
        cur.execute(SCHEMA_SQL_PATH.read_text(encoding="utf-8"))
        cur.execute("TRUNCATE TABLE public.clinical_guideline_documents CASCADE;")

        doc_tuples = [
            (
                str(uuid.uuid5(CAREFLOW_NAMESPACE, f"doc:{spec.code}")),
                spec.code, spec.title, spec.issuer, spec.published_year,
                spec.specialty, spec.source_url, True,
            )
            for spec in PROTOCOL_REGISTRY
        ]
        psycopg2.extras.execute_values(
            cur,
            """
            INSERT INTO public.clinical_guideline_documents
                (id, code, title, issuer, published_year, specialty, source_url, is_active)
            VALUES %s
            """,
            doc_tuples,
        )

        chunk_sql = """
            INSERT INTO public.clinical_guideline_chunks
                (id, document_id, parent_chunk_id, section_title, content, parent_content,
                 embedding_content, content_unaccent, metadata, embedding)
            VALUES %s
        """
        batch: List[Tuple[Any, ...]] = []
        for rec, vec in zip(all_chunks, embeddings):
            batch.append(
                (
                    str(rec.chunk_id), str(rec.document_id), str(rec.parent_chunk_id),
                    rec.section_title, rec.content, rec.parent_content,
                    rec.embedding_content, rec.content_unaccent,
                    json.dumps(rec.metadata, ensure_ascii=False), _vec_literal(vec),
                )
            )
            if len(batch) >= 250:
                psycopg2.extras.execute_values(cur, chunk_sql, batch, page_size=250)
                batch.clear()
        if batch:
            psycopg2.extras.execute_values(cur, chunk_sql, batch, page_size=250)

        _insert_layer2_rows(cur, ddi_rows, allergy_rows, icd10_rows)

    conn.commit()
    conn.autocommit = True
    with conn.cursor() as cur:
        for tbl in (
            "clinical_guideline_documents", "clinical_guideline_chunks",
            "clinical_ddi_rules", "clinical_allergy_groups", "clinical_icd10_dictionary",
        ):
            cur.execute(f"ANALYZE public.{tbl};")


def run_post_ingest_audit(conn, sample_vec: np.ndarray, prefix_mode: str) -> Dict[str, Any]:
    with conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM public.clinical_guideline_documents;")
        doc_count = cur.fetchone()[0]
        cur.execute("SELECT count(*), count(DISTINCT parent_chunk_id) FROM public.clinical_guideline_chunks;")
        chunk_count, parent_count = cur.fetchone()
        cur.execute("SELECT count(*) FROM public.clinical_guideline_chunks WHERE section_title IS NULL OR btrim(section_title) = '';")
        missing_heading_count = cur.fetchone()[0]
        cur.execute(
            """
            SELECT count(*) FROM public.clinical_guideline_chunks
            WHERE content ~* '(^#+\\s*(mục lục|tài liệu tham khảo|nơi nhận)|kt\\.\\s*bộ trưởng|syt_hochiminh_vt|syt_binhdinh_vt)';
            """
        )
        admin_noise_chunks = cur.fetchone()[0]

        cur.execute("SELECT content FROM public.clinical_guideline_chunks WHERE (metadata->>'has_table')::boolean = true;")
        table_chunks = [r[0] for r in cur.fetchall()]
        headerless_tables = sum(
            1
            for tc in table_chunks
            if len([ln.strip() for ln in tc.splitlines() if ln.strip().startswith("|")]) < 2
            or not any(re.match(r"^\|[\s:\-|]+\|$", ln.strip()) for ln in tc.splitlines() if ln.strip().startswith("|"))
        )

        cur.execute("SELECT vector_dims(embedding) FROM public.clinical_guideline_chunks LIMIT 1;")
        vec_dim = cur.fetchone()[0]
        cur.execute("SELECT count(*) FROM public.clinical_ddi_rules;")
        ddi_count = cur.fetchone()[0]
        cur.execute("SELECT count(*) FROM public.clinical_allergy_groups;")
        allergy_count = cur.fetchone()[0]
        cur.execute("SELECT count(*) FROM public.clinical_icd10_dictionary;")
        icd10_count = cur.fetchone()[0]

        cur.execute(
            """
            SELECT d.code, d.specialty, count(c.id), count(DISTINCT c.parent_chunk_id),
                   round(avg((c.metadata->>'token_count')::numeric), 1),
                   round(avg((c.metadata->>'parent_token_count')::numeric), 1)
            FROM public.clinical_guideline_documents d
            LEFT JOIN public.clinical_guideline_chunks c ON c.document_id = d.id
            GROUP BY d.code, d.specialty ORDER BY d.code;
            """
        )
        per_doc = [
            {
                "code": r[0], "specialty": r[1], "child_chunks": r[2], "parent_chunks": r[3],
                "avg_child_tokens": float(r[4] or 0), "avg_parent_tokens": float(r[5] or 0),
            }
            for r in cur.fetchall()
        ]

        vec_lit = _vec_literal(sample_vec)
        cur.execute("BEGIN;")
        cur.execute("SET LOCAL hnsw.ef_search = 100;")
        cur.execute("SET LOCAL hnsw.iterative_scan = relaxed_order;")
        cur.execute(
            """
            SELECT d.code, c.section_title, round((1.0 - (c.embedding <=> %s::vector))::numeric, 4)
            FROM public.clinical_guideline_chunks c
            JOIN public.clinical_guideline_documents d ON d.id = c.document_id
            WHERE d.specialty = 'HO_HAP'
            ORDER BY c.embedding <=> %s::vector ASC LIMIT 3;
            """,
            (vec_lit, vec_lit),
        )
        hnsw_hits = [{"code": r[0], "section": r[1], "similarity": float(r[2])} for r in cur.fetchall()]
        cur.execute("COMMIT;")

        cur.execute(
            """
            SELECT d.code, c.section_title,
                   round(ts_rank_cd(c.tsv_content, to_tsquery('simple', 'viem & phoi & levofloxacin'))::numeric, 4) AS rank
            FROM public.clinical_guideline_chunks c
            JOIN public.clinical_guideline_documents d ON d.id = c.document_id
            WHERE c.tsv_content @@ to_tsquery('simple', 'viem & phoi & levofloxacin')
            ORDER BY rank DESC LIMIT 3;
            """
        )
        bm25_hits = [{"code": r[0], "section": r[1], "rank": float(r[2])} for r in cur.fetchall()]

        cur.execute(
            """
            SELECT drug_1_raw, drug_2_raw, severity, consequence
            FROM public.clinical_ddi_rules
            WHERE (drug_1_aliases @> '["simvastatin"]'::jsonb AND drug_2_aliases @> '["clarithromycin"]'::jsonb)
               OR (drug_1_aliases @> '["clarithromycin"]'::jsonb AND drug_2_aliases @> '["simvastatin"]'::jsonb)
               OR (drug_1_aliases @> '["acitretin"]'::jsonb AND drug_2_aliases @> '["doxycyclin"]'::jsonb)
            LIMIT 3;
            """
        )
        ddi_smoke = [{"drug_1": r[0], "drug_2": r[1], "severity": r[2], "consequence": r[3][:120]} for r in cur.fetchall()]

        cur.execute(
            """
            SELECT icd10_code, disease_name_vi,
                   round(similarity(disease_name_vi_unaccent, 'trao nguoc da day thuc quan')::numeric, 4) AS trgm_sim
            FROM public.clinical_icd10_dictionary
            WHERE disease_name_vi_unaccent % 'trao nguoc da day thuc quan'
            ORDER BY trgm_sim DESC LIMIT 3;
            """
        )
        icd10_smoke = [{"code": r[0], "name_vi": r[1], "trgm_sim": float(r[2])} for r in cur.fetchall()]

    checks = {
        "layer1_documents_eq_12": doc_count == 12,
        "zero_admin_noise_chunks": admin_noise_chunks == 0,
        "zero_missing_headings": missing_heading_count == 0,
        "zero_headerless_tables": headerless_tables == 0,
        "vector_dimension_eq_1024": vec_dim == EMBED_DIMENSION,
        "layer2_ddi_eq_701": ddi_count == 701,
        "layer2_allergy_groups_eq_6": allergy_count == 6,
        "layer2_icd10_eq_15844": icd10_count == 15844,
        "hnsw_filtered_query_ok": len(hnsw_hits) > 0,
        "unaccent_bm25_query_ok": len(bm25_hits) > 0,
        "ddi_exact_lookup_ok": len(ddi_smoke) > 0,
        "icd10_trgm_lookup_ok": len(icd10_smoke) > 0,
    }

    report = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "prefix_mode": prefix_mode,
        "embed_model": EMBED_MODEL_NAME,
        "vector_dimension": vec_dim,
        "all_checks_passed": all(checks.values()),
        "checks": checks,
        "counts": {
            "clinical_guideline_documents": doc_count,
            "clinical_guideline_chunks_child": chunk_count,
            "unique_parent_chunks": parent_count,
            "table_chunks": len(table_chunks),
            "clinical_ddi_rules": ddi_count,
            "clinical_allergy_groups": allergy_count,
            "clinical_icd10_dictionary": icd10_count,
        },
        "per_document_summary": per_doc,
        "smoke_tests": {
            "hnsw_1024d_iterative_scan": hnsw_hits,
            "weighted_unaccent_bm25": bm25_hits,
            "deterministic_ddi_sql": ddi_smoke,
            "icd10_pg_trgm_unaccent": icd10_smoke,
        },
    }
    AUDIT_REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    AUDIT_REPORT_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report
