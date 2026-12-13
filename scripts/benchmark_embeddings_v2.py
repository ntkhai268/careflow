#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Thực nghiệm 1 — Embedding Benchmark trên 85 ca In-Scope của Clinical Golden Dataset v2.
So sánh 4 cấu hình:
  1. BAAI/bge-m3 (1024d, GPU inference worker / local CUDA)
  2. AITeamVN/Vietnamese_Embedding (fallback intfloat/multilingual-e5-large nếu không tải/chạy được)
  3. gemini-embedding-2-preview (không truyền taskType)
  4. gemini-embedding-2-preview (có taskType RETRIEVAL_DOCUMENT / RETRIEVAL_QUERY)

Chấm chuẩn bằng evaluate_retrieval_for_case (cả cấp child và parent) từ app.core.metrics_v2.
Không sinh số liệu giả khi thiếu GEMINI_API_KEY: ghi trạng thái PENDING_API_KEY để hợp nhất sau bằng --merge.
"""

from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

import httpx
import numpy as np
import psycopg2

REPO_ROOT = Path(__file__).resolve().parent.parent
EVAL_ROOT = REPO_ROOT / "careflow-rag-eval-service"
if str(EVAL_ROOT) not in sys.path:
    sys.path.insert(0, str(EVAL_ROOT))

from app.config import settings  # noqa: E402
from app.core.metrics_v2 import evaluate_retrieval_for_case  # noqa: E402
from app.core.rag_debug_client import DebugChunkDto  # noqa: E402
from app.models.dataset_v2 import GoldenCaseV2, load_golden_dataset_v2  # noqa: E402

DEFAULT_OUTPUT_PATH = (
    REPO_ROOT / "docs" / "ai-service" / "03-benchmarks-and-data" / "embedding_benchmark_v2_report.json"
)
BGE_M3_CORPUS_CACHE = REPO_ROOT / "careflow-rag-indexing" / ".cache" / "bge_m3_embeddings.npz"
BENCH_CACHE_DIR = REPO_ROOT / "careflow-rag-indexing" / ".cache" / "bench_embeddings"

ALL_MODEL_KEYS = ["bge_m3", "vietnamese_embedding", "gemini_no_task", "gemini_with_task"]
GEMINI_CANDIDATE_MODELS = ["gemini-embedding-2-preview", "gemini-embedding-001"]


@dataclass
class CorpusChunkRow:
    chunk_id: str
    parent_chunk_id: str
    document_code: str
    specialty: str
    section_title: str
    embedding_content: str


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load_npz_cache(cache_path: Path) -> Dict[str, np.ndarray]:
    if not cache_path.exists():
        return {}
    try:
        with np.load(cache_path, allow_pickle=False) as data:
            hashes = data["hashes"]
            vectors = data["vectors"]
        return {str(h): vectors[i].astype(np.float32) for i, h in enumerate(hashes)}
    except Exception as exc:
        print(f"[WARN] Không đọc được cache {cache_path}: {exc}")
        return {}


def save_npz_cache(cache: Dict[str, np.ndarray], cache_path: Path) -> None:
    if not cache:
        return
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    hashes = np.array(list(cache.keys()), dtype="<U64")
    vectors = np.stack(list(cache.values()), axis=0).astype(np.float32)
    np.savez_compressed(cache_path, hashes=hashes, vectors=vectors)


def l2_normalize(arr: np.ndarray) -> np.ndarray:
    mat = np.asarray(arr, dtype=np.float32)
    if mat.ndim == 1:
        norm = float(np.linalg.norm(mat))
        return mat / norm if norm > 0.0 else mat
    norms = np.linalg.norm(mat, axis=1, keepdims=True)
    safe_norms = np.where(norms > 0.0, norms, 1.0)
    return (mat / safe_norms).astype(np.float32)


def fetch_corpus_from_db(
    host: str,
    port: int,
    dbname: str,
    user: str,
    password: str,
) -> List[CorpusChunkRow]:
    conn = psycopg2.connect(
        host=host,
        port=port,
        dbname=dbname,
        user=user,
        password=password,
        connect_timeout=10,
    )
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    c.id::text,
                    c.parent_chunk_id::text,
                    d.code,
                    d.specialty,
                    COALESCE(c.section_title, ''),
                    c.embedding_content
                FROM public.clinical_guideline_chunks c
                JOIN public.clinical_guideline_documents d ON c.document_id = d.id
                WHERE d.is_active = true
                ORDER BY c.id
                """
            )
            rows = cur.fetchall()
            return [
                CorpusChunkRow(
                    chunk_id=r[0],
                    parent_chunk_id=r[1],
                    document_code=r[2],
                    specialty=r[3],
                    section_title=r[4],
                    embedding_content=r[5],
                )
                for r in rows
            ]
    finally:
        conn.close()


