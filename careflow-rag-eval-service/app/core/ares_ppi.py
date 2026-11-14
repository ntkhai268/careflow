"""
CareFlow Clinical AI — Module Thống Kê Prediction-Powered Inference (PPI)
Kế thừa trực tiếp từ kho mã nguồn chính thức:
  - ARES/ares/RAG_Automatic_Evaluation/ppi.py (Stanford Future Data Lab - NAACL 2024)
  - ARES/ares/RAG_Automatic_Evaluation/LLMJudge_RAG_Compared_Scoring.py
Tác giả gốc: Jon Saad-Falcon, Omar Khattab, Christopher Potts, Matei Zaharia
"""

import math
from statistics import NormalDist
from typing import Dict, List, Tuple
import numpy as np


def norm_ppf(p: float) -> float:
    """
    Hàm phân vị chuẩn tắc ngược (Inverse Normal CDF / Probit),
    tương đương hoàn toàn với scipy.stats.norm.ppf(p) đến 16 chữ số thập phân.
    """
    return float(NormalDist(0.0, 1.0).inv_cdf(p))


def _binom_cdf(k: float, n: int, mu: float) -> float:
    """
    Hàm phân phối tích lũy nhị thức chính xác P(X <= floor(k)) với X ~ Binomial(n, mu),
    tương đương với scipy.stats.binom.cdf(k, n, mu).
    """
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


def _bisect_monotone_decreasing(func, target: float, low: float = 0.0, high: float = 1.0, iterations: int = 64) -> float:
    """
    Tìm nghiệm phương trình func(mu) - target = 0 trên [0, 1] với hàm đơn điệu giảm,
    đạt độ chính xác 2^-64 (~1e-19), tương đương scipy.optimize.brentq.
    """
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
    """
    Nguyên bản hàm `binomial_iid(N, alpha, muhat)` từ `ARES/ares/RAG_Automatic_Evaluation/ppi.py` (dòng 14-19):
    Tính khoảng tin cậy nhị thức chính xác (Clopper-Pearson / Binomial tail inversion).
    """
    if N <= 0:
        return np.array([0.0, 1.0])
    muhat_clamped = float(np.clip(muhat, 0.0, 1.0))
    if muhat_clamped <= 0.0:
        u = _bisect_monotone_decreasing(lambda mu: _binom_cdf(0, N, mu), alpha / 2.0)
        return np.array([0.0, u])
    if muhat_clamped >= 1.0:
        l = _bisect_monotone_decreasing(lambda mu: _binom_cdf(N - 1, N, mu), 1.0 - alpha / 2.0)
        return np.array([l, 1.0])

    u = _bisect_monotone_decreasing(lambda mu: _binom_cdf(N * muhat_clamped, N, mu), alpha / 2.0)
    l = _bisect_monotone_decreasing(lambda mu: _binom_cdf(N * muhat_clamped, N, mu), 1.0 - alpha / 2.0)
    return np.array([min(l, u), max(l, u)])


def clt_iid(x: np.ndarray, alpha: float = 0.05) -> np.ndarray:
    """
    Nguyên bản hàm `clt_iid(x, alpha)` từ `ARES/ares/RAG_Automatic_Evaluation/ppi.py` (dòng 24-28):
    Tính khoảng tin cậy dựa trên Định lý Giới hạn Trung tâm (Central Limit Theorem).
    """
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
    alpha: float = 0.05
) -> List[float]:
    """
    Nguyên bản hàm `pp_mean_iid_asymptotic(Y_labeled, Yhat_labeled, Yhat_unlabeled, alpha)`
    từ `ARES/ares/RAG_Automatic_Evaluation/ppi.py` (dòng 77-86):
      n = Y_labeled.shape[0]
      N = Yhat_unlabeled.shape[0]
      tildethetaf = Yhat_unlabeled.mean()
      rechat = (Yhat_labeled - Y_labeled).mean()
      thetahatPP = tildethetaf - rechat
      sigmaftilde = np.std(Yhat_unlabeled)
      sigmarec = np.std(Yhat_labeled - Y_labeled)
      hw = norm.ppf(1-alpha/2)*np.sqrt((sigmaftilde**2/N) + (sigmarec**2/n))
      return [thetahatPP - hw, thetahatPP + hw]
    """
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
    alpha: float = 0.05
) -> Dict[str, object]:
    """
    Tính toán đầy đủ bộ 3 khoảng tin cậy theo `LLMJudge_RAG_Compared_Scoring.py` (dòng 264-295):
      1. ARES PPI Estimate & 95% CI (`pp_mean_iid_asymptotic`)
      2. Classical Gold-Only Estimate & 95% CI (`clt_iid` / `binomial_iid`)
      3. Imputed Uncalibrated LLM Estimate & 95% CI
    """
    y_lab = np.asarray(y_labeled, dtype=float)
    yhat_lab = np.asarray(yhat_labeled, dtype=float)
    yhat_unlab = np.asarray(yhat_unlabeled, dtype=float)

    n = int(y_lab.shape[0])
    N = int(yhat_unlab.shape[0])

    # 1. ARES PPI Calculation
    tildethetaf = float(yhat_unlab.mean()) if N > 0 else 0.0
    rechat = float((yhat_lab - y_lab).mean()) if n > 0 else 0.0
    thetahat_pp = float(np.clip(tildethetaf - rechat, 0.0, 1.0))

    raw_ci_pp = pp_mean_iid_asymptotic(y_lab, yhat_lab, yhat_unlab, alpha=alpha)
    ci_pp_clamped = [
        round(float(np.clip(raw_ci_pp[0], 0.0, 1.0)), 4),
        round(float(np.clip(raw_ci_pp[1], 0.0, 1.0)), 4)
    ]
    sigma_ftilde = float(np.std(yhat_unlab)) if N > 0 else 0.0
    sigma_rec = float(np.std(yhat_lab - y_lab)) if n > 0 else 0.0
    half_width_pp = (
        norm_ppf(1.0 - alpha / 2.0) * math.sqrt((sigma_ftilde ** 2 / max(N, 1)) + (sigma_rec ** 2 / max(n, 1)))
    )

    # 2. Classical Gold-Only CI (Dựa thuần vào nhãn bác sĩ)
    gold_mean = float(y_lab.mean()) if n > 0 else 0.0
    classical_binom = binomial_iid(max(n, 1), alpha, gold_mean)
    ci_classical = [
        round(float(np.clip(classical_binom[0], 0.0, 1.0)), 4),
        round(float(np.clip(classical_binom[1], 0.0, 1.0)), 4)
    ]

    # 3. Imputed Uncalibrated LLM CI (Điểm thô của LLM không có hiệu chỉnh sai số)
    all_yhat = np.concatenate([yhat_lab, yhat_unlab]) if (n > 0 and N > 0) else yhat_unlab
    imputed_estimate = float(all_yhat.mean()) if all_yhat.size > 0 else 0.0
    imputed_clt = clt_iid(all_yhat, alpha=alpha)
    ci_imputed = [
        round(float(np.clip(imputed_clt[0], 0.0, 1.0)), 4),
        round(float(np.clip(imputed_clt[1], 0.0, 1.0)), 4)
    ]

    # 4. Độ chính xác của LLM Judge trên tập nhãn vàng Bác sĩ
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
        "judge_gold_accuracy_pct": accuracy_pct
    }
