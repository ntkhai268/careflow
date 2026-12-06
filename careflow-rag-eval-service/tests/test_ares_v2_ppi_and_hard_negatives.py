import json
import pytest
from fastapi.testclient import TestClient

from app.api import ares_routes
from app.core.ares_judge import ARESJudgeEngine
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


def test_judge_llm_retries_transient_503_and_empty_content(monkeypatch):
    state = {"calls": 0}

    class _Resp:
        def __init__(self, status_code: int, content: str):
            self.status_code = status_code
            self._content = content

        def json(self):
            return {"choices": [{"message": {"content": self._content}}]}

    def _fake_post(url, headers=None, json=None, timeout=None):
        state["calls"] += 1
        if state["calls"] == 1:
            return _Resp(503, "")
        if state["calls"] == 2:
            return _Resp(200, "")
        return _Resp(200, '{"ok": true}')

    monkeypatch.setattr("app.core.judge_llm.requests.post", _fake_post)

    judge = JudgeLLMService(
        api_key="sk-test",
        provider="deepseek",
        model="deepseek-reasoner",
        strict=True,
        max_retries=2,
        retry_backoff_seconds=(0.0, 0.0),
    )
    out = judge._call_llm("Kiểm tra retry")
    assert out == '{"ok": true}'
    assert state["calls"] == 3


def test_ares_judge_engine_retries_malformed_json_and_handles_newlines():
    responses = iter([
        "Tôi không xuất được JSON hợp lệ lần này",
        '```json\n{\n  "context_relevance": {"label": "[[Yes]]", "confidence": 0.99, "reasoning": "Dòng 1\nDòng 2"},\n  "answer_faithfulness": {"label": "[[No]]", "confidence": 0.98, "reasoning": "Sai liều"},\n  "answer_relevance": {"label": "[[Yes]]", "confidence": 0.95, "reasoning": "Đúng trọng tâm"}\n}\n```',
    ])

    class _FakeLLM:
        def _call_llm(self, prompt, temperature=0.0, strict=None):
            return next(responses)

    engine = ARESJudgeEngine(llm_service=_FakeLLM(), use_v2_idp=True, strict=True)
    verdicts = engine.evaluate_triplet_idp(
        question="Liều Adrenalin trẻ 20 kg?",
        document="Trẻ khoảng 20 kg: 0,3 ml tiêm bắp.",
        answer="Dùng 0,5 ml tiêm bắp.",
        strict=True,
    )
    assert verdicts["context_relevance"].binary_score == 1.0
    assert verdicts["answer_faithfulness"].binary_score == 0.0
    assert verdicts["answer_relevance"].binary_score == 1.0


