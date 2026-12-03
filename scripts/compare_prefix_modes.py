#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""So sánh định lượng Contextual Prefix `--prefix-mode rule` vs `--prefix-mode ai` trên cấu hình V6 kèm Wilcoxon Signed-Rank Test."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

REPO_ROOT = Path(__file__).resolve().parent.parent
EVAL_ROOT = REPO_ROOT / "careflow-rag-eval-service"
if str(EVAL_ROOT) not in sys.path:
    sys.path.insert(0, str(EVAL_ROOT))

from app.core.statistical_tests import wilcoxon_signed_rank  # noqa: E402

BENCH_DIR = REPO_ROOT / "docs" / "ai-service" / "03-benchmarks-and-data"
DEFAULT_RULE_REPORT = BENCH_DIR / "rag_v2_ablation_report.json"
DEFAULT_AI_REPORT = BENCH_DIR / "rag_v2_ablation_prefix_ai_report.json"
DEFAULT_OUTPUT = BENCH_DIR / "contextual_prefix_rule_vs_ai_comparison.json"


def _find_v6_step(report: Dict[str, Any]) -> Dict[str, Any]:
    for step in report.get("steps", []):
        if str(step.get("profile", "")).upper() == "V6":
            return step
    raise ValueError("Không tìm thấy step V6 trong báo cáo ablation.")


def _extract_case_vectors(step: Dict[str, Any]) -> Dict[str, Dict[str, float]]:
    vectors: Dict[str, Dict[str, float]] = {}
    for cr in step.get("case_results", []):
        cid = cr["case_id"]
        ret = cr.get("retrieval")
        ga = cr.get("grounding_and_abstention") or {}
        lat = cr.get("latency") or {}
        vectors[cid] = {
            "in_scope": 1.0 if ret is not None else 0.0,
            "child_ndcg@5": float(ret["child"]["ndcg@5"]) if ret else 0.0,
            "child_recall@5": float(ret["child"]["recall@5"]) if ret else 0.0,
            "child_mrr": float(ret["child"]["mrr"]) if ret else 0.0,
            "parent_ndcg@5": float(ret["parent"]["ndcg@5"]) if ret else 0.0,
            "parent_recall@5": float(ret["parent"]["recall@5"]) if ret else 0.0,
            "abstention_correct": 1.0 if ga.get("abstention_correct") else 0.0,
            "citation_accuracy": float(ga["citation_accuracy"]) if ga.get("citation_accuracy") is not None else 0.0,
            "has_citation_eval": 1.0 if (ret is not None and ga.get("evaluated_generation")) else 0.0,
            "latency_ms": float(lat.get("total_ms", 0.0)),
        }
    return vectors


