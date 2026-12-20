import json

import pytest

from app.core.exceptions import RagServiceUnavailableError
from app.core.ragas_evaluator import GeminiRagasEmbeddings, RagasEvaluator
from app.models.dataset import RetrievedChunk


class ScriptedJudge:
    gemini_api_key = "unused-test-key"
    last_used_provider = "MOCK"

    def __init__(self, responses):
        self.responses = iter(responses)
        self.prompts = []

    def _call_llm(self, prompt, **kwargs):
        assert kwargs["strict"] is True
        self.prompts.append(prompt)
        return json.dumps(next(self.responses))


class TestEmbeddings:
    model = "test-embeddings"

    def embed_query(self, text):
        return [1.0, 0.0]

    def embed_documents(self, texts):
        return [self.embed_query(t) for t in texts]


def metric_responses(with_reference=True):
    responses = [
        {"statements": ["Claim A", "Claim B"]},
        {"statements": [
            {"statement": "Claim A", "reason": "Supported", "verdict": 1},
            {"statement": "Claim B", "reason": "Contradicted", "verdict": 0},
        ]},
        {"reason": "Relevant", "verdict": 1},
        {"reason": "Irrelevant", "verdict": 0},
        {"reason": "Relevant", "verdict": 1},
    ]
    if with_reference:
        responses.append({"classifications": [
            {"statement": "Reference A", "reason": "Present", "attributed": 1},
            {"statement": "Reference B", "reason": "Missing", "attributed": 0},
        ]})
    responses.extend([{"question": "Question?", "noncommittal": 0}] * 3)
    return responses


def test_official_metrics_use_judge_labels_and_reference():
    judge = ScriptedJudge(metric_responses())
    evaluator = RagasEvaluator(judge, embeddings=TestEmbeddings())
    result = evaluator.evaluate("Question?", "Response-only marker", ["Source A", "Source B", "Source C"], "Reference-only marker")
    assert result["scores"] == {"faithfulness": 0.5, "context_precision": 0.8333,
                                "context_recall": 0.5, "answer_relevance": 1.0}
    assert [v["verdict"] for v in result["details"]["precision_verdicts"]] == [1, 0, 1]
    assert result["details"]["recall_classifications"][1]["attributed"] == 0
    assert result["claims"][1].is_supported is False
    assert result["details"]["fallback_used"] is False
    precision_calls = [c for c in evaluator.llm.calls if c["metric"] == "context_precision"]
    assert all("Reference-only marker" in c["prompt"] and "Response-only marker" not in c["prompt"] for c in precision_calls)
    recall_call = next(c for c in evaluator.llm.calls if c["metric"] == "context_recall")
    assert "Reference-only marker" in recall_call["prompt"] and "Response-only marker" not in recall_call["prompt"]
    assert len([c for c in evaluator.llm.calls if c["metric"] == "answer_relevance"]) == 3


def test_no_reference_does_not_invent_recall():
    evaluator = RagasEvaluator(ScriptedJudge(metric_responses(False)), embeddings=TestEmbeddings())
    result = evaluator.evaluate("Question?", "Response", ["A", "B", "C"])
    assert result["scores"]["context_recall"] is None
    assert result["details"]["precision_variant"] == "LLMContextPrecisionWithoutReference"
    assert not any(c["metric"] == "context_recall" for c in evaluator.llm.calls)


def test_failed_judge_does_not_return_keyword_scores():
    judge = ScriptedJudge([])

    def unavailable(*args, **kwargs):
        raise RagServiceUnavailableError("test unavailable")

    judge._call_llm = unavailable
    with pytest.raises(RagServiceUnavailableError):
        RagasEvaluator(judge, embeddings=TestEmbeddings()).evaluate("Q", "A", ["C"], "R")


def test_embedding_failure_raises_instead_of_lexical_fallback(monkeypatch):
    class Failure:
        status_code = 429

    monkeypatch.setattr("app.core.ragas_evaluator.requests.post", lambda *args, **kwargs: Failure())
    with pytest.raises(RagServiceUnavailableError, match="429"):
        GeminiRagasEmbeddings("test-key").embed_query("Do not truncate this input")


@pytest.mark.parametrize("metric,value", [("faithfulness", 0.94), ("context_precision", 0.79),
                                         ("context_recall", 0.89), ("answer_relevance", 0.84)])
def test_each_threshold_can_prevent_pass(monkeypatch, metric, value):
    from types import SimpleNamespace
    from app.api import eval_routes

    scores = dict(faithfulness=1.0, context_precision=1.0, context_recall=1.0, answer_relevance=1.0)
    scores[metric] = value

    class Evaluator:
        def __init__(self, judge):
            self.llm = SimpleNamespace(calls=[{"provider": "test"}])

        def evaluate(self, **kwargs):
            return {"scores": scores, "claims": [], "details": {"precision_verdicts": []}}

    monkeypatch.setattr(eval_routes, "RagasEvaluator", Evaluator)
    result = eval_routes.evaluate_case_instance(
        "test", "Q", "test", ground_truth="R", provided_answer="A",
        provided_contexts=[RetrievedChunk(id="test", section="test", content="C", rank=1, score=1)],
    )
    assert result.status != "PASS"


def test_gemini_retries_rate_limit_and_filters_thinking(monkeypatch):
    from app.core.judge_llm import JudgeLLMService

    class Reply:
        def __init__(self, status):
            self.status_code = status

        def json(self):
            return {"candidates": [{"finishReason": "STOP", "content": {"parts": [
                {"text": "internal", "thought": True}, {"text": "result"}]}}]}

    replies = iter([Reply(429), Reply(200)])
    waits = []
    monkeypatch.setattr("app.core.judge_llm.requests.post", lambda *a, **kw: next(replies))
    monkeypatch.setattr("app.core.judge_llm.time.sleep", waits.append)
    judge = JudgeLLMService(provider="gemini", model="gemini-2.5-flash", api_key="test-key", max_retries=1)
    assert judge._call_gemini("test") == "result"
    assert waits == [20.0]


def test_gemini_does_not_accept_truncated_json(monkeypatch):
    from app.core.judge_llm import JudgeLLMService

    class Reply:
        status_code = 200

        def json(self):
            return {"candidates": [{"finishReason": "MAX_TOKENS", "content": {"parts": [{"text": "{"}]}}]}

    monkeypatch.setattr("app.core.judge_llm.requests.post", lambda *a, **kw: Reply())
    judge = JudgeLLMService(provider="gemini", model="gemini-2.5-flash", api_key="test-key")
    assert judge._call_gemini("test") is None
