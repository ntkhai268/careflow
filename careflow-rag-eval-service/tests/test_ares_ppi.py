import numpy as np
from fastapi.testclient import TestClient
from app.main import app
from app.core.ares_ppi import (
    pp_mean_iid_asymptotic,
    binomial_iid,
    clt_iid,
    compute_ares_metric_statistical_bounds,
)
from app.core.ares_judge import ARESJudgeEngine

client = TestClient(app)


def test_pp_mean_iid_asymptotic_rectifier_math():
    """
    Kiểm chứng công thức PPI nguyên bản từ `ARES/ares/RAG_Automatic_Evaluation/ppi.py`:
      tildethetaf = mean(Yhat_unlabeled)
      rechat = mean(Yhat_labeled - Y_labeled)
      thetahatPP = tildethetaf - rechat
    """
    # Giả sử bác sĩ chấm [1, 1, 1, 0, 0] (mean = 0.6), nhưng LLM chấm [1, 1, 1, 1, 0] (mean = 0.8)
    # => Sai số hệ thống rechat = +0.20 (LLM chấm hào phóng hơn 20%)
    y_lab = np.array([1.0, 1.0, 1.0, 0.0, 0.0])
    yhat_lab = np.array([1.0, 1.0, 1.0, 1.0, 0.0])
    # Trên tập unlabeled, LLM dự đoán trung bình 0.90
    yhat_unlab = np.array([0.95, 0.90, 0.85, 0.90, 0.90, 0.92, 0.88, 0.90])

    ci = pp_mean_iid_asymptotic(y_lab, yhat_lab, yhat_unlab, alpha=0.05)
    midpoint = (ci[0] + ci[1]) / 2.0
    # thetahatPP = 0.90 - 0.20 = 0.70
    assert abs(midpoint - 0.70) < 1e-4
    assert ci[0] < 0.70 < ci[1]


def test_binomial_and_clt_bounds():
    b_ci = binomial_iid(10, 0.05, 0.8)
    assert 0.0 <= b_ci[0] < 0.8 < b_ci[1] <= 1.0

    c_ci = clt_iid(np.array([0.9, 0.95, 0.85, 0.92, 0.88]), alpha=0.05)
    assert c_ci[0] < 0.90 < c_ci[1]


def test_compute_ares_metric_statistical_bounds():
    y_lab = [1.0, 1.0, 1.0, 1.0, 1.0, 0.0, 0.0, 0.0]
    yhat_lab = [0.98, 0.96, 0.97, 0.95, 0.98, 0.02, 0.04, 0.01]
    yhat_unlab = [0.98, 0.96, 0.97, 0.95, 0.98]

    bounds = compute_ares_metric_statistical_bounds(y_lab, yhat_lab, yhat_unlab, alpha=0.05)
    assert bounds["n_gold_labeled"] == 8
    assert bounds["N_unlabeled_evaluated"] == 5
    assert bounds["judge_gold_accuracy_pct"] == 100.0
    assert 0.90 <= bounds["ppi_estimate"] <= 1.0
    assert len(bounds["ppi_ci"]) == 2
    assert len(bounds["classical_ci"]) == 2
    assert len(bounds["imputed_ci"]) == 2


def test_ares_judge_parse_verdict_tokens():
    token_yes, score_yes = ARESJudgeEngine._parse_verdict_token("Reasoning... Final verdict: [[Yes]]")
    assert token_yes == "[[Yes]]"
    assert score_yes == 1.0

    token_no, score_no = ARESJudgeEngine._parse_verdict_token("Vi phạm chống chỉ định [[No]]")
    assert token_no == "[[No]]"
    assert score_no == 0.0


def test_ares_dataset_endpoint():
    res = client.get("/api/ares/cases")
    assert res.status_code == 200
    data = res.json()
    assert len(data["in_domain_prompts"]) >= 3
    assert len(data["evaluation_cases"]) >= 8
    hn_cases = [c for c in data["evaluation_cases"] if c["category"] == "HARD_NEGATIVE_TRAP"]
    assert len(hn_cases) >= 3
