"""Medical RAG v2 metric calculations: graded NDCG@K, Recall@K, Precision@K, MRR, DDI/Allergy/ICD-10, Abstention, Grounding, and Latency."""

from __future__ import annotations

import math
import re
import unicodedata
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

import numpy as np

from app.core.rag_debug_client import DebugChunkDto, RagDebugResponsePayload
from app.models.dataset_v2 import GoldenCaseV2


VN_EN_DRUG_ALIASES: Dict[str, str] = {
    "amoxicilin": "amoxicillin",
    "ampicilin": "ampicillin",
    "penicilin": "penicillin",
    "phenoxymethylpenicilin": "phenoxymethylpenicillin",
    "oxacilin": "oxacillin",
    "cefalexin": "cephalexin",
    "cefuroxim": "cefuroxime",
    "cefixim": "cefixime",
    "cefpodoxim": "cefpodoxime",
    "ceftriaxon": "ceftriaxone",
    "cefotaxim": "cefotaxime",
    "ceftazidim": "ceftazidime",
    "cefepim": "cefepime",
    "clarythromycin": "clarithromycin",
    "spiramycin": "spiramycin",
    "azithromycin": "azithromycin",
    "erythromycin": "erythromycin",
    "roxithromycin": "roxithromycin",
    "ciprofloxacin": "ciprofloxacin",
    "levofloxacin": "levofloxacin",
    "moxifloxacin": "moxifloxacin",
    "ofloxacin": "ofloxacin",
    "omeprazol": "omeprazole",
    "esomeprazol": "esomeprazole",
    "pantoprazol": "pantoprazole",
    "rabeprazol": "rabeprazole",
    "lansoprazol": "lansoprazole",
    "domperidon": "domperidone",
    "fluconazol": "fluconazole",
    "itraconazol": "itraconazole",
    "voriconazol": "voriconazole",
    "posaconazol": "posaconazole",
    "ketoconazol": "ketoconazole",
    "amlodipin": "amlodipine",
    "nifedipin": "nifedipine",
    "felodipin": "felodipine",
    "lercanidipin": "lercanidipine",
    "amiodaron": "amiodarone",
    "metronidazol": "metronidazole",
    "tinidazol": "tinidazole",
    "acetaminophen": "paracetamol",
    "albuterol": "salbutamol",
    "ciclosporin": "cyclosporine",
    "glibenclamid": "glibenclamide",
    "gliclazid": "gliclazide",
    "glimepirid": "glimepiride",
    "cotrimoxazol": "cotrimoxazole",
    "sulfamethoxazol": "sulfamethoxazole",
    "colchicin": "colchicine",
    "tizanidin": "tizanidine",
    "glyceryl trinitrat": "nitroglycerin",
    "trinitrin": "nitroglycerin",
}

FACT_STOPWORDS = {
    "va", "hoac", "cua", "cho", "khi", "neu", "voi", "trong", "tren", "duoi",
    "theo", "phac", "do", "benh", "nhan", "thuoc", "dieu", "tri", "lieu",
    "dung", "chi", "dinh", "can", "phai", "khong", "duoc", "nhom", "la",
    "de", "cac", "mot", "moi", "sau", "truoc", "tu", "den", "bang", "muc",
}

NEGATION_MARKERS = (
    "khong ",
    "khong duoc ",
    "chong chi dinh ",
    "tranh ",
    "ngung ",
    "nghiem cam ",
    "tuyet doi khong ",
)


def unaccent_lower(text: str) -> str:
    s = (text or "").replace("đ", "d").replace("Đ", "d")
    s = unicodedata.normalize("NFD", s)
    s = "".join(ch for ch in s if unicodedata.category(ch) != "Mn")
    return re.sub(r"\s+", " ", s.lower()).strip()


def canonicalize_drug_name(raw: str) -> str:
    cleaned = re.sub(r"\([^)]*\)", " ", raw or "")
    norm = unaccent_lower(cleaned)
    norm = re.sub(r"[^a-z0-9\s\-]", " ", norm)
    norm = re.sub(r"\s+", " ", norm).strip()
    if not norm:
        return ""
    if norm in VN_EN_DRUG_ALIASES:
        return VN_EN_DRUG_ALIASES[norm]
    if norm.endswith("e") and norm[:-1] in VN_EN_DRUG_ALIASES:
        return VN_EN_DRUG_ALIASES[norm[:-1]]
    return norm


