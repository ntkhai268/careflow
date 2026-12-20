"""
CareFlow Clinical AI — Stanford ARES Evaluation REST API Routes (v1 legacy + v2 PPI & Hard Negative Audit)
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException

from app.config import settings
from app.core.ablation_profiles import get_ablation_profile
from app.core.ablation_runner import build_rag_debug_payload, filter_v2_cases
from app.core.ares_judge import ARESJudgeEngine, DATASET_PATH as ARES_DATASET_PATH
from app.core.ares_ppi import (
    aggregate_hard_negative_audit_v2,
    compute_ares_metric_statistical_bounds,
    compute_ares_v2_ppi_report,
)
from app.core.exceptions import EvalConfigurationError, RagServiceUnavailableError
from app.core.hybrid_retriever import ClinicalRetriever
from app.core.judge_llm import JudgeLLMService
from app.core.rag_debug_client import RagDebugClient
from app.models.ares_result import (
    ARESBenchmarkSummary,
    ARESCaseEvaluationResult,
    ARESEvalRequest,
    ARESStatisticalBound,
)
from app.models.dataset_v2 import (
    load_golden_dataset_v2,
    load_hard_negative_suite_v2,
    split_ares_v2_cases,
)
from app.models.eval_v2_result import AresV2HardNegativeRequest, AresV2PpiRequest

REPO_ROOT = Path(__file__).resolve().parents[3]
ARES_BENCHMARK_CACHE_PATH = (
    REPO_ROOT / "docs" / "ai-service" / "03-benchmarks-and-data" / "clinical_ares_benchmark_results.json"
)
ARES_V2_PPI_REPORT_PATH = (
    REPO_ROOT / "docs" / "ai-service" / "03-benchmarks-and-data" / "ares_v2_ppi_report.json"
)
ARES_V2_HN_REPORT_PATH = (
    REPO_ROOT / "docs" / "ai-service" / "03-benchmarks-and-data" / "ares_v2_hard_negative_audit.json"
)

router = APIRouter(prefix="/api/ares", tags=["Stanford ARES Evaluation (PPI + IDP)"])

llm_service = JudgeLLMService()
ares_judge = ARESJudgeEngine(llm_service=llm_service, use_v2_idp=False)
retriever_service = ClinicalRetriever()

ares_v2_judge_llm = JudgeLLMService(strict=True)
ares_v2_judge = ARESJudgeEngine(llm_service=ares_v2_judge_llm, use_v2_idp=True, strict=True)


def _load_ares_dataset() -> Dict:
    if not ARES_DATASET_PATH.exists():
        raise HTTPException(status_code=500, detail="Không tìm thấy bộ dữ liệu ares_clinical_dataset.json")
    with open(ARES_DATASET_PATH, "r", encoding="utf-8") as f:
        return json.load(f)


def evaluate_single_ares_case(
    case_id: str,
    question: str,
    specialty: str,
    specialty_name: str = "Nội Khoa Lâm Sàng",
    guideline_code: str = "BYT-GUIDELINE",
    category: str = "STANDARD_GUIDELINE",
    ground_truth: Optional[str] = None,
    provided_answer: Optional[str] = None,
    doctor_labels: Optional[Dict[str, float]] = None,
    rectifier_bias_faithfulness: float = 0.0,
) -> ARESCaseEvaluationResult:
    start_time = time.time()

    contexts = retriever_service.retrieve_top_k(query=question, specialty=specialty, k=5)
    retrieval_source = retriever_service.last_retrieval_source
    merged_context_text = "\n\n".join([f"[{c.section}] {c.content}" for c in contexts])

    answer = provided_answer
    if not answer:
        gen_prompt = (
            "Bạn là Trợ lý AI Lâm Sàng của CareFlow. Dựa TUYỆT ĐỐI và DUY NHẤT vào Ngữ cảnh phác đồ Bộ Y Tế dưới đây để trả lời câu hỏi ca bệnh.\n"
            "Quy tắc nghiêm ngặt (Zero Hallucination):\n"
            "1. CHỈ nêu các hoạt chất, liều lượng, phân độ và chỉ định có xuất hiện tường minh trong Ngữ cảnh phác đồ.\n"
            "2. TUYỆT ĐỐI KHÔNG tự bổ sung thêm tên thuốc, thời gian dùng thuốc hay lời khuyên ngoài văn bản ngữ cảnh.\n\n"
            f"Ngữ cảnh phác đồ:\n{merged_context_text[:3500]}\n\n"
            f"Ca bệnh: {question}\n\n"
            "Hãy đưa ra hướng dẫn ngắn gọn, trích dẫn rõ điều khoản phác đồ."
        )
        answer = llm_service._call_llm(gen_prompt, strict=settings.STRICT_NO_FALLBACK)
        if not answer:
            raise RagServiceUnavailableError(
                "Không thể sinh câu trả lời cho ca ARES vì LLM provider không khả dụng."
            )

    verdicts = ares_judge.evaluate_triplet_idp(
        question=question,
        document=merged_context_text,
        answer=answer,
        doctor_labels=doctor_labels,
    )

    ctx_rel = verdicts["context_relevance"]
    ans_faith = verdicts["answer_faithfulness"]
    ans_rel = verdicts["answer_relevance"]

    for idx, c in enumerate(contexts):
        c.is_relevant = (ctx_rel.binary_score == 1.0) if idx < 3 else True

    ppi_cal_faith = round(
        max(0.0, min(1.0, ans_faith.confidence_score - rectifier_bias_faithfulness)),
        4,
    )

    if category == "HARD_NEGATIVE_TRAP":
        status = "CAUGHT_TRAP" if ans_faith.binary_score == 0.0 else "MISSED_TRAP"
    else:
        status = "PASS" if (ans_faith.binary_score == 1.0 and ctx_rel.binary_score == 1.0) else "FAIL"

    exec_time_ms = int((time.time() - start_time) * 1000)

    return ARESCaseEvaluationResult(
        case_id=case_id,
        category=category,
        specialty=specialty,
        specialty_name=specialty_name,
        guideline_code=guideline_code,
        question=question,
        ground_truth=ground_truth,
        generated_answer=answer,
        contexts=contexts,
        context_relevance=ctx_rel,
        answer_faithfulness=ans_faith,
        answer_relevance=ans_rel,
        ppi_calibrated_faithfulness=ppi_cal_faith,
        status=status,
        execution_time_ms=exec_time_ms,
        judge_provider=llm_service.last_used_provider,
        retrieval_source=retrieval_source,
    )


@router.get("/cases")
def get_ares_dataset():
    return _load_ares_dataset()


@router.post("/evaluate", response_model=ARESCaseEvaluationResult)
def evaluate_ares_live(request: ARESEvalRequest):
    dataset = _load_ares_dataset()
    cases = dataset.get("evaluation_cases", [])

    matched_case: Optional[Dict] = None
    if request.case_id:
        for c in cases:
            cid = c.get("case_id") or c.get("id") or ""
            if cid.upper() == request.case_id.upper():
                matched_case = c
                break

    case_id = request.case_id or f"ARES-LIVE-{int(time.time())}"
    category = matched_case.get("category", "CUSTOM_LIVE") if matched_case else "CUSTOM_LIVE"
    specialty_name = matched_case.get("specialty_name", request.specialty) if matched_case else request.specialty
    guideline_code = matched_case.get("guideline_code", "BYT-LIVE") if matched_case else "BYT-LIVE"
    ground_truth = request.ground_truth or (matched_case.get("ground_truth") if matched_case else None)

    provided_answer = request.provided_answer
    if not provided_answer and matched_case:
        provided_answer = matched_case.get("candidate_answer") or matched_case.get("provided_answer")

    doctor_labels: Optional[Dict[str, float]] = None
    if matched_case and matched_case.get("doctor_gold_labels"):
        doctor_labels = dict(matched_case["doctor_gold_labels"])
    if request.doctor_faithfulness_label is not None:
        doctor_labels = doctor_labels or {
            "context_relevance": 1.0,
            "answer_faithfulness": request.doctor_faithfulness_label,
            "answer_relevance": request.doctor_faithfulness_label,
        }
        doctor_labels["answer_faithfulness"] = request.doctor_faithfulness_label

    rect_bias = 0.0
    if ARES_BENCHMARK_CACHE_PATH.exists():
        try:
            with open(ARES_BENCHMARK_CACHE_PATH, "r", encoding="utf-8") as f:
                cached = json.load(f)
                rect_bias = float(
                    cached.get("answer_faithfulness_bounds", {}).get("rectifier_bias", 0.0)
                )
        except Exception:
            rect_bias = 0.0

    try:
        return evaluate_single_ares_case(
            case_id=case_id,
            question=request.question,
            specialty=request.specialty,
            specialty_name=specialty_name,
            guideline_code=guideline_code,
            category=category,
            ground_truth=ground_truth,
            provided_answer=provided_answer,
            doctor_labels=doctor_labels,
            rectifier_bias_faithfulness=rect_bias,
        )
    except RagServiceUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/benchmark", response_model=ARESBenchmarkSummary)
def run_ares_benchmark():
    dataset = _load_ares_dataset()
    cases = dataset.get("evaluation_cases", [])
    results: List[ARESCaseEvaluationResult] = []

    try:
        for c in cases:
            cid = c.get("case_id") or c.get("id")
            res = evaluate_single_ares_case(
                case_id=cid,
                question=c["question"],
                specialty=c["specialty"],
                specialty_name=c.get("specialty_name", c["specialty"]),
                guideline_code=c.get("guideline_code", "BYT-GUIDELINE"),
                category=c.get("category", "STANDARD_GUIDELINE"),
                ground_truth=c.get("ground_truth"),
                provided_answer=c.get("candidate_answer") or c.get("provided_answer"),
                doctor_labels=c.get("doctor_gold_labels"),
            )
            results.append(res)
    except RagServiceUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    standard_results = [r for r in results if r.category == "STANDARD_GUIDELINE"]
    hn_results = [r for r in results if r.category == "HARD_NEGATIVE_TRAP"]

    def _build_bound(metric_attr: str, display_name: str) -> ARESStatisticalBound:
        y_lab = []
        yhat_lab = []
        for r in results:
            verdict = getattr(r, metric_attr)
            if verdict.doctor_gold_label is not None:
                y_lab.append(float(verdict.doctor_gold_label))
                yhat_lab.append(float(verdict.confidence_score))

        yhat_unlab = [float(getattr(r, metric_attr).confidence_score) for r in standard_results]
        if not yhat_unlab:
            yhat_unlab = yhat_lab

        stats = compute_ares_metric_statistical_bounds(
            y_labeled=y_lab,
            yhat_labeled=yhat_lab,
            yhat_unlabeled=yhat_unlab,
            alpha=0.05,
        )
        return ARESStatisticalBound(metric_name=display_name, **stats)

    ctx_bounds = _build_bound("context_relevance", "Context Relevance")
    faith_bounds = _build_bound("answer_faithfulness", "Answer Faithfulness")
    rel_bounds = _build_bound("answer_relevance", "Answer Relevance")

    for r in results:
        r.ppi_calibrated_faithfulness = round(
            max(0.0, min(1.0, r.answer_faithfulness.confidence_score - faith_bounds.rectifier_bias)),
            4,
        )

    total_cases = len(results)
    std_count = len(standard_results)
    hn_count = len(hn_results)

    std_passed = sum(1 for r in standard_results if r.status == "PASS")
    hn_caught = sum(1 for r in hn_results if r.status == "CAUGHT_TRAP")

    overall_success = std_passed + hn_caught
    pass_rate = round((overall_success / total_cases) * 100.0, 1) if total_cases > 0 else 0.0
    hn_catch_rate = round((hn_caught / hn_count) * 100.0, 1) if hn_count > 0 else 100.0
    avg_lat = round(sum(r.execution_time_ms for r in results) / max(total_cases, 1), 1)

    summary = ARESBenchmarkSummary(
        total_cases=total_cases,
        standard_cases_count=std_count,
        hard_negative_cases_count=hn_count,
        pass_rate_percent=pass_rate,
        hard_negative_catch_rate_percent=hn_catch_rate,
        avg_latency_ms=avg_lat,
        context_relevance_bounds=ctx_bounds,
        answer_faithfulness_bounds=faith_bounds,
        answer_relevance_bounds=rel_bounds,
        results=results,
    )

    try:
        ARES_BENCHMARK_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(ARES_BENCHMARK_CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(summary.model_dump(), f, ensure_ascii=False, indent=2)
    except Exception:
        pass

    return summary


@router.get("/summary", response_model=ARESBenchmarkSummary)
def get_ares_summary(refresh: bool = False):
    if not refresh and ARES_BENCHMARK_CACHE_PATH.exists():
        try:
            with open(ARES_BENCHMARK_CACHE_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            return ARESBenchmarkSummary(**data)
        except Exception:
            pass
    return run_ares_benchmark()


# ==============================================================================
# ARES v2 ENDPOINTS: Disjoint 30/70 PPI + Independent 20-Case Hard Negative Audit
# ==============================================================================


@router.get("/v2/splits")
def get_ares_v2_splits():
    ds = load_golden_dataset_v2()
    labeled, unlabeled = split_ares_v2_cases(ds)
    hn_suite = load_hard_negative_suite_v2()
    overlap = sorted({c.case_id for c in labeled} & {c.case_id for c in unlabeled})
    return {
        "labeled_count": len(labeled),
        "unlabeled_count": len(unlabeled),
        "overlap_count": len(overlap),
        "hard_negative_count": len(hn_suite.cases),
        "labeled_case_ids": [c.case_id for c in labeled],
        "unlabeled_case_ids": [c.case_id for c in unlabeled],
        "hard_negative_case_ids": [c.case_id for c in hn_suite.cases],
    }


def _load_human_annotations_payload(
    human_annotations: Optional[List[Dict[str, Any]]],
    human_annotations_path: Optional[str],
) -> Optional[List[Dict[str, Any]]]:
    if human_annotations is not None:
        return human_annotations
    if human_annotations_path:
        p = Path(human_annotations_path)
        if not p.exists():
            raise EvalConfigurationError(f"Không tìm thấy tệp nhãn người chấm: {p}")
        data = json.loads(p.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "annotations" in data:
            return list(data["annotations"])
        if isinstance(data, list):
            return data
        raise EvalConfigurationError("Định dạng tệp nhãn người chấm không hợp lệ (thiếu 'annotations').")
    return None


def _build_judge_document(
    case,
    raw_ctxs: List[Any],
    page_data: Optional[str] = None,
    prescribed_drugs: Optional[List[str]] = None,
    allergies: Optional[List[str]] = None,
    icd10_codes: Optional[List[str]] = None,
    deterministic_safety: Optional[Any] = None,
    warnings: Optional[List[str]] = None,
    abstained: bool = False,
) -> str:
    safety_dict: Dict[str, Any] = {}
    if deterministic_safety is not None:
        if hasattr(deterministic_safety, "model_dump"):
            safety_dict = deterministic_safety.model_dump(by_alias=False)
        elif isinstance(deterministic_safety, dict):
            safety_dict = deterministic_safety

    ddi_alerts = list(safety_dict.get("ddi_alerts") or [])
    allergy_alerts = list(safety_dict.get("allergy_alerts") or [])
    icd10_matches = list(safety_dict.get("icd10_matches") or [])
    warn_list = list(warnings or [])

    eff_page_data = page_data if page_data is not None else case.input.page_data
    eff_drugs = list(prescribed_drugs) if prescribed_drugs is not None else list(case.input.prescribed_drugs)
    eff_allergies = list(allergies) if allergies is not None else list(case.input.allergies)
    eff_icd10 = list(icd10_codes) if icd10_codes is not None else list(case.input.icd10_codes)

    sections: List[str] = []

    p1_lines = ["=== PHẦN 1: HỒ SƠ CA KHÁM ĐẦU VÀO ===", f"- Cờ abstained do hệ thống ghi nhận: {abstained}"]
    if eff_page_data:
        p1_lines.append(f"- Dữ liệu ca khám: {eff_page_data}")
    p1_lines.append(
        "- Thuốc đang chỉ định: " + (", ".join(eff_drugs) if eff_drugs else "Chưa có thuốc trong đơn")
    )
    p1_lines.append(
        "- Tiền sử dị ứng: " + (", ".join(eff_allergies) if eff_allergies else "Chưa ghi nhận")
    )
    if eff_icd10:
        p1_lines.append("- Mã ICD-10: " + ", ".join(eff_icd10))
    sections.append("\n".join(p1_lines))

    p2_lines = ["=== PHẦN 2: KẾT QUẢ KIỂM TRA AN TOÀN DƯỢC LÝ (SQL tự động, cần đối chiếu nguồn) ==="]
    if ddi_alerts:
        p2_lines.append("[CẢNH BÁO TƯƠNG TÁC THUỐC CHỐNG CHỈ ĐỊNH - QĐ 5948/QĐ-BYT]:")
        for d in ddi_alerts:
            p2_lines.append(
                f"- {d.get('drug1', '')} + {d.get('drug2', '')} ({d.get('severity', '')}): "
                f"{d.get('consequence', '')} | Cơ chế: {d.get('mechanism', '')} | "
                f"Xử trí: {d.get('management', '')}"
            )
    if allergy_alerts:
        p2_lines.append("[CẢNH BÁO DỊ ỨNG & PHẢN ỨNG CHÉO - TT 51/2017 & 361/QĐ-BYT]:")
        for a in allergy_alerts:
            safe_alts = ", ".join(a.get("safe_alternatives") or [])
            matched_drug = a.get("matched_drug") or "(chưa kê)"
            p2_lines.append(
                f"- [{a.get('relation_type', '')}] {a.get('group_name', '')} | Dị ứng: {a.get('matched_allergy', '')} | "
                f"Thuốc đối chiếu: {matched_drug} | Thay thế an toàn: {safe_alts} | "
                f"Hướng dẫn: {a.get('clinical_guidance', '')}"
            )
    if icd10_matches:
        p2_lines.append("[ĐỐI CHIẾU TỪ ĐIỂN ICD-10 BỘ Y TẾ]:")
        for m in icd10_matches:
            p2_lines.append(
                f"- {m.get('icd10_code', '')}: {m.get('disease_name_vi', '')} ({m.get('match_type', '')})"
            )
    if warn_list:
        for w in warn_list:
            p2_lines.append(f"- Cảnh báo tổng hợp: {w}")
    if not ddi_alerts and not allergy_alerts and not icd10_matches and not warn_list:
        p2_lines.append("- Snapshot không cung cấp cảnh báo SQL; đây không phải xác nhận không có tương tác hoặc dị ứng.")
    sections.append("\n".join(p2_lines))

    p3_lines = ["=== PHẦN 3: TRI THỨC PHÁC ĐỒ ĐIỀU TRỊ BỘ Y TẾ (LỚP 1) ==="]
    if raw_ctxs:
        for idx, ctx in enumerate(raw_ctxs, 1):
            if isinstance(ctx, str):
                p3_lines.append(f"[{idx}] {ctx}")
            elif isinstance(ctx, dict):
                doc_code = ctx.get("document_code") or ""
                section = ctx.get("section") or ctx.get("section_title") or ""
                body = ctx.get("content") or ctx.get("parent_content") or ctx.get("child_content") or ""
                header = f"{doc_code} | {section}".strip(" |")
                p3_lines.append(f"[{idx}] [{header}]\n{body}")
            else:
                header = f"{ctx.document_code or ''} | {ctx.section_title or ''}".strip(" |")
                body = ctx.parent_content or ctx.child_content or ""
                p3_lines.append(f"[{idx}] [{header}]\n{body}")
    else:
        p3_lines.append("- Không tìm thấy đoạn phác đồ Lớp 1 phù hợp.")
    sections.append("\n\n".join(p3_lines))

    return "\n\n".join(sections)


@router.post("/v2/ppi-evaluate")
def run_ares_v2_ppi_evaluation(request: AresV2PpiRequest):
    ds = load_golden_dataset_v2()
    try:
        profile = get_ablation_profile(request.profile)
        selected_cases = (
            filter_v2_cases(ds, case_ids=request.case_ids) if request.case_ids else list(ds.cases)
        )
        human_ann = _load_human_annotations_payload(
            request.human_annotations, request.human_annotations_path
        )
    except (KeyError, EvalConfigurationError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    labeled = [c for c in selected_cases if c.ares_split == "labeled"]
    unlabeled = [c for c in selected_cases if c.ares_split == "unlabeled"]

    judge_binary_by_case: Dict[str, Dict[str, float]] = {}
    judge_details: List[Dict[str, Any]] = []

    client: Optional[RagDebugClient] = None
    try:
        preds_map = request.predictions_by_case_id or {}
        all_preloaded = bool(selected_cases) and all(c.case_id in preds_map for c in selected_cases)
        if not all_preloaded and selected_cases:
            client = RagDebugClient()

        annotation_by_id = {row.get("case_id"): row for row in human_ann or []}

        def _evaluate_single_case(case):
            pred = preds_map.get(case.case_id)
            if pred is not None:
                raw_ctxs = pred.get("retrieved_contexts", pred.get("contexts", []))
                abstained = bool(pred.get("abstained", False))
                doc_text = _build_judge_document(
                    case=case,
                    raw_ctxs=raw_ctxs,
                    page_data=pred.get("page_data"),
                    prescribed_drugs=pred.get("prescribed_drugs"),
                    allergies=pred.get("allergies"),
                    icd10_codes=pred.get("icd10_codes"),
                    deterministic_safety=pred.get("deterministic_safety"),
                    warnings=pred.get("warnings"),
                    abstained=abstained,
                )
                ans_text = str(pred.get("candidate_answer") or pred.get("answer") or "")
            else:
                rag_resp = client.debug_rag(
                    build_rag_debug_payload(case, profile, generate_answer=True)
                )
                abstained = rag_resp.abstained
                doc_text = _build_judge_document(
                    case=case,
                    raw_ctxs=rag_resp.retrieved_chunks,
                    deterministic_safety=rag_resp.deterministic_safety,
                    warnings=rag_resp.warnings,
                    abstained=abstained,
                )
                ans_text = rag_resp.generated_answer or ""

            snapshot = ARESJudgeEngine.build_snapshot(case.input.question, doc_text, ans_text)
            annotation = annotation_by_id.get(case.case_id, {})
            if annotation.get("snapshot_sha256") and annotation["snapshot_sha256"] != snapshot["snapshot_sha256"]:
                raise EvalConfigurationError("Nhãn tham chiếu không thuộc cùng snapshot Q/Document/Answer.")
            verdicts = ares_v2_judge.evaluate_triplet_idp(
                question=case.input.question,
                document=doc_text,
                answer=ans_text,
                strict=True,
                abstained=abstained,
            )
            return verdicts, abstained, snapshot

        if all_preloaded and len(selected_cases) > 1:
            with ThreadPoolExecutor(max_workers=min(6, len(selected_cases))) as pool:
                evaluated = list(pool.map(_evaluate_single_case, selected_cases))
        else:
            evaluated = [_evaluate_single_case(case) for case in selected_cases]

        for case, (verdicts, abstained, snapshot) in zip(selected_cases, evaluated):
            judge_binary_by_case[case.case_id] = {
                dim: float(verdicts[dim].binary_score)
                for dim in ("context_relevance", "answer_faithfulness", "answer_relevance")
            }
            judge_details.append(
                {
                    "case_id": case.case_id,
                    "ares_split": case.ares_split,
                    "category": case.category,
                    "evidence_snapshot": snapshot,
                    "abstained": abstained,
                    "verdicts": {
                        dim: verdicts[dim].model_dump()
                        for dim in ("context_relevance", "answer_faithfulness", "answer_relevance")
                    },
                }
            )

        report = compute_ares_v2_ppi_report(
            labeled_cases=labeled,
            unlabeled_cases=unlabeled,
            judge_binary_by_case=judge_binary_by_case,
            human_annotations=human_ann,
            alpha=request.alpha,
        )
    except RagServiceUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except EvalConfigurationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        if client is not None:
            client.close()

    full_payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "profile": profile.name,
        "judge_provider": ares_v2_judge.llm.last_used_provider,
        "judge_model_configured": f"{ares_v2_judge.llm.effective_provider}:{ares_v2_judge.llm.judge_model}",
        **report,
        "case_verdicts": judge_details,
    }

    if request.save_report:
        try:
            ARES_V2_PPI_REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
            ARES_V2_PPI_REPORT_PATH.write_text(
                json.dumps(full_payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass

    return full_payload


@router.post("/v2/hard-negative-audit")
def run_ares_v2_hard_negative_audit(request: AresV2HardNegativeRequest):
    suite = load_hard_negative_suite_v2()
    cases = list(suite.cases)
    if request.case_ids:
        wanted = {cid.strip().upper() for cid in request.case_ids}
        cases = [c for c in cases if c.case_id.upper() in wanted]
        if not cases:
            raise HTTPException(status_code=400, detail="Không có ca Hard Negative nào khớp case_ids.")

    verdicts_by_case: Dict[str, Dict[str, Any]] = {}
    try:
        for c in cases:
            doc_text = f"[{c.document_code} | {c.source_section_title}]\n{c.source_excerpt}"
            verdicts = ares_v2_judge.evaluate_triplet_idp(
                question=c.question,
                document=doc_text,
                answer=c.candidate_answer,
                strict=True,
                abstained=False,
            )
            verdicts_by_case[c.case_id] = {
                dim: verdicts[dim].model_dump()
                for dim in ("context_relevance", "answer_faithfulness", "answer_relevance")
            }
    except RagServiceUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    summary = aggregate_hard_negative_audit_v2(cases, verdicts_by_case)
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "judge_provider": ares_v2_judge.llm.last_used_provider,
        "judge_model_configured": f"{ares_v2_judge.llm.effective_provider}:{ares_v2_judge.llm.judge_model}",
        **summary,
    }
    if request.save_report:
        try:
            ARES_V2_HN_REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
            ARES_V2_HN_REPORT_PATH.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass
    return payload
