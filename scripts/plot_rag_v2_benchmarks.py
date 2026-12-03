#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Sinh bộ biểu đồ thực chứng 300 DPI PNG cho CareFlow Clinical RAG v2 (Tuần 2, Ngày 12-14):
  1. embedding_benchmark_v2.png
  2. hnsw_pareto_recall_latency.png
  3. hnsw_filtered_iterative_scan.png
  4. rag_v2_ablation_progression.png
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent
BENCH_DIR = REPO_ROOT / "docs" / "ai-service" / "03-benchmarks-and-data"
IMG_DIR = REPO_ROOT / "docs" / "ai-service" / "images"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 11,
        "axes.labelsize": 10,
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.9,
        "grid.color": "#E2E8F0",
        "grid.linestyle": "--",
        "grid.linewidth": 0.7,
    }
)


def plot_embedding_benchmark(report_path: Path, out_path: Path) -> bool:
    if not report_path.exists():
        return False
    data = json.loads(report_path.read_text(encoding="utf-8"))
    models = data.get("models", [])
    completed = [m for m in models if m.get("status") == "COMPLETED" and m.get("metrics")]
    if not completed:
        return False

    labels: List[str] = []
    c_ndcg5: List[float] = []
    c_rec5: List[float] = []
    c_mrr: List[float] = []
    p_rec5: List[float] = []
    lat_p50: List[float] = []
    lat_p95: List[float] = []
    pending_names: List[str] = [m["display_name"] for m in models if m.get("status") != "COMPLETED"]

    short_label_map = {
        "bge_m3": "BAAI/bge-m3\n(1024d)",
        "vietnamese_embedding": "AITeamVN/\nVN-Embedding",
        "gemini_no_task": "gemini-emb-2\n(no taskType)",
        "gemini_with_task": "gemini-emb-2\n(taskType)",
    }

    for m in completed:
        mkey = m.get("model_key", "")
        labels.append(short_label_map.get(mkey, m["display_name"].replace(" ", "\n", 1)))
        met = m["metrics"]
        c_ndcg5.append(float(met["child"].get("ndcg@5", 0.0)))
        c_rec5.append(float(met["child"].get("recall@5", 0.0)))
        c_mrr.append(float(met["child"].get("mrr", 0.0)))
        p_rec5.append(float(met["parent"].get("recall@5", 0.0)))
        lat_p50.append(float(met["latency_ms"].get("p50", 0.0)))
        lat_p95.append(float(met["latency_ms"].get("p95", 0.0)))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 5.4), gridspec_kw={"width_ratios": [1.45, 1.0]})
    x = np.arange(len(labels))
    w = 0.20

    bars1 = ax1.bar(x - 1.5 * w, c_rec5, w, label="Child Recall@5", color="#5B3A70")
    bars2 = ax1.bar(x - 0.5 * w, c_mrr, w, label="Child MRR", color="#2563EB")
    bars3 = ax1.bar(x + 0.5 * w, c_ndcg5, w, label="Child NDCG@5", color="#0D9488")
    bars4 = ax1.bar(x + 1.5 * w, p_rec5, w, label="Parent Recall@5", color="#D97706")

    for group in (bars1, bars2, bars3, bars4):
        for b in group:
            h = b.get_height()
            ax1.text(b.get_x() + b.get_width() / 2, h + 0.014, f"{h:.3f}", ha="center", va="bottom", fontsize=7.0)

    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=9)
    ax1.set_ylim(0, 1.08)
    ax1.set_ylabel("Điểm số (0–1)")
    ax1.set_title("Độ chính xác truy xuất (85 ca In-Scope)")
    ax1.grid(axis="y", alpha=0.6)
    ax1.legend(loc="upper right", fontsize=8.5, frameon=True)

    w2 = 0.32
    b_p50 = ax2.bar(x - w2 / 2, lat_p50, w2, label="Latency p50 (ms)", color="#64748B")
    b_p95 = ax2.bar(x + w2 / 2, lat_p95, w2, label="Latency p95 (ms)", color="#DC2626")
    for group in (b_p50, b_p95):
        for b in group:
            h = b.get_height()
            ax2.text(b.get_x() + b.get_width() / 2, h + max(lat_p95) * 0.02, f"{h:.1f}", ha="center", va="bottom", fontsize=8)

    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=9)
    ax2.set_ylim(0, max(lat_p95 + [10.0]) * 1.32)
    ax2.set_ylabel("Độ trễ nhúng truy vấn (ms)")
    ax2.set_title("Độ trễ Encode 1 truy vấn (p50 vs p95)")
    ax2.grid(axis="y", alpha=0.6)
    ax2.legend(loc="upper right", fontsize=8.5, frameon=True)

    title = "Thực nghiệm 1 — So sánh Embedding Models (CareFlow Clinical RAG v2)"
    if pending_names:
        title += f"\n(Chưa chạy do thiếu GEMINI_API_KEY: {', '.join(pending_names)})"
    fig.suptitle(title, fontsize=12, fontweight="bold", y=0.98)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return True


