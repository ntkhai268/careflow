"""
Read-only corpus inspection & multi-source candidate pooling tool for Clinical Golden Dataset v2.
Queries PostgreSQL (careflow_ai @ localhost:5433) and careflow-rag-inference (127.0.0.1:8096).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
import psycopg2
from psycopg2.extras import RealDictCursor


DEFAULT_DB_URL = os.getenv("RAG_DB_URL", "postgresql://careflow:careflow@localhost:5433/careflow_ai")
DEFAULT_INFER_URL = os.getenv("RAG_INFERENCE_URL", "http://127.0.0.1:8096")

RAW_STOPWORDS = {
    "là", "của", "và", "các", "những", "một", "được", "cho", "với", "trong",
    "khi", "nào", "gì", "thế", "sao", "như", "vậy", "tôi", "mình", "hãy",
    "xin", "vui", "lòng", "giúp", "nhé", "ạ", "thì", "mà", "bị", "tại",
    "về", "từ", "để", "trên", "dưới", "hay", "hoặc", "có", "không", "nên",
    "cần", "phải", "bệnh", "nhân", "người", "hiện", "đang", "bác", "sĩ",
    "gợi", "ý", "tư", "vấn", "này", "kia", "đó", "đây", "vào", "ra", "theo",
    "bằng", "sau", "trước", "nếu", "cùng", "kèm", "loại", "dùng", "thuốc",
}


def unaccent_lower(text: str) -> str:
    if not text:
        return ""
    s = text.replace("đ", "d").replace("Đ", "d")
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", s.lower()).strip()


STOPWORDS_UNACC = {unaccent_lower(w) for w in RAW_STOPWORDS} | RAW_STOPWORDS


def build_or_tsquery(query: str) -> str:
    parts = re.split(r"[^\w]+", query.strip(), flags=re.UNICODE)
    tokens: List[str] = []
    seen = set()
    for raw in parts:
        if not raw:
            continue
        low = raw.lower().strip()
        unacc = unaccent_lower(low)
        if len(unacc) < 2 or low in STOPWORDS_UNACC or unacc in STOPWORDS_UNACC:
            continue
        for tok in (low, unacc):
            clean = re.sub(r"[^\w]", "", tok, flags=re.UNICODE)
            if len(clean) >= 2 and clean not in seen:
                seen.add(clean)
                tokens.append(clean)
            if len(tokens) >= 24:
                break
        if len(tokens) >= 24:
            break
    return " | ".join(tokens)


def extract_trigram_terms(query: str) -> List[str]:
    terms: List[str] = []
    seen = set()
    for raw in re.split(r"[^\w\-]+", query.strip(), flags=re.UNICODE):
        unacc = unaccent_lower(raw)
        if len(unacc) < 4 or unacc in STOPWORDS_UNACC:
            continue
        if re.match(r"^[a-z0-9][a-z0-9\-]{2,}$", unacc) and unacc not in seen:
            seen.add(unacc)
            terms.append(unacc)
        if len(terms) >= 5:
            break
    return terms


def embed_query(query: str, infer_url: str) -> Optional[str]:
    try:
        resp = httpx.post(
            f"{infer_url.rstrip('/')}/embed",
            json={"texts": [query], "batch_size": 1, "max_length": 1024, "return_sparse": False},
            timeout=15.0,
        )
        resp.raise_for_status()
        data = resp.json()
        vec = data["embeddings"][0]
        return "[" + ",".join(f"{float(v):.6f}" for v in vec) + "]"
    except Exception as exc:
        print(f"[WARN] Embed failed: {exc}", file=sys.stderr)
        return None


def cmd_catalog(conn, out_path: Path) -> None:
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT d.code, d.title, d.specialty, d.published_year,
                   COUNT(c.id) AS child_count,
                   COUNT(DISTINCT c.parent_chunk_id) AS parent_count
            FROM clinical_guideline_documents d
            LEFT JOIN clinical_guideline_chunks c ON c.document_id = d.id
            GROUP BY d.id
            ORDER BY d.code
            """
        )
        documents = [dict(r) for r in cur.fetchall()]

        cur.execute(
            """
            SELECT c.id::text AS chunk_id,
                   c.parent_chunk_id::text AS parent_chunk_id,
                   d.code AS document_code,
                   d.specialty,
                   c.section_title,
                   COALESCE((c.metadata->>'has_table')::boolean, false) AS has_table,
                   LEFT(c.content, 380) AS content_preview
            FROM clinical_guideline_chunks c
            JOIN clinical_guideline_documents d ON d.id = c.document_id
            ORDER BY d.code, c.created_at, c.id
            """
        )
        chunks = [dict(r) for r in cur.fetchall()]

        cur.execute(
            """
            SELECT c.id::text AS chunk_id,
                   c.parent_chunk_id::text AS parent_chunk_id,
                   d.code AS document_code,
                   d.specialty,
                   c.section_title,
                   c.content
            FROM clinical_guideline_chunks c
            JOIN clinical_guideline_documents d ON d.id = c.document_id
            WHERE COALESCE((c.metadata->>'has_table')::boolean, false) = true
               OR c.content LIKE '%| --- |%'
            ORDER BY d.code, c.section_title, c.id
            """
        )
        tables = [dict(r) for r in cur.fetchall()]

        cur.execute(
            """
            SELECT group_code, group_name, source_reference, cross_reactivity_severity,
                   allergy_triggers, direct_contraindicated_drugs, cross_reactive_drugs,
                   safe_alternatives, clinical_guidance
            FROM clinical_allergy_groups
            ORDER BY group_code
            """
        )
        allergy_groups = [dict(r) for r in cur.fetchall()]

        cur.execute(
            """
            SELECT stt, table_type, drug_1_raw, drug_2_raw, drug_1_norm, drug_2_norm,
                   drug_1_aliases, drug_2_aliases, severity, mechanism, consequence, management
            FROM clinical_ddi_rules
            ORDER BY stt
            """
        )
        ddi_rules = [dict(r) for r in cur.fetchall()]

    payload = {
        "documents": documents,
        "chunk_index": chunks,
        "table_chunks": tables,
        "allergy_groups": allergy_groups,
        "ddi_rules": ddi_rules,
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"Catalog written to {out_path} | docs={len(documents)} chunks={len(chunks)} "
        f"tables={len(tables)} allergies={len(allergy_groups)} ddi={len(ddi_rules)}"
    )