def load_in_scope_cases() -> List[GoldenCaseV2]:
    ds = load_golden_dataset_v2()
    return [c for c in ds.cases if not c.generation_ground_truth.expected_abstained]


def score_corpus_and_queries(
    corpus_rows: Sequence[CorpusChunkRow],
    corpus_vecs: np.ndarray,
    query_cases: Sequence[GoldenCaseV2],
    query_vecs: np.ndarray,
    query_latencies_ms: Sequence[float],
    top_k_eval: int = 10,
) -> Dict[str, Any]:
    if len(corpus_rows) != corpus_vecs.shape[0]:
        raise ValueError(f"Corpus size mismatch: {len(corpus_rows)} vs {corpus_vecs.shape[0]}")
    if len(query_cases) != query_vecs.shape[0]:
        raise ValueError(f"Query size mismatch: {len(query_cases)} vs {query_vecs.shape[0]}")

    c_norm = l2_normalize(corpus_vecs)
    q_norm = l2_normalize(query_vecs)
    sims = np.matmul(q_norm, c_norm.T)

    child_acc: Dict[str, List[float]] = {}
    parent_acc: Dict[str, List[float]] = {}
    doc_acc: Dict[str, List[float]] = {}
    child_hits_5: List[float] = []
    parent_hits_5: List[float] = []
    per_category: Dict[str, Dict[str, List[float]]] = {}
    per_case_summary: List[Dict[str, Any]] = []

    limit_k = min(top_k_eval, len(corpus_rows))

    for idx, case in enumerate(query_cases):
        row_sims = sims[idx]
        if limit_k < len(corpus_rows):
            part_idx = np.argpartition(-row_sims, limit_k - 1)[:limit_k]
            top_indices = part_idx[np.argsort(-row_sims[part_idx])]
        else:
            top_indices = np.argsort(-row_sims)

        ranked_dtos: List[DebugChunkDto] = []
        for rank_idx in top_indices:
            ch = corpus_rows[int(rank_idx)]
            ranked_dtos.append(
                DebugChunkDto(
                    chunkId=ch.chunk_id,
                    parentChunkId=ch.parent_chunk_id,
                    documentCode=ch.document_code,
                    specialty=ch.specialty,
                    sectionTitle=ch.section_title,
                    vectorScore=float(row_sims[int(rank_idx)]),
                )
            )

        ev = evaluate_retrieval_for_case(case, ranked_dtos, k_values=(1, 3, 5))
        if ev is None:
            continue

        for k, v in ev["child"].items():
            child_acc.setdefault(k, []).append(float(v))
        for k, v in ev["parent"].items():
            parent_acc.setdefault(k, []).append(float(v))
        for k, v in ev["doc_hit"].items():
            doc_acc.setdefault(k, []).append(float(v))
        child_hits_5.append(float(ev["child_hit@5"]))
        parent_hits_5.append(float(ev["parent_hit@5"]))

        cat_bucket = per_category.setdefault(
            case.category,
            {"child_recall@5": [], "child_mrr": [], "child_ndcg@5": [], "parent_recall@5": [], "parent_ndcg@5": []},
        )
        cat_bucket["child_recall@5"].append(float(ev["child"]["recall@5"]))
        cat_bucket["child_mrr"].append(float(ev["child"]["mrr"]))
        cat_bucket["child_ndcg@5"].append(float(ev["child"]["ndcg@5"]))
        cat_bucket["parent_recall@5"].append(float(ev["parent"]["recall@5"]))
        cat_bucket["parent_ndcg@5"].append(float(ev["parent"]["ndcg@5"]))

        per_case_summary.append(
            {
                "case_id": case.case_id,
                "category": case.category,
                "specialty": case.input.specialty,
                "child_recall@5": ev["child"]["recall@5"],
                "child_mrr": ev["child"]["mrr"],
                "child_ndcg@5": ev["child"]["ndcg@5"],
                "parent_recall@5": ev["parent"]["recall@5"],
                "parent_ndcg@5": ev["parent"]["ndcg@5"],
                "top1_chunk_id": ranked_dtos[0].chunk_id if ranked_dtos else None,
                "top1_doc": ranked_dtos[0].document_code if ranked_dtos else None,
                "latency_ms": round(float(query_latencies_ms[idx]), 2),
            }
        )

    def _mean(vals: Sequence[float]) -> float:
        return round(float(sum(vals) / len(vals)), 4) if vals else 0.0

    lat_arr = np.asarray(query_latencies_ms, dtype=float)
    by_category = {
        cat: {
            "count": len(vals["child_recall@5"]),
            "child_recall@5": _mean(vals["child_recall@5"]),
            "child_mrr": _mean(vals["child_mrr"]),
            "child_ndcg@5": _mean(vals["child_ndcg@5"]),
            "parent_recall@5": _mean(vals["parent_recall@5"]),
            "parent_ndcg@5": _mean(vals["parent_ndcg@5"]),
        }
        for cat, vals in per_category.items()
    }

    return {
        "evaluated_cases": len(per_case_summary),
        "dimension": int(corpus_vecs.shape[1]),
        "child": {k: _mean(v) for k, v in child_acc.items()},
        "parent": {k: _mean(v) for k, v in parent_acc.items()},
        "doc_hit": {k: _mean(v) for k, v in doc_acc.items()},
        "child_hit@5": _mean(child_hits_5),
        "parent_hit@5": _mean(parent_hits_5),
        "latency_ms": {
            "mean": round(float(np.mean(lat_arr)), 2) if lat_arr.size else 0.0,
            "p50": round(float(np.percentile(lat_arr, 50)), 2) if lat_arr.size else 0.0,
            "p95": round(float(np.percentile(lat_arr, 95)), 2) if lat_arr.size else 0.0,
        },
        "by_category": by_category,
        "per_case": per_case_summary,
    }


