"""CLI runner for CareFlow Clinical RAG v2 offline indexing."""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from typing import Dict, List, Optional

import psycopg2

from chunker import chunk_protocol_document
from database import (
    apply_schema_and_ingest_all,
    load_layer2_data,
    run_post_ingest_audit,
    sync_layer2_tables,
)
from embedder import embed_texts_bge_m3
from registry import AI_PREFIX_CACHE_PATH, AUDIT_REPORT_PATH, MARKDOWN_V2_DIR, PROTOCOL_REGISTRY, ChildChunkRecord


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="CareFlow Clinical RAG v2 Indexing CLI")
    parser.add_argument("--prefix-mode", choices=["rule", "ai"], default="rule")
    parser.add_argument("--embed-mode", choices=["auto", "service", "local"], default="auto")
    parser.add_argument("--service-url", default=os.getenv("RAG_INFERENCE_URL", "http://127.0.0.1:8096"))
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--db-host", default=os.getenv("AI_DB_HOST", "127.0.0.1"))
    parser.add_argument("--db-port", type=int, default=int(os.getenv("AI_DB_PORT", "5433")))
    parser.add_argument("--db-name", default=os.getenv("AI_DB_NAME", "careflow_ai"))
    parser.add_argument("--db-user", default=os.getenv("AI_DB_USER", "careflow"))
    parser.add_argument("--db-password", default=os.getenv("AI_DB_PASS", "careflow"))
    parser.add_argument("--chunk-only", action="store_true")
    parser.add_argument("--embed-only", action="store_true")
    parser.add_argument("--audit-only", action="store_true")
    parser.add_argument("--layer2-only", action="store_true")
    return parser.parse_args(argv)


def run_pipeline(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    t_start = time.perf_counter()

    ddi_rows, allergy_rows, icd10_rows = load_layer2_data()
    if args.layer2_only:
        import json as _json

        print("=== CareFlow Clinical RAG v2 Layer-2 Sync ===")
        print(f"[SUMMARY] Layer 2: {len(ddi_rows)} DDI pairs | {len(allergy_rows)} Allergy groups | {len(icd10_rows)} ICD-10 codes")
        conn = psycopg2.connect(
            host=args.db_host,
            port=args.db_port,
            dbname=args.db_name,
            user=args.db_user,
            password=args.db_password,
            connect_timeout=10,
        )
        try:
            sync_layer2_tables(conn, ddi_rows, allergy_rows, icd10_rows)
            with conn.cursor() as cur:
                cur.execute("SELECT embedding::text FROM public.clinical_guideline_chunks LIMIT 1;")
                row = cur.fetchone()
                if not row:
                    raise RuntimeError("No chunks found in clinical_guideline_chunks for post-sync audit.")
                sample_vec = _json.loads(row[0])
            report = run_post_ingest_audit(conn, sample_vec, args.prefix_mode)
        finally:
            conn.close()
        for check_name, ok in report["checks"].items():
            print(f"  [{'PASS' if ok else 'FAIL'}] {check_name}")
        return 0 if report["all_checks_passed"] else 2

    ai_cache: Dict[str, str] = {}
    if args.prefix_mode == "ai" and AI_PREFIX_CACHE_PATH.exists():
        ai_cache = json.loads(AI_PREFIX_CACHE_PATH.read_text(encoding="utf-8"))

    all_chunks: List[ChildChunkRecord] = []
    print(f"=== CareFlow Clinical RAG v2 Indexing (prefix_mode={args.prefix_mode}) ===")
    for spec in PROTOCOL_REGISTRY:
        md_path = MARKDOWN_V2_DIR / spec.filename
        if not md_path.exists():
            raise FileNotFoundError(f"Missing clean protocol markdown: {md_path}")
        doc_chunks = chunk_protocol_document(spec, md_path.read_text(encoding="utf-8"), args.prefix_mode, ai_cache)
        parents_n = len({c.parent_chunk_id for c in doc_chunks})
        tables_n = sum(1 for c in doc_chunks if c.metadata["has_table"])
        avg_tok = round(sum(c.metadata["token_count"] for c in doc_chunks) / max(1, len(doc_chunks)), 1)
        print(
            f"  [DOC] {spec.code:<16} | Parents: {parents_n:>4} | Children: {len(doc_chunks):>4} | "
            f"Tables: {tables_n:>3} | Avg Child Tok: {avg_tok:>5}"
        )
        all_chunks.extend(doc_chunks)
        if args.prefix_mode == "ai" and ai_cache:
            AI_PREFIX_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
            AI_PREFIX_CACHE_PATH.write_text(json.dumps(ai_cache, ensure_ascii=False, indent=2), encoding="utf-8")

    unique_parents = len({c.parent_chunk_id for c in all_chunks})
    print(f"\n[SUMMARY] Layer 1: {len(PROTOCOL_REGISTRY)} docs -> {unique_parents} Parent chunks -> {len(all_chunks)} Child chunks")
    print(f"[SUMMARY] Layer 2: {len(ddi_rows)} DDI pairs | {len(allergy_rows)} Allergy groups | {len(icd10_rows)} ICD-10 codes")

    if args.chunk_only:
        return 0

    embeddings = embed_texts_bge_m3(
        texts=[c.embedding_content for c in all_chunks],
        embed_mode=args.embed_mode,
        service_url=args.service_url,
        batch_size=args.batch_size,
    )
    if args.embed_only:
        print(f"[DONE] Offline chunking + BGE-M3 embedding cache completed in {time.perf_counter() - t_start:.1f}s.")
        return 0

    conn = psycopg2.connect(
        host=args.db_host,
        port=args.db_port,
        dbname=args.db_name,
        user=args.db_user,
        password=args.db_password,
        connect_timeout=10,
    )
    try:
        if not args.audit_only:
            apply_schema_and_ingest_all(conn, all_chunks, embeddings, ddi_rows, allergy_rows, icd10_rows)
        report = run_post_ingest_audit(conn, embeddings[0], args.prefix_mode)
    finally:
        conn.close()

    print(f"\n[AUDIT] Saved report -> {AUDIT_REPORT_PATH}")
    for check_name, ok in report["checks"].items():
        print(f"  [{'PASS' if ok else 'FAIL'}] {check_name}")

    if not report["all_checks_passed"]:
        print("[ERROR] Post-ingest audit detected failed checks!", file=sys.stderr)
        return 2

    print(f"\n[SUCCESS] Full RAG v2 ingestion & audit completed in {time.perf_counter() - t_start:.1f}s.")
    return 0


if __name__ == "__main__":
    sys.exit(run_pipeline())
