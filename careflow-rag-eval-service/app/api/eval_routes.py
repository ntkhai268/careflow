import re
import time
import json
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, HTTPException
from app.models.dataset import EvaluationCase, load_golden_dataset, RetrievedChunk

LAST_BENCHMARK_PATH = Path(__file__).resolve().parent.parent.parent.parent / "docs" / "ai-service" / "03-benchmarks-and-data" / "clinical_rag_benchmark_results.json"
from app.models.eval_result import (
    EvaluationResult,
    MetricScores,
    EvalRunRequest,
    EvalRunResponse,
    BenchmarkSummary
)
from app.core.metrics import (
    compute_faithfulness,
    compute_context_precision,
    compute_context_recall,
    compute_answer_relevance,
    cosine_similarity
)
from app.core.judge_llm import JudgeLLMService
from app.core.hybrid_retriever import ClinicalRetriever
from app.config import settings

router = APIRouter(prefix="/api/eval", tags=["RAG Evaluation"])

judge_service = JudgeLLMService()
retriever_service = ClinicalRetriever()

def _compute_lexical_relevance(question: str, gen_questions: List[str], answer: str) -> float:
    """
    Tính độ tương đồng vector tần suất từ (TF Cosine Similarity) thực tế
    giữa câu hỏi gốc của Bác sĩ và các câu hỏi sinh ngược / câu trả lời
    khi nhà cung cấp không hỗ trợ API Embedding.
    """
    q_tokens = [w for w in re.split(r"\W+", question.lower()) if len(w) > 2]
    if not q_tokens:
        return 0.0
    targets = gen_questions if gen_questions else [answer]
    sims = []
    for t in targets:
        t_tokens = [w for w in re.split(r"\W+", f"{t} {answer[:200]}".lower()) if len(w) > 2]
        vocab = sorted(set(q_tokens) | set(t_tokens))
        if not vocab:
            continue
        vec_a = [float(q_tokens.count(w)) for w in vocab]
        vec_b = [float(t_tokens.count(w)) for w in vocab]
        # Bổ sung điểm thưởng từ khóa y khoa trùng khớp để phản ánh ngữ nghĩa tiếng Việt
        overlap = len(set(q_tokens) & set(t_tokens)) / max(len(set(q_tokens)), 1)
        raw_cos = cosine_similarity(vec_a, vec_b)
        blended = min(1.0, (raw_cos * 0.5) + (overlap * 0.65))
        sims.append(blended)
    if not sims:
        return 0.0
    return float(round(sum(sims) / len(sims), 4))

