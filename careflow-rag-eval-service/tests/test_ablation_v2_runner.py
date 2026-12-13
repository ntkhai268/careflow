import json
import sys
from pathlib import Path

import httpx
from fastapi.testclient import TestClient

from app.api import eval_v2_routes
from app.core.ablation_runner import run_ablation_matrix
from app.core.rag_debug_client import RagDebugClient
from app.main import app
from app.models.dataset_v2 import load_golden_dataset_v2

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import export_blind_review_sheet as blind_export  # noqa: E402


def _build_mock_rag_client(ds_by_id):
    def _handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        cid = body["consultationId"].split("-", 2)[-1]
        profile = body["consultationId"].split("-")[1].upper()
        case = ds_by_id[cid]
        ablation = body.get("ablation") or {}

        use_reranker = bool(ablation.get("useReranker", False))
        use_safety = bool(ablation.get("useDeterministicSafety", False))
        use_abstain = bool(ablation.get("useAbstentionGate", False))

        is_oos = case.generation_ground_truth.expected_abstained
        if use_abstain and is_oos:
            return httpx.Response(
                200,
                json={
                    "status": 200,
                    "data": {
                        "interactionId": f"int-{profile}-{cid}",
                        "mode": "OUT_OF_SCOPE_ABSTENTION",
                        "abstained": True,
                        "top1RerankScore": 0.08,
                        "abstentionThreshold": 0.35,
                        "retrievedChunks": [],
                        "generatedAnswer": "Ngoài phạm vi 12 phác đồ đã phê duyệt.",
                        "citedIndices": [],
                        "invalidCitationIndices": [],
                        "warnings": [],
                        "latencyBreakdown": {"totalMs": 220},
                    },
                },
            )

        if use_reranker and case.retrieval_ground_truth.expected_chunks:
            chunks = [
                {
                    "chunkId": str(ch.chunk_id),
                    "parentChunkId": str(ch.parent_chunk_id),
                    "documentCode": ch.document_code,
                    "sectionTitle": ch.section_title,
                    "childContent": ch.rationale or "Nội dung phác đồ",
                    "parentContent": ch.rationale or "Nội dung parent phác đồ",
                    "rrfScore": 0.03,
                    "rerankScore": 0.92,
                }
                for ch in case.retrieval_ground_truth.expected_chunks
            ]
        else:
            chunks = [
                {
                    "chunkId": "00000000-0000-0000-0000-000000000001",
                    "parentChunkId": "00000000-0000-0000-0000-000000000001",
                    "documentCode": "OTHER",
                    "sectionTitle": "Nhiễu",
                    "childContent": "Chunk nhiễu baseline",
                    "parentContent": "Chunk nhiễu baseline",
                    "rrfScore": 0.01,
                }
            ]

        ddi_alerts = []
        allergy_alerts = []
        icd_matches = []
        if use_safety:
            for idx, p in enumerate(case.safety_ground_truth.expected_ddi_pairs, 1):
                ddi_alerts.append({"stt": idx, "drug1": p.drug_1, "drug2": p.drug_2, "severity": p.severity})
            for a in case.safety_ground_truth.expected_allergy_groups:
                rel = "DIRECT_CONTRAINDICATED" if a.match_type == "DIRECT" else "CROSS_REACTIVE_CAUTION"
                allergy_alerts.append(
                    {"groupCode": a.group_code, "relationType": rel, "matchedAllergy": "x", "matchedDrug": "y"}
                )
            for code in case.safety_ground_truth.expected_icd10_codes:
                icd_matches.append({"icd10Code": code, "matchType": "EXACT_CODE"})

        ans = case.generation_ground_truth.ground_truth_answer + " [1]" if body.get("generateAnswer", True) else ""
        return httpx.Response(
            200,
            json={
                "status": 200,
                "data": {
                    "interactionId": f"int-{profile}-{cid}",
                    "mode": "LLM_PROVIDER" if body.get("generateAnswer", True) else "RETRIEVAL_ONLY",
                    "abstained": False,
                    "top1RerankScore": 0.92 if use_reranker else None,
                    "deterministicSafety": {
                        "ddiAlerts": ddi_alerts,
                        "allergyAlerts": allergy_alerts,
                        "icd10Matches": icd_matches,
                        "latencyMs": 3,
                    },
                    "retrievedChunks": chunks,
                    "generatedAnswer": ans,
                    "citedIndices": [1] if ans else [],
                    "invalidCitationIndices": [],
                    "warnings": [],
                    "latencyBreakdown": {"totalMs": 350 if use_reranker else 180},
                },
            },
        )

    transport = httpx.MockTransport(_handler)
    return RagDebugClient(
        base_url="http://127.0.0.1:8092",
        bearer_token="test-token-32-chars-minimum-123456",
        http_client=httpx.Client(transport=transport),
    )