def _check_inference_service(url: str) -> Optional[Dict[str, Any]]:
    try:
        resp = httpx.get(f"{url.rstrip('/')}/health", timeout=3.0)
        if resp.status_code == 200:
            return resp.json()
    except Exception:
        pass
    return None


def _encode_via_inference_service(
    texts: Sequence[str],
    service_url: str,
    batch_size: int = 32,
) -> Tuple[np.ndarray, float]:
    all_vecs: List[np.ndarray] = []
    t0 = time.perf_counter()
    with httpx.Client(timeout=120.0) as client:
        for start in range(0, len(texts), batch_size):
            sub = list(texts[start : start + batch_size])
            resp = client.post(
                f"{service_url.rstrip('/')}/embed",
                json={"texts": sub, "batch_size": min(batch_size, len(sub)), "max_length": 1024, "return_sparse": False},
            )
            resp.raise_for_status()
            body = resp.json()
            all_vecs.append(np.asarray(body["embeddings"], dtype=np.float32))
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return np.vstack(all_vecs) if all_vecs else np.zeros((0, 1024), dtype=np.float32), elapsed_ms


def _load_hf_pooling_mode(model_name: str) -> str:
    try:
        from huggingface_hub import hf_hub_download

        cfg_path = hf_hub_download(repo_id=model_name, filename="1_Pooling/config.json")
        cfg = json.loads(Path(cfg_path).read_text(encoding="utf-8"))
        if cfg.get("pooling_mode_cls_token"):
            return "cls"
        if cfg.get("pooling_mode_mean_tokens"):
            return "mean"
    except Exception:
        pass
    return "cls" if "bge-m3" in model_name.lower() else "mean"