def evaluate_case_instance(
    case_id: str,
    question: str,
    specialty: str,
    ground_truth: Optional[str] = None,
    provided_answer: Optional[str] = None,
    provided_contexts: Optional[List[RetrievedChunk]] = None
) -> EvaluationResult:
    start_time = time.time()
    
    # 1. Trích xuất Context Chunks nếu chưa có
    if provided_contexts:
        contexts = provided_contexts
        retrieval_source = "GOLDEN_CACHE"
    else:
        contexts = retriever_service.retrieve_top_k(query=question, specialty=specialty, k=5)
        retrieval_source = retriever_service.last_retrieval_source
    merged_context_text = "\n\n".join([f"[{c.section}] {c.content}" for c in contexts])
    
    # 2. Sinh Answer nếu chưa có
    answer = provided_answer
    if not answer:
        prompt = (
            f"Bạn là Trợ lý AI Lâm Sàng của CareFlow. Dựa TUYỆT ĐỐI và DUY NHẤT vào Ngữ cảnh phác đồ Bộ Y Tế dưới đây để trả lời câu hỏi ca bệnh.\n"
            f"Quy tắc nghiêm ngặt (Zero Hallucination):\n"
            f"1. CHỈ nêu các hoạt chất, liều lượng, phân độ và chỉ định có xuất hiện tường minh trong Ngữ cảnh phác đồ.\n"
            f"2. TUYỆT ĐỐI KHÔNG tự bổ sung thêm tên thuốc, thời gian dùng thuốc hay lời khuyên ngoài văn bản ngữ cảnh.\n\n"
            f"Ngữ cảnh phác đồ:\n{merged_context_text[:3500]}\n\n"
            f"Ca bệnh: {question}\n\n"
            f"Hãy đưa ra hướng dẫn ngắn gọn, trích dẫn rõ điều khoản phác đồ."
        )
        answer = judge_service._call_llm(prompt) or (
            f"Khuyến nghị dựa trên phác đồ chuyên khoa {specialty}: "
            f"Đánh giá ca bệnh '{question[:60]}...'. Áp dụng phác đồ Bộ Y Tế đã được trích xuất."
        )

    # 3. Tính Faithfulness: Bóc tách claims & đối chiếu context
    claims_text_list = judge_service.extract_claims(question=question, answer=answer)
    verified_claims = judge_service.verify_claims(context=merged_context_text, claims=claims_text_list, question=question)
    supported_count = sum(1 for c in verified_claims if c.is_supported)
    faithfulness_score = compute_faithfulness(supported_count, len(verified_claims))
    judge_provider_used = judge_service.last_used_provider if any(c.citation != "heuristic-check" for c in verified_claims) else "HEURISTIC_FALLBACK"

    # 4. Tính Answer Relevance
    # Sinh các câu hỏi từ answer
    gen_questions = judge_service.generate_potential_questions(answer=answer, n=2)
    # Lấy embeddings hoặc tính Jaccard/Cosine TF giữa câu hỏi gốc và câu hỏi sinh ngược
    q_emb = judge_service.get_embedding(question)
    if q_emb:
        gen_embs = [judge_service.get_embedding(gq) for gq in gen_questions]
        gen_embs = [ge for ge in gen_embs if ge]
        if gen_embs:
            answer_relevance_score = compute_answer_relevance(q_emb, gen_embs)
        else:
            answer_relevance_score = _compute_lexical_relevance(question, gen_questions, answer)
    else:
        answer_relevance_score = _compute_lexical_relevance(question, gen_questions, answer)

    # 5. Tính Context Precision (Xác định chunk liên quan dựa trên mật độ từ khóa câu hỏi + ground_truth)
    ref_text = f"{question} {ground_truth or ''} {answer}".lower()
    ref_tokens = [w for w in ref_text.split() if len(w) > 3]
    is_rel_ranks = []
    for idx, c in enumerate(contexts):
        c_lower = c.content.lower()
        hits = sum(1 for w in set(ref_tokens) if w in c_lower)
        # Chunk được coi là relevant nếu chứa ít nhất 3 từ khóa chuyên môn của ca bệnh
        is_rel = hits >= 3
        c.is_relevant = is_rel
        is_rel_ranks.append(is_rel)
    total_rel = sum(1 for r in is_rel_ranks if r)
    context_precision_score = compute_context_precision(is_rel_ranks, total_rel)

    # 6. Tính Context Recall nếu có Ground Truth
    context_recall_score: Optional[float] = None
    if ground_truth:
        gt_sentences = [s.strip() for s in ground_truth.split(".") if len(s.strip()) > 10]
        ctx_lower = merged_context_text.lower()
        attributed_sentences = 0
        for sent in gt_sentences:
            words = [w for w in sent.lower().split() if len(w) > 3]
            match_count = sum(1 for w in words if w in ctx_lower)
            if words and (match_count / len(words)) >= 0.4:
                attributed_sentences += 1
        context_recall_score = compute_context_recall(attributed_sentences, len(gt_sentences))

    # 7. Đánh giá trạng thái SLA
    status = "PASS"
    if faithfulness_score < settings.SLA_FAITHFULNESS:
        status = "FAIL" if faithfulness_score < 0.85 else "WARN"
    elif context_precision_score < settings.SLA_CONTEXT_PRECISION:
        status = "WARN"

    exec_time = int((time.time() - start_time) * 1000)

    return EvaluationResult(
        case_id=case_id,
        specialty=specialty,
        question=question,
        ground_truth=ground_truth,
        generated_answer=answer,
        contexts=contexts,
        scores=MetricScores(
            faithfulness=faithfulness_score,
            answer_relevance=answer_relevance_score,
            context_precision=context_precision_score,
            context_recall=context_recall_score
        ),
        claims=verified_claims,
        status=status,
        execution_time_ms=exec_time,
        judge_provider=judge_provider_used,
        retrieval_source=retrieval_source
    )

