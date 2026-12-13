import json
import uuid

import httpx
import pytest

from app.core.ablation_profiles import get_ablation_profile
from app.core.exceptions import RagServiceUnavailableError
from app.core.rag_debug_client import RagDebugClient, RagDebugRequestPayload


def test_rag_debug_client_serializes_and_unwraps_api_response():
    captured = {}

    def _handler(request: httpx.Request) -> httpx.Response:
        captured["auth"] = request.headers.get("Authorization")
        captured["url"] = str(request.url)
        captured["body"] = json.loads(request.content.decode("utf-8"))
        chunk_id = str(uuid.uuid4())
        return httpx.Response(
            200,
            json={
                "status": 200,
                "message": "OK",
                "data": {
                    "interactionId": "int-001",
                    "mode": "LLM_PROVIDER",
                    "abstained": False,
                    "top1RerankScore": 0.91,
                    "abstentionThreshold": 0.35,
                    "cleanQuestion": "Điều trị VPCĐ",
                    "retrievedChunks": [
                        {
                            "chunkId": chunk_id,
                            "parentChunkId": chunk_id,
                            "documentCode": "4815/QĐ-BYT",
                            "sectionTitle": "3.2",
                            "childContent": "Nội dung child",
                            "parentContent": "Nội dung parent",
                            "rrfScore": 0.032,
                            "rerankScore": 0.91,
                        }
                    ],
                    "generatedAnswer": "Kháng sinh Amoxicillin/Acid clavulanic [1].",
                    "citedIndices": [1],
                    "invalidCitationIndices": [],
                    "warnings": [],
                    "latencyBreakdown": {"totalMs": 850, "rerankMs": 28, "llmMs": 710},
                },
            },
        )

    transport = httpx.MockTransport(_handler)
    http_client = httpx.Client(transport=transport)
    client = RagDebugClient(
        base_url="http://127.0.0.1:8092",
        bearer_token="careflow-rag-v2-eval-secret-token-32chars-minimum",
        http_client=http_client,
    )

    v6 = get_ablation_profile("V6")
    resp = client.debug_rag(
        RagDebugRequestPayload(
            question="Điều trị VPCĐ",
            specialty="HO_HAP",
            prescribed_drugs=["Amoxicillin"],
            generate_answer=True,
            ablation=v6.flags,
        )
    )

    assert captured["auth"] == "Bearer careflow-rag-v2-eval-secret-token-32chars-minimum"
    assert captured["url"] == "http://127.0.0.1:8092/api/ai/internal/rag-debug"
    assert captured["body"]["ablation"]["useReranker"] is True
    assert captured["body"]["ablation"]["useAbstentionGate"] is True
    assert captured["body"]["prescribedDrugs"] == ["Amoxicillin"]

    assert resp.mode == "LLM_PROVIDER"
    assert resp.abstained is False
    assert resp.top1_rerank_score == 0.91
    assert len(resp.retrieved_chunks) == 1
    assert resp.retrieved_chunks[0].document_code == "4815/QĐ-BYT"
    assert resp.latency_breakdown is not None
    assert resp.latency_breakdown.total_ms == 850


@pytest.mark.parametrize("status_code", [401, 403, 503])
def test_rag_debug_client_fails_fast_on_auth_or_service_error(status_code):
    transport = httpx.MockTransport(lambda req: httpx.Response(status_code, text="error"))
    client = RagDebugClient(
        base_url="http://127.0.0.1:8092",
        bearer_token="test-token-32-chars-minimum-123456",
        http_client=httpx.Client(transport=transport),
        retry_backoff_seconds=(0.0, 0.0),
    )

    with pytest.raises(RagServiceUnavailableError):
        client.debug_rag(RagDebugRequestPayload(question="test"))


def test_rag_debug_client_retries_transient_503_and_recovers():
    attempts = {"count": 0}

    def _handler(_request: httpx.Request) -> httpx.Response:
        attempts["count"] += 1
        if attempts["count"] < 2:
            return httpx.Response(503, text="temporary")
        return httpx.Response(
            200,
            json={
                "status": 200,
                "message": "OK",
                "data": {
                    "interactionId": "int-retry",
                    "mode": "RETRIEVAL_ONLY",
                    "abstained": False,
                    "top1RerankScore": 0.88,
                    "abstentionThreshold": 0.35,
                    "retrievedChunks": [],
                    "citedIndices": [],
                    "invalidCitationIndices": [],
                    "warnings": [],
                },
            },
        )

    client = RagDebugClient(
        base_url="http://127.0.0.1:8092",
        bearer_token="test-token-32-chars-minimum-123456",
        http_client=httpx.Client(transport=httpx.MockTransport(_handler)),
        max_transient_retries=2,
        retry_backoff_seconds=(0.0, 0.0),
    )
    resp = client.debug_rag(RagDebugRequestPayload(question="test"))
    assert attempts["count"] == 2
    assert resp.interaction_id == "int-retry"