def _encode_hf_local(
    model_name: str,
    corpus_texts: Sequence[str],
    query_texts: Sequence[str],
    cache_path: Path,
    batch_size: int = 8,
    max_length: int = 1024,
    corpus_prefix: str = "",
    query_prefix: str = "",
) -> Tuple[np.ndarray, np.ndarray, List[float], str, str]:
    import torch
    import torch.nn.functional as F
    from transformers import AutoModel, AutoTokenizer

    cache = load_npz_cache(cache_path)
    tagged_corpus = [f"{corpus_prefix}{t}" for t in corpus_texts]
    hashes = [_sha256_text(f"{model_name}::{t}") for t in tagged_corpus]
    missing_idx = [i for i, h in enumerate(hashes) if h not in cache]

    pooling = _load_hf_pooling_mode(model_name)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    dtype = torch.float16 if device == "cuda" else torch.float32

    print(
        f"[{model_name}] Device={device}, pooling={pooling}, corpus={len(corpus_texts)}, "
        f"cache_hits={len(corpus_texts) - len(missing_idx)}, to_encode={len(missing_idx)}"
    )

    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model_max_len = getattr(tokenizer, "model_max_length", 512)
    eff_max_len = min(max_length, model_max_len if isinstance(model_max_len, int) and 32 <= model_max_len <= 8192 else 512)
    model = AutoModel.from_pretrained(model_name, dtype=dtype).to(device)
    model.eval()

    def _embed_batch(batch_texts: List[str]) -> np.ndarray:
        enc = tokenizer(
            batch_texts,
            padding=True,
            truncation=True,
            max_length=eff_max_len,
            return_tensors="pt",
        ).to(device)
        with torch.inference_mode():
            out = model(**enc)
            if pooling == "cls":
                emb = out.last_hidden_state[:, 0]
            else:
                mask = enc["attention_mask"].unsqueeze(-1).expand(out.last_hidden_state.size()).float()
                summed = torch.sum(out.last_hidden_state.float() * mask, dim=1)
                denom = torch.clamp(mask.sum(dim=1), min=1e-9)
                emb = summed / denom
            vecs = F.normalize(emb, p=2, dim=-1).cpu().to(torch.float32).numpy()
        return vecs

    try:
        if missing_idx:
            t0 = time.perf_counter()
            for start in range(0, len(missing_idx), batch_size):
                sub_idx = missing_idx[start : start + batch_size]
                sub_texts = [tagged_corpus[i] for i in sub_idx]
                vecs = _embed_batch(sub_texts)
                for idx_i, vec in zip(sub_idx, vecs):
                    cache[hashes[idx_i]] = vec
                done = min(start + batch_size, len(missing_idx))
                if done % 256 == 0 or done == len(missing_idx):
                    print(f"  -> Encoded {done}/{len(missing_idx)} ({time.perf_counter() - t0:.1f}s)")
            save_npz_cache(cache, cache_path)

        # Warm-up 3 queries
        tagged_queries = [f"{query_prefix}{q}" for q in query_texts]
        for q_w in tagged_queries[:3]:
            _ = _embed_batch([q_w])
        if device == "cuda":
            torch.cuda.synchronize()

        query_vecs: List[np.ndarray] = []
        query_latencies: List[float] = []
        for q_txt in tagged_queries:
            if device == "cuda":
                torch.cuda.synchronize()
            qt0 = time.perf_counter()
            qv = _embed_batch([q_txt])[0]
            if device == "cuda":
                torch.cuda.synchronize()
            query_latencies.append((time.perf_counter() - qt0) * 1000.0)
            query_vecs.append(qv)

        corpus_mat = np.stack([cache[h] for h in hashes], axis=0).astype(np.float32)
        query_mat = np.stack(query_vecs, axis=0).astype(np.float32)
        return corpus_mat, query_mat, query_latencies, device, pooling
    finally:
        del model
        del tokenizer
        gc.collect()
        if torch.cuda.is_available():
            torch.cuda.empty_cache()