def cmd_search_sql(conn, doc: Optional[str], kw: str, tables_only: bool, limit: int) -> None:
    kw_unacc = unaccent_lower(kw)
    clauses = ["(c.content_unaccent ILIKE %s OR public.immutable_unaccent(lower(COALESCE(c.section_title, ''))) ILIKE %s)"]
    params: List[Any] = [f"%{kw_unacc}%", f"%{kw_unacc}%"]
    if doc:
        clauses.append("d.code = %s")
        params.append(doc)
    if tables_only:
        clauses.append("(COALESCE((c.metadata->>'has_table')::boolean, false) = true OR c.content LIKE '%| --- |%')")
    params.append(limit)

    sql = f"""
        SELECT c.id::text AS chunk_id,
               c.parent_chunk_id::text AS parent_chunk_id,
               d.code AS document_code,
               d.specialty,
               c.section_title,
               c.content
        FROM clinical_guideline_chunks c
        JOIN clinical_guideline_documents d ON d.id = c.document_id
        WHERE {' AND '.join(clauses)}
        ORDER BY d.code, length(c.content) DESC
        LIMIT %s
    """
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(sql, params)
        rows = [dict(r) for r in cur.fetchall()]
    print(json.dumps(rows, ensure_ascii=False, indent=2))


def cmd_pool(conn, infer_url: str, query: str, specialty: Optional[str], top_k: int) -> None:
    vec_lit = embed_query(query, infer_url)
    tsq = build_or_tsquery(query)
    trgm_terms = extract_trigram_terms(query)

    pool: Dict[str, Dict[str, Any]] = {}
    spec_filter = "AND d.specialty = %s" if specialty else ""

    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        if vec_lit:
            cur.execute("BEGIN")
            cur.execute("SET LOCAL hnsw.ef_search = 100")
            cur.execute("SET LOCAL hnsw.iterative_scan = relaxed_order")
            params: List[Any] = [vec_lit]
            if specialty:
                params.append(specialty)
            params.extend([vec_lit, top_k])
            cur.execute(
                f"""
                SELECT c.id::text AS chunk_id,
                       c.parent_chunk_id::text AS parent_chunk_id,
                       d.code AS document_code,
                       d.specialty,
                       c.section_title,
                       c.content,
                       (1.0 - (c.embedding <=> %s::vector)) AS score
                FROM clinical_guideline_chunks c
                JOIN clinical_guideline_documents d ON d.id = c.document_id
                WHERE d.is_active = true {spec_filter}
                ORDER BY c.embedding <=> %s::vector
                LIMIT %s
                """,
                params,
            )
            for rank, row in enumerate(cur.fetchall(), start=1):
                cid = row["chunk_id"]
                entry = pool.setdefault(cid, {**dict(row), "channels": {}})
                entry["channels"]["dense"] = {"rank": rank, "score": round(float(row["score"]), 4)}
            cur.execute("COMMIT")

        if tsq:
            params = [tsq, tsq]
            if specialty:
                params.append(specialty)
            params.append(top_k)
            cur.execute(
                f"""
                SELECT c.id::text AS chunk_id,
                       c.parent_chunk_id::text AS parent_chunk_id,
                       d.code AS document_code,
                       d.specialty,
                       c.section_title,
                       c.content,
                       ts_rank_cd(c.tsv_content, to_tsquery('simple', %s)) AS score
                FROM clinical_guideline_chunks c
                JOIN clinical_guideline_documents d ON d.id = c.document_id
                WHERE d.is_active = true
                  AND c.tsv_content @@ to_tsquery('simple', %s)
                  {spec_filter}
                ORDER BY score DESC
                LIMIT %s
                """,
                params,
            )
            for rank, row in enumerate(cur.fetchall(), start=1):
                cid = row["chunk_id"]
                entry = pool.setdefault(cid, {**dict(row), "channels": {}})
                entry["channels"]["bm25_or"] = {"rank": rank, "score": round(float(row["score"]), 4)}

        if trgm_terms:
            for term in trgm_terms:
                params = [term, term]
                if specialty:
                    params.append(specialty)
                params.append(top_k)
                cur.execute(
                    f"""
                    SELECT c.id::text AS chunk_id,
                           c.parent_chunk_id::text AS parent_chunk_id,
                           d.code AS document_code,
                           d.specialty,
                           c.section_title,
                           c.content,
                           word_similarity(%s, c.content_unaccent) AS score
                    FROM clinical_guideline_chunks c
                    JOIN clinical_guideline_documents d ON d.id = c.document_id
                    WHERE d.is_active = true
                      AND %s <%% c.content_unaccent
                      {spec_filter}
                    ORDER BY score DESC
                    LIMIT %s
                    """,
                    params,
                )
                for rank, row in enumerate(cur.fetchall(), start=1):
                    cid = row["chunk_id"]
                    entry = pool.setdefault(cid, {**dict(row), "channels": {}})
                    entry["channels"][f"trgm:{term}"] = {"rank": rank, "score": round(float(row["score"]), 4)}

    results = sorted(
        pool.values(),
        key=lambda item: (-len(item["channels"]), min(v["rank"] for v in item["channels"].values())),
    )
    print(json.dumps(results, ensure_ascii=False, indent=2))


