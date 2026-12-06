"""Automated V0 -> V6 Ablation Study runner calling live careflow-ai-service /api/ai/internal/rag-debug."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

from app.core.ablation_profiles import AblationProfile, get_ablation_profile, list_ablation_profiles
from app.core.exceptions import EvalConfigurationError
from app.core.metrics_v2 import aggregate_case_metrics_v2, evaluate_case_v2
from app.core.rag_debug_client import RagDebugClient, RagDebugRequestPayload, RagDebugResponsePayload
from app.core.statistical_tests import wilcoxon_signed_rank
from app.models.dataset_v2 import GoldenCaseV2, GoldenDatasetV2, load_golden_dataset_v2
from app.models.eval_v2_result import (
    AblationMatrixReport,
    AblationStepSummary,
    CaseEvalV2Result,
    WilcoxonComparison,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_ABLATION_REPORT_PATH = (
    REPO_ROOT / "docs" / "ai-service" / "03-benchmarks-and-data" / "rag_v2_ablation_report.json"
)
DEFAULT_LABELED_PREDICTIONS_PATH = (
    REPO_ROOT / "docs" / "ai-service" / "03-benchmarks-and-data" / "predictions_v6_labeled_30.json"
)
DEFAULT_ALL_PREDICTIONS_PATH = (
    REPO_ROOT / "docs" / "ai-service" / "03-benchmarks-and-data" / "predictions_v6_all_100.json"
)


def build_rag_debug_payload(
    case: GoldenCaseV2,
    profile: AblationProfile,
    generate_answer: bool = True,
) -> RagDebugRequestPayload:
    return RagDebugRequestPayload(
        consultation_id=f"eval-{profile.name.lower()}-{case.case_id}",
        question=case.input.question,
        specialty=case.input.specialty,
        page_data=case.input.page_data,
        prescribed_drugs=list(case.input.prescribed_drugs),
        allergies=list(case.input.allergies),
        icd10_codes=list(case.input.icd10_codes),
        generate_answer=generate_answer,
        ablation=profile.flags,
    )


def filter_v2_cases(
    dataset: GoldenDatasetV2,
    case_ids: Optional[Sequence[str]] = None,
    categories: Optional[Sequence[str]] = None,
    ares_split: Optional[str] = None,
    limit: Optional[int] = None,
) -> List[GoldenCaseV2]:
    cases = list(dataset.cases)
    if case_ids:
        wanted = {cid.strip().upper() for cid in case_ids}
        cases = [c for c in cases if c.case_id.upper() in wanted]
    if categories:
        cats = {cat.strip().upper() for cat in categories}
        cases = [c for c in cases if c.category.upper() in cats]
    if ares_split:
        sp = ares_split.strip().lower()
        cases = [c for c in cases if c.ares_split.lower() == sp]
    if limit is not None and limit > 0:
        cases = cases[:limit]
    if not cases:
        raise EvalConfigurationError("Không có ca kiểm thử v2 nào khớp bộ lọc.")
    return cases


def _extract_case_metric_vector(
    cases: Sequence[GoldenCaseV2],
    eval_map: Dict[str, Dict[str, Any]],
    metric_name: str,
) -> Optional[List[float]]:
    vals: List[float] = []
    if metric_name in {"child_ndcg@5", "child_recall@5", "child_mrr", "parent_ndcg@5", "parent_recall@5", "parent_mrr"}:
        level, mkey = metric_name.split("_", 1)
        for c in cases:
            r = eval_map[c.case_id]["retrieval"]
            if r is not None:
                vals.append(float(r[level][mkey]))
        return vals

    if metric_name == "abstention_correct":
        for c in cases:
            vals.append(1.0 if eval_map[c.case_id]["grounding_and_abstention"]["abstention_correct"] else 0.0)
        return vals

    if metric_name in {"key_fact_coverage_in_scope", "citation_accuracy_in_scope"}:
        field = "key_fact_coverage" if metric_name == "key_fact_coverage_in_scope" else "citation_accuracy"
        any_gen = any(eval_map[c.case_id]["grounding_and_abstention"]["evaluated_generation"] for c in cases)
        if not any_gen:
            return None
        for c in cases:
            if c.generation_ground_truth.expected_abstained:
                continue
            ga = eval_map[c.case_id]["grounding_and_abstention"]
            val = ga.get(field)
            vals.append(float(val) if val is not None else 0.0)
        return vals

    return None


def _compare_steps_wilcoxon(
    cases: Sequence[GoldenCaseV2],
    base_step: AblationStepSummary,
    cand_step: AblationStepSummary,
    base_eval_map: Dict[str, Dict[str, Any]],
    cand_eval_map: Dict[str, Dict[str, Any]],
    generate_answer: bool,
) -> List[WilcoxonComparison]:
    metrics_to_test = [
        "child_ndcg@5",
        "child_recall@5",
        "child_mrr",
        "parent_ndcg@5",
        "parent_recall@5",
        "abstention_correct",
    ]
    if generate_answer:
        metrics_to_test.extend(["key_fact_coverage_in_scope", "citation_accuracy_in_scope"])

    comparisons: List[WilcoxonComparison] = []
    for metric_name in metrics_to_test:
        v_base = _extract_case_metric_vector(cases, base_eval_map, metric_name)
        v_cand = _extract_case_metric_vector(cases, cand_eval_map, metric_name)
        if not v_base or not v_cand:
            continue
        stat = wilcoxon_signed_rank(v_base, v_cand)
        comparisons.append(
            WilcoxonComparison(
                baseline_profile=base_step.profile,
                candidate_profile=cand_step.profile,
                metric=metric_name,
                **stat,
            )
        )
    return comparisons


def _build_predictions_records(
    cases: Sequence[GoldenCaseV2],
    raw_responses: Dict[str, RagDebugResponsePayload],
    split_filter: Optional[str] = None,
) -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    for c in cases:
        if split_filter is not None and c.ares_split != split_filter:
            continue
        resp = raw_responses.get(c.case_id)
        if resp is None:
            continue
        contexts_payload = [
            {
                "chunk_id": ch.chunk_id,
                "parent_chunk_id": ch.parent_chunk_id,
                "document_code": ch.document_code,
                "section": ch.section_title or "",
                "content": ch.parent_content or ch.child_content or "",
                "rerank_score": ch.rerank_score,
            }
            for ch in resp.retrieved_chunks
        ]
        records.append(
            {
                "case_id": c.case_id,
                "ares_split": c.ares_split,
                "category": c.category,
                "mode": resp.mode,
                "abstained": resp.abstained,
                "candidate_answer": resp.generated_answer or "",
                "page_data": c.input.page_data,
                "prescribed_drugs": list(c.input.prescribed_drugs),
                "allergies": list(c.input.allergies),
                "icd10_codes": list(c.input.icd10_codes),
                "deterministic_safety": (
                    resp.deterministic_safety.model_dump(by_alias=False)
                    if resp.deterministic_safety is not None
                    else None
                ),
                "retrieved_contexts": contexts_payload,
                "warnings": list(resp.warnings),
                "cited_indices": list(resp.cited_indices),
            }
        )
    return records


def build_blind_review_predictions(
    cases: Sequence[GoldenCaseV2],
    raw_responses: Dict[str, RagDebugResponsePayload],
) -> List[Dict[str, Any]]:
    """
    Xuất output mô hình sạch cho 30 ca labeled để nạp vào `scripts/export_blind_review_sheet.py --predictions`.
    Tuyệt đối không đính kèm trường chấm điểm của LLM Judge để bảo đảm chấm mù (blind review).
    """
    return _build_predictions_records(cases, raw_responses, split_filter="labeled")


def build_all_predictions(
    cases: Sequence[GoldenCaseV2],
    raw_responses: Dict[str, RagDebugResponsePayload],
) -> List[Dict[str, Any]]:
    """Xuất output mô hình sạch cho toàn bộ 100 ca (30 labeled + 70 unlabeled) để nạp vào ARES PPI v2."""
    return _build_predictions_records(cases, raw_responses, split_filter=None)


def run_ablation_matrix(
    client: RagDebugClient,
    dataset: Optional[GoldenDatasetV2] = None,
    profiles: Optional[Sequence[str]] = None,
    generate_answer: bool = True,
    case_ids: Optional[Sequence[str]] = None,
    categories: Optional[Sequence[str]] = None,
    ares_split: Optional[str] = None,
    limit: Optional[int] = None,
    save_report: bool = True,
    report_path: Optional[Path] = None,
    export_labeled_predictions: bool = True,
    predictions_profile: str = "V6",
    predictions_path: Optional[Path] = None,
    export_all_predictions: bool = False,
    all_predictions_path: Optional[Path] = None,
    checkpoint_dir: Optional[Path] = None,
    concurrency: int = 1,
) -> AblationMatrixReport:
    ds = dataset or load_golden_dataset_v2()
    selected_cases = filter_v2_cases(
        ds, case_ids=case_ids, categories=categories, ares_split=ares_split, limit=limit
    )
    selected_profiles = list_ablation_profiles(list(profiles) if profiles else None)

    if checkpoint_dir is not None:
        checkpoint_dir.mkdir(parents=True, exist_ok=True)

    steps: List[AblationStepSummary] = []
    eval_maps_by_profile: Dict[str, Dict[str, Dict[str, Any]]] = {}
    raw_responses_by_profile: Dict[str, Dict[str, RagDebugResponsePayload]] = {}

    for profile in selected_profiles:
        ckpt_file = checkpoint_dir / f"checkpoint_{profile.name}.json" if checkpoint_dir is not None else None
        if ckpt_file is not None and ckpt_file.exists():
            cached = json.loads(ckpt_file.read_text(encoding="utf-8"))
            cached_step = AblationStepSummary.model_validate(cached["step"])
            cached_eval_map = cached["eval_map"]
            cached_raw_map = {
                cid: RagDebugResponsePayload.model_validate(raw_obj)
                for cid, raw_obj in (cached.get("raw_responses") or {}).items()
            }
            if len(cached_step.case_results) == len(selected_cases):
                print(
                    f"[{profile.name}] Loaded checkpoint ({len(cached_step.case_results)} cases)",
                    flush=True,
                )
                steps.append(cached_step)
                eval_maps_by_profile[profile.name] = cached_eval_map
                raw_responses_by_profile[profile.name] = cached_raw_map
                continue

        case_evals: List[Dict[str, Any]] = []
        case_results: List[CaseEvalV2Result] = []
        eval_map: Dict[str, Dict[str, Any]] = {}
        raw_map: Dict[str, RagDebugResponsePayload] = {}
        total_cases = len(selected_cases)
        workers = max(1, int(concurrency))
        print(
            f"[{profile.name}] Running {total_cases} cases (generate_answer={generate_answer}, concurrency={workers})...",
            flush=True,
        )

        ordered_responses: List[Optional[RagDebugResponsePayload]] = [None] * total_cases
        if workers <= 1:
            for i, case in enumerate(selected_cases):
                payload = build_rag_debug_payload(case, profile, generate_answer=generate_answer)
                ordered_responses[i] = client.debug_rag(payload)
                done = i + 1
                if done % 20 == 0 or done == total_cases:
                    print(f"[{profile.name}] {done}/{total_cases}...", flush=True)
        else:
            def _run_one(case_item: GoldenCaseV2) -> RagDebugResponsePayload:
                payload = build_rag_debug_payload(case_item, profile, generate_answer=generate_answer)
                return client.debug_rag(payload)

            with ThreadPoolExecutor(max_workers=workers) as pool:
                future_to_idx = {
                    pool.submit(_run_one, case): i for i, case in enumerate(selected_cases)
                }
                completed = 0
                for fut in as_completed(future_to_idx):
                    idx_pos = future_to_idx[fut]
                    ordered_responses[idx_pos] = fut.result()
                    completed += 1
                    if completed % 20 == 0 or completed == total_cases:
                        print(f"[{profile.name}] {completed}/{total_cases}...", flush=True)

        for case, resp in zip(selected_cases, ordered_responses):
            assert resp is not None
            ev = evaluate_case_v2(case, resp)

            raw_map[case.case_id] = resp
            eval_map[case.case_id] = ev
            case_evals.append(ev)

            case_results.append(
                CaseEvalV2Result(
                    case_id=case.case_id,
                    profile=profile.name,
                    category=case.category,
                    ares_split=case.ares_split,
                    mode=resp.mode,
                    abstained=resp.abstained,
                    top1_rerank_score=resp.top1_rerank_score,
                    retrieved_chunk_ids=[ch.chunk_id for ch in resp.retrieved_chunks],
                    retrieved_parent_chunk_ids=[
                        ch.parent_chunk_id or ch.chunk_id for ch in resp.retrieved_chunks
                    ],
                    generated_answer=resp.generated_answer,
                    cited_indices=list(resp.cited_indices),
                    invalid_citation_indices=list(resp.invalid_citation_indices),
                    warnings=list(resp.warnings),
                    retrieval=ev["retrieval"],
                    safety=ev["safety"],
                    grounding_and_abstention=ev["grounding_and_abstention"],
                    latency=ev["latency"],
                )
            )

        agg = aggregate_case_metrics_v2(case_evals)
        step_summary = AblationStepSummary(
            profile=profile.name,
            step_index=profile.step_index,
            title=profile.title,
            description=profile.description,
            flags=profile.flags.model_dump(by_alias=False),
            metrics=agg,
            case_results=case_results,
        )
        steps.append(step_summary)
        eval_maps_by_profile[profile.name] = eval_map
        raw_responses_by_profile[profile.name] = raw_map

        if ckpt_file is not None:
            ckpt_payload = {
                "step": step_summary.model_dump(),
                "eval_map": eval_map,
                "raw_responses": {
                    cid: r.model_dump(by_alias=True) for cid, r in raw_map.items()
                },
            }
            ckpt_file.write_text(json.dumps(ckpt_payload, ensure_ascii=False), encoding="utf-8")
            print(f"[{profile.name}] Saved checkpoint -> {ckpt_file.name}", flush=True)

    wilcoxon_seq: List[WilcoxonComparison] = []
    for i in range(1, len(steps)):
        prev_s = steps[i - 1]
        curr_s = steps[i]
        wilcoxon_seq.extend(
            _compare_steps_wilcoxon(
                selected_cases,
                prev_s,
                curr_s,
                eval_maps_by_profile[prev_s.profile],
                eval_maps_by_profile[curr_s.profile],
                generate_answer=generate_answer,
            )
        )

    wilcoxon_vs_v0: List[WilcoxonComparison] = []
    if len(steps) >= 2:
        base_s = steps[0]
        for curr_s in steps[1:]:
            wilcoxon_vs_v0.extend(
                _compare_steps_wilcoxon(
                    selected_cases,
                    base_s,
                    curr_s,
                    eval_maps_by_profile[base_s.profile],
                    eval_maps_by_profile[curr_s.profile],
                    generate_answer=generate_answer,
                )
            )

    saved_predictions_str: Optional[str] = None
    saved_all_predictions_str: Optional[str] = None
    target_pred_profile = predictions_profile.strip().upper()
    if export_labeled_predictions and target_pred_profile in raw_responses_by_profile:
        pred_records = build_blind_review_predictions(
            selected_cases, raw_responses_by_profile[target_pred_profile]
        )
        if pred_records:
            out_pred = predictions_path or DEFAULT_LABELED_PREDICTIONS_PATH
            out_pred.parent.mkdir(parents=True, exist_ok=True)
            out_pred.write_text(
                json.dumps(
                    {
                        "schema_version": "2.0.0",
                        "profile": target_pred_profile,
                        "generated_at": datetime.now(timezone.utc).isoformat(),
                        "predictions": pred_records,
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            saved_predictions_str = str(out_pred)

    if export_all_predictions and target_pred_profile in raw_responses_by_profile:
        all_records = build_all_predictions(
            selected_cases, raw_responses_by_profile[target_pred_profile]
        )
        if all_records:
            out_all = all_predictions_path or DEFAULT_ALL_PREDICTIONS_PATH
            out_all.parent.mkdir(parents=True, exist_ok=True)
            out_all.write_text(
                json.dumps(
                    {
                        "schema_version": "2.0.0",
                        "profile": target_pred_profile,
                        "generated_at": datetime.now(timezone.utc).isoformat(),
                        "predictions": all_records,
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
            saved_all_predictions_str = str(out_all)

    saved_report_str: Optional[str] = None
    report = AblationMatrixReport(
        generated_at=datetime.now(timezone.utc).isoformat(),
        total_cases_evaluated=len(selected_cases),
        generate_answer=generate_answer,
        profiles_order=[p.name for p in selected_profiles],
        steps=steps,
        wilcoxon_sequential=wilcoxon_seq,
        wilcoxon_vs_v0=wilcoxon_vs_v0,
        labeled_predictions_path=saved_predictions_str,
        all_predictions_path=saved_all_predictions_str,
        report_path=None,
    )

    if save_report:
        out_report = report_path or DEFAULT_ABLATION_REPORT_PATH
        out_report.parent.mkdir(parents=True, exist_ok=True)
        report.report_path = str(out_report)
        out_report.write_text(
            json.dumps(report.model_dump(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        saved_report_str = str(out_report)
        report.report_path = saved_report_str

    return report