def run_bge_m3(
    corpus_rows: Sequence[CorpusChunkRow],
    query_cases: Sequence[GoldenCaseV2],
    service_url: str,
) -> Dict[str, Any]:
    health = _check_inference_service(service_url)
    corpus_texts = [r.embedding_content for r in corpus_rows]
    query_texts = [c.input.question for c in query_cases]

    if health is not None and health.get("status") == "ok":
        cache = load_npz_cache(BGE_M3_CORPUS_CACHE)
        hashes = [_sha256_text(t) for t in corpus_texts]
        missing = [i for i, h in enumerate(hashes) if h not in cache]
        print(
            f"[bge_m3] Service :8096 OK ({health.get('device')}); corpus cache hits={len(hashes)-len(missing)}/{len(hashes)}"
        )
        if missing:
            missing_texts = [corpus_texts[i] for i in missing]
            vecs, _ = _encode_via_inference_service(missing_texts, service_url, batch_size=32)
            for idx_i, vec in zip(missing, vecs):
                cache[hashes[idx_i]] = vec
            save_npz_cache(cache, BGE_M3_CORPUS_CACHE)
        corpus_mat = np.stack([cache[h] for h in hashes], axis=0).astype(np.float32)

        # Warm-up 3 queries
        for q in query_texts[:3]:
            _encode_via_inference_service([q], service_url, batch_size=1)

        q_vecs: List[np.ndarray] = []
        q_lats: List[float] = []
        with httpx.Client(timeout=30.0) as client:
            for q in query_texts:
                t0 = time.perf_counter()
                resp = client.post(
                    f"{service_url.rstrip('/')}/embed",
                    json={"texts": [q], "batch_size": 1, "max_length": 1024, "return_sparse": False},
                )
                resp.raise_for_status()
                q_lats.append((time.perf_counter() - t0) * 1000.0)
                q_vecs.append(np.asarray(resp.json()["embeddings"][0], dtype=np.float32))
        query_mat = np.stack(q_vecs, axis=0).astype(np.float32)
        runtime_note = f"HTTP inference worker {service_url} ({health.get('device')})"
    else:
        corpus_mat, query_mat, q_lats, device, _ = _encode_hf_local(
            "BAAI/bge-m3",
            corpus_texts,
            query_texts,
            cache_path=BENCH_CACHE_DIR / "bge_m3_local.npz",
            batch_size=8,
            max_length=1024,
        )
        runtime_note = f"Local transformers ({device})"

    metrics = score_corpus_and_queries(corpus_rows, corpus_mat, query_cases, query_mat, q_lats)
    return {
        "model_key": "bge_m3",
        "model_id": "BAAI/bge-m3",
        "display_name": "BAAI/bge-m3 (1024d)",
        "status": "COMPLETED",
        "runtime": runtime_note,
        "task_type_used": False,
        "metrics": metrics,
    }


