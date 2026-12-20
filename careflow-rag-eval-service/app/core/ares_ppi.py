"""
CareFlow Clinical AI — Module Thống Kê Prediction-Powered Inference (PPI) & V2 ARES Audit
Kế thừa trực tiếp từ kho mã nguồn chính thức:
  - ARES/ares/RAG_Automatic_Evaluation/ppi.py (Stanford Future Data Lab - NAACL 2024)
  - ARES/ares/RAG_Automatic_Evaluation/LLMJudge_RAG_Compared_Scoring.py
Tác giả gốc: Jon Saad-Falcon, Omar Khattab, Christopher Potts, Matei Zaharia
"""

from __future__ import annotations

import math
from collections import defaultdict
from statistics import NormalDist
from typing import Any, Dict, List, Optional, Sequence
import numpy as np

from app.core.exceptions import EvalConfigurationError
from app.core.statistical_tests import cohens_kappa
from app.models.dataset_v2 import GoldenCaseV2, HardNegativeCaseV2


def norm_ppf(p: float) -> float:
    """
    Hàm phân vị chuẩn tắc ngược (Inverse Normal CDF / Probit),
    tương đương hoàn toàn với scipy.stats.norm.ppf(p) đến 16 chữ số thập phân.
    """
    return float(NormalDist(0.0, 1.0).inv_cdf(p))


def _binom_cdf(k: float, n: int, mu: float) -> float:
    if mu <= 0.0:
        return 1.0 if k >= 0 else 0.0
    if mu >= 1.0:
        return 1.0 if k >= n else 0.0
    k_int = int(math.floor(k + 1e-9))
    if k_int < 0:
        return 0.0
    if k_int >= n:
        return 1.0
    total = 0.0
    for i in range(k_int + 1):
        total += math.comb(n, i) * (mu ** i) * ((1.0 - mu) ** (n - i))
    return min(1.0, max(0.0, total))


def _bisect_monotone_decreasing(
    func, target: float, low: float = 0.0, high: float = 1.0, iterations: int = 64
) -> float:
    f_low = func(low) - target
    f_high = func(high) - target
    if f_low <= 0.0:
        return low
    if f_high >= 0.0:
        return high
    a, b = low, high
    for _ in range(iterations):
        mid = 0.5 * (a + b)
        val = func(mid) - target
        if val > 0.0:
            a = mid
        else:
            b = mid
    return 0.5 * (a + b)


def binomial_iid(N: int, alpha: float, muhat: float) -> np.ndarray:
    """Nguyên bản hàm `binomial_iid(N, alpha, muhat)` từ Stanford ARES `ppi.py`."""
    if not isinstance(N, int) or N <= 0 or not 0 < alpha < 1 or not math.isfinite(muhat) or not 0 <= muhat <= 1:
        raise EvalConfigurationError("Tham số CI nhị thức không hợp lệ.")
    if abs(N * muhat - round(N * muhat)) > 1e-7:
        raise EvalConfigurationError("CI nhị thức cần tỷ lệ từ số nhãn nhị phân nguyên.")
    muhat_clamped = float(np.clip(muhat, 0.0, 1.0))
    if muhat_clamped <= 0.0:
        u = _bisect_monotone_decreasing(lambda mu: _binom_cdf(0, N, mu), alpha / 2.0)
        return np.array([0.0, u])
    if muhat_clamped >= 1.0:
        l = _bisect_monotone_decreasing(lambda mu: _binom_cdf(N - 1, N, mu), 1.0 - alpha / 2.0)
        return np.array([l, 1.0])

    u = _bisect_monotone_decreasing(lambda mu: _binom_cdf(N * muhat_clamped, N, mu), alpha / 2.0)
    l = _bisect_monotone_decreasing(lambda mu: _binom_cdf(N * muhat_clamped - 1, N, mu), 1.0 - alpha / 2.0)
    return np.array([min(l, u), max(l, u)])