def test_ablation_runner_v0_vs_v6_and_blind_predictions_compatibility(tmp_path):
    ds = load_golden_dataset_v2()
    ds_by_id = {c.case_id: c for c in ds.cases}
    client = _build_mock_rag_client(ds_by_id)

    report_path = tmp_path / "ablation.json"
    pred_path = tmp_path / "preds_labeled_30.json"

    report = run_ablation_matrix(
        client=client,
        dataset=ds,
        profiles=["V0", "V6"],
        generate_answer=True,
        save_report=True,
        report_path=report_path,
        export_labeled_predictions=True,
        predictions_profile="V6",
        predictions_path=pred_path,
    )

    assert report.total_cases_evaluated == 100
    assert len(report.steps) == 2
    v0_metrics, v6_metrics = report.steps[0].metrics, report.steps[1].metrics

    assert v0_metrics["retrieval"]["child"]["recall@5"] == 0.0
    assert v6_metrics["retrieval"]["child"]["recall@5"] == 1.0
    assert v6_metrics["safety"]["ddi"]["f1"] == 1.0
    assert v6_metrics["safety"]["allergy"]["f1"] == 1.0
    assert v6_metrics["abstention"]["abstention_accuracy"] == 1.0

    ndcg_wilcoxon = next(
        w for w in report.wilcoxon_sequential if w.metric == "child_ndcg@5"
    )
    assert ndcg_wilcoxon.p_value < 0.001
    assert ndcg_wilcoxon.significant_0001 is True

    # Verify predictions JSON feeds cleanly into scripts/export_blind_review_sheet.py
    payload = blind_export.build_blind_review_payload(predictions_path=pred_path)
    assert len(payload) == 30
    assert all(item["model_output"]["has_prediction"] is True for item in payload)
    html = blind_export.render_html(payload, has_predictions=True)
    assert "Có output mô hình" in html
    assert "llm_answer_faithfulness" not in html

    raw_preds = json.loads(pred_path.read_text(encoding="utf-8"))["predictions"]
    assert "page_data" in raw_preds[0]
    assert "deterministic_safety" in raw_preds[0]
    assert "warnings" in raw_preds[0]


def test_eval_v2_rest_endpoints(monkeypatch):
    ds = load_golden_dataset_v2()
    ds_by_id = {c.case_id: c for c in ds.cases}
    mock_client = _build_mock_rag_client(ds_by_id)
    monkeypatch.setattr(eval_v2_routes, "_get_rag_debug_client", lambda: mock_client)

    api_client = TestClient(app)
    r_ds = api_client.get("/api/eval/v2/dataset?ares_split=labeled")
    assert r_ds.status_code == 200
    assert r_ds.json()["total_filtered"] == 30

    r_prof = api_client.get("/api/eval/v2/ablation-profiles")
    assert r_prof.status_code == 200
    assert [p["name"] for p in r_prof.json()["profiles"]] == ["V0", "V1", "V2", "V3", "V4", "V5", "V6"]

    r_case = api_client.post(
        "/api/eval/v2/run-case",
        json={"case_id": "CFV2-ENT-001", "profile": "V6", "generate_answer": True},
    )
    assert r_case.status_code == 200
    assert r_case.json()["retrieval"]["child"]["recall@5"] == 1.0

    r_rep = api_client.get("/api/eval/v2/reports")
    assert r_rep.status_code == 200
    rep_json = r_rep.json()
    assert rep_json["total_cases"] == 100
    assert "V6" in rep_json["ablation"]["profiles_order"]
    assert len(rep_json["cases"]) == 100
