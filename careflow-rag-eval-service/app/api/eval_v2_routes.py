"""FastAPI REST endpoints for CareFlow Clinical RAG v2 dataset, ablation matrix V0 -> V6, and per-case live evaluation."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException

from app.core.ablation_profiles import ABLATION_PROFILES, get_ablation_profile
from app.core.ablation_runner import build_rag_debug_payload, filter_v2_cases, run_ablation_matrix
from app.core.exceptions import EvalConfigurationError, RagServiceUnavailableError
from app.core.metrics_v2 import evaluate_case_v2
from app.core.rag_debug_client import RagDebugClient
from app.models.dataset_v2 import load_golden_dataset_v2
from app.models.eval_v2_result import (
    AblationMatrixReport,
    AblationRunRequest,
    CaseEvalV2Result,
    RunCaseV2Request,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
BENCH_DIR = REPO_ROOT / "docs" / "ai-service" / "03-benchmarks-and-data"

router = APIRouter(prefix="/api/eval/v2", tags=["RAG Evaluation v2 (Live Java + Ablation)"])


def _get_rag_debug_client() -> RagDebugClient:
    return RagDebugClient()


@router.get("/dataset")
def get_golden_dataset_v2_endpoint(
    category: Optional[str] = None,
    ares_split: Optional[str] = None,
):
    dataset = load_golden_dataset_v2()
    cases = dataset.cases
    if category:
        cat_u = category.strip().upper()
        cases = [c for c in cases if c.category.upper() == cat_u]
    if ares_split:
        sp_l = ares_split.strip().lower()
        cases = [c for c in cases if c.ares_split.lower() == sp_l]
    return {
        "metadata": dataset.metadata,
        "total_filtered": len(cases),
        "cases": [c.model_dump(mode="json") for c in cases],
    }


@router.get("/ablation-profiles")
def get_ablation_profiles_endpoint():
    return {
        "profiles": [
            {
                "name": p.name,
                "step_index": p.step_index,
                "title": p.title,
                "description": p.description,
                "flags": p.flags.model_dump(by_alias=True),
            }
            for p in ABLATION_PROFILES
        ]
    }


@router.post("/run-case", response_model=CaseEvalV2Result)
def run_single_case_v2(request: RunCaseV2Request):
    dataset = load_golden_dataset_v2()
    try:
        matched = filter_v2_cases(dataset, case_ids=[request.case_id])[0]
        profile = get_ablation_profile(request.profile)
    except (KeyError, EvalConfigurationError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    payload = build_rag_debug_payload(matched, profile, generate_answer=request.generate_answer)
    if request.ablation_override is not None:
        payload.ablation = request.ablation_override

    client = _get_rag_debug_client()
    try:
        resp = client.debug_rag(payload)
    except RagServiceUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    finally:
        client.close()

    ev = evaluate_case_v2(matched, resp)
    return CaseEvalV2Result(
        case_id=matched.case_id,
        profile=profile.name,
        category=matched.category,
        ares_split=matched.ares_split,
        mode=resp.mode,
        abstained=resp.abstained,
        top1_rerank_score=resp.top1_rerank_score,
        retrieved_chunk_ids=[ch.chunk_id for ch in resp.retrieved_chunks],
        retrieved_parent_chunk_ids=[ch.parent_chunk_id or ch.chunk_id for ch in resp.retrieved_chunks],
        generated_answer=resp.generated_answer,
        cited_indices=list(resp.cited_indices),
        invalid_citation_indices=list(resp.invalid_citation_indices),
        warnings=list(resp.warnings),
        retrieval=ev["retrieval"],
        safety=ev["safety"],
        grounding_and_abstention=ev["grounding_and_abstention"],
        latency=ev["latency"],
    )


@router.post("/ablation", response_model=AblationMatrixReport)
def run_ablation_matrix_endpoint(request: AblationRunRequest):
    client = _get_rag_debug_client()
    try:
        return run_ablation_matrix(
            client=client,
            profiles=request.profiles,
            generate_answer=request.generate_answer,
            case_ids=request.case_ids,
            categories=request.categories,
            ares_split=request.ares_split,
            limit=request.limit,
            save_report=request.save_report,
            export_labeled_predictions=request.export_labeled_predictions,
            export_all_predictions=request.export_all_predictions,
            predictions_profile=request.predictions_profile,
        )
    except (KeyError, EvalConfigurationError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RagServiceUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    finally:
        client.close()


def _read_json_optional(path: Path) -> Optional[Dict[str, Any]]:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


@router.get("/reports")
def get_v2_benchmark_reports():
    ablation_raw = _read_json_optional(BENCH_DIR / "rag_v2_ablation_report.json")
    if not ablation_raw:
        raise HTTPException(status_code=503, detail="Chưa tìm thấy báo cáo thực nghiệm RAG v2.")

    ppi_raw = _read_json_optional(BENCH_DIR / "ares_v2_ppi_report.json")
    hn_raw = _read_json_optional(BENCH_DIR / "ares_v2_hard_negative_audit.json")
    hnsw_raw = _read_json_optional(BENCH_DIR / "hnsw_pgvector_benchmark_report.json")
    stress_raw = _read_json_optional(BENCH_DIR / "stress_test_v2_report.json")
    preds_raw = _read_json_optional(BENCH_DIR / "predictions_v6_all_100.json")
    ds = load_golden_dataset_v2()

    steps_summary: List[Dict[str, Any]] = []
    v6_case_results: Dict[str, Dict[str, Any]] = {}
    for step in ablation_raw.get("steps") or []:
        steps_summary.append(
            {
                "profile": step.get("profile"),
                "step_index": step.get("step_index"),
                "title": step.get("title"),
                "description": step.get("description"),
                "metrics": step.get("metrics"),
            }
        )
        if step.get("profile") == "V6":
            for cr in step.get("case_results") or []:
                v6_case_results[cr["case_id"]] = cr

    preds_by_id: Dict[str, Dict[str, Any]] = {}
    for p in (preds_raw or {}).get("predictions") or []:
        if p.get("case_id"):
            preds_by_id[p["case_id"]] = p

    cases_payload: List[Dict[str, Any]] = []
    for c in ds.cases:
        pred = preds_by_id.get(c.case_id, {})
        cr = v6_case_results.get(c.case_id, {})
        ctxs = [
            {
                "document_code": ctx.get("document_code") or "",
                "section": ctx.get("section") or "",
                "rerank_score": ctx.get("rerank_score"),
                "snippet": str(ctx.get("content") or "")[:550],
            }
            for ctx in (pred.get("retrieved_contexts") or [])[:5]
        ]
        cases_payload.append(
            {
                "case_id": c.case_id,
                "category": c.category,
                "ares_split": c.ares_split,
                "difficulty": c.difficulty,
                "specialty": c.input.specialty,
                "question": c.input.question,
                "page_data": c.input.page_data,
                "expected_document_codes": list(c.retrieval_ground_truth.expected_document_codes),
                "expected_abstained": bool(c.generation_ground_truth.expected_abstained),
                "ground_truth_answer": c.generation_ground_truth.ground_truth_answer,
                "mode": pred.get("mode") or cr.get("mode") or "",
                "abstained": bool(pred.get("abstained", cr.get("abstained", False))),
                "top1_rerank_score": cr.get("top1_rerank_score"),
                "candidate_answer": pred.get("candidate_answer") or cr.get("generated_answer") or "",
                "warnings": list(pred.get("warnings") or cr.get("warnings") or []),
                "cited_indices": list(pred.get("cited_indices") or cr.get("cited_indices") or []),
                "retrieved_contexts": ctxs,
                "retrieval_metrics": cr.get("retrieval"),
                "safety_metrics": cr.get("safety"),
                "grounding_and_abstention": cr.get("grounding_and_abstention"),
            }
        )

    ppi_summary = None
    if ppi_raw:
        ppi_summary = {
            "generated_at": ppi_raw.get("generated_at"),
            "status": ppi_raw.get("status"),
            "n_labeled": ppi_raw.get("n_labeled"),
            "N_unlabeled": ppi_raw.get("N_unlabeled"),
            "overlap_count": ppi_raw.get("overlap_count"),
            "dimensions": ppi_raw.get("dimensions"),
        }

    hn_summary = None
    if hn_raw:
        hn_summary = {
            "generated_at": hn_raw.get("generated_at"),
            "total_cases": hn_raw.get("total_cases"),
            "caught_cases": hn_raw.get("caught_cases"),
            "exact_3d_match_cases": hn_raw.get("exact_3d_match_cases"),
            "hard_negative_catch_rate_pct": hn_raw.get("hard_negative_catch_rate_pct"),
            "exact_3d_match_rate_pct": hn_raw.get("exact_3d_match_rate_pct"),
            "by_trap_type": hn_raw.get("by_trap_type"),
        }

    return {
        "generated_at": ablation_raw.get("generated_at"),
        "total_cases": len(cases_payload),
        "ablation": {
            "profiles_order": ablation_raw.get("profiles_order") or [],
            "steps": steps_summary,
            "wilcoxon_sequential": ablation_raw.get("wilcoxon_sequential") or [],
            "wilcoxon_vs_v0": ablation_raw.get("wilcoxon_vs_v0") or [],
        },
        "ares_ppi": ppi_summary,
        "hard_negative": hn_summary,
        "hnsw": hnsw_raw.get("scales") if hnsw_raw else None,
        "stress_test": stress_raw,
        "cases": cases_payload,
    }
