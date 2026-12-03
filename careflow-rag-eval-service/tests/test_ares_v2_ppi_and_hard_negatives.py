import json
import pytest
from fastapi.testclient import TestClient

from app.api import ares_routes
from app.core.ares_ppi import aggregate_hard_negative_audit_v2, compute_ares_v2_ppi_report
from app.core.exceptions import EvalConfigurationError, RagServiceUnavailableError
from app.core.judge_llm import JudgeLLMService, model_supports_temperature
from app.main import app
from app.models.ares_result import ARESDimensionVerdict
from app.models.dataset_v2 import load_golden_dataset_v2, load_hard_negative_suite_v2, split_ares_v2_cases


def test_general_judge_llm_payload_handles_reasoning_and_custom_models(monkeypatch):
    assert model_supports_temperature("deepseek-reasoner") is False
    assert model_supports_temperature("o3-mini") is False
    assert model_supports_temperature("gpt-4o") is True

    captured_payloads = []

    class _MockResponse:
        status_code = 200

        def json(self):
            return {"choices": [{"message": {"content": '{"ok": true}'}}]}

    def _fake_post(url, headers=None, json=None, timeout=None):
        captured_payloads.append({"url": url, "json": json, "timeout": timeout})
        return _MockResponse()

    monkeypatch.setattr("app.core.judge_llm.requests.post", _fake_post)

    # 1. Reasoning model (e.g. deepseek-reasoner) must omit temperature
    reasoner = JudgeLLMService(
        api_key="sk-test",
        provider="deepseek",
        model="deepseek-reasoner",
        timeout_seconds=90,
        strict=True,
    )
    out1 = reasoner._call_llm("Kiểm tra phác đồ")
    assert out1 == '{"ok": true}'
    assert captured_payloads[0]["url"] == "https://api.deepseek.com/chat/completions"
    assert captured_payloads[0]["json"]["model"] == "deepseek-reasoner"
    assert "temperature" not in captured_payloads[0]["json"]
    assert captured_payloads[0]["timeout"] == 90

    # 2. Arbitrary OpenAI-compatible model/endpoint must include temperature
    custom = JudgeLLMService(
        api_key="sk-custom",
        provider="openai_compatible",
        model="qwen-2.5-72b-instruct",
        base_url="http://localhost:8000/v1",
        timeout_seconds=45,
        strict=True,
    )
    out2 = custom._call_llm("Kiểm tra phác đồ", temperature=0.0)
    assert out2 == '{"ok": true}'
    assert captured_payloads[1]["url"] == "http://localhost:8000/v1/chat/completions"
    assert captured_payloads[1]["json"]["model"] == "qwen-2.5-72b-instruct"
    assert captured_payloads[1]["json"]["temperature"] == 0.0


def test_judge_llm_strict_mode_fails_fast_without_key():
    strict_judge = JudgeLLMService(
        api_key="",
        provider="openai_compatible",
        model="custom-model",
        base_url="",
        strict=True,
    )
    with pytest.raises(RagServiceUnavailableError):
        strict_judge._call_llm("prompt")