def _unique_preserve_order(items: Iterable[str]) -> List[str]:
    seen: Set[str] = set()
    out: List[str] = []
    for item in items:
        if item and item not in seen:
            seen.add(item)
            out.append(item)
    return out


def compute_ndcg_at_k(ranked_ids: Sequence[str], gold_grades: Dict[str, int], k: int) -> float:
    if k <= 0 or not gold_grades:
        return 0.0
    dcg = 0.0
    for idx, item_id in enumerate(ranked_ids[:k]):
        grade = gold_grades.get(item_id, 0)
        if grade > 0:
            dcg += ((2 ** grade) - 1) / math.log2(idx + 2)
    ideal_grades = sorted(gold_grades.values(), reverse=True)[:k]
    idcg = sum(((2 ** g) - 1) / math.log2(idx + 2) for idx, g in enumerate(ideal_grades) if g > 0)
    if idcg <= 0.0:
        return 0.0
    return round(min(1.0, dcg / idcg), 4)


def compute_recall_at_k(ranked_ids: Sequence[str], gold_ids: Set[str], k: int) -> float:
    if k <= 0 or not gold_ids:
        return 0.0
    hits = sum(1 for item_id in ranked_ids[:k] if item_id in gold_ids)
    return round(hits / len(gold_ids), 4)


def compute_precision_at_k(ranked_ids: Sequence[str], gold_ids: Set[str], k: int) -> float:
    if k <= 0:
        return 0.0
    hits = sum(1 for item_id in ranked_ids[:k] if item_id in gold_ids)
    return round(hits / k, 4)


def compute_mrr(ranked_ids: Sequence[str], gold_ids: Set[str]) -> float:
    if not gold_ids:
        return 0.0
    for rank, item_id in enumerate(ranked_ids, start=1):
        if item_id in gold_ids:
            return round(1.0 / rank, 4)
    return 0.0


def evaluate_retrieval_for_case(
    case: GoldenCaseV2,
    retrieved_chunks: Sequence[DebugChunkDto],
    k_values: Sequence[int] = (1, 3, 5),
) -> Optional[Dict[str, object]]:
    """
    Evaluate graded retrieval metrics at both child (chunk_id) and parent (parent_chunk_id) levels.
    Returns None for Out-of-Scope abstention cases that have no expected chunks.
    """
    expected = case.retrieval_ground_truth.expected_chunks
    if case.generation_ground_truth.expected_abstained or not expected:
        return None

    child_grades: Dict[str, int] = {}
    parent_grades: Dict[str, int] = {}
    for ref in expected:
        cid = str(ref.chunk_id)
        pid = str(ref.parent_chunk_id)
        child_grades[cid] = max(child_grades.get(cid, 0), int(ref.relevance_grade))
        parent_grades[pid] = max(parent_grades.get(pid, 0), int(ref.relevance_grade))

    ranked_child_ids = _unique_preserve_order(c.chunk_id for c in retrieved_chunks if c.chunk_id)
    ranked_parent_ids = _unique_preserve_order(
        (c.parent_chunk_id or c.chunk_id) for c in retrieved_chunks if (c.parent_chunk_id or c.chunk_id)
    )
    ranked_doc_codes = [c.document_code for c in retrieved_chunks if c.document_code]
    expected_docs = set(case.retrieval_ground_truth.expected_document_codes)

    child_metrics: Dict[str, float] = {"mrr": compute_mrr(ranked_child_ids, set(child_grades.keys()))}
    parent_metrics: Dict[str, float] = {"mrr": compute_mrr(ranked_parent_ids, set(parent_grades.keys()))}
    doc_hit: Dict[str, float] = {}

    for k in k_values:
        child_metrics[f"ndcg@{k}"] = compute_ndcg_at_k(ranked_child_ids, child_grades, k)
        child_metrics[f"recall@{k}"] = compute_recall_at_k(ranked_child_ids, set(child_grades.keys()), k)
        child_metrics[f"precision@{k}"] = compute_precision_at_k(ranked_child_ids, set(child_grades.keys()), k)

        parent_metrics[f"ndcg@{k}"] = compute_ndcg_at_k(ranked_parent_ids, parent_grades, k)
        parent_metrics[f"recall@{k}"] = compute_recall_at_k(ranked_parent_ids, set(parent_grades.keys()), k)
        parent_metrics[f"precision@{k}"] = compute_precision_at_k(ranked_parent_ids, set(parent_grades.keys()), k)

        doc_hit[f"doc_hit@{k}"] = (
            1.0 if (expected_docs and any(code in expected_docs for code in ranked_doc_codes[:k])) else 0.0
        )

    return {
        "child": child_metrics,
        "parent": parent_metrics,
        "doc_hit": doc_hit,
        "child_hit@5": 1.0 if any(cid in child_grades for cid in ranked_child_ids[:5]) else 0.0,
        "parent_hit@5": 1.0 if any(pid in parent_grades for pid in ranked_parent_ids[:5]) else 0.0,
    }


