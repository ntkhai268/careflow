#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Thực nghiệm 2 — HNSW Parameter Tuning & Filtered Search trên pgvector 0.8.7.

Đo trên cả 2 quy mô dữ liệu:
  - real_1882: 1.882 chunks lâm sàng thật (1024d BAAI/bge-m3)
  - scale_25k: 25.000 vectors (1.882 vector thật + 23.118 vector chuẩn hóa L2 giữ nguyên tỷ lệ chuyên khoa)

An toàn tuyệt đối cho CSDL sản xuất:
  - Chỉ tạo và thao tác trên 2 bảng tạm bench_hnsw_real_1882 & bench_hnsw_scale_25k.
  - Luôn DROP TABLE IF EXISTS trong khối finally, không sửa bảng clinical_guideline_chunks.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
import uuid
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import httpx
import numpy as np
import psycopg2
import psycopg2.extras

REPO_ROOT = Path(__file__).resolve().parent.parent
EVAL_ROOT = REPO_ROOT / "careflow-rag-eval-service"
if str(EVAL_ROOT) not in sys.path:
    sys.path.insert(0, str(EVAL_ROOT))

from app.config import settings  # noqa: E402
from app.models.dataset_v2 import GoldenCaseV2, load_golden_dataset_v2  # noqa: E402

DEFAULT_OUTPUT_PATH = (
    REPO_ROOT / "docs" / "ai-service" / "03-benchmarks-and-data" / "hnsw_pgvector_benchmark_report.json"
)
QUERY_CACHE_PATH = (
    REPO_ROOT / "careflow-rag-indexing" / ".cache" / "bench_embeddings" / "bge_m3_queries_85.npz"
)
CAREFLOW_NAMESPACE = uuid.UUID("6ba7b810-9dad-11d1-80b4-00c04fd430c8")

BUILD_GRID: List[Tuple[int, int]] = [(8, 64), (16, 64), (16, 128), (32, 200)]
QUERY_EF_SEARCH_GRID: List[int] = [10, 20, 40, 64, 100, 200]
FILTER_ITERATIVE_MODES: List[str] = ["off", "relaxed_order", "strict_order"]
FILTER_EF_SEARCH_VALUES: List[int] = [40, 100]

REAL_TABLE = "public.bench_hnsw_real_1882"
SCALE_TABLE = "public.bench_hnsw_scale_25k"


def parse_vector_text(vec_text: str) -> np.ndarray:
    stripped = vec_text.strip().lstrip("[").rstrip("]")
    return np.fromstring(stripped, sep=",", dtype=np.float32)


def vec_to_literal(vec: np.ndarray) -> str:
    return "[" + ",".join(f"{float(x):.6f}" for x in vec) + "]"


