import pytest

from app.core.statistical_tests import cohens_kappa, wilcoxon_signed_rank


def test_wilcoxon_signed_rank_significant_improvement():
    baseline = [0.20, 0.30, 0.40, 0.25, 0.35, 0.15, 0.20, 0.30, 0.45, 0.10, 0.22, 0.33]
    candidate = [0.85, 0.90, 0.92, 0.88, 0.95, 0.80, 0.86, 0.89, 0.94, 0.82, 0.91, 0.87]

    res = wilcoxon_signed_rank(baseline, candidate)
    assert res["n_pairs"] == 12
    assert res["n_nonzero"] == 12
    assert res["mean_delta"] > 0.5
    assert res["p_value"] < 0.001
    assert res["significant_005"] is True
    assert res["significant_001"] is True
    assert res["significant_0001"] is True


def test_wilcoxon_signed_rank_zero_differences():
    vec = [0.5, 0.7, 0.9]
    res = wilcoxon_signed_rank(vec, vec)
    assert res["n_nonzero"] == 0
    assert res["p_value"] == 1.0
    assert res["significant_005"] is False


def test_cohens_kappa_perfect_and_partial_agreement():
    perfect = cohens_kappa([1, 1, 0, 0, 1, 0], [1, 1, 0, 0, 1, 0])
    assert perfect["kappa"] == 1.0
    assert perfect["agreement_pct"] == 100.0

    # Partial agreement: 8/10 match (TP=5, FP=1, FN=1, TN=3)
    # po = 0.8, pe = 0.6*0.6 + 0.4*0.4 = 0.52 -> kappa = (0.8 - 0.52)/0.48 = 0.5833
    partial = cohens_kappa([1, 1, 1, 1, 1, 1, 0, 0, 0, 0], [1, 1, 1, 1, 1, 0, 1, 0, 0, 0])
    assert partial["tp"] == 5
    assert partial["fp"] == 1
    assert partial["fn"] == 1
    assert partial["tn"] == 3
    assert partial["agreement_pct"] == 80.0
    assert partial["kappa"] == pytest.approx(0.5833, abs=1e-4)