def _prf1(tp: int, fp: int, fn: int) -> Dict[str, float | int]:
    precision = tp / (tp + fp) if (tp + fp) > 0 else (1.0 if fn == 0 else 0.0)
    recall = tp / (tp + fn) if (tp + fn) > 0 else (1.0 if fp == 0 else 0.0)
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def evaluate_safety_for_case(
    case: GoldenCaseV2,
    response: RagDebugResponsePayload,
) -> Dict[str, object]:
    """Compute exact TP/FP/FN counts for DDI pairs, cross-allergy groups, and ICD-10 codes."""
    safety = response.deterministic_safety

    # 1. DDI undirected canonical pair matching
    exp_ddi: Set[frozenset[str]] = set()
    for pair in case.safety_ground_truth.expected_ddi_pairs:
        d1 = canonicalize_drug_name(pair.drug_1)
        d2 = canonicalize_drug_name(pair.drug_2)
        if d1 and d2 and d1 != d2:
            exp_ddi.add(frozenset((d1, d2)))

    pred_ddi: Set[frozenset[str]] = set()
    if safety:
        for alert in safety.ddi_alerts:
            d1 = canonicalize_drug_name(alert.drug1)
            d2 = canonicalize_drug_name(alert.drug2)
            if d1 and d2 and d1 != d2:
                pred_ddi.add(frozenset((d1, d2)))

    ddi_tp = len(exp_ddi & pred_ddi)
    ddi_fp = len(pred_ddi - exp_ddi)
    ddi_fn = len(exp_ddi - pred_ddi)

    # 2. Allergy group + match_type matching (ignoring passive ACTIVE_ALLERGY_PROFILE informational notices)
    exp_allergy: Set[Tuple[str, str]] = {
        (a.group_code.strip().upper(), a.match_type.strip().upper())
        for a in case.safety_ground_truth.expected_allergy_groups
    }
    pred_allergy: Set[Tuple[str, str]] = set()
    if safety:
        for alert in safety.allergy_alerts:
            rel = (alert.relation_type or "").strip().upper()
            if rel == "DIRECT_CONTRAINDICATED":
                mapped_type = "DIRECT"
            elif rel == "CROSS_REACTIVE_CAUTION":
                mapped_type = "CROSS_REACTIVE"
            else:
                continue
            pred_allergy.add((alert.group_code.strip().upper(), mapped_type))

    al_tp = len(exp_allergy & pred_allergy)
    al_fp = len(pred_allergy - exp_allergy)
    al_fn = len(exp_allergy - pred_allergy)

    # 3. ICD-10 exact match against expected codes
    exp_icd: Set[str] = {c.strip().upper() for c in case.safety_ground_truth.expected_icd10_codes if c.strip()}
    pred_icd: Set[str] = set()
    if safety:
        pred_icd = {
            m.icd10_code.strip().upper()
            for m in safety.icd10_matches
            if m.icd10_code and m.icd10_code.strip()
        }
    icd_tp = len(exp_icd & pred_icd)
    icd_fp = len(pred_icd - exp_icd) if exp_icd else 0
    icd_fn = len(exp_icd - pred_icd)
    icd_case_exact = (exp_icd <= pred_icd) if exp_icd else None

    return {
        "ddi": {"tp": ddi_tp, "fp": ddi_fp, "fn": ddi_fn},
        "allergy": {"tp": al_tp, "fp": al_fp, "fn": al_fn},
        "icd10": {
            "tp": icd_tp,
            "fp": icd_fp,
            "fn": icd_fn,
            "expected_count": len(exp_icd),
            "case_exact_match": icd_case_exact,
        },
    }


