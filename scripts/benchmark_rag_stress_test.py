#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Thực nghiệm Stress Test tải đồng thời cho CareFlow Clinical RAG v2 (POST /api/ai/internal/rag-debug).
Đo khả năng chịu tải ở 2 chế độ:
  1. Core Pipeline (Retrieval + GPU Rerank + Layer-2 SQL, generateAnswer=false) tại c = 1, 4, 8, 16.
  2. Full E2E LLM Generation (generateAnswer=true) tại c = 4, 8.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
EVAL_ROOT = REPO_ROOT / "careflow-rag-eval-service"
if str(EVAL_ROOT) not in sys.path:
    sys.path.insert(0, str(EVAL_ROOT))

from app.core.ablation_profiles import get_ablation_profile  # noqa: E402
from app.core.ablation_runner import build_rag_debug_payload  # noqa: E402
from app.core.rag_debug_client import RagDebugClient  # noqa: E402
from app.models.dataset_v2 import GoldenCaseV2, load_golden_dataset_v2  # noqa: E402

DEFAULT_REPORT_PATH = (
    REPO_ROOT / "docs" / "ai-service" / "03-benchmarks-and-data" / "stress_test_v2_report.json"
)
DEFAULT_CHART_PATH = REPO_ROOT / "docs" / "ai-service" / "images" / "rag_v2_stress_test.png"


def _select_workload(cases: List[GoldenCaseV2], count: int) -> List[GoldenCaseV2]:
    if not cases:
        return []
    selected: List[GoldenCaseV2] = []
    idx = 0
    while len(selected) < count:
        selected.append(cases[idx % len(cases)])
        idx += 1
    return selected


def _run_concurrent_stage(
    workload: List[GoldenCaseV2],
    concurrency: int,
    generate_answer: bool,
    stage_tag: str,
) -> Dict[str, Any]:
    profile = get_ablation_profile("V6")
    client = RagDebugClient()
    results: List[Dict[str, Any]] = []

    def _invoke(seq_idx: int, case_item: GoldenCaseV2) -> Dict[str, Any]:
        payload = build_rag_debug_payload(case_item, profile, generate_answer=generate_answer)
        payload.consultation_id = f"stress-{stage_tag}-c{concurrency}-{seq_idx:03d}"
        t0 = time.perf_counter()
        try:
            resp = client.debug_rag(payload)
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            lat = resp.latency_breakdown
            return {
                "ok": True,
                "case_id": case_item.case_id,
                "client_ms": round(elapsed_ms, 2),
                "server_total_ms": lat.total_ms if lat else None,
                "track1_safety_ms": lat.track1_safety_ms if lat else None,
                "embed_ms": lat.embed_ms if lat else None,
                "vector_sql_ms": lat.vector_sql_ms if lat else None,
                "sparse_sql_ms": lat.sparse_sql_ms if lat else None,
                "trigram_sql_ms": lat.trigram_sql_ms if lat else None,
                "rerank_ms": lat.rerank_ms if lat else None,
                "llm_ms": lat.llm_ms if lat else None,
                "mode": resp.mode,
            }
        except Exception as exc:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            return {
                "ok": False,
                "case_id": case_item.case_id,
                "client_ms": round(elapsed_ms, 2),
                "error": str(exc)[:220],
            }

    try:
        # Warm-up 1 call so JIT / connection pool effects are stabilized cleanly
        if concurrency == 1 and stage_tag == "retrieval":
            _invoke(999, workload[0])

        t_wall0 = time.perf_counter()
        with ThreadPoolExecutor(max_workers=concurrency) as pool:
            futs = [pool.submit(_invoke, i, c) for i, c in enumerate(workload)]
            for fut in as_completed(futs):
                results.append(fut.result())
        wall_s = max(1e-6, time.perf_counter() - t_wall0)
    finally:
        client.close()

    ok_items = [r for r in results if r["ok"]]
    err_items = [r for r in results if not r["ok"]]
    lat_arr = np.asarray([r["client_ms"] for r in ok_items], dtype=float)

    def _avg_field(field: str) -> Optional[float]:
        vals = [float(r[field]) for r in ok_items if r.get(field) is not None]
        return round(float(np.mean(vals)), 2) if vals else None

    return {
        "stage": stage_tag,
        "concurrency": concurrency,
        "generate_answer": generate_answer,
        "total_requests": len(results),
        "success_count": len(ok_items),
        "error_count": len(err_items),
        "error_rate_pct": round(100.0 * len(err_items) / max(1, len(results)), 2),
        "wall_time_s": round(wall_s, 3),
        "throughput_rps": round(len(ok_items) / wall_s, 3),
        "latency_ms": {
            "mean": round(float(np.mean(lat_arr)), 2) if lat_arr.size else 0.0,
            "p50": round(float(np.percentile(lat_arr, 50)), 2) if lat_arr.size else 0.0,
            "p95": round(float(np.percentile(lat_arr, 95)), 2) if lat_arr.size else 0.0,
            "p99": round(float(np.percentile(lat_arr, 99)), 2) if lat_arr.size else 0.0,
            "max": round(float(np.max(lat_arr)), 2) if lat_arr.size else 0.0,
        },
        "stage_breakdown_mean_ms": {
            "track1_safety_ms": _avg_field("track1_safety_ms"),
            "embed_ms": _avg_field("embed_ms"),
            "vector_sql_ms": _avg_field("vector_sql_ms"),
            "sparse_sql_ms": _avg_field("sparse_sql_ms"),
            "trigram_sql_ms": _avg_field("trigram_sql_ms"),
            "rerank_ms": _avg_field("rerank_ms"),
            "llm_ms": _avg_field("llm_ms"),
        },
        "sample_errors": [e["error"] for e in err_items[:3]],
    }