def cmd_lookup_icd10(conn, kw: str, limit: int) -> None:
    kw_unacc = unaccent_lower(kw)
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT icd10_code, disease_name_vi, disease_name_en, chapter, block
            FROM clinical_icd10_dictionary
            WHERE lower(icd10_code) LIKE %s OR disease_name_vi_unaccent ILIKE %s
            ORDER BY icd10_code
            LIMIT %s
            """,
            [f"{kw.lower()}%", f"%{kw_unacc}%", limit],
        )
        rows = [dict(r) for r in cur.fetchall()]
    print(json.dumps(rows, ensure_ascii=False, indent=2))


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect CareFlow Clinical RAG v2 PostgreSQL corpus.")
    parser.add_argument("--db-url", default=DEFAULT_DB_URL)
    parser.add_argument("--infer-url", default=DEFAULT_INFER_URL)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_cat = sub.add_parser("catalog")
    p_cat.add_argument("--out", required=True)

    p_sql = sub.add_parser("search-sql")
    p_sql.add_argument("--doc", default=None)
    p_sql.add_argument("--kw", required=True)
    p_sql.add_argument("--tables-only", action="store_true")
    p_sql.add_argument("--limit", type=int, default=20)

    p_pool = sub.add_parser("pool")
    p_pool.add_argument("--query", required=True)
    p_pool.add_argument("--specialty", default=None)
    p_pool.add_argument("--top-k", type=int, default=8)

    p_icd = sub.add_parser("icd10")
    p_icd.add_argument("--kw", required=True)
    p_icd.add_argument("--limit", type=int, default=20)

    args = parser.parse_args()
    conn = psycopg2.connect(args.db_url)
    try:
        if args.cmd == "catalog":
            cmd_catalog(conn, Path(args.out))
        elif args.cmd == "search-sql":
            cmd_search_sql(conn, args.doc, args.kw, args.tables_only, args.limit)
        elif args.cmd == "pool":
            cmd_pool(conn, args.infer_url, args.query, args.specialty, args.top_k)
        elif args.cmd == "icd10":
            cmd_lookup_icd10(conn, args.kw, args.limit)
    finally:
        conn.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