def l2_normalize(arr: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(arr, axis=1, keepdims=True)
    safe = np.where(norms > 0.0, norms, 1.0)
    return (arr / safe).astype(np.float32)


def generate_scaled_vectors(
    real_ids: Sequence[str],
    real_specialties: Sequence[str],
    real_vectors: np.ndarray,
    target_total: int = 25000,
    seed: int = 42,
    noise_std: float = 0.25,
) -> Tuple[List[str], List[str], np.ndarray]:
    """
    Mở rộng từ tập vector thật lên target_total bằng cách giữ nguyên toàn bộ bản ghi thật
    và sinh thêm các vector nhiễu Gaussian chuẩn hóa L2 quanh các điểm thật (giữ nguyên tỷ lệ chuyên khoa).
    """
    n_real, dim = real_vectors.shape
    real_norm = l2_normalize(real_vectors)
    if target_total <= n_real:
        return list(real_ids[:target_total]), list(real_specialties[:target_total]), real_norm[:target_total]

    n_syn = target_total - n_real
    rng = np.random.default_rng(seed)
    src_indices = rng.integers(0, n_real, size=n_syn)
    noise = rng.normal(loc=0.0, scale=noise_std, size=(n_syn, dim)).astype(np.float32)
    syn_vecs = l2_normalize(real_norm[src_indices] + noise)

    syn_ids = [str(uuid.uuid5(CAREFLOW_NAMESPACE, f"bench_hnsw_syn:{i}")) for i in range(n_syn)]
    syn_specs = [real_specialties[int(idx)] for idx in src_indices]

    all_ids = list(real_ids) + syn_ids
    all_specs = list(real_specialties) + syn_specs
    all_vecs = np.vstack([real_norm, syn_vecs]).astype(np.float32)
    return all_ids, all_specs, all_vecs


def load_real_vectors_from_db(conn) -> Tuple[List[str], List[str], np.ndarray]:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT c.id::text, d.specialty, c.embedding::text
            FROM public.clinical_guideline_chunks c
            JOIN public.clinical_guideline_documents d ON c.document_id = d.id
            WHERE d.is_active = true
            ORDER BY c.id
            """
        )
        rows = cur.fetchall()
    ids = [r[0] for r in rows]
    specs = [r[1] for r in rows]
    vecs = np.stack([parse_vector_text(r[2]) for r in rows], axis=0).astype(np.float32)
    return ids, specs, vecs


def load_or_encode_in_scope_queries(
    inference_url: str,
) -> Tuple[List[GoldenCaseV2], List[str]]:
    ds = load_golden_dataset_v2()
    in_scope = [c for c in ds.cases if not c.generation_ground_truth.expected_abstained]
    questions = [c.input.question for c in in_scope]

    cache: Dict[str, np.ndarray] = {}
    if QUERY_CACHE_PATH.exists():
        try:
            data = np.load(QUERY_CACHE_PATH, allow_pickle=False)
            cache = {str(cid): data["vectors"][i].astype(np.float32) for i, cid in enumerate(data["case_ids"])}
        except Exception:
            cache = {}

    missing_indices = [i for i, c in enumerate(in_scope) if c.case_id not in cache]
    if missing_indices:
        with httpx.Client(timeout=120.0) as client:
            for start in range(0, len(missing_indices), 32):
                sub_idx = missing_indices[start : start + 32]
                sub_texts = [questions[i] for i in sub_idx]
                resp = client.post(
                    f"{inference_url.rstrip('/')}/embed",
                    json={"texts": sub_texts, "batch_size": len(sub_texts), "max_length": 1024, "return_sparse": False},
                )
                resp.raise_for_status()
                embs = resp.json()["embeddings"]
                for idx_i, vec in zip(sub_idx, embs):
                    cache[in_scope[idx_i].case_id] = np.asarray(vec, dtype=np.float32)

        QUERY_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(
            QUERY_CACHE_PATH,
            case_ids=np.array([c.case_id for c in in_scope]),
            vectors=np.stack([cache[c.case_id] for c in in_scope], axis=0).astype(np.float32),
        )

    literals = [vec_to_literal(cache[c.case_id]) for c in in_scope]
    return in_scope, literals


def populate_benchmark_table(
    conn,
    table_name: str,
    ids: Sequence[str],
    specialties: Sequence[str],
    vectors: np.ndarray,
) -> None:
    idx_suffix = table_name.split(".")[-1]
    with conn.cursor() as cur:
        cur.execute(f"DROP TABLE IF EXISTS {table_name} CASCADE;")
        cur.execute(
            f"""
            CREATE TABLE {table_name} (
                id uuid PRIMARY KEY,
                specialty varchar(100) NOT NULL,
                embedding public.vector(1024) NOT NULL
            );
            """
        )
        batch: List[Tuple[str, str, str]] = []
        for row_id, spec, vec in zip(ids, specialties, vectors):
            batch.append((row_id, spec, vec_to_literal(vec)))
            if len(batch) >= 1000:
                psycopg2.extras.execute_values(
                    cur,
                    f"INSERT INTO {table_name} (id, specialty, embedding) VALUES %s",
                    batch,
                    template="(%s::uuid, %s, %s::vector)",
                )
                batch.clear()
        if batch:
            psycopg2.extras.execute_values(
                cur,
                f"INSERT INTO {table_name} (id, specialty, embedding) VALUES %s",
                batch,
                template="(%s::uuid, %s, %s::vector)",
            )
        cur.execute(f"CREATE INDEX idx_{idx_suffix}_specialty ON {table_name} USING btree (specialty);")
    conn.commit()
    with conn.cursor() as cur:
        cur.execute(f"ANALYZE {table_name};")
    conn.commit()


def compute_exact_ground_truth(
    conn,
    table_name: str,
    query_cases: Sequence[GoldenCaseV2],
    query_literals: Sequence[str],
    filtered: bool,
    top_k: int = 10,
) -> Tuple[List[List[str]], Dict[str, float]]:
    results: List[List[str]] = []
    latencies: List[float] = []

    # Warm-up
    with conn.cursor() as cur:
        for i in range(min(3, len(query_cases))):
            cur.execute("SET LOCAL enable_indexscan = off; SET LOCAL enable_bitmapscan = off;")
            if filtered:
                cur.execute(
                    f"SELECT id::text FROM {table_name} WHERE specialty = %s ORDER BY embedding <=> %s::vector LIMIT %s",
                    (query_cases[i].input.specialty, query_literals[i], top_k),
                )
            else:
                cur.execute(
                    f"SELECT id::text FROM {table_name} ORDER BY embedding <=> %s::vector LIMIT %s",
                    (query_literals[i], top_k),
                )
            _ = cur.fetchall()
            conn.rollback()

        for case, q_lit in zip(query_cases, query_literals):
            t0 = time.perf_counter()
            cur.execute("SET LOCAL enable_indexscan = off; SET LOCAL enable_bitmapscan = off;")
            if filtered:
                cur.execute(
                    f"SELECT id::text FROM {table_name} WHERE specialty = %s ORDER BY embedding <=> %s::vector LIMIT %s",
                    (case.input.specialty, q_lit, top_k),
                )
            else:
                cur.execute(
                    f"SELECT id::text FROM {table_name} ORDER BY embedding <=> %s::vector LIMIT %s",
                    (q_lit, top_k),
                )
            rows = cur.fetchall()
            latencies.append((time.perf_counter() - t0) * 1000.0)
            results.append([r[0] for r in rows])
            conn.rollback()

    lat_arr = np.asarray(latencies, dtype=float)
    return results, {
        "mean_ms": round(float(np.mean(lat_arr)), 3),
        "p50_ms": round(float(np.percentile(lat_arr, 50)), 3),
        "p95_ms": round(float(np.percentile(lat_arr, 95)), 3),
    }


def _recall_at_k(pred_ids: Sequence[str], exact_ids: Sequence[str], k: int) -> float:
    denom = min(k, len(exact_ids))
    if denom == 0:
        return 1.0
    return len(set(pred_ids[:k]) & set(exact_ids[:k])) / denom


def run_hnsw_queries(
    conn,
    table_name: str,
    query_cases: Sequence[GoldenCaseV2],
    query_literals: Sequence[str],
    exact_truth: Sequence[Sequence[str]],
    ef_search: int,
    filtered: bool,
    iterative_scan: str = "off",
    repeats: int = 3,
    top_k: int = 10,
) -> Dict[str, Any]:
    with conn.cursor() as cur:
        # Warm-up 10 queries
        for i in range(min(10, len(query_cases))):
            cur.execute(f"SET LOCAL hnsw.ef_search = {ef_search};")
            if iterative_scan != "off":
                cur.execute(f"SET LOCAL hnsw.iterative_scan = {iterative_scan};")
            else:
                cur.execute("SET LOCAL hnsw.iterative_scan = off;")
            if filtered:
                cur.execute(
                    f"SELECT id::text FROM {table_name} WHERE specialty = %s ORDER BY embedding <=> %s::vector LIMIT %s",
                    (query_cases[i].input.specialty, query_literals[i], top_k),
                )
            else:
                cur.execute(
                    f"SELECT id::text FROM {table_name} ORDER BY embedding <=> %s::vector LIMIT %s",
                    (query_literals[i], top_k),
                )
            _ = cur.fetchall()
            conn.rollback()

        all_latencies: List[float] = []
        first_run_preds: List[List[str]] = []

        for rep in range(repeats):
            for case, q_lit in zip(query_cases, query_literals):
                t0 = time.perf_counter()
                cur.execute(f"SET LOCAL hnsw.ef_search = {ef_search};")
                if iterative_scan != "off":
                    cur.execute(f"SET LOCAL hnsw.iterative_scan = {iterative_scan};")
                else:
                    cur.execute("SET LOCAL hnsw.iterative_scan = off;")

                if filtered:
                    cur.execute(
                        f"SELECT id::text FROM {table_name} WHERE specialty = %s ORDER BY embedding <=> %s::vector LIMIT %s",
                        (case.input.specialty, q_lit, top_k),
                    )
                else:
                    cur.execute(
                        f"SELECT id::text FROM {table_name} ORDER BY embedding <=> %s::vector LIMIT %s",
                        (q_lit, top_k),
                    )
                rows = cur.fetchall()
                all_latencies.append((time.perf_counter() - t0) * 1000.0)
                if rep == 0:
                    first_run_preds.append([r[0] for r in rows])
                conn.rollback()

    rec5_list: List[float] = []
    rec10_list: List[float] = []
    underfilled_top5 = 0
    by_spec_acc: Dict[str, Dict[str, Any]] = {}

    for case, pred, exact in zip(query_cases, first_run_preds, exact_truth):
        r5 = _recall_at_k(pred, exact, 5)
        r10 = _recall_at_k(pred, exact, 10)
        rec5_list.append(r5)
        rec10_list.append(r10)
        expected_at5 = min(5, len(exact))
        is_underfilled = len(pred[:5]) < expected_at5
        if is_underfilled:
            underfilled_top5 += 1

        spec = case.input.specialty or "UNKNOWN"
        bucket = by_spec_acc.setdefault(spec, {"count": 0, "recall5": [], "underfilled": 0})
        bucket["count"] += 1
        bucket["recall5"].append(r5)
        if is_underfilled:
            bucket["underfilled"] += 1

    lat_arr = np.asarray(all_latencies, dtype=float)
    by_specialty = {
        spec: {
            "queries": b["count"],
            "recall@5": round(float(sum(b["recall5"]) / len(b["recall5"])), 4),
            "underfilled_top5_count": b["underfilled"],
            "underfilled_top5_rate": round(b["underfilled"] / b["count"], 4),
        }
        for spec, b in sorted(by_spec_acc.items())
    }

    return {
        "ef_search": ef_search,
        "iterative_scan": iterative_scan,
        "recall@5": round(float(sum(rec5_list) / len(rec5_list)), 4),
        "recall@10": round(float(sum(rec10_list) / len(rec10_list)), 4),
        "underfilled_top5_count": underfilled_top5,
        "underfilled_top5_rate": round(underfilled_top5 / max(1, len(query_cases)), 4),
        "latency_mean_ms": round(float(np.mean(lat_arr)), 3),
        "latency_p50_ms": round(float(np.percentile(lat_arr, 50)), 3),
        "latency_p95_ms": round(float(np.percentile(lat_arr, 95)), 3),
        "by_specialty": by_specialty if filtered else None,
    }


def rebuild_hnsw_index(conn, table_name: str, index_name: str, m: int, ef_construction: int) -> Tuple[float, int]:
    with conn.cursor() as cur:
        cur.execute(f"DROP INDEX IF EXISTS public.{index_name};")
    conn.commit()

    t0 = time.perf_counter()
    with conn.cursor() as cur:
        cur.execute(
            f"""
            CREATE INDEX {index_name}
            ON {table_name} USING hnsw (embedding public.vector_cosine_ops)
            WITH (m = {m}, ef_construction = {ef_construction});
            """
        )
    conn.commit()
    build_ms = (time.perf_counter() - t0) * 1000.0

    with conn.cursor() as cur:
        cur.execute(f"ANALYZE {table_name};")
        cur.execute(f"SELECT pg_relation_size('public.{index_name}');")
        size_bytes = int(cur.fetchone()[0])
    conn.commit()
    return round(build_ms, 2), size_bytes


def benchmark_single_scale(
    conn,
    label: str,
    table_name: str,
    query_cases: Sequence[GoldenCaseV2],
    query_literals: Sequence[str],
    row_count: int,
    spec_counts: Dict[str, int],
) -> Dict[str, Any]:
    idx_name = f"idx_{table_name.split('.')[-1]}_hnsw"
    print(f"\n=== HNSW BENCHMARK: {label} ({row_count} vectors) ===")

    exact_unfiltered, exact_unf_lat = compute_exact_ground_truth(
        conn, table_name, query_cases, query_literals, filtered=False
    )
    exact_filtered, exact_filt_lat = compute_exact_ground_truth(
        conn, table_name, query_cases, query_literals, filtered=True
    )
    print(
        f"[EXACT SCAN] Unfiltered p95={exact_unf_lat['p95_ms']:.2f}ms | Filtered p95={exact_filt_lat['p95_ms']:.2f}ms"
    )

    build_grid_results: List[Dict[str, Any]] = []
    for m_val, ef_con in BUILD_GRID:
        build_ms, size_bytes = rebuild_hnsw_index(conn, table_name, idx_name, m_val, ef_con)
        q_res = run_hnsw_queries(
            conn,
            table_name,
            query_cases,
            query_literals,
            exact_unfiltered,
            ef_search=100,
            filtered=False,
            iterative_scan="off",
        )
        row = {
            "m": m_val,
            "ef_construction": ef_con,
            "build_time_ms": build_ms,
            "index_size_bytes": size_bytes,
            "index_size_mb": round(size_bytes / (1024 * 1024), 3),
            "recall@5_at_ef100": q_res["recall@5"],
            "recall@10_at_ef100": q_res["recall@10"],
            "query_p50_ms": q_res["latency_p50_ms"],
            "query_p95_ms": q_res["latency_p95_ms"],
        }
        build_grid_results.append(row)
        print(
            f"  [BUILD m={m_val:>2}, ef_c={ef_con:>3}] build={build_ms:>7.1f}ms | "
            f"size={row['index_size_mb']:>6.3f}MB | Rec@5={row['recall@5_at_ef100']:.4f} | p95={row['query_p95_ms']:.2f}ms"
        )

    # Rebuild standard production config (m=16, ef_construction=128) for Query Grid & Filtered Search
    rebuild_hnsw_index(conn, table_name, idx_name, 16, 128)

    query_grid_results: List[Dict[str, Any]] = []
    for ef_s in QUERY_EF_SEARCH_GRID:
        res = run_hnsw_queries(
            conn,
            table_name,
            query_cases,
            query_literals,
            exact_unfiltered,
            ef_search=ef_s,
            filtered=False,
            iterative_scan="off",
        )
        query_grid_results.append(res)
        print(
            f"  [QUERY ef_search={ef_s:>3}] Rec@5={res['recall@5']:.4f} | "
            f"Rec@10={res['recall@10']:.4f} | p50={res['latency_p50_ms']:.2f}ms | p95={res['latency_p95_ms']:.2f}ms"
        )

    filtered_results: List[Dict[str, Any]] = []
    for ef_s in FILTER_EF_SEARCH_VALUES:
        for iter_mode in FILTER_ITERATIVE_MODES:
            res = run_hnsw_queries(
                conn,
                table_name,
                query_cases,
                query_literals,
                exact_filtered,
                ef_search=ef_s,
                filtered=True,
                iterative_scan=iter_mode,
            )
            filtered_results.append(res)
            print(
                f"  [FILTERED ef={ef_s:>3}, iter={iter_mode:<13}] Rec@5={res['recall@5']:.4f} | "
                f"underfill={res['underfilled_top5_count']}/85 ({res['underfilled_top5_rate']*100:.1f}%) | "
                f"p95={res['latency_p95_ms']:.2f}ms"
            )

    return {
        "scale_label": label,
        "vector_count": row_count,
        "specialty_distribution": spec_counts,
        "exact_scan_baseline": {
            "unfiltered": exact_unf_lat,
            "filtered": exact_filt_lat,
        },
        "build_grid": build_grid_results,
        "query_grid_m16_ef128": query_grid_results,
        "filtered_search_m16_ef128": filtered_results,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Benchmark pgvector 0.8.7 HNSW tuning & filtered search.")
    parser.add_argument("--scale-total", type=int, default=25000)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    parser.add_argument("--inference-url", default=os.getenv("RAG_INFERENCE_URL", "http://127.0.0.1:8096"))
    parser.add_argument("--db-host", default=settings.DB_HOST)
    parser.add_argument("--db-port", type=int, default=settings.DB_PORT)
    parser.add_argument("--db-name", default=settings.DB_NAME)
    parser.add_argument("--db-user", default=settings.DB_USER)
    parser.add_argument("--db-password", default=settings.DB_PASSWORD)
    args = parser.parse_args(argv)

    query_cases, query_literals = load_or_encode_in_scope_queries(args.inference_url)
    conn = psycopg2.connect(
        host=args.db_host,
        port=args.db_port,
        dbname=args.db_name,
        user=args.db_user,
        password=args.db_password,
        connect_timeout=10,
    )
    conn.autocommit = False

    try:
        with conn.cursor() as cur:
            cur.execute("SHOW server_version;")
            pg_ver = cur.fetchone()[0]
            cur.execute("SELECT extversion FROM pg_extension WHERE extname = 'vector';")
            pgvec_ver = cur.fetchone()[0]

        real_ids, real_specs, real_vecs = load_real_vectors_from_db(conn)
        scale_ids, scale_specs, scale_vecs = generate_scaled_vectors(
            real_ids, real_specs, real_vecs, target_total=args.scale_total, seed=42, noise_std=0.25
        )

        print(f"[SETUP] Populating temporary tables ({len(real_ids)} real, {len(scale_ids)} scaled)...")
        populate_benchmark_table(conn, REAL_TABLE, real_ids, real_specs, real_vecs)
        populate_benchmark_table(conn, SCALE_TABLE, scale_ids, scale_specs, scale_vecs)

        real_report = benchmark_single_scale(
            conn, "real_1882", REAL_TABLE, query_cases, query_literals, len(real_ids), dict(Counter(real_specs))
        )
        scale_report = benchmark_single_scale(
            conn, "scale_25k", SCALE_TABLE, query_cases, query_literals, len(scale_ids), dict(Counter(scale_specs))
        )

        report = {
            "experiment": "HNSW Parameter Tuning & Filtered Search (pgvector 0.8.7)",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "postgres_version": pg_ver,
            "pgvector_version": pgvec_ver,
            "vector_dimension": int(real_vecs.shape[1]),
            "in_scope_queries": len(query_cases),
            "scale_up_method": (
                f"exact_{len(real_ids)}_real_plus_{len(scale_ids)-len(real_ids)}"
                "_gaussian_perturbed_l2_normalized(seed=42,sigma=0.25)"
            ),
            "scales": {
                "real_1882": real_report,
                "scale_25k": scale_report,
            },
        }
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"\n[SUCCESS] Saved HNSW benchmark report -> {args.output}")
        return 0
    finally:
        try:
            conn.rollback()
            with conn.cursor() as cur:
                cur.execute(f"DROP TABLE IF EXISTS {REAL_TABLE} CASCADE;")
                cur.execute(f"DROP TABLE IF EXISTS {SCALE_TABLE} CASCADE;")
            conn.commit()
            print("[CLEANUP] Dropped temporary benchmark tables bench_hnsw_real_1882 & bench_hnsw_scale_25k.")
        except Exception as exc:
            print(f"[WARN] Cleanup error: {exc}")
        finally:
            conn.close()


if __name__ == "__main__":
    raise SystemExit(main())