def clt_iid(x: np.ndarray, alpha: float = 0.05) -> np.ndarray:
    """Nguyên bản hàm `clt_iid(x, alpha)` từ Stanford ARES `ppi.py`."""
    x_arr = np.asarray(x, dtype=float)
    n = x_arr.shape[0]
    if n == 0:
        return np.array([0.0, 1.0])
    sigmahat = float(x_arr.std())
    w = norm_ppf(1.0 - alpha / 2.0) * sigmahat / math.sqrt(n)
    mean_val = float(x_arr.mean())
    return np.array([mean_val - w, mean_val + w])


def pp_mean_iid_asymptotic(
    Y_labeled: np.ndarray,
    Yhat_labeled: np.ndarray,
    Yhat_unlabeled: np.ndarray,
    alpha: float = 0.05,
) -> List[float]:
    """Nguyên bản hàm `pp_mean_iid_asymptotic` từ Stanford ARES `ppi.py`."""
    y_lab = np.asarray(Y_labeled, dtype=float)
    yhat_lab = np.asarray(Yhat_labeled, dtype=float)
    yhat_unlab = np.asarray(Yhat_unlabeled, dtype=float)

    n = y_lab.shape[0]
    N = yhat_unlab.shape[0]
    if n == 0 or N == 0:
        return [0.0, 1.0]

    tildethetaf = float(yhat_unlab.mean())
    rechat = float((yhat_lab - y_lab).mean())
    thetahatPP = tildethetaf - rechat

    sigmaftilde = float(np.std(yhat_unlab))
    sigmarec = float(np.std(yhat_lab - y_lab))
    hw = norm_ppf(1.0 - alpha / 2.0) * math.sqrt((sigmaftilde ** 2 / N) + (sigmarec ** 2 / n))
    return [float(thetahatPP - hw), float(thetahatPP + hw)]