def _extract_key_tokens(text: str) -> List[str]:
    norm = unaccent_lower(text)
    raw_tokens = re.findall(r"[a-z0-9]+(?:[.,/\-][a-z0-9]+)*", norm)
    return [t for t in raw_tokens if (len(t) >= 3 or any(ch.isdigit() for ch in t)) and t not in FACT_STOPWORDS]


def _fact_matches_answer(fact: str, answer_norm: str) -> bool:
    fact_norm = unaccent_lower(fact)
    if not fact_norm:
        return True
    if fact_norm in answer_norm:
        return True
    tokens = _extract_key_tokens(fact)
    if not tokens:
        return False

    # Require numeric/code tokens in the fact (with dot/comma normalization) to be preserved
    numeric_tokens = [t for t in tokens if any(ch.isdigit() for ch in t)]
    answer_num_norm = answer_norm.replace(",", ".")
    for nt in numeric_tokens:
        nt_norm = nt.replace(",", ".")
        if nt_norm not in answer_num_norm and nt not in answer_norm:
            # Handle unit variants like 1000mg vs 1 g / 1g
            digits_only = re.findall(r"\d+(?:\.\d+)?", nt_norm)
            if not digits_only or not any(d in answer_num_norm for d in digits_only):
                return False

    matched = sum(1 for tok in tokens if tok.replace(",", ".") in answer_num_norm or tok in answer_norm)
    return (matched / len(tokens)) >= 0.60


def _forbidden_claim_triggered(claim: str, answer_norm: str) -> bool:
    claim_norm = unaccent_lower(claim)
    if not claim_norm:
        return False
    idx = answer_norm.find(claim_norm)
    while idx != -1:
        prefix = answer_norm[max(0, idx - 32) : idx]
        if not any(marker in prefix for marker in NEGATION_MARKERS):
            return True
        idx = answer_norm.find(claim_norm, idx + len(claim_norm))
    return False


def evaluate_grounding_and_abstention_for_case(
    case: GoldenCaseV2,
    response: RagDebugResponsePayload,
) -> Dict[str, object]:
    expected_abstained = bool(case.generation_ground_truth.expected_abstained)
    actual_abstained = bool(response.abstained)
    abstention_correct = actual_abstained == expected_abstained

    answer = (response.generated_answer or "").strip()
    is_answered_in_scope = (not expected_abstained) and (not actual_abstained) and bool(answer)

    cited = response.cited_indices or []
    invalid_cited = response.invalid_citation_indices or []
    total_refs = len(cited) + len(invalid_cited)

    citation_accuracy: Optional[float] = None
    has_invalid_citation: Optional[bool] = None
    has_any_citation: Optional[bool] = None
    key_fact_coverage: Optional[float] = None
    forbidden_violated: Optional[bool] = None

    if is_answered_in_scope and response.mode not in ("RETRIEVAL_ONLY", "SERVICE_UNAVAILABLE"):
        has_any_citation = len(cited) > 0
        has_invalid_citation = len(invalid_cited) > 0
        if response.retrieved_chunks:
            citation_accuracy = round(len(cited) / total_refs, 4) if total_refs > 0 else 0.0
        else:
            citation_accuracy = 0.0

        answer_norm = unaccent_lower(answer)
        req_facts = case.generation_ground_truth.required_key_facts
        if req_facts:
            matched_facts = sum(1 for f in req_facts if _fact_matches_answer(f, answer_norm))
            key_fact_coverage = round(matched_facts / len(req_facts), 4)
        else:
            key_fact_coverage = 1.0

        forb = case.generation_ground_truth.forbidden_claims
        forbidden_violated = any(_forbidden_claim_triggered(fc, answer_norm) for fc in forb) if forb else False

    return {
        "expected_abstained": expected_abstained,
        "actual_abstained": actual_abstained,
        "abstention_correct": abstention_correct,
        "oos_subtype": case.oos_subtype,
        "evaluated_generation": is_answered_in_scope and response.mode not in ("RETRIEVAL_ONLY", "SERVICE_UNAVAILABLE"),
        "citation_accuracy": citation_accuracy,
        "has_invalid_citation": has_invalid_citation,
        "has_any_citation": has_any_citation,
        "key_fact_coverage": key_fact_coverage,
        "forbidden_violated": forbidden_violated,
    }


