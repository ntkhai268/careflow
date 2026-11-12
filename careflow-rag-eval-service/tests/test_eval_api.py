from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_get_cases_api():
    response = client.get("/api/eval/cases")
    assert response.status_code == 200
    cases = response.json()
    assert isinstance(cases, list)
    assert len(cases) >= 5
    assert cases[0]["id"] == "TC-CAP-01"

def test_get_single_case_api():
    response = client.get("/api/eval/cases/TC-CAP-01")
    assert response.status_code == 200
    case = response.json()
    assert case["id"] == "TC-CAP-01"
    assert case["specialty"] == "HO_HAP"

def test_run_eval_api_with_case_id():
    payload = {
        "case_id": "TC-CAP-01",
        "question": "Bệnh nhân nam 58 tuổi, sốt cao 39 độ, ho có đờm rỉ sét...",
        "specialty": "HO_HAP"
    }
    response = client.post("/api/eval/run", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "result" in data
    res = data["result"]
    assert res["case_id"] == "TC-CAP-01"
    assert "scores" in res
    assert res["scores"]["faithfulness"] >= 0.0
    assert res["scores"]["answer_relevance"] >= 0.0
    assert res["scores"]["context_precision"] >= 0.0
    assert len(res["claims"]) > 0

def test_get_summary_api():
    response = client.get("/api/eval/summary")
    assert response.status_code == 200
    summary = response.json()
    assert summary["total_cases"] >= 5
    assert summary["avg_faithfulness"] > 0.0
    assert summary["pass_rate_percent"] >= 80.0