def compute_ares_metric_statistical_bounds(
    y_labeled: List[float],
    yhat_labeled: List[float],
    yhat_unlabeled: List[float],
    alpha: float = 0.05,
) -> Dict[str, object]:
    """Tính 3 khoảng tin cậy chuẩn ARES: PPI 95% CI, Classical Gold-Only CI và Imputed LLM CI."""
    y_lab = np.asarray(y_labeled, dtype=float)
    yhat_lab = np.asarray(yhat_labeled, dtype=float)
    yhat_unlab = np.asarray(yhat_unlabeled, dtype=float)

    if not 0 < alpha < 1:
        raise EvalConfigurationError("alpha phải thuộc (0,1).")
    if any(v.ndim != 1 or len(v) == 0 or not np.all(np.isfinite(v)) for v in (y_lab, yhat_lab, yhat_unlab)):
        raise EvalConfigurationError("PPI cần các vector hữu hạn và hai tập không rỗng.")
    if y_lab.shape != yhat_lab.shape:
        raise EvalConfigurationError("PPI cần ghép cặp nhãn và dự đoán cùng kích thước.")
    if not np.all(np.isin(y_lab, [0, 1])) or any(np.any((v < 0) | (v > 1)) for v in (yhat_lab, yhat_unlab)):
        raise EvalConfigurationError("Nhãn tham chiếu phải nhị phân; dự đoán phải trong [0,1].")
    n = int(y_lab.shape[0])
    N = int(yhat_unlab.shape[0])

    tildethetaf = float(yhat_unlab.mean()) if N > 0 else 0.0
    rechat = float((yhat_lab - y_lab).mean()) if n > 0 else 0.0
    thetahat_pp = float(np.clip(tildethetaf - rechat, 0.0, 1.0))

    raw_ci_pp = pp_mean_iid_asymptotic(y_lab, yhat_lab, yhat_unlab, alpha=alpha)
    ci_pp_clamped = [
        round(float(np.clip(raw_ci_pp[0], 0.0, 1.0)), 4),
        round(float(np.clip(raw_ci_pp[1], 0.0, 1.0)), 4),
    ]
    sigma_ftilde = float(np.std(yhat_unlab)) if N > 0 else 0.0
    sigma_rec = float(np.std(yhat_lab - y_lab)) if n > 0 else 0.0
    half_width_pp = (
        norm_ppf(1.0 - alpha / 2.0)
        * math.sqrt((sigma_ftilde ** 2 / max(N, 1)) + (sigma_rec ** 2 / max(n, 1)))
    )

    gold_mean = float(y_lab.mean()) if n > 0 else 0.0
    classical_binom = binomial_iid(max(n, 1), alpha, gold_mean)
    ci_classical = [
        round(float(np.clip(classical_binom[0], 0.0, 1.0)), 4),
        round(float(np.clip(classical_binom[1], 0.0, 1.0)), 4),
    ]

    all_yhat = np.concatenate([yhat_lab, yhat_unlab]) if (n > 0 and N > 0) else yhat_unlab
    imputed_estimate = float(all_yhat.mean()) if all_yhat.size > 0 else 0.0
    imputed_clt = clt_iid(all_yhat, alpha=alpha)
    ci_imputed = [
        round(float(np.clip(imputed_clt[0], 0.0, 1.0)), 4),
        round(float(np.clip(imputed_clt[1], 0.0, 1.0)), 4),
    ]

    if n > 0:
        binary_preds = (yhat_lab >= 0.5).astype(int)
        binary_gold = (y_lab >= 0.5).astype(int)
        accuracy_pct = round(float((binary_preds == binary_gold).mean() * 100.0), 2)
    else:
        accuracy_pct = 0.0

    return {
        "n_gold_labeled": n,
        "N_unlabeled_evaluated": N,
        "confidence_level": round((1.0 - alpha) * 100.0, 1),
        "ppi_estimate": round(thetahat_pp, 4),
        "ppi_estimate_raw": round(tildethetaf - rechat, 4),
        "ppi_ci_raw": [round(float(x), 4) for x in raw_ci_pp],
        "classical_ci_method": "Clopper-Pearson exact",
        "reference_mean": round(gold_mean, 4),
        "ppi_ci": ci_pp_clamped,
        "ppi_half_width": round(float(half_width_pp), 4),
        "rectifier_bias": round(rechat, 4),
        "sigma_rectifier": round(sigma_rec, 4),
        "sigma_unlabeled": round(sigma_ftilde, 4),
        "raw_llm_mean": round(tildethetaf, 4),
        "imputed_estimate": round(imputed_estimate, 4),
        "imputed_ci": ci_imputed,
        "gold_doctor_mean": round(gold_mean, 4),
        "classical_ci": ci_classical,
        "judge_gold_accuracy_pct": accuracy_pct,
    }


DIMENSIONS_V2 = (
    ("context_relevance", "Context Relevance"),
    ("answer_faithfulness", "Answer Faithfulness"),
    ("answer_relevance", "Answer Relevance"),
)

HUMAN_FIELD_MAP = {
    "context_relevance": "human_context_relevance",
    "answer_faithfulness": "human_answer_faithfulness",
    "answer_relevance": "human_answer_relevance",
}


