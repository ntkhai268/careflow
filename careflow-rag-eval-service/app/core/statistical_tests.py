"""Statistical verification utilities for CareFlow RAG v2: Wilcoxon Signed-Rank Test & Cohen's Kappa."""

from __future__ import annotations

from typing import Dict, Sequence
import numpy as np
from scipy.stats import wilcoxon


def wilcoxon_signed_rank(
    baseline_scores: Sequence[float],
    candidate_scores: Sequence[float],
) -> Dict[str, object]:
    """
    Compute two-sided paired Wilcoxon Signed-Rank Test between baseline and candidate scores.
    Safely handles zero-difference vectors without raising ValueError.
    """
    base = np.asarray(baseline_scores, dtype=float)
    cand = np.asarray(candidate_scores, dtype=float)
    if base.shape != cand.shape:
        raise ValueError(f"Mismatched vector lengths: {base.shape} vs {cand.shape}")

    n_pairs = int(base.shape[0])
    if n_pairs == 0:
        return {
            "n_pairs": 0,
            "n_nonzero": 0,
            "statistic": None,
            "p_value": 1.0,
            "mean_baseline": 0.0,
            "mean_candidate": 0.0,
            "mean_delta": 0.0,
            "median_delta": 0.0,
            "significant_005": False,
            "significant_001": False,
            "significant_0001": False,
        }

    diffs = cand - base
    nonzero_mask = np.abs(diffs) > 1e-12
    n_nonzero = int(np.sum(nonzero_mask))
    mean_base = float(np.mean(base))
    mean_cand = float(np.mean(cand))
    mean_delta = float(np.mean(diffs))
    median_delta = float(np.median(diffs))

    if n_nonzero == 0:
        return {
            "n_pairs": n_pairs,
            "n_nonzero": 0,
            "statistic": 0.0,
            "p_value": 1.0,
            "mean_baseline": round(mean_base, 4),
            "mean_candidate": round(mean_cand, 4),
            "mean_delta": 0.0,
            "median_delta": 0.0,
            "significant_005": False,
            "significant_001": False,
            "significant_0001": False,
        }

    res = wilcoxon(cand, base, zero_method="wilcox", alternative="two-sided")
    p_val = float(res.pvalue)
    stat = float(res.statistic)

    return {
        "n_pairs": n_pairs,
        "n_nonzero": n_nonzero,
        "statistic": round(stat, 4),
        "p_value": float(p_val),
        "mean_baseline": round(mean_base, 4),
        "mean_candidate": round(mean_cand, 4),
        "mean_delta": round(mean_delta, 4),
        "median_delta": round(median_delta, 4),
        "significant_005": bool(p_val < 0.05),
        "significant_001": bool(p_val < 0.01),
        "significant_0001": bool(p_val < 0.001),
    }


def cohens_kappa(
    y_human: Sequence[int | float],
    y_judge: Sequence[int | float],
) -> Dict[str, object]:
    """
    Compute binary Cohen's Kappa agreement between human expert labels and LLM Judge predictions.
    """
    if len(y_human) != len(y_judge):
        raise ValueError(f"Mismatched annotation lengths: {len(y_human)} vs {len(y_judge)}")

    n = len(y_human)
    if n == 0:
        return {
            "n": 0,
            "kappa": 0.0,
            "agreement_pct": 0.0,
            "tp": 0,
            "fp": 0,
            "fn": 0,
            "tn": 0,
        }

    h_bin = [1 if float(v) >= 0.5 else 0 for v in y_human]
    j_bin = [1 if float(v) >= 0.5 else 0 for v in y_judge]

    tp = sum(1 for h, j in zip(h_bin, j_bin) if h == 1 and j == 1)
    fp = sum(1 for h, j in zip(h_bin, j_bin) if h == 0 and j == 1)
    fn = sum(1 for h, j in zip(h_bin, j_bin) if h == 1 and j == 0)
    tn = sum(1 for h, j in zip(h_bin, j_bin) if h == 0 and j == 0)

    po = (tp + tn) / n
    p_yes = ((tp + fp) / n) * ((tp + fn) / n)
    p_no = ((fn + tn) / n) * ((fp + tn) / n)
    pe = p_yes + p_no

    if abs(1.0 - pe) < 1e-12:
        kappa = 1.0 if abs(po - 1.0) < 1e-12 else 0.0
    else:
        kappa = (po - pe) / (1.0 - pe)

    return {
        "n": n,
        "kappa": round(float(kappa), 4),
        "agreement_pct": round(float(po * 100.0), 2),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
    }
