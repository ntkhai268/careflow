"""FastAPI REST endpoints for CareFlow Clinical RAG v2 dataset, ablation matrix V0 -> V6, and per-case live evaluation."""

from __future__ import annotations

from typing import Optional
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