def run_vietnamese_embedding(
    corpus_rows: Sequence[CorpusChunkRow],
    query_cases: Sequence[GoldenCaseV2],
) -> Dict[str, Any]:
    corpus_texts = [r.embedding_content for r in corpus_rows]
    query_texts = [c.input.question for c in query_cases]

    candidates = [
        ("AITeamVN/Vietnamese_Embedding", "", "", "AITeamVN/Vietnamese_Embedding"),
        ("intfloat/multilingual-e5-large", "passage: ", "query: ", "intfloat/multilingual-e5-large (fallback)"),
    ]
    errors: List[str] = []
    for model_id, c_pref, q_pref, label in candidates:
        cache_file = BENCH_CACHE_DIR / (model_id.replace("/", "__") + ".npz")
        for bsz in (8, 4):
            try:
                corpus_mat, query_mat, q_lats, device, pooling = _encode_hf_local(
                    model_id,
                    corpus_texts,
                    query_texts,
                    cache_path=cache_file,
                    batch_size=bsz,
                    max_length=512,
                    corpus_prefix=c_pref,
                    query_prefix=q_pref,
                )
                metrics = score_corpus_and_queries(corpus_rows, corpus_mat, query_cases, query_mat, q_lats)
                return {
                    "model_key": "vietnamese_embedding",
                    "model_id": model_id,
                    "display_name": label,
                    "status": "COMPLETED",
                    "runtime": f"Local transformers ({device}, pooling={pooling}, batch={bsz})",
                    "task_type_used": False,
                    "metrics": metrics,
                }
            except Exception as exc:
                errors.append(f"{model_id} (batch={bsz}): {exc}")
                gc.collect()
                try:
                    import torch

                    if torch.cuda.is_available():
                        torch.cuda.empty_cache()
                except Exception:
                    pass

    return {
        "model_key": "vietnamese_embedding",
        "model_id": "AITeamVN/Vietnamese_Embedding",
        "display_name": "AITeamVN/Vietnamese_Embedding",
        "status": "ERROR",
        "error": "; ".join(errors),
        "metrics": None,
    }


def _gemini_embed_batch(
    client: httpx.Client,
    api_key: str,
    model_name: str,
    items: Sequence[Tuple[str, Optional[str], Optional[str]]],
) -> List[np.ndarray]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:batchEmbedContents?key={api_key}"
    requests_payload = []
    for text, task_type, title in items:
        req_obj: Dict[str, Any] = {
            "model": f"models/{model_name}",
            "content": {"parts": [{"text": text[:6000]}]},
        }
        if task_type:
            req_obj["taskType"] = task_type
        if title and task_type == "RETRIEVAL_DOCUMENT":
            req_obj["title"] = title[:256]
        requests_payload.append(req_obj)

    for attempt in range(4):
        resp = client.post(url, json={"requests": requests_payload})
        if resp.status_code == 200:
            data = resp.json()
            embs = data.get("embeddings", [])
            return [np.asarray(e["values"], dtype=np.float32) for e in embs]
        if resp.status_code in (429, 500, 503) and attempt < 3:
            time.sleep(1.5 * (2**attempt))
            continue
        resp.raise_for_status()
    raise RuntimeError(f"Gemini batchEmbedContents thất bại cho {model_name}")