def plot_stress_test(report: Dict[str, Any], out_path: Path) -> None:
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.edgecolor": "#CBD5E1",
            "grid.color": "#E2E8F0",
            "grid.linestyle": "--",
        }
    )

    ret_stages = report.get("retrieval_stages", [])
    e2e_stages = report.get("e2e_llm_stages", [])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2))

    if ret_stages:
        concs = [str(s["concurrency"]) for s in ret_stages]
        x = np.arange(len(concs))
        p50 = [s["latency_ms"]["p50"] for s in ret_stages]
        p95 = [s["latency_ms"]["p95"] for s in ret_stages]
        p99 = [s["latency_ms"]["p99"] for s in ret_stages]
        rps = [s["throughput_rps"] for s in ret_stages]

        ax1.plot(x, p50, marker="o", linewidth=2.2, color="#0D9488", label="Latency p50 (ms)")
        ax1.plot(x, p95, marker="s", linewidth=2.2, color="#5B3A70", label="Latency p95 (ms)")
        ax1.plot(x, p99, marker="^", linewidth=2.0, linestyle="--", color="#DC2626", label="Latency p99 (ms)")
        for xi, v95 in zip(x, p95):
            ax1.annotate(f"{v95:.0f}ms", (xi, v95), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=8)

        ax1_r = ax1.twinx()
        ax1_r.bar(x, rps, width=0.32, alpha=0.22, color="#2563EB", label="Throughput (req/s)")
        for xi, vr in zip(x, rps):
            ax1_r.text(xi, vr * 0.55, f"{vr:.2f}\nreq/s", ha="center", va="center", fontsize=8, fontweight="bold", color="#1E40AF")

        ax1.set_xticks(x)
        ax1.set_xticklabels([f"c={c}" for c in concs])
        ax1.set_xlabel("Số luồng gọi đồng thời (Concurrency)")
        ax1.set_ylabel("Độ trễ Client End-to-End (ms)")
        ax1_r.set_ylabel("Thông lượng (requests/giây)")
        ax1.set_title("Core Retrieval + Lớp 2 SQL + GPU Reranker (Non-LLM)")
        ax1.set_ylim(0, max(p99 + [100.0]) * 1.22)
        ax1.grid(True, alpha=0.6)
        lines1, labels1 = ax1.get_legend_handles_labels()
        lines2, labels2 = ax1_r.get_legend_handles_labels()
        ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left", fontsize=8.2, frameon=True)

    if e2e_stages:
        concs_e2e = [f"c={s['concurrency']} ({s['success_count']}/{s['total_requests']} OK)" for s in e2e_stages]
        x2 = np.arange(len(concs_e2e))
        w = 0.25
        ep50 = [s["latency_ms"]["p50"] for s in e2e_stages]
        ep95 = [s["latency_ms"]["p95"] for s in e2e_stages]
        ep99 = [s["latency_ms"]["p99"] for s in e2e_stages]
        ax2.bar(x2 - w, ep50, w, label="E2E p50 (ms)", color="#0D9488")
        ax2.bar(x2, ep95, w, label="E2E p95 (ms)", color="#5B3A70")
        ax2.bar(x2 + w, ep99, w, label="E2E p99 (ms)", color="#DC2626")
        for group in (ax2.containers[0], ax2.containers[1], ax2.containers[2]):
            for b in group:
                h = b.get_height()
                ax2.text(b.get_x() + b.get_width() / 2, h + max(ep99 + [100.0]) * 0.015, f"{h:.0f}", ha="center", va="bottom", fontsize=8)
        ax2.set_xticks(x2)
        ax2.set_xticklabels(concs_e2e)
        ax2.set_ylabel("Độ trễ Full E2E RAG + LLM (ms)")
        ax2.set_ylim(0, max(ep99 + [100.0]) * 1.22)
        ax2.set_title("Full E2E Clinical RAG v2 (bao gồm sinh câu trả lời)")
        ax2.grid(axis="y", alpha=0.6)
        ax2.legend(loc="upper left", fontsize=8.5, frameon=True)

    fig.suptitle("Stress Test Chịu Tải Đồng Thời — CareFlow Clinical RAG v2 (HNSW + Lớp 2 SQL + GPU Worker)", fontsize=11.8, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)