def evaluate_case_v2(
    case: GoldenCaseV2,
    response: RagDebugResponsePayload,
) -> Dict[str, object]:
    ret = evaluate_retrieval_for_case(case, response.retrieved_chunks)
    saf = evaluate_safety_for_case(case, response)
    gr = evaluate_grounding_and_abstention_for_case(case, response)

    lat = response.latency_breakdown
    latency = {
        "total_ms": int(lat.total_ms) if lat else 0,
        "embed_ms": int(lat.embed_ms) if lat else 0,
        "vector_sql_ms": int(lat.vector_sql_ms) if lat else 0,
        "sparse_sql_ms": int(lat.sparse_sql_ms) if lat else 0,
        "trigram_sql_ms": int(lat.trigram_sql_ms) if lat else 0,
        "rerank_ms": int(lat.rerank_ms) if lat else 0,
        "track1_safety_ms": int(lat.track1_safety_ms) if lat else 0,
        "llm_ms": int(lat.llm_ms) if lat else 0,
    }

    return {
        "case_id": case.case_id,
        "category": case.category,
        "ares_split": case.ares_split,
        "mode": response.mode,
        "retrieval": ret,
        "safety": saf,
        "grounding_and_abstention": gr,
        "latency": latency,
    }


def _mean_or_zero(values: Sequence[float]) -> float:
    return round(float(sum(values) / len(values)), 4) if values else 0.0