def run_gemini_embedding(
    model_key: str,
    use_task_type: bool,
    corpus_rows: Sequence[CorpusChunkRow],
    query_cases: Sequence[GoldenCaseV2],
    api_key: str,
) -> Dict[str, Any]:
    label = (
        "gemini-embedding-2 (taskType)" if use_task_type else "gemini-embedding-2 (no taskType)"
    )
    if not api_key:
        return {
            "model_key": model_key,
            "model_id": GEMINI_CANDIDATE_MODELS[0],
            "display_name": label,
            "status": "PENDING_API_KEY",
            "message": "Chưa cấu hình GEMINI_API_KEY. Chạy lại với GEMINI_API_KEY và cờ --merge để bổ sung.",
            "task_type_used": use_task_type,
            "metrics": None,
        }

    cache_path = BENCH_CACHE_DIR / f"{model_key}.npz"
    cache = load_npz_cache(cache_path)

    selected_model: Optional[str] = None
    with httpx.Client(timeout=60.0) as client:
        for cand in GEMINI_CANDIDATE_MODELS:
            try:
                _ = _gemini_embed_batch(
                    client,
                    api_key,
                    cand,
                    [(corpus_rows[0].embedding_content[:200], "RETRIEVAL_DOCUMENT" if use_task_type else None, corpus_rows[0].section_title)],
                )
                selected_model = cand
                break
            except Exception as exc:
                print(f"[{model_key}] Thử {cand} thất bại: {exc}")

        if not selected_model:
            return {
                "model_key": model_key,
                "model_id": GEMINI_CANDIDATE_MODELS[0],
                "display_name": label,
                "status": "ERROR",
                "message": "Không gọi được API Gemini Embedding.",
                "task_type_used": use_task_type,
                "metrics": None,
            }

        c_hashes = [
            _sha256_text(f"{selected_model}::{use_task_type}::{r.section_title if use_task_type else ''}::{r.embedding_content}")
            for r in corpus_rows
        ]
        missing = [i for i, h in enumerate(c_hashes) if h not in cache]
        if missing:
            for start in range(0, len(missing), 50):
                sub_idx = missing[start : start + 50]
                batch_items = [
                    (
                        corpus_rows[i].embedding_content,
                        "RETRIEVAL_DOCUMENT" if use_task_type else None,
                        corpus_rows[i].section_title if use_task_type else None,
                    )
                    for i in sub_idx
                ]
                vecs = _gemini_embed_batch(client, api_key, selected_model, batch_items)
                for idx_i, vec in zip(sub_idx, vecs):
                    cache[c_hashes[idx_i]] = vec
            save_npz_cache(cache, cache_path)

        corpus_mat = np.stack([cache[h] for h in c_hashes], axis=0).astype(np.float32)

        # Warm-up 2 queries then measure single-query latency
        q_task = "RETRIEVAL_QUERY" if use_task_type else None
        for q_case in query_cases[:2]:
            _gemini_embed_batch(client, api_key, selected_model, [(q_case.input.question, q_task, None)])

        q_vecs: List[np.ndarray] = []
        q_lats: List[float] = []
        for q_case in query_cases:
            t0 = time.perf_counter()
            vec = _gemini_embed_batch(client, api_key, selected_model, [(q_case.input.question, q_task, None)])[0]
            q_lats.append((time.perf_counter() - t0) * 1000.0)
            q_vecs.append(vec)
        query_mat = np.stack(q_vecs, axis=0).astype(np.float32)

    metrics = score_corpus_and_queries(corpus_rows, corpus_mat, query_cases, query_mat, q_lats)
    return {
        "model_key": model_key,
        "model_id": selected_model,
        "display_name": f"{selected_model} ({'taskType' if use_task_type else 'no taskType'})",
        "status": "COMPLETED",
        "runtime": "Google Generative Language API",
        "task_type_used": use_task_type,
        "metrics": metrics,
    }