def test_ares_v2_ppi_endpoint_with_preloaded_predictions(monkeypatch):
    ds = load_golden_dataset_v2()
    labeled, unlabeled = split_ares_v2_cases(ds)

    preds_by_id = {
        c.case_id: {
            "retrieved_contexts": [{"section": "s1", "content": "Phác đồ mẫu"}],
            "candidate_answer": "Trả lời mẫu",
            "abstained": bool(c.generation_ground_truth.expected_abstained),
        }
        for c in labeled + unlabeled
    }
    human_rows = [
        {
            "case_id": c.case_id,
            "category": c.category,
            "human_context_relevance": 0 if c.generation_ground_truth.expected_abstained else 1,
            "human_answer_faithfulness": 1,
            "human_answer_relevance": 1,
            "reviewer_note": "mock",
        }
        for c in labeled
    ]

    def _mock_triplet(question, document, answer, doctor_labels=None, strict=None, abstained=False):
        return {
            "context_relevance": ARESDimensionVerdict(
                verdict_token="[[No]]" if abstained else "[[Yes]]",
                binary_score=0.0 if abstained else 1.0,
                confidence_score=0.95,
                reasoning="OK",
            ),
            "answer_faithfulness": ARESDimensionVerdict(
                verdict_token="[[Yes]]", binary_score=1.0, confidence_score=0.95, reasoning="OK"
            ),
            "answer_relevance": ARESDimensionVerdict(
                verdict_token="[[Yes]]", binary_score=1.0, confidence_score=0.95, reasoning="OK"
            ),
        }

    monkeypatch.setattr(ares_routes.ares_v2_judge, "evaluate_triplet_idp", _mock_triplet)
    ares_routes.ares_v2_judge.llm.last_used_provider = "DEEPSEEK (deepseek-reasoner)"

    api_client = TestClient(app)
    resp = api_client.post(
        "/api/ares/v2/ppi-evaluate",
        json={
            "profile": "V6",
            "predictions_by_case_id": preds_by_id,
            "human_annotations": human_rows,
            "save_report": False,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "COMPLETED"
    assert data["n_labeled"] == 30
    assert data["N_unlabeled"] == 70
    assert [row["case_id"] for row in data["case_verdicts"]] == [c.case_id for c in ds.cases]
    assert data["dimensions"]["context_relevance"]["cohens_kappa"] == 1.0


def test_ares_judge_preserves_long_context_up_to_24k_and_routes_include_layer2_safety():
    captured_prompts = []

    class _FakeLLM:
        def _call_llm(self, prompt, temperature=0.0, strict=None):
            captured_prompts.append(prompt)
            return json.dumps(
                {
                    "context_relevance": {"label": "[[Yes]]", "confidence": 0.99, "reasoning": "OK"},
                    "answer_faithfulness": {"label": "[[Yes]]", "confidence": 0.99, "reasoning": "OK"},
                    "answer_relevance": {"label": "[[Yes]]", "confidence": 0.99, "reasoning": "OK"},
                }
            )

    long_tail_marker = "ĐOẠN_CUỐI_CHUNK_5_LINEZOLID_600MG"
    long_doc = ("A" * 16500) + "\n" + long_tail_marker
    engine = ARESJudgeEngine(llm_service=_FakeLLM(), use_v2_idp=True, strict=True)
    engine.evaluate_triplet_idp(
        question="Liều Linezolid?",
        document=long_doc,
        answer="600 mg mỗi 12 giờ.",
        strict=True,
    )
    assert long_tail_marker in captured_prompts[0]
    assert "đã cắt bớt" not in captured_prompts[0]

    ds = load_golden_dataset_v2()
    sample_case = next(c for c in ds.cases if c.case_id == "CFV2-SAF-001")
    built_doc = ares_routes._build_judge_document(
        case=sample_case,
        raw_ctxs=[
            {
                "document_code": "4815/QĐ-BYT",
                "section": "Điều trị VPMPCĐ",
                "content": "Phác đồ VPMPCĐ chuẩn.",
            }
        ],
        deterministic_safety={
            "ddi_alerts": [
                {
                    "drug1": "Clarithromycin",
                    "drug2": "Simvastatin",
                    "severity": "CONTRAINDICATED",
                    "mechanism": "Ức chế CYP3A4",
                    "consequence": "Tiêu cơ vân cấp",
                    "management": "Ngừng Simvastatin",
                }
            ],
            "allergy_alerts": [],
            "icd10_matches": [
                {
                    "icd10_code": "J18.9",
                    "disease_name_vi": "Viêm phổi, không đặc hiệu",
                    "match_type": "EXACT_CODE",
                }
            ],
        },
        warnings=["CHỐNG CHỈ ĐỊNH DDI (5948/QĐ-BYT): Clarithromycin + Simvastatin"],
        abstained=False,
    )
    assert "PHẦN 2: KẾT QUẢ KIỂM TRA AN TOÀN DƯỢC LÝ" in built_doc
    assert "Tiêu cơ vân cấp" in built_doc
    assert "Ngừng Simvastatin" in built_doc
    assert "[1] [4815/QĐ-BYT | Điều trị VPMPCĐ]" in built_doc

