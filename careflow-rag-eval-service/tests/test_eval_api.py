from fastapi.testclient import TestClient

from app.api import eval_routes
from app.core.exceptions import RagServiceUnavailableError
from app.main import app
from app.models.dataset import ClaimItem, RetrievedChunk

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


def test_run_eval_api_with_case_id(monkeypatch):
    sample_chunks = [
        RetrievedChunk(
            id="6ee62447-2b2f-5aca-8d16-47e74599385d",
            section="[4815/QĐ-BYT] Điều trị ngoại trú",
            content="Amoxicillin/Acid clavulanic 1g x 2 lần/ngày hoặc Cefuroxim 500mg x 2 lần/ngày cho bệnh nhân CURB-65 thấp.",
            rank=1,
            score=0.95,
            is_relevant=True,
        )
    ]

    monkeypatch.setattr(
        eval_routes.retriever_service,
        "retrieve_top_k",
        lambda query, specialty, k=5: list(sample_chunks),
    )
    eval_routes.retriever_service.last_retrieval_source = "PGVECTOR_DB_5433"
    monkeypatch.setattr(
        eval_routes.judge_service,
        "_call_llm",
        lambda prompt, temperature=0.0, strict=None: "Dùng Amoxicillin/Acid clavulanic 1g x 2 lần/ngày.",
    )
    monkeypatch.setattr(
        eval_routes.judge_service,
        "extract_claims",
        lambda question, answer: ["Dùng Amoxicillin/Acid clavulanic 1g x 2 lần/ngày"],
    )
    monkeypatch.setattr(
        eval_routes.judge_service,
        "verify_claims",
        lambda context, claims, question=None: [
            ClaimItem(
                statement=claims[0],
                is_supported=True,
                citation="4815/QĐ-BYT",
                reasoning="Khớp phác đồ",
            )
        ],
    )
    monkeypatch.setattr(
        eval_routes.judge_service,
        "generate_potential_questions",
        lambda answer, n=2: ["Kháng sinh ngoại trú VPMPCĐ là gì?"],
    )
    monkeypatch.setattr(eval_routes.judge_service, "get_embedding", lambda text: None)
    eval_routes.judge_service.last_used_provider = "DEEPSEEK (deepseek-reasoner)"

    payload = {
        "case_id": "TC-CAP-01",
        "question": "Bệnh nhân nam 58 tuổi, sốt cao 39 độ, ho có đờm rỉ sét...",
        "specialty": "HO_HAP",
    }
    response = client.post("/api/eval/run", json=payload)
    assert response.status_code == 200
    data = response.json()
    res = data["result"]
    assert res["case_id"] == "TC-CAP-01"
    assert res["retrieval_source"] == "PGVECTOR_DB_5433"
    assert res["scores"]["faithfulness"] == 1.0
    assert res["scores"]["answer_relevance"] >= 0.0
    assert res["scores"]["context_precision"] >= 0.0
    assert len(res["claims"]) == 1


def test_run_eval_api_returns_503_when_db_unavailable(monkeypatch):
    def _raise_unavailable(query, specialty, k=5):
        raise RagServiceUnavailableError("PostgreSQL 127.0.0.1:5433 không khả dụng")

    monkeypatch.setattr(eval_routes.retriever_service, "retrieve_top_k", _raise_unavailable)

    payload = {
        "case_id": "TC-CAP-01",
        "question": "Bệnh nhân nam 58 tuổi, viêm phổi cộng đồng...",
        "specialty": "HO_HAP",
    }
    response = client.post("/api/eval/run", json=payload)
    assert response.status_code == 503
    assert "không khả dụng" in response.json()["detail"]


def test_get_summary_api():
    response = client.get("/api/eval/summary")
    assert response.status_code == 200
    summary = response.json()
    assert summary["total_cases"] >= 5
    assert 0.0 <= summary["avg_faithfulness"] <= 1.0
    assert 0.0 <= summary["pass_rate_percent"] <= 100.0
    assert all("judge_provider" in c and "retrieval_source" in c for c in summary["cases"])