def merge_embedding_reports(
    existing_report: Optional[Dict[str, Any]],
    new_results: List[Dict[str, Any]],
    total_corpus_chunks: int,
    total_in_scope_queries: int,
) -> Dict[str, Any]:
    merged_by_key: Dict[str, Dict[str, Any]] = {}
    if existing_report and isinstance(existing_report.get("models"), list):
        for item in existing_report["models"]:
            if isinstance(item, dict) and item.get("model_key"):
                merged_by_key[item["model_key"]] = item

    for item in new_results:
        merged_by_key[item["model_key"]] = item

    ordered = [merged_by_key[k] for k in ALL_MODEL_KEYS if k in merged_by_key]
    for k, v in merged_by_key.items():
        if k not in ALL_MODEL_KEYS:
            ordered.append(v)

    completed_models = [m for m in ordered if m.get("status") == "COMPLETED" and m.get("metrics")]
    winner = None
    if completed_models:
        best = max(
            completed_models,
            key=lambda m: (
                m["metrics"]["child"].get("ndcg@5", 0.0),
                m["metrics"]["child"].get("mrr", 0.0),
                m["metrics"]["parent"].get("recall@5", 0.0),
            ),
        )
        winner = {
            "model_key": best["model_key"],
            "model_id": best["model_id"],
            "child_ndcg@5": best["metrics"]["child"].get("ndcg@5"),
            "child_recall@5": best["metrics"]["child"].get("recall@5"),
            "child_mrr": best["metrics"]["child"].get("mrr"),
            "parent_recall@5": best["metrics"]["parent"].get("recall@5"),
        }

    return {
        "experiment": "Embedding Benchmark v2 (4 configurations on 85 In-Scope queries)",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "corpus_chunks": total_corpus_chunks,
        "in_scope_queries": total_in_scope_queries,
        "completed_count": len(completed_models),
        "total_configured": len(ordered),
        "winner_among_completed": winner,
        "models": ordered,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Benchmark 4 Embedding models on CareFlow RAG v2 (85 In-Scope cases).")
    parser.add_argument("--models", nargs="+", choices=ALL_MODEL_KEYS, default=ALL_MODEL_KEYS)
    parser.add_argument("--merge", action="store_true", help="Merge new model runs into existing report JSON")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT_PATH)
    parser.add_argument("--inference-url", default=os.getenv("RAG_INFERENCE_URL", "http://127.0.0.1:8096"))
    parser.add_argument("--db-host", default=settings.DB_HOST)
    parser.add_argument("--db-port", type=int, default=settings.DB_PORT)
    parser.add_argument("--db-name", default=settings.DB_NAME)
    parser.add_argument("--db-user", default=settings.DB_USER)
    parser.add_argument("--db-password", default=settings.DB_PASSWORD)
    args = parser.parse_args(argv)

    corpus_rows = fetch_corpus_from_db(args.db_host, args.db_port, args.db_name, args.db_user, args.db_password)
    query_cases = load_in_scope_cases()
    print(f"[DATA] Corpus: {len(corpus_rows)} chunks | In-scope queries: {len(query_cases)} cases")

    gemini_key = (os.getenv("GEMINI_API_KEY") or settings.GEMINI_API_KEY or "").strip()
    results: List[Dict[str, Any]] = []

    for mkey in args.models:
        if mkey == "bge_m3":
            results.append(run_bge_m3(corpus_rows, query_cases, args.inference_url))
        elif mkey == "vietnamese_embedding":
            results.append(run_vietnamese_embedding(corpus_rows, query_cases))
        elif mkey == "gemini_no_task":
            results.append(run_gemini_embedding("gemini_no_task", False, corpus_rows, query_cases, gemini_key))
        elif mkey == "gemini_with_task":
            results.append(run_gemini_embedding("gemini_with_task", True, corpus_rows, query_cases, gemini_key))

    existing = None
    if args.merge and args.output.exists():
        existing = json.loads(args.output.read_text(encoding="utf-8"))

    report = merge_embedding_reports(existing, results, len(corpus_rows), len(query_cases))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== EMBEDDING BENCHMARK SUMMARY (85 In-Scope Cases) ===")
    print(f"{'Model':<36} | {'Status':<15} | {'C-Rec@5':<7} | {'C-MRR':<6} | {'C-NDCG@5':<8} | {'P-Rec@5':<7} | {'Lat p95(ms)'}")
    print("-" * 105)
    for item in report["models"]:
        st = item["status"]
        m = item.get("metrics")
        if m:
            c = m["child"]
            p = m["parent"]
            lat = m["latency_ms"]["p95"]
            print(
                f"{item['display_name']:<36} | {st:<15} | {c['recall@5']:<7.4f} | "
                f"{c['mrr']:<6.4f} | {c['ndcg@5']:<8.4f} | {p['recall@5']:<7.4f} | {lat:.2f}"
            )
        else:
            print(f"{item['display_name']:<36} | {st:<15} | {'--':<7} | {'--':<6} | {'--':<8} | {'--':<7} | --")

    print(f"\nReport saved: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