def main() -> int:
    parser = argparse.ArgumentParser(description="CareFlow Clinical RAG v2 Concurrency Stress Test.")
    parser.add_argument("--retrieval-concurrencies", nargs="+", type=int, default=[1, 4, 8, 16])
    parser.add_argument("--retrieval-requests", type=int, default=24)
    parser.add_argument("--e2e-concurrencies", nargs="+", type=int, default=[4, 8])
    parser.add_argument("--e2e-requests", type=int, default=16)
    parser.add_argument("--output", type=Path, default=DEFAULT_REPORT_PATH)
    parser.add_argument("--chart", type=Path, default=DEFAULT_CHART_PATH)
    args = parser.parse_args()

    ds = load_golden_dataset_v2()
    sample_pool = [c for c in ds.cases if not c.generation_ground_truth.expected_abstained][:20] + [
        c for c in ds.cases if c.generation_ground_truth.expected_abstained
    ][:4]
    ret_workload = _select_workload(sample_pool, args.retrieval_requests)
    e2e_workload = _select_workload(sample_pool, args.e2e_requests)

    ret_stages: List[Dict[str, Any]] = []
    for c in args.retrieval_concurrencies:
        print(f"[STRESS-RETRIEVAL] c={c}, requests={len(ret_workload)}...", flush=True)
        stage = _run_concurrent_stage(ret_workload, c, generate_answer=False, stage_tag="retrieval")
        ret_stages.append(stage)
        print(
            f"  -> OK={stage['success_count']}/{stage['total_requests']} | RPS={stage['throughput_rps']} | "
            f"p50={stage['latency_ms']['p50']}ms | p95={stage['latency_ms']['p95']}ms | p99={stage['latency_ms']['p99']}ms",
            flush=True,
        )

    e2e_stages: List[Dict[str, Any]] = []
    for c in args.e2e_concurrencies:
        print(f"[STRESS-E2E-LLM] c={c}, requests={len(e2e_workload)}...", flush=True)
        stage = _run_concurrent_stage(e2e_workload, c, generate_answer=True, stage_tag="e2e")
        e2e_stages.append(stage)
        print(
            f"  -> OK={stage['success_count']}/{stage['total_requests']} | RPS={stage['throughput_rps']} | "
            f"p50={stage['latency_ms']['p50']}ms | p95={stage['latency_ms']['p95']}ms | p99={stage['latency_ms']['p99']}ms",
            flush=True,
        )

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "profile": "V6",
        "retrieval_stages": ret_stages,
        "e2e_llm_stages": e2e_stages,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    plot_stress_test(report, args.chart)
    print(f"\nReport saved: {args.output}")
    print(f"Chart saved: {args.chart}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