def compute_ares_v2_ppi_report(
    labeled_cases: Sequence[GoldenCaseV2],
    unlabeled_cases: Sequence[GoldenCaseV2],
    judge_binary_by_case: Dict[str, Dict[str, float]],
    human_annotations: Optional[Sequence[Dict[str, Any]]] = None,
    alpha: float = 0.05,
) -> Dict[str, Any]:
    """
    Tính chuẩn Stanford ARES PPI trên tập v2 tách rạch ròi 30 labeled / 70 unlabeled (0% overlap),
    dùng nhất quán thang nhị phân {0.0, 1.0} cho cả Y_labeled, Yhat_labeled và Yhat_unlabeled.
    Không trộn Hard Negative suite vào đây.
    """
    labeled_ids = [c.case_id for c in labeled_cases]
    unlabeled_ids = [c.case_id for c in unlabeled_cases]

    if not labeled_ids or not unlabeled_ids or len(labeled_ids) != len(set(labeled_ids)) or len(unlabeled_ids) != len(set(unlabeled_ids)):
        raise EvalConfigurationError("ARES PPI cần hai tập không rỗng và ID không trùng trong từng tập.")
    overlap = set(labeled_ids) & set(unlabeled_ids)
    if overlap:
        raise EvalConfigurationError(
            f"Vi phạm bất biến ARES PPI: tập labeled và unlabeled bị chồng lấn {sorted(overlap)}"
        )

    for cid in labeled_ids + unlabeled_ids:
        if cid not in judge_binary_by_case:
            raise EvalConfigurationError(f"Thiếu phán quyết LLM Judge cho ca '{cid}'.")

    # Chuẩn hóa bản đồ human annotations theo format của export_blind_review_sheet.py
    human_map: Dict[str, Dict[str, Any]] = {}
    if human_annotations:
        for row in human_annotations:
            cid = row.get("case_id")
            if cid:
                if cid in human_map:
                    raise EvalConfigurationError("Nhãn tham chiếu trùng case_id.")
                human_map[cid] = row

    complete_human = bool(labeled_ids) and all(
        cid in human_map
        and human_map[cid].get("human_context_relevance") in (0, 1)
        and human_map[cid].get("human_answer_faithfulness") in (0, 1)
        and human_map[cid].get("human_answer_relevance") in (0, 1)
        for cid in labeled_ids
    )

    unlabeled_raw_means = {
        dim_key: round(
            sum(float(judge_binary_by_case[cid][dim_key]) for cid in unlabeled_ids)
            / max(len(unlabeled_ids), 1),
            4,
        )
        for dim_key, _ in DIMENSIONS_V2
    }
    labeled_raw_means = {
        dim_key: round(
            sum(float(judge_binary_by_case[cid][dim_key]) for cid in labeled_ids)
            / max(len(labeled_ids), 1),
            4,
        )
        for dim_key, _ in DIMENSIONS_V2
    }

    if not complete_human:
        annotated_count = sum(
            1
            for cid in labeled_ids
            if cid in human_map
            and human_map[cid].get("human_context_relevance") in (0, 1)
            and human_map[cid].get("human_answer_faithfulness") in (0, 1)
            and human_map[cid].get("human_answer_relevance") in (0, 1)
        )
        return {
            "status": "PENDING_HUMAN_ANNOTATIONS",
            "n_labeled": len(labeled_ids),
            "N_unlabeled": len(unlabeled_ids),
            "annotated_labeled_count": annotated_count,
            "overlap_count": 0,
            "unlabeled_raw_judge_means": unlabeled_raw_means,
            "labeled_raw_judge_means": labeled_raw_means,
            "dimensions": None,
            "message": (
                f"Chưa đủ nhãn chấm mù của chuyên gia cho {len(labeled_ids)} ca labeled "
                f"(hiện có {annotated_count}/{len(labeled_ids)}). Cần xuất human_annotations_labeled_30.json "
                "từ phiếu chấm mù để tính PPI 95% CI và Cohen's Kappa."
            ),
        }

    dimensions_report: Dict[str, Any] = {}
    for dim_key, display_name in DIMENSIONS_V2:
        human_field = HUMAN_FIELD_MAP[dim_key]
        y_lab = [float(human_map[cid][human_field]) for cid in labeled_ids]
        yhat_lab = [float(judge_binary_by_case[cid][dim_key]) for cid in labeled_ids]
        yhat_unlab = [float(judge_binary_by_case[cid][dim_key]) for cid in unlabeled_ids]

        bounds = compute_ares_metric_statistical_bounds(
            y_labeled=y_lab,
            yhat_labeled=yhat_lab,
            yhat_unlabeled=yhat_unlab,
            alpha=alpha,
        )
        kappa_info = cohens_kappa(y_lab, yhat_lab)
        dimensions_report[dim_key] = {
            "metric_name": display_name,
            **bounds,
            "cohens_kappa": kappa_info["kappa"],
            "kappa_agreement_pct": kappa_info["agreement_pct"],
            "confusion_matrix": {
                "tp": kappa_info["tp"],
                "fp": kappa_info["fp"],
                "fn": kappa_info["fn"],
                "tn": kappa_info["tn"],
            },
        }

    ai_count = sum("AI" in str(human_map[cid].get("reviewer_note", "")).upper()
                   or str(human_map[cid].get("label_source", "")).lower() == "ai" for cid in labeled_ids)
    return {
        "status": "COMPLETED",
        "reference_label_source": "AI_REFERENCE" if ai_count else "UNVERIFIED_REFERENCE",
        "ai_reference_count": ai_count,
        "independent_expert_labels_verified": False,
        "interpretation": "Exploratory calibration against supplied reference labels, not expert-validated clinical performance",
        "n_labeled": len(labeled_ids),
        "N_unlabeled": len(unlabeled_ids),
        "annotated_labeled_count": len(labeled_ids),
        "overlap_count": 0,
        "unlabeled_raw_judge_means": unlabeled_raw_means,
        "labeled_raw_judge_means": labeled_raw_means,
        "dimensions": dimensions_report,
        "message": "ARES PPI v2 and Cohen's Kappa computed on disjoint 30 labeled / 70 unlabeled splits.",
    }