def plot_hnsw_pareto(report_path: Path, out_path: Path) -> bool:
    if not report_path.exists():
        return False
    data = json.loads(report_path.read_text(encoding="utf-8"))
    scales = data.get("scales", {})
    if not scales:
        return False

    fig, axes = plt.subplots(1, 2, figsize=(13, 5.2), sharey=True)
    configs = [
        ("real_1882", "Tập thực tế CareFlow (1.882 chunks)", "#5B3A70"),
        ("scale_25k", "Tập mô phỏng mở rộng (25.000 vectors)", "#0D9488"),
    ]

    for ax, (skey, title, color) in zip(axes, configs):
        sc = scales.get(skey)
        if not sc:
            continue
        qgrid = sc["query_grid_m16_ef128"]
        xs = [float(r["latency_p95_ms"]) for r in qgrid]
        ys = [float(r["recall@5"]) for r in qgrid]
        efs = [int(r["ef_search"]) for r in qgrid]

        ax.plot(xs, ys, marker="o", linewidth=2.2, markersize=7, color=color, label="HNSW (m=16, ef_c=128)")
        offsets_by_ef = {
            10: (6, -12),
            20: (6, -4),
            40: (6, -12),
            64: (-36, -13),
            100: (6, 5),
            200: (6, 5),
        }
        for x_val, y_val, ef_val in zip(xs, ys, efs):
            dx, dy = offsets_by_ef.get(ef_val, (6, 4))
            ax.annotate(
                f"ef={ef_val}",
                (x_val, y_val),
                textcoords="offset points",
                xytext=(dx, dy),
                fontsize=8,
                color="#1E293B",
            )

        exact_p95 = float(sc["exact_scan_baseline"]["unfiltered"]["p95_ms"])
        ax.axvline(exact_p95, color="#DC2626", linestyle="--", linewidth=1.4, label=f"Exact Scan p95 ({exact_p95:.2f} ms)")
        ax.axhline(0.95, color="#94A3B8", linestyle=":", linewidth=1.0, label="Ngưỡng Recall@5 = 0.95")

        ax.set_xscale("log")
        ax.set_title(title)
        ax.set_xlabel("Độ trễ truy vấn p95 (ms, thang log)")
        ax.grid(True, alpha=0.6)
        ax.legend(loc="lower right", fontsize=8.5, frameon=True)

    axes[0].set_ylabel("Recall@5 so với Exact Scan")
    axes[0].set_ylim(0.65, 1.03)
    fig.suptitle("Thực nghiệm 2A — Đường cong Pareto Recall@5 – Latency p95 (pgvector 0.8.7 HNSW)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return True


def plot_hnsw_filtered(report_path: Path, out_path: Path) -> bool:
    if not report_path.exists():
        return False
    data = json.loads(report_path.read_text(encoding="utf-8"))
    scales = data.get("scales", {})
    scale_25k = scales.get("scale_25k") or scales.get("real_1882")
    real_1882 = scales.get("real_1882")
    if not scale_25k or not real_1882:
        return False

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2))

    # Panel 1: Overall Recall@5 & Under-filled Rate across iterative_scan modes at ef_search=100
    modes = ["off", "relaxed_order", "strict_order"]
    mode_labels = ["iterative_scan\nOFF", "relaxed_order", "strict_order"]

    def _get_row(sc: Dict[str, Any], ef: int, mode: str) -> Dict[str, Any]:
        for r in sc["filtered_search_m16_ef128"]:
            if r["ef_search"] == ef and r["iterative_scan"] == mode:
                return r
        return {"recall@5": 0.0, "underfilled_top5_rate": 0.0}

    r_real = [_get_row(real_1882, 100, m)["recall@5"] for m in modes]
    r_25k = [_get_row(scale_25k, 100, m)["recall@5"] for m in modes]
    uf_25k = [_get_row(scale_25k, 100, m)["underfilled_top5_rate"] for m in modes]

    x = np.arange(len(modes))
    w = 0.25
    b1 = ax1.bar(x - w, r_real, w, label="Recall@5 (1.882 chunks)", color="#5B3A70")
    b2 = ax1.bar(x, r_25k, w, label="Recall@5 (25.000 vectors)", color="#0D9488")
    b3 = ax1.bar(x + w, uf_25k, w, label="Tỷ lệ thiếu Top-5 (25k)", color="#DC2626")

    for group in (b1, b2, b3):
        for b in group:
            h = b.get_height()
            ax1.text(b.get_x() + b.get_width() / 2, h + 0.015, f"{h:.3f}", ha="center", va="bottom", fontsize=8)

    ax1.set_xticks(x)
    ax1.set_xticklabels(mode_labels)
    ax1.set_ylim(0, 1.28)
    ax1.set_ylabel("Tỷ lệ (0–1)")
    ax1.set_title("Hiệu quả hnsw.iterative_scan khi lọc WHERE specialty (ef_search=100)")
    ax1.grid(axis="y", alpha=0.6)
    ax1.legend(loc="upper center", ncol=2, fontsize=8.2, frameon=True)

    # Panel 2: Per-specialty Recall@5 on scale_25k comparing OFF vs relaxed_order (ef_search=100)
    off_spec = _get_row(scale_25k, 100, "off").get("by_specialty") or {}
    rel_spec = _get_row(scale_25k, 100, "relaxed_order").get("by_specialty") or {}
    specs = sorted(off_spec.keys(), key=lambda s: off_spec[s]["recall@5"])
    xs2 = np.arange(len(specs))
    w2 = 0.34
    off_vals = [off_spec[s]["recall@5"] for s in specs]
    rel_vals = [rel_spec[s]["recall@5"] for s in specs]

    ax2.bar(xs2 - w2 / 2, off_vals, w2, label="iterative_scan = off", color="#94A3B8")
    ax2.bar(xs2 + w2 / 2, rel_vals, w2, label="iterative_scan = relaxed_order", color="#0D9488")
    for idx_s, (v_off, v_rel) in enumerate(zip(off_vals, rel_vals)):
        ax2.text(idx_s - w2 / 2, v_off + 0.015, f"{v_off:.2f}", ha="center", va="bottom", fontsize=7.5)
        ax2.text(idx_s + w2 / 2, v_rel + 0.015, f"{v_rel:.2f}", ha="center", va="bottom", fontsize=7.5)

    ax2.set_xticks(xs2)
    ax2.set_xticklabels(specs, rotation=22, ha="right", fontsize=8.5)
    ax2.set_ylim(0, 1.12)
    ax2.set_ylabel("Recall@5 so với Exact Filtered Scan")
    ax2.set_title("Phân rã theo chuyên khoa trên 25.000 vectors (ef_search=100)")
    ax2.grid(axis="y", alpha=0.6)
    ax2.legend(loc="lower right", fontsize=8.5, frameon=True)

    fig.suptitle("Thực nghiệm 2B — Filtered Vector Search & Chống sụt giảm ứng viên (pgvector 0.8.7)", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return True


def plot_ablation_progression(report_path: Path, out_path: Path) -> bool:
    if not report_path.exists():
        return False
    data = json.loads(report_path.read_text(encoding="utf-8"))
    steps = data.get("steps", [])
    if not steps:
        return False

    profiles = [s["profile"] for s in steps]
    c_ndcg5 = [float(s["metrics"]["retrieval"]["child"].get("ndcg@5", 0.0)) for s in steps]
    p_rec5 = [float(s["metrics"]["retrieval"]["parent"].get("recall@5", 0.0)) for s in steps]
    ddi_f1 = [float(s["metrics"]["safety"]["ddi"].get("f1", 0.0)) for s in steps]
    abst_acc = [float(s["metrics"]["abstention"].get("abstention_accuracy", 0.0)) for s in steps]
    p50_ms = [float(s["metrics"]["latency"].get("p50_ms", 0.0)) for s in steps]
    p95_ms = [float(s["metrics"]["latency"].get("p95_ms", 0.0)) for s in steps]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), gridspec_kw={"width_ratios": [1.4, 1.0]})
    x = np.arange(len(profiles))

    ax1.plot(x, c_ndcg5, marker="o", linewidth=2.2, label="Child NDCG@5", color="#5B3A70")
    ax1.plot(x, p_rec5, marker="s", linewidth=2.2, label="Parent Recall@5", color="#0D9488")
    ax1.plot(x, ddi_f1, marker="^", linewidth=2.0, linestyle="--", label="DDI F1 (Lớp 2 SQL)", color="#D97706")
    ax1.plot(x, abst_acc, marker="D", linewidth=2.0, linestyle="-.", label="Abstention Accuracy", color="#2563EB")

    for xi, yi in zip(x, c_ndcg5):
        ax1.annotate(f"{yi:.3f}", (xi, yi), textcoords="offset points", xytext=(0, -13), ha="center", fontsize=7.8, color="#5B3A70")
    for xi, yi in zip(x, p_rec5):
        ax1.annotate(f"{yi:.3f}", (xi, yi), textcoords="offset points", xytext=(0, 8), ha="center", fontsize=7.8, color="#0D9488")

    ax1.set_xticks(x)
    ax1.set_xticklabels(profiles)
    ax1.set_ylim(-0.02, 1.08)
    ax1.set_ylabel("Điểm chỉ số (0–1)")
    ax1.set_title("Tiến trình chất lượng Retrieval, Safety & Abstention (V0 → V6)")
    ax1.grid(True, alpha=0.6)
    ax1.legend(loc="lower right", fontsize=8.5, frameon=True)

    w = 0.34
    ax2.bar(x - w / 2, p50_ms, w, label="Latency p50 (ms)", color="#64748B")
    ax2.bar(x + w / 2, p95_ms, w, label="Latency p95 (ms)", color="#DC2626")
    for xi, v95 in zip(x, p95_ms):
        ax2.text(xi + w / 2, v95 + max(p95_ms + [10.0]) * 0.02, f"{v95:.0f}", ha="center", va="bottom", fontsize=7.5)

    ax2.set_xticks(x)
    ax2.set_xticklabels(profiles)
    ax2.set_ylim(0, max(p95_ms + [10.0]) * 1.18)
    ax2.set_ylabel("Độ trễ E2E trên Java /rag-debug (ms)")
    ax2.set_title("Chi phí độ trễ p50 & p95 theo từng cấu hình")
    ax2.grid(axis="y", alpha=0.6)
    ax2.legend(loc="upper left", fontsize=8.5, frameon=True)

    mode_note = "Full LLM Generation" if data.get("generate_answer") else "Retrieval + Safety + Abstention (Non-LLM)"
    fig.suptitle(f"Thực nghiệm 3 — Ablation Study V0 → V6 trên 100 ca Core ({mode_note})", fontsize=12, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=300)
    plt.close(fig)
    return True


def main() -> int:
    generated: List[str] = []
    if plot_embedding_benchmark(BENCH_DIR / "embedding_benchmark_v2_report.json", IMG_DIR / "embedding_benchmark_v2.png"):
        generated.append("embedding_benchmark_v2.png")
    if plot_hnsw_pareto(BENCH_DIR / "hnsw_pgvector_benchmark_report.json", IMG_DIR / "hnsw_pareto_recall_latency.png"):
        generated.append("hnsw_pareto_recall_latency.png")
    if plot_hnsw_filtered(BENCH_DIR / "hnsw_pgvector_benchmark_report.json", IMG_DIR / "hnsw_filtered_iterative_scan.png"):
        generated.append("hnsw_filtered_iterative_scan.png")

    ablation_src = BENCH_DIR / "rag_v2_ablation_report.json"
    if not ablation_src.exists():
        ablation_src = BENCH_DIR / "rag_v2_ablation_retrieval_report.json"
    if plot_ablation_progression(ablation_src, IMG_DIR / "rag_v2_ablation_progression.png"):
        generated.append("rag_v2_ablation_progression.png")

    print(f"Generated {len(generated)} charts in {IMG_DIR}: {generated}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