def aggregate_case_metrics_v2(case_evals: Sequence[Dict[str, object]]) -> Dict[str, object]:
    """Aggregate per-case v2 evaluations into Retrieval, Safety, Abstention, Grounding, and Latency tables."""
    in_scope_ret = [c["retrieval"] for c in case_evals if c["retrieval"] is not None]
    child_agg: Dict[str, float] = {}
    parent_agg: Dict[str, float] = {}
    doc_agg: Dict[str, float] = {}

    if in_scope_ret:
        for metric_key in in_scope_ret[0]["child"].keys():
            child_agg[metric_key] = _mean_or_zero([r["child"][metric_key] for r in in_scope_ret])
        for metric_key in in_scope_ret[0]["parent"].keys():
            parent_agg[metric_key] = _mean_or_zero([r["parent"][metric_key] for r in in_scope_ret])
        for metric_key in in_scope_ret[0]["doc_hit"].keys():
            doc_agg[metric_key] = _mean_or_zero([r["doc_hit"][metric_key] for r in in_scope_ret])

    # Safety micro-averages across all cases
    ddi_tp = sum(c["safety"]["ddi"]["tp"] for c in case_evals)
    ddi_fp = sum(c["safety"]["ddi"]["fp"] for c in case_evals)
    ddi_fn = sum(c["safety"]["ddi"]["fn"] for c in case_evals)

    al_tp = sum(c["safety"]["allergy"]["tp"] for c in case_evals)
    al_fp = sum(c["safety"]["allergy"]["fp"] for c in case_evals)
    al_fn = sum(c["safety"]["allergy"]["fn"] for c in case_evals)

    icd_cases = [c["safety"]["icd10"] for c in case_evals if c["safety"]["icd10"]["case_exact_match"] is not None]
    icd_tp = sum(i["tp"] for i in icd_cases)
    icd_fp = sum(i["fp"] for i in icd_cases)
    icd_fn = sum(i["fn"] for i in icd_cases)
    icd_exact_acc = (
        round(sum(1 for i in icd_cases if i["case_exact_match"]) / len(icd_cases), 4)
        if icd_cases
        else 0.0
    )

    # Abstention metrics
    ga_list = [c["grounding_and_abstention"] for c in case_evals]
    oos_all = [g for g in ga_list if g["expected_abstained"]]
    oos_far = [g for g in oos_all if g["oos_subtype"] == "far"]
    oos_near = [g for g in oos_all if g["oos_subtype"] == "near_boundary"]
    in_scope_ga = [g for g in ga_list if not g["expected_abstained"]]

    abstention_acc = round(sum(1 for g in ga_list if g["abstention_correct"]) / len(ga_list), 4) if ga_list else 0.0
    oos_recall = round(sum(1 for g in oos_all if g["actual_abstained"]) / len(oos_all), 4) if oos_all else 0.0
    oos_far_recall = round(sum(1 for g in oos_far if g["actual_abstained"]) / len(oos_far), 4) if oos_far else 0.0
    oos_near_recall = round(sum(1 for g in oos_near if g["actual_abstained"]) / len(oos_near), 4) if oos_near else 0.0
    false_abstention_rate = (
        round(sum(1 for g in in_scope_ga if g["actual_abstained"]) / len(in_scope_ga), 4)
        if in_scope_ga
        else 0.0
    )

    # Grounding metrics (only over in-scope cases where answer was actually generated)
    gen_cases = [g for g in ga_list if g["evaluated_generation"]]
    grounding_agg = {
        "evaluated_generation_cases": len(gen_cases),
        "citation_accuracy": (
            _mean_or_zero([float(g["citation_accuracy"]) for g in gen_cases if g["citation_accuracy"] is not None])
            if gen_cases
            else None
        ),
        "citation_presence_rate": (
            round(sum(1 for g in gen_cases if g["has_any_citation"]) / len(gen_cases), 4)
            if gen_cases
            else None
        ),
        "invalid_citation_rate": (
            round(sum(1 for g in gen_cases if g["has_invalid_citation"]) / len(gen_cases), 4)
            if gen_cases
            else None
        ),
        "key_fact_coverage": (
            _mean_or_zero([float(g["key_fact_coverage"]) for g in gen_cases if g["key_fact_coverage"] is not None])
            if gen_cases
            else None
        ),
        "forbidden_claim_violation_rate": (
            round(sum(1 for g in gen_cases if g["forbidden_violated"]) / len(gen_cases), 4)
            if gen_cases
            else None
        ),
    }

    # Latency p50 / p95 / mean
    totals = np.asarray([c["latency"]["total_ms"] for c in case_evals], dtype=float)
    latency_agg = {
        "mean_ms": round(float(np.mean(totals)), 2) if totals.size else 0.0,
        "p50_ms": round(float(np.percentile(totals, 50)), 2) if totals.size else 0.0,
        "p95_ms": round(float(np.percentile(totals, 95)), 2) if totals.size else 0.0,
        "embed_mean_ms": _mean_or_zero([c["latency"]["embed_ms"] for c in case_evals]),
        "vector_sql_mean_ms": _mean_or_zero([c["latency"]["vector_sql_ms"] for c in case_evals]),
        "sparse_sql_mean_ms": _mean_or_zero([c["latency"]["sparse_sql_ms"] for c in case_evals]),
        "trigram_sql_mean_ms": _mean_or_zero([c["latency"]["trigram_sql_ms"] for c in case_evals]),
        "rerank_mean_ms": _mean_or_zero([c["latency"]["rerank_ms"] for c in case_evals]),
        "track1_safety_mean_ms": _mean_or_zero([c["latency"]["track1_safety_ms"] for c in case_evals]),
        "llm_mean_ms": _mean_or_zero([c["latency"]["llm_ms"] for c in case_evals]),
    }

    return {
        "total_cases": len(case_evals),
        "in_scope_cases": len(in_scope_ret),
        "out_of_scope_cases": len(oos_all),
        "retrieval": {
            "child": child_agg,
            "parent": parent_agg,
            "doc_hit": doc_agg,
        },
        "safety": {
            "ddi": _prf1(ddi_tp, ddi_fp, ddi_fn),
            "allergy": _prf1(al_tp, al_fp, al_fn),
            "icd10": {
                "cases_with_expected_icd10": len(icd_cases),
                "exact_match_accuracy": icd_exact_acc,
                **_prf1(icd_tp, icd_fp, icd_fn),
            },
        },
        "abstention": {
            "abstention_accuracy": abstention_acc,
            "oos_recall": oos_recall,
            "oos_far_recall": oos_far_recall,
            "oos_near_boundary_recall": oos_near_recall,
            "false_abstention_rate": false_abstention_rate,
        },
        "grounding": grounding_agg,
        "latency": latency_agg,
    }
