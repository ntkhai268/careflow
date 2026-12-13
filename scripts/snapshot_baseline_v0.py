#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Lock Baseline V0 Snapshot (No Fallbacks).
Measures current V0 retrieval directly against PostgreSQL careflow_ai (port 5433)
and optionally careflow-ai-service if online, saving baseline_v0_snapshot.json.
"""

import json
import re
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import psycopg2
import psycopg2.extras

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR / "careflow-rag-eval-service"))

from app.config import settings
from app.core.hybrid_retriever import ClinicalRetriever
from app.models.dataset import load_golden_dataset

OUT_PATH = ROOT_DIR / "docs" / "ai-service" / "03-benchmarks-and-data" / "baseline_v0_snapshot.json"


def _normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "").lower()).strip()


def _is_chunk_match(retrieved_content: str, retrieved_section: str, expected_contexts) -> bool:
    if not expected_contexts:
        return False
    ret_norm = _normalize_text(retrieved_content)
    for exp in expected_contexts:
        exp_norm = _normalize_text(exp.content)
        if not exp_norm:
            continue
        snippet = exp_norm[:80]
        if snippet in ret_norm or ret_norm[:80] in exp_norm:
            return True
    return False


def _check_ai_service_health(url: str) -> bool:
    try:
        with urllib.request.urlopen(f"{url.rstrip('/')}/actuator/health", timeout=2) as resp:
            return resp.status == 200
    except Exception:
        return False


def main() -> int:
    # 1. Fail-fast DB check
    conn = psycopg2.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        dbname=settings.DB_NAME,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD,
        connect_timeout=5,
    )
    with conn.cursor() as cur:
        cur.execute("SELECT count(*) FROM clinical_guideline_documents;")
        doc_count = cur.fetchone()[0]
        cur.execute("SELECT count(*) FROM clinical_guideline_chunks;")
        chunk_count = cur.fetchone()[0]
    conn.close()

    cases = load_golden_dataset()
    if not cases:
        print("[ERROR] golden_dataset.json is empty or missing.")
        return 1

    retriever = ClinicalRetriever()
    ai_online = _check_ai_service_health("http://127.0.0.1:8092")

    results = []
    hits_at_5 = 0
    mrr_sum = 0.0
    empty_retrievals = 0
    latencies = []

    for case in cases:
        t0 = time.perf_counter()
        # Run ONLY the real DB retrieval (bypass GOLDEN_DATASET_FALLBACK by checking source)
        retrieved = retriever.retrieve_top_k(query=case.question, specialty=case.specialty, k=5)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        latencies.append(latency_ms)

        source = retriever.last_retrieval_source
        if source != "PGVECTOR_DB_5433":
            # No fallback allowed in V0 snapshot
            retrieved = []
            empty_retrievals += 1

        first_hit_rank = None
        for idx, ch in enumerate(retrieved, start=1):
            if _is_chunk_match(ch.content, ch.section, case.contexts):
                first_hit_rank = idx
                break

        if first_hit_rank is not None:
            hits_at_5 += 1
            mrr_sum += 1.0 / first_hit_rank

        results.append({
            "case_id": case.id,
            "specialty": case.specialty,
            "guideline_code": case.guideline_code,
            "retrieval_source": "PGVECTOR_DB_5433" if retrieved else "EMPTY_NO_FALLBACK",
            "retrieved_count": len(retrieved),
            "hit_at_5": first_hit_rank is not None,
            "first_hit_rank": first_hit_rank,
            "latency_ms": latency_ms,
            "top1_section": retrieved[0].section if retrieved else None,
        })

    n = len(cases)
    lat_sorted = sorted(latencies)
    p95_idx = min(n - 1, max(0, int(round(0.95 * (n - 1)))))

    snapshot = {
        "snapshot_version": "V0_BASELINE",
        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
        "db_state": {
            "host": settings.DB_HOST,
            "port": settings.DB_PORT,
            "database": settings.DB_NAME,
            "documents": doc_count,
            "chunks": chunk_count,
        },
        "ai_service_online": ai_online,
        "fallback_disabled": True,
        "total_cases": n,
        "metrics": {
            "hit_rate_at_5": round(hits_at_5 / n, 4),
            "mrr_at_5": round(mrr_sum / n, 4),
            "empty_retrieval_count": empty_retrievals,
            "empty_retrieval_rate": round(empty_retrievals / n, 4),
            "avg_latency_ms": round(sum(latencies) / n, 2),
            "p95_latency_ms": lat_sorted[p95_idx],
        },
        "cases": results,
    }

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=2)

    print(f"[OK] Saved Baseline V0 snapshot to {OUT_PATH}")
    print(f"     Docs={doc_count}, Chunks={chunk_count}, Cases={n}")
    print(f"     Hit@5={snapshot['metrics']['hit_rate_at_5']} | MRR@5={snapshot['metrics']['mrr_at_5']} | Empty={empty_retrievals}/{n}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