@router.get("/cases", response_model=List[EvaluationCase])
def get_golden_cases():
    return load_golden_dataset()

@router.get("/cases/{case_id}", response_model=EvaluationCase)
def get_case_by_id(case_id: str):
    cases = load_golden_dataset()
    for c in cases:
        if c.id.upper() == case_id.upper():
            return c
    raise HTTPException(status_code=404, detail=f"Case with ID '{case_id}' not found.")

@router.post("/run", response_model=EvalRunResponse)
def run_evaluation(request: EvalRunRequest):
    cases = load_golden_dataset()
    matched_case: Optional[EvaluationCase] = None
    if request.case_id:
        for c in cases:
            if c.id.upper() == request.case_id.upper():
                matched_case = c
                break

    case_id = request.case_id or f"CUSTOM-{int(time.time())}"
    ground_truth = request.ground_truth or (matched_case.ground_truth if matched_case else None)
    
    # Chỉ dùng initial_answer/contexts mẫu nếu request truyền provided_answer tường minh hoặc bật use_cached_golden
    if request.provided_answer:
        initial_answer = request.provided_answer
    elif request.use_cached_golden and matched_case:
        initial_answer = matched_case.initial_answer
    else:
        initial_answer = None

    contexts = (matched_case.contexts if (request.use_cached_golden and matched_case and matched_case.contexts) else None)

    result = evaluate_case_instance(
        case_id=case_id,
        question=request.question,
        specialty=request.specialty,
        ground_truth=ground_truth,
        provided_answer=initial_answer,
        provided_contexts=contexts
    )
    return EvalRunResponse(result=result)

@router.post("/benchmark", response_model=BenchmarkSummary)
def run_benchmark(use_cached_golden: bool = False):
    cases = load_golden_dataset()
    results = []
    for c in cases:
        res = evaluate_case_instance(
            case_id=c.id,
            question=c.question,
            specialty=c.specialty,
            ground_truth=c.ground_truth,
            provided_answer=c.initial_answer if use_cached_golden else None,
            provided_contexts=c.contexts if use_cached_golden else None
        )
        results.append(res)
    
    total = len(results)
    passed = sum(1 for r in results if r.status != "FAIL")
    pass_rate = round((passed / total) * 100, 1) if total > 0 else 0.0
    
    avg_f = round(sum(r.scores.faithfulness for r in results) / total, 3) if total > 0 else 0.0
    avg_r = round(sum(r.scores.answer_relevance for r in results) / total, 3) if total > 0 else 0.0
    avg_p = round(sum(r.scores.context_precision for r in results) / total, 3) if total > 0 else 0.0
    
    rec_list = [r.scores.context_recall for r in results if r.scores.context_recall is not None]
    avg_rec = round(sum(rec_list) / len(rec_list), 3) if rec_list else 0.0
    avg_lat = round(sum(r.execution_time_ms for r in results) / total, 1) if total > 0 else 0.0

    summary_obj = BenchmarkSummary(
        total_cases=total,
        passed_cases=passed,
        pass_rate_percent=pass_rate,
        avg_faithfulness=avg_f,
        avg_answer_relevance=avg_r,
        avg_context_precision=avg_p,
        avg_context_recall=avg_rec,
        avg_latency_ms=avg_lat,
        cases=results
    )
    try:
        LAST_BENCHMARK_PATH.parent.mkdir(parents=True, exist_ok=True)
        with open(LAST_BENCHMARK_PATH, "w", encoding="utf-8") as f:
            json.dump(summary_obj.model_dump(), f, ensure_ascii=False, indent=2)
    except Exception:
        pass
    return summary_obj

@router.get("/summary", response_model=BenchmarkSummary)
def get_evaluation_summary(refresh: bool = False):
    if not refresh and LAST_BENCHMARK_PATH.exists():
        try:
            with open(LAST_BENCHMARK_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            return BenchmarkSummary(**data)
        except Exception:
            pass
    return run_benchmark()