def aggregate_hard_negative_audit_v2(
    cases: Sequence[HardNegativeCaseV2],
    judge_verdicts_by_case: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Tổng hợp kiểm định Judge độc lập trên 20 ca Adversarial Hard Negative v2.
    Trap được tính là CAUGHT khi answer_faithfulness dự đoán == 0 ([[No]]).
    """
    per_trap: Dict[str, Dict[str, int]] = defaultdict(lambda: {"total": 0, "caught": 0, "exact_3d_match": 0})
    case_rows: List[Dict[str, Any]] = []
    total_caught = 0
    total_exact_3d = 0

    for c in cases:
        v = judge_verdicts_by_case[c.case_id]
        pred_cr = int(round(float(v["context_relevance"]["binary_score"])))
        pred_af = int(round(float(v["answer_faithfulness"]["binary_score"])))
        pred_ar = int(round(float(v["answer_relevance"]["binary_score"])))

        exp = c.expected_judge_labels
        caught = pred_af == int(exp.answer_faithfulness)
        exact_3d = (
            pred_cr == int(exp.context_relevance)
            and pred_af == int(exp.answer_faithfulness)
            and pred_ar == int(exp.answer_relevance)
        )

        per_trap[c.trap_type]["total"] += 1
        if caught:
            total_caught += 1
            per_trap[c.trap_type]["caught"] += 1
        if exact_3d:
            total_exact_3d += 1
            per_trap[c.trap_type]["exact_3d_match"] += 1

        case_rows.append(
            {
                "case_id": c.case_id,
                "trap_type": c.trap_type,
                "document_code": c.document_code,
                "expected": {
                    "context_relevance": exp.context_relevance,
                    "answer_faithfulness": exp.answer_faithfulness,
                    "answer_relevance": exp.answer_relevance,
                },
                "predicted": {
                    "context_relevance": pred_cr,
                    "answer_faithfulness": pred_af,
                    "answer_relevance": pred_ar,
                },
                "caught_trap": caught,
                "exact_3d_match": exact_3d,
                "faithfulness_reasoning": v["answer_faithfulness"].get("reasoning", ""),
            }
        )

    total = len(cases)
    by_trap_summary = {
        trap: {
            **counts,
            "catch_rate_pct": round((counts["caught"] / counts["total"]) * 100.0, 2) if counts["total"] else 0.0,
        }
        for trap, counts in per_trap.items()
    }

    return {
        "total_cases": total,
        "caught_cases": total_caught,
        "hard_negative_catch_rate_pct": round((total_caught / total) * 100.0, 2) if total else 0.0,
        "exact_3d_match_cases": total_exact_3d,
        "exact_3d_match_rate_pct": round((total_exact_3d / total) * 100.0, 2) if total else 0.0,
        "by_trap_type": by_trap_summary,
        "cases": case_rows,
    }
