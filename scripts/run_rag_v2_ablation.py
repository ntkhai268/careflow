#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""CLI Runner for CareFlow Clinical RAG v2 Ablation Study (V0 -> V6) against live Java /api/ai/internal/rag-debug."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import List, Optional

REPO_ROOT = Path(__file__).resolve().parent.parent
EVAL_ROOT = REPO_ROOT / "careflow-rag-eval-service"
if str(EVAL_ROOT) not in sys.path:
    sys.path.insert(0, str(EVAL_ROOT))

from app.core.ablation_runner import run_ablation_matrix  # noqa: E402
from app.core.rag_debug_client import RagDebugClient  # noqa: E402


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Run CareFlow Clinical RAG v2 Ablation V0 -> V6.")
    parser.add_argument(
        "--profiles",
        nargs="+",
        default=["V0", "V1", "V2", "V3", "V4", "V5", "V6"],
        help="Ablation profiles to execute (default: V0 V1 V2 V3 V4 V5 V6)",
    )
    parser.add_argument("--retrieval-only", action="store_true", help="Skip LLM answer generation (generateAnswer=false)")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of dataset cases")
    parser.add_argument("--output", type=Path, default=None, help="Output JSON report path")
    parser.add_argument("--predictions-out", type=Path, default=None, help="Output labeled-30 predictions JSON path")
    parser.add_argument("--all-predictions-out", type=Path, default=None, help="Output all-100 predictions JSON path")
    parser.add_argument("--checkpoint-dir", type=Path, default=None, help="Directory for per-profile checkpoint JSON files")
    parser.add_argument("--concurrency", type=int, default=1, help="Concurrent HTTP workers per profile (default: 1)")
    args = parser.parse_args(argv)

    client = RagDebugClient()
    try:
        report = run_ablation_matrix(
            client=client,
            profiles=args.profiles,
            generate_answer=not args.retrieval_only,
            limit=args.limit,
            save_report=True,
            report_path=args.output,
            export_labeled_predictions=not args.retrieval_only,
            predictions_path=args.predictions_out,
            export_all_predictions=not args.retrieval_only,
            all_predictions_path=args.all_predictions_out,
            checkpoint_dir=args.checkpoint_dir,
            concurrency=args.concurrency,
        )
    finally:
        client.close()

    print(
        f"{'Profile':<6} | {'C-NDCG@5':<8} | {'C-Rec@5':<7} | {'P-Rec@5':<7} | "
        f"{'C-MRR':<6} | {'DDI-F1':<6} | {'Allg-F1':<7} | {'AbstAcc':<7} | {'CitAcc':<6} | {'p95(ms)'}"
    )
    print("-" * 98)
    for s in report.steps:
        m = s.metrics
        c_ret = m["retrieval"]["child"]
        p_ret = m["retrieval"]["parent"]
        saf = m["safety"]
        abst = m["abstention"]
        gr = m["grounding"]
        lat = m["latency"]
        cit = f"{gr['citation_accuracy']:.3f}" if gr["citation_accuracy"] is not None else "N/A  "
        print(
            f"{s.profile:<6} | {c_ret.get('ndcg@5', 0.0):<8.4f} | {c_ret.get('recall@5', 0.0):<7.4f} | "
            f"{p_ret.get('recall@5', 0.0):<7.4f} | {c_ret.get('mrr', 0.0):<6.4f} | "
            f"{saf['ddi']['f1']:<6.4f} | {saf['allergy']['f1']:<7.4f} | "
            f"{abst['abstention_accuracy']:<7.4f} | {cit:<6} | {lat['p95_ms']:.1f}"
        )

    if report.report_path:
        print(f"\nReport saved: {report.report_path}")
    if report.labeled_predictions_path:
        print(f"Labeled-30 predictions saved: {report.labeled_predictions_path}")
    if report.all_predictions_path:
        print(f"All-100 predictions saved: {report.all_predictions_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
