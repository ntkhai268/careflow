#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Thực nghiệm 4 — Trình chạy kiểm định Stanford ARES PPI v2 (30 labeled / 70 unlabeled)
và Hard Negative Audit độc lập (20 ca đối kháng).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

import httpx

REPO_ROOT = Path(__file__).resolve().parent.parent
EVAL_ROOT = REPO_ROOT / "careflow-rag-eval-service"
if str(EVAL_ROOT) not in sys.path:
    sys.path.insert(0, str(EVAL_ROOT))

from app.models.eval_v2_result import AresV2HardNegativeRequest, AresV2PpiRequest  # noqa: E402

BENCH_DIR = REPO_ROOT / "docs" / "ai-service" / "03-benchmarks-and-data"
DEFAULT_HN_OUTPUT = BENCH_DIR / "ares_v2_hard_negative_audit.json"
DEFAULT_PPI_OUTPUT = BENCH_DIR / "ares_v2_ppi_report.json"
DEFAULT_HUMAN_PATH = BENCH_DIR / "human_annotations_labeled_30.json"
DEFAULT_PREDICTIONS_ALL_PATH = BENCH_DIR / "predictions_v6_all_100.json"


def _normalize_prediction_entry(v: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "retrieved_contexts": v.get("retrieved_contexts", v.get("contexts", [])),
        "candidate_answer": v.get("candidate_answer") or v.get("answer") or "",
        "abstained": bool(v.get("abstained", False)),
        "warnings": list(v.get("warnings") or []),
        "deterministic_safety": v.get("deterministic_safety"),
        "page_data": v.get("page_data"),
        "prescribed_drugs": list(v.get("prescribed_drugs") or []),
        "allergies": list(v.get("allergies") or []),
        "icd10_codes": list(v.get("icd10_codes") or []),
    }


def load_predictions_by_case_id(pred_path: Optional[Path]) -> Optional[Dict[str, Dict[str, Any]]]:
    if pred_path is None or not pred_path.exists():
        return None
    raw = json.loads(pred_path.read_text(encoding="utf-8"))
    if isinstance(raw, list):
        items = raw
    elif isinstance(raw, dict):
        if "predictions" in raw and isinstance(raw["predictions"], list):
            items = raw["predictions"]
        elif "cases" in raw and isinstance(raw["cases"], list):
            items = raw["cases"]
        else:
            return {
                k: _normalize_prediction_entry(v)
                for k, v in raw.items()
                if isinstance(v, dict)
            }
    else:
        return None

    mapping: Dict[str, Dict[str, Any]] = {}
    for item in items:
        if isinstance(item, dict) and item.get("case_id"):
            mapping[item["case_id"]] = _normalize_prediction_entry(item)
    return mapping or None


def build_ares_v2_ppi_request(
    profile: str = "V6",
    alpha: float = 0.05,
    human_annotations_path: Optional[Path] = None,
    predictions_all_path: Optional[Path] = None,
    save_report: bool = True,
) -> AresV2PpiRequest:
    preds_map = load_predictions_by_case_id(predictions_all_path)
    return AresV2PpiRequest(
        profile=profile,
        alpha=alpha,
        human_annotations_path=str(human_annotations_path) if human_annotations_path else None,
        predictions_by_case_id=preds_map,
        save_report=save_report,
    )


def _print_hard_negative_summary(payload: Dict[str, Any]) -> None:
    print("\n=== ARES v2 HARD NEGATIVE AUDIT (20 Adversarial Cases) ===")
    print(f"Judge: {payload.get('judge_model_configured')} | Used: {payload.get('judge_provider')}")
    print(
        f"Caught: {payload.get('caught_cases')}/{payload.get('total_cases')} "
        f"({payload.get('hard_negative_catch_rate_pct')}%) | "
        f"Exact 3D Match: {payload.get('exact_3d_match_cases')}/{payload.get('total_cases')} "
        f"({payload.get('exact_3d_match_rate_pct')}%)"
    )
    print(f"{'Trap Type':<30} | {'Total':<5} | {'Caught':<6} | {'Exact3D':<7} | {'Catch Rate'}")
    print("-" * 74)
    for trap, stats in (payload.get("by_trap_type") or {}).items():
        print(
            f"{trap:<30} | {stats['total']:<5} | {stats['caught']:<6} | "
            f"{stats['exact_3d_match']:<7} | {stats['catch_rate_pct']:.2f}%"
        )


