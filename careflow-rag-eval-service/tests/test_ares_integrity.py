import json

import numpy as np
import pytest
from scipy.stats import binomtest

from app.core.ares_judge import ARESJudgeEngine
from app.core.ares_ppi import binomial_iid, compute_ares_metric_statistical_bounds
from app.core.exceptions import EvalConfigurationError, RagServiceUnavailableError


def verdicts():
    return {k: {"label": "[[Yes]]", "confidence": 0.8, "reasoning": "Supported"}
            for k in ("context_relevance", "answer_faithfulness", "answer_relevance")}


class Stub:
    def __init__(self, outputs):
        self.outputs = iter(outputs)
        self.calls = 0

    def _call_llm(self, *args, **kwargs):
        self.calls += 1
        return json.dumps(next(self.outputs))


@pytest.mark.parametrize("value", [None, "", "unknown", "[[Yes]] [[No]]", "Yes", 1])
def test_invalid_label_never_becomes_yes(value):
    payload = verdicts()
    if value is None:
        payload["answer_faithfulness"].pop("label")
    else:
        payload["answer_faithfulness"]["label"] = value
    engine = ARESJudgeEngine(Stub([payload] * 3), strict=True)
    with pytest.raises(RagServiceUnavailableError):
        engine.evaluate_triplet_idp("Q", "C", "A", strict=True)


def test_invalid_label_is_retried_and_valid_result_retained():
    bad = verdicts()
    bad["context_relevance"] = {}
    llm = Stub([bad, verdicts()])
    result = ARESJudgeEngine(llm, strict=True).evaluate_triplet_idp("Q", "C", "A")
    assert llm.calls == 2
    assert result["context_relevance"].binary_score == 1


def test_oversized_document_is_rejected_not_silently_cut():
    with pytest.raises(RagServiceUnavailableError):
        ARESJudgeEngine._truncate_document("evidence tail", max_chars=4)


@pytest.mark.parametrize("k,n", [(0, 30), (1, 30), (20, 30), (29, 30), (30, 30)])
def test_binomial_ci_matches_clopper_pearson(k, n):
    expected = binomtest(k, n).proportion_ci(.95, method="exact")
    assert np.allclose(binomial_iid(n, .05, k / n), [expected.low, expected.high], atol=1e-10)


def test_raw_ppi_is_preserved_before_clipping():
    report = compute_ares_metric_statistical_bounds([0, 0], [1, 1], [0, 0])
    assert report["ppi_estimate_raw"] == -1
    assert report["ppi_estimate"] == 0
    assert report["reference_mean"] == 0


@pytest.mark.parametrize("y,pred,unlabeled", [([], [], [1]), ([0, 1], [1], [0]),
                                           ([0, 1], [0, float('nan')], [0]),
                                           ([0, 1], [0, 1], [])])
def test_invalid_statistical_inputs_are_rejected(y, pred, unlabeled):
    with pytest.raises(EvalConfigurationError):
        compute_ares_metric_statistical_bounds(y, pred, unlabeled)


@pytest.mark.parametrize("confidence", [float("nan"), 1.2, -0.1, "0.9", True])
def test_invalid_confidence_is_rejected(confidence):
    payload = verdicts()
    payload["context_relevance"]["confidence"] = confidence
    with pytest.raises(RagServiceUnavailableError):
        ARESJudgeEngine(Stub([payload] * 3), strict=True).evaluate_triplet_idp("Q", "C", "A")


def test_context_keeps_patient_and_does_not_claim_absolute_safety():
    from app.api.ares_routes import _build_judge_document
    from app.models.dataset_v2 import load_golden_dataset_v2

    case = load_golden_dataset_v2().cases[0]
    document = _build_judge_document(case, [], page_data="PATIENT_MARKER", abstained=True)
    assert "PATIENT_MARKER" in document
    assert "100%" not in document
    assert "abstained" in document
    assert "Snapshot không cung cấp" in document


def test_ai_reference_is_not_reported_as_independent_expert():
    from app.core.ares_ppi import compute_ares_v2_ppi_report
    from app.models.dataset_v2 import load_golden_dataset_v2, split_ares_v2_cases

    labeled, unlabeled = split_ares_v2_cases(load_golden_dataset_v2())
    judge = {c.case_id: {k: 1 for k in verdicts()} for c in labeled + unlabeled}
    rows = [{"case_id": c.case_id, "label_source": "ai", **{"human_" + k: 1 for k in verdicts()}} for c in labeled]
    report = compute_ares_v2_ppi_report(labeled, unlabeled, judge, rows)
    assert report["status"] == "COMPLETED"
    assert report["reference_label_source"] == "AI_REFERENCE"
    assert report["independent_expert_labels_verified"] is False


def test_snapshot_hash_changes_with_answer():
    first = ARESJudgeEngine.build_snapshot("Q", "C", "A")
    second = ARESJudgeEngine.build_snapshot("Q", "C", "B")
    assert first["snapshot_sha256"] != second["snapshot_sha256"]
    assert first["document_truncated"] is False


def test_mismatched_reference_snapshot_is_rejected_before_judge(monkeypatch):
    from fastapi.testclient import TestClient
    from app.api import ares_routes
    from app.main import app
    from app.models.dataset_v2 import load_golden_dataset_v2

    case = load_golden_dataset_v2().cases[0]

    def no_call(*args, **kwargs):
        raise AssertionError("Do not spend a judge request on mismatched labels")

    monkeypatch.setattr(ares_routes.ares_v2_judge, "evaluate_triplet_idp", no_call)
    response = TestClient(app).post("/api/ares/v2/ppi-evaluate", json={
        "case_ids": [case.case_id], "save_report": False,
        "predictions_by_case_id": {case.case_id: {"retrieved_contexts": [], "candidate_answer": "A"}},
        "human_annotations": [{"case_id": case.case_id, "snapshot_sha256": "different-snapshot"}],
    })
    assert response.status_code == 400


def test_duplicate_reference_id_is_rejected():
    from app.core.ares_ppi import compute_ares_v2_ppi_report
    from app.models.dataset_v2 import load_golden_dataset_v2, split_ares_v2_cases

    labeled, unlabeled = split_ares_v2_cases(load_golden_dataset_v2())
    judge = {c.case_id: {k: 1 for k in verdicts()} for c in labeled + unlabeled}
    duplicate = [{"case_id": labeled[0].case_id}] * 2
    with pytest.raises(EvalConfigurationError, match="trùng"):
        compute_ares_v2_ppi_report(labeled, unlabeled, judge, duplicate)