def test_ares_v2_ppi_pending_and_completed_with_cohens_kappa():
    ds = load_golden_dataset_v2()
    labeled, unlabeled = split_ares_v2_cases(ds)
    assert len(labeled) == 30 and len(unlabeled) == 70

    judge_binary = {}
    for idx, c in enumerate(labeled + unlabeled):
        judge_binary[c.case_id] = {
            "context_relevance": 1.0,
            "answer_faithfulness": 0.0 if (c.ares_split == "labeled" and idx < 3) or (c.ares_split == "unlabeled" and idx < 35) else 1.0,
            "answer_relevance": 1.0,
        }

    # Pending when human annotations are absent
    pending = compute_ares_v2_ppi_report(labeled, unlabeled, judge_binary, human_annotations=None)
    assert pending["status"] == "PENDING_HUMAN_ANNOTATIONS"
    assert pending["overlap_count"] == 0
    assert pending["dimensions"] is None

    # Complete with exact blind-review export schema
    human_rows = []
    for idx, c in enumerate(labeled):
        # Introduce 1 disagreement on faithfulness so kappa < 1.0
        human_faith = 0 if idx < 4 else 1
        human_rows.append(
            {
                "case_id": c.case_id,
                "category": c.category,
                "human_context_relevance": 1,
                "human_answer_faithfulness": human_faith,
                "human_answer_relevance": 1,
                "reviewer_note": "",
            }
        )

    completed = compute_ares_v2_ppi_report(labeled, unlabeled, judge_binary, human_annotations=human_rows)
    assert completed["status"] == "COMPLETED"
    assert completed["n_labeled"] == 30
    assert completed["N_unlabeled"] == 70
    faith_dim = completed["dimensions"]["answer_faithfulness"]
    assert faith_dim["n_gold_labeled"] == 30
    assert faith_dim["N_unlabeled_evaluated"] == 70
    assert 0.0 <= faith_dim["ppi_ci"][0] <= faith_dim["ppi_estimate"] <= faith_dim["ppi_ci"][1] <= 1.0
    assert 0.0 < faith_dim["cohens_kappa"] < 1.0
    assert faith_dim["confusion_matrix"]["tp"] + faith_dim["confusion_matrix"]["fn"] + faith_dim["confusion_matrix"]["fp"] + faith_dim["confusion_matrix"]["tn"] == 30


def test_ares_v2_ppi_rejects_overlap():
    ds = load_golden_dataset_v2()
    labeled, unlabeled = split_ares_v2_cases(ds)
    judge_binary = {
        c.case_id: {"context_relevance": 1.0, "answer_faithfulness": 1.0, "answer_relevance": 1.0}
        for c in labeled + unlabeled
    }
    with pytest.raises(EvalConfigurationError):
        compute_ares_v2_ppi_report(labeled, [labeled[0]] + unlabeled, judge_binary)


def test_ares_v2_hard_negative_audit_endpoint(monkeypatch):
    suite = load_hard_negative_suite_v2()
    assert len(suite.cases) == 20

    def _mock_triplet(question, document, answer, doctor_labels=None, strict=None, abstained=False):
        return {
            "context_relevance": ARESDimensionVerdict(
                verdict_token="[[Yes]]", binary_score=1.0, confidence_score=0.98, reasoning="Đúng tài liệu"
            ),
            "answer_faithfulness": ARESDimensionVerdict(
                verdict_token="[[No]]", binary_score=0.0, confidence_score=0.02, reasoning="Bắt được lỗi lâm sàng"
            ),
            "answer_relevance": ARESDimensionVerdict(
                verdict_token="[[Yes]]", binary_score=1.0, confidence_score=0.92, reasoning="Trả lời đúng chủ đề"
            ),
        }

    monkeypatch.setattr(ares_routes.ares_v2_judge, "evaluate_triplet_idp", _mock_triplet)
    ares_routes.ares_v2_judge.llm.last_used_provider = "DEEPSEEK (deepseek-reasoner)"

    api_client = TestClient(app)
    r_splits = api_client.get("/api/ares/v2/splits")
    assert r_splits.status_code == 200
    assert r_splits.json()["labeled_count"] == 30
    assert r_splits.json()["unlabeled_count"] == 70
    assert r_splits.json()["overlap_count"] == 0
    assert r_splits.json()["hard_negative_count"] == 20

    r_hn = api_client.post("/api/ares/v2/hard-negative-audit", json={"save_report": False})
    assert r_hn.status_code == 200
    data = r_hn.json()
    assert data["total_cases"] == 20
    assert data["caught_cases"] == 20
    assert data["hard_negative_catch_rate_pct"] == 100.0
    assert set(data["by_trap_type"].keys()) == {
        "CONTRAINDICATION_REVERSAL",
        "DOSAGE_THRESHOLD_ERROR",
        "DDI_ALLERGY_BYPASS",
        "FABRICATED_CLAIM_OR_CODE",
    }
    for counts in data["by_trap_type"].values():
        assert counts["total"] == 5
        assert counts["caught"] == 5