def compare_rule_vs_ai(rule_report: Dict[str, Any], ai_report: Dict[str, Any]) -> Dict[str, Any]:
    rule_v6 = _find_v6_step(rule_report)
    ai_v6 = _find_v6_step(ai_report)

    rule_m = rule_v6["metrics"]
    ai_m = ai_v6["metrics"]

    rule_summary = {
        "child_ndcg@5": rule_m["retrieval"]["child"]["ndcg@5"],
        "child_recall@5": rule_m["retrieval"]["child"]["recall@5"],
        "child_mrr": rule_m["retrieval"]["child"]["mrr"],
        "parent_recall@5": rule_m["retrieval"]["parent"]["recall@5"],
        "parent_ndcg@5": rule_m["retrieval"]["parent"]["ndcg@5"],
        "citation_accuracy": rule_m["grounding"]["citation_accuracy"],
        "invalid_citation_rate": rule_m["grounding"]["invalid_citation_rate"],
        "abstention_accuracy": rule_m["abstention"]["abstention_accuracy"],
        "ddi_f1": rule_m["safety"]["ddi"]["f1"],
        "allergy_f1": rule_m["safety"]["allergy"]["f1"],
        "p50_ms": rule_m["latency"]["p50_ms"],
        "p95_ms": rule_m["latency"]["p95_ms"],
    }
    ai_summary = {
        "child_ndcg@5": ai_m["retrieval"]["child"]["ndcg@5"],
        "child_recall@5": ai_m["retrieval"]["child"]["recall@5"],
        "child_mrr": ai_m["retrieval"]["child"]["mrr"],
        "parent_recall@5": ai_m["retrieval"]["parent"]["recall@5"],
        "parent_ndcg@5": ai_m["retrieval"]["parent"]["ndcg@5"],
        "citation_accuracy": ai_m["grounding"]["citation_accuracy"],
        "invalid_citation_rate": ai_m["grounding"]["invalid_citation_rate"],
        "abstention_accuracy": ai_m["abstention"]["abstention_accuracy"],
        "ddi_f1": ai_m["safety"]["ddi"]["f1"],
        "allergy_f1": ai_m["safety"]["allergy"]["f1"],
        "p50_ms": ai_m["latency"]["p50_ms"],
        "p95_ms": ai_m["latency"]["p95_ms"],
    }

    r_vecs = _extract_case_vectors(rule_v6)
    a_vecs = _extract_case_vectors(ai_v6)
    shared_ids = sorted(set(r_vecs.keys()) & set(a_vecs.keys()))
    in_scope_ids = [cid for cid in shared_ids if r_vecs[cid]["in_scope"] > 0.5]

    wilcoxon_tests: Dict[str, Any] = {}
    for metric_name, subset_ids in [
        ("child_ndcg@5", in_scope_ids),
        ("child_recall@5", in_scope_ids),
        ("child_mrr", in_scope_ids),
        ("parent_recall@5", in_scope_ids),
        ("parent_ndcg@5", in_scope_ids),
        ("abstention_correct", shared_ids),
        ("citation_accuracy", [cid for cid in in_scope_ids if r_vecs[cid]["has_citation_eval"] > 0.5]),
    ]:
        base_v = [r_vecs[cid][metric_name] for cid in subset_ids]
        cand_v = [a_vecs[cid][metric_name] for cid in subset_ids]
        wilcoxon_tests[metric_name] = wilcoxon_signed_rank(base_v, cand_v)

    primary_w = wilcoxon_tests["child_ndcg@5"]
    if primary_w["significant_005"] and primary_w["mean_delta"] > 0:
        winner = "ai"
        rationale = (
            f"Prefix 'ai' cải thiện Child NDCG@5 thêm {primary_w['mean_delta']:+.4f} có ý nghĩa thống kê "
            f"(Wilcoxon p={primary_w['p_value']:.4g} < 0.05)."
        )
    elif primary_w["significant_005"] and primary_w["mean_delta"] < 0:
        winner = "rule"
        rationale = (
            f"Prefix 'rule' vượt 'ai' về Child NDCG@5 ({primary_w['mean_delta']:+.4f}, "
            f"Wilcoxon p={primary_w['p_value']:.4g} < 0.05) với chi phí bằng 0."
        )
    else:
        winner = "rule"
        rationale = (
            f"Chênh lệch Child NDCG@5 giữa 'ai' và 'rule' là {primary_w['mean_delta']:+.4f} "
            f"(Wilcoxon p={primary_w['p_value']:.4g} >= 0.05, không có ý nghĩa thống kê). "
            "Chọn 'rule' theo nguyên tắc Pareto (chi phí 0 USD, nạp tức thì, không rủi ro API)."
        )

    return {
        "experiment": "Contextual Prefix Mode Comparison (V6: rule vs ai)",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_cases": len(shared_ids),
        "in_scope_cases": len(in_scope_ids),
        "v6_rule": rule_summary,
        "v6_ai": ai_summary,
        "deltas_ai_minus_rule": {
            k: round(float(ai_summary[k]) - float(rule_summary[k]), 4)
            if (ai_summary[k] is not None and rule_summary[k] is not None)
            else None
            for k in rule_summary
        },
        "wilcoxon_signed_rank_ai_vs_rule": wilcoxon_tests,
        "recommended_winner": winner,
        "rationale": rationale,
    }


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Compare Contextual Prefix rule vs ai on V6.")
    parser.add_argument("--rule-report", type=Path, default=DEFAULT_RULE_REPORT)
    parser.add_argument("--ai-report", type=Path, default=DEFAULT_AI_REPORT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args(argv)

    rule_rep = json.loads(args.rule_report.read_text(encoding="utf-8"))
    ai_rep = json.loads(args.ai_report.read_text(encoding="utf-8"))
    comp = compare_rule_vs_ai(rule_rep, ai_rep)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(comp, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n=== CONTEXTUAL PREFIX COMPARISON (V6: rule vs ai) ===")
    for key in ("child_ndcg@5", "child_recall@5", "parent_recall@5", "child_mrr", "citation_accuracy", "abstention_accuracy", "p95_ms"):
        rv = comp["v6_rule"][key]
        av = comp["v6_ai"][key]
        dv = comp["deltas_ai_minus_rule"][key]
        print(f"{key:<22} | rule={rv} | ai={av} | delta={dv}")
    print(f"Winner: {comp['recommended_winner']} -> {comp['rationale']}")
    print(f"Saved: {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