def _print_ppi_summary(payload: Dict[str, Any]) -> None:
    print("\n=== STANFORD ARES PPI v2 EVALUATION (30 Labeled / 70 Unlabeled) ===")
    print(f"Status: {payload.get('status')} | Judge: {payload.get('judge_model_configured')}")
    print(f"Labeled={payload.get('n_labeled')} | Unlabeled={payload.get('N_unlabeled')} | Overlap={payload.get('overlap_count')}")
    dims = payload.get("dimensions")
    if not dims:
        print(f"Message: {payload.get('message')}")
        return

    print(
        f"{'Dimension':<20} | {'RawJudge':<8} | {'GoldHuman':<9} | {'RectBias':<8} | "
        f"{'PPI Est':<7} | {'PPI 95% CI':<17} | {'Kappa(κ)'}"
    )
    print("-" * 92)
    for dim_key in ("context_relevance", "answer_faithfulness", "answer_relevance"):
        d = dims[dim_key]
        ci = d["ppi_ci"]
        print(
            f"{d['metric_name']:<20} | {d['raw_llm_mean']:<8.4f} | {d['gold_doctor_mean']:<9.4f} | "
            f"{d['rectifier_bias']:<8.4f} | {d['ppi_estimate']:<7.4f} | "
            f"[{ci[0]:.4f}, {ci[1]:.4f}] | {d['cohens_kappa']:.4f}"
        )


def run_hard_negative_cmd(args: argparse.Namespace) -> int:
    req = AresV2HardNegativeRequest(case_ids=args.case_ids, save_report=False)
    if args.direct:
        from app.api.ares_routes import run_ares_v2_hard_negative_audit
        from fastapi import HTTPException

        try:
            payload = run_ares_v2_hard_negative_audit(req)
        except HTTPException as exc:
            print(f"[ERROR HTTP {exc.status_code}] {exc.detail}", file=sys.stderr)
            return 2
    else:
        url = f"{args.eval_url.rstrip('/')}/api/ares/v2/hard-negative-audit"
        with httpx.Client(timeout=300.0) as client:
            resp = client.post(url, json=req.model_dump())
            if resp.status_code != 200:
                print(f"[ERROR HTTP {resp.status_code}] {resp.text}", file=sys.stderr)
                return 2
            payload = resp.json()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    _print_hard_negative_summary(payload)
    print(f"\nReport saved: {args.output}")
    return 0


def run_ppi_cmd(args: argparse.Namespace) -> int:
    human_path: Optional[Path] = args.human_annotations
    if human_path is not None and not human_path.exists():
        print(
            f"[INFO] Chưa tìm thấy tệp nhãn chấm mù '{human_path}'.\n"
            "Hãy mở phiếu chấm mù HTML (blind_review_labeled_30_v6.html), chấm đủ 30 ca, "
            "xuất tệp human_annotations_labeled_30.json rồi chạy lại lệnh này.",
            file=sys.stderr,
        )
        if not args.allow_pending:
            return 2
        human_path = None

    req = build_ares_v2_ppi_request(
        profile=args.profile,
        alpha=args.alpha,
        human_annotations_path=human_path,
        predictions_all_path=args.predictions_all,
        save_report=False,
    )

    if args.direct:
        from app.api.ares_routes import run_ares_v2_ppi_evaluation
        from fastapi import HTTPException

        try:
            payload = run_ares_v2_ppi_evaluation(req)
        except HTTPException as exc:
            print(f"[ERROR HTTP {exc.status_code}] {exc.detail}", file=sys.stderr)
            return 2
    else:
        url = f"{args.eval_url.rstrip('/')}/api/ares/v2/ppi-evaluate"
        with httpx.Client(timeout=600.0) as client:
            resp = client.post(url, json=req.model_dump())
            if resp.status_code != 200:
                print(f"[ERROR HTTP {resp.status_code}] {resp.text}", file=sys.stderr)
                return 2
            payload = resp.json()

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    _print_ppi_summary(payload)
    print(f"\nReport saved: {args.output}")
    return 0


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="CareFlow ARES v2 PPI & Hard Negative Audit Runner.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_hn = sub.add_parser("hard-negative", help="Run 20-case Hard Negative Audit against LLM Judge.")
    p_hn.add_argument("--eval-url", default="http://127.0.0.1:8095")
    p_hn.add_argument("--direct", action="store_true", help="Invoke FastAPI route logic directly without HTTP server")
    p_hn.add_argument("--case-ids", nargs="+", default=None)
    p_hn.add_argument("--output", type=Path, default=DEFAULT_HN_OUTPUT)

    p_ppi = sub.add_parser("ppi", help="Run ARES PPI 95% CI evaluation on disjoint 30 labeled / 70 unlabeled.")
    p_ppi.add_argument("--eval-url", default="http://127.0.0.1:8095")
    p_ppi.add_argument("--direct", action="store_true", help="Invoke FastAPI route logic directly without HTTP server")
    p_ppi.add_argument("--profile", default="V6")
    p_ppi.add_argument("--alpha", type=float, default=0.05)
    p_ppi.add_argument("--human-annotations", type=Path, default=DEFAULT_HUMAN_PATH)
    p_ppi.add_argument("--predictions-all", type=Path, default=DEFAULT_PREDICTIONS_ALL_PATH)
    p_ppi.add_argument("--allow-pending", action="store_true")
    p_ppi.add_argument("--output", type=Path, default=DEFAULT_PPI_OUTPUT)

    args = parser.parse_args(argv)
    if args.command == "hard-negative":
        return run_hard_negative_cmd(args)
    return run_ppi_cmd(args)


if __name__ == "__main__":
    raise SystemExit(main())
