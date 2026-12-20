"""Pinned RAGAS metrics; provider failures never become lexical fallback scores."""

import asyncio
import json
import math
import os
from importlib.metadata import version

# Disable optional analytics before importing RAGAS.
os.environ.setdefault("RAGAS_DO_NOT_TRACK", "true")

import requests
from langchain_core.outputs import Generation, LLMResult
from ragas.dataset_schema import SingleTurnSample
from ragas.embeddings.base import BaseRagasEmbeddings
from ragas.llms.base import BaseRagasLLM
from ragas.metrics import (
    Faithfulness,
    LLMContextPrecisionWithReference,
    LLMContextPrecisionWithoutReference,
    LLMContextRecall,
    ResponseRelevancy,
)
from ragas.run_config import RunConfig

from app.config import settings
from app.core.exceptions import RagServiceUnavailableError
from app.models.dataset import ClaimItem


class JudgeRagasLLM(BaseRagasLLM):
    def __init__(self, judge):
        super().__init__(run_config=RunConfig(timeout=180, max_retries=1))
        self.judge = judge
        self.metric = ""
        self.calls = []

    def generate_text(self, prompt, n=1, temperature=None, stop=None, callbacks=None):
        generations = []
        for _ in range(n):
            text = self.judge._call_llm(prompt.to_string(), temperature=0.0, strict=True)
            if not text:
                raise RagServiceUnavailableError("RAGAS judge không trả về kết quả.")
            self.calls.append({"metric": self.metric, "prompt": prompt.to_string(),
                               "response": text, "provider": self.judge.last_used_provider})
            generations.append(Generation(text=text))
        return LLMResult(generations=[generations])

    async def agenerate_text(self, prompt, n=1, temperature=None, stop=None, callbacks=None):
        return await asyncio.to_thread(self.generate_text, prompt, n, temperature, stop, callbacks)

    def is_finished(self, response):
        return True


class GeminiRagasEmbeddings(BaseRagasEmbeddings):
    """One fixed model for all vectors; no truncation or provider substitution."""

    def __init__(self, api_key, model=None):
        super().__init__()
        self.api_key = api_key
        self.model = model or settings.RAGAS_EMBEDDING_MODEL
        self.vectors = {}
        self.calls = []

    def embed_query(self, text):
        if text in self.vectors:
            return self.vectors[text]
        if not self.api_key:
            raise RagServiceUnavailableError("Thiếu cấu hình khóa embedding cho RAGAS.")
        try:
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:embedContent",
                headers={"x-goog-api-key": self.api_key},
                json={"model": f"models/{self.model}", "content": {"parts": [{"text": text}]}},
                timeout=60,
            )
            if response.status_code != 200:
                raise RagServiceUnavailableError(f"RAGAS embedding không khả dụng (HTTP {response.status_code}).")
            vector = response.json().get("embedding", {}).get("values")
            if not vector or not all(isinstance(v, (float, int)) and math.isfinite(v) for v in vector):
                raise RagServiceUnavailableError("Vector embedding RAGAS không hợp lệ.")
        except (requests.RequestException, ValueError) as error:
            raise RagServiceUnavailableError("Không thể lấy embedding RAGAS.") from error
        if self.vectors and len(vector) != len(next(iter(self.vectors.values()))):
            raise RagServiceUnavailableError("Kích thước vector RAGAS không nhất quán.")
        self.vectors[text] = vector
        self.calls.append({"text": text, "model": self.model, "dimensions": len(vector), "vector": vector})
        return vector

    def embed_documents(self, texts):
        return [self.embed_query(text) for text in texts]

    async def aembed_query(self, text):
        return await asyncio.to_thread(self.embed_query, text)

    async def aembed_documents(self, texts):
        return await asyncio.to_thread(self.embed_documents, texts)


class RagasEvaluator:
    def __init__(self, judge, embeddings=None):
        self.llm = JudgeRagasLLM(judge)
        self.embeddings = embeddings or GeminiRagasEmbeddings(judge.gemini_api_key)
        self.completed_scores = {}
        self.parsed_judgments = {}

    def _capture(self, prompt, name):
        original = prompt.generate_multiple

        async def capture(*args, **kwargs):
            outputs = await original(*args, **kwargs)
            self.parsed_judgments.setdefault(name, []).extend(o.model_dump() for o in outputs)
            return outputs

        prompt.generate_multiple = capture

    def evaluate(self, question, answer, contexts, reference=None):
        return asyncio.run(self._evaluate(question, answer, contexts, reference))

    async def _evaluate(self, question, answer, contexts, reference):
        sample = SingleTurnSample(user_input=question, response=answer,
                                  retrieved_contexts=contexts, reference=reference or None)
        faithfulness = Faithfulness(llm=self.llm)
        faithfulness.statement_generator_prompt.instruction += (
            " Do not add facts or correct the answer. Each statement must express one independently verifiable idea."
            " Preserve subjects, negation, conditions, exceptions, uncertainty, drug names, numeric values,"
            " comparison signs, doses, units, administration routes, frequencies and durations."
            " Repeat a shared condition in each statement to which it applies."
        )
        precision = (LLMContextPrecisionWithReference(llm=self.llm) if reference
                     else LLMContextPrecisionWithoutReference(llm=self.llm))
        self._capture(faithfulness.nli_statements_prompt, "faithfulness")
        self._capture(precision.context_precision_prompt, "context_precision")
        metrics = [("faithfulness", faithfulness), ("context_precision", precision)]
        if reference:
            recall = LLMContextRecall(llm=self.llm)
            self._capture(recall.context_recall_prompt, "context_recall")
            metrics.append(("context_recall", recall))
        metrics.append(("answer_relevance", ResponseRelevancy(llm=self.llm, embeddings=self.embeddings, strictness=3)))
        scores = {"context_recall": None}
        for name, metric in metrics:
            if name in self.completed_scores:
                scores[name] = self.completed_scores[name]
                continue
            self.llm.metric = name
            try:
                value = float(await metric.single_turn_ascore(sample))
            except RagServiceUnavailableError:
                raise
            except Exception as error:
                raise RagServiceUnavailableError(f"RAGAS không chấm được {name}; không dùng điểm dự phòng.") from error
            if not math.isfinite(value) or value < -1e-8 or value > 1 + 1e-8:
                raise RagServiceUnavailableError(f"RAGAS trả điểm {name} không hợp lệ.")
            scores[name] = round(min(1.0, max(0.0, value)), 4)
            self.completed_scores[name] = scores[name]
        details = {"framework": "ragas", "version": version("ragas"),
                   "precision_variant": type(precision).__name__,
                   "recall_variant": "LLMContextRecall" if reference else None,
                   "relevance_questions": 3, "embedding_model": getattr(self.embeddings, "model", "test"),
                   "faithfulness_statement_prompt_customized": True,
                   "fallback_used": False, "precision_verdicts": [], "recall_classifications": []}
        claims = []
        for call in self.llm.calls:
            try:
                raw = call["response"].strip()
                if raw.startswith("```"):
                    raw = raw[raw.index("\n") + 1:raw.rfind("```")].strip()
                parsed = json.loads(raw)
            except (ValueError, TypeError):
                continue
            if call["metric"] == "context_precision" and "verdict" in parsed:
                details["precision_verdicts"].append(parsed)
            elif call["metric"] == "context_recall" and "classifications" in parsed:
                details["recall_classifications"] = parsed["classifications"]
            elif call["metric"] == "faithfulness" and "statements" in parsed and parsed["statements"] and isinstance(parsed["statements"][0], dict):
                claims = [ClaimItem(statement=s["statement"], is_supported=s["verdict"] == 1,
                                    reasoning=s.get("reason")) for s in parsed["statements"]]
        # Capture validated RAGAS outputs, including outputs repaired by its parser.
        if self.parsed_judgments.get("context_precision"):
            details["precision_verdicts"] = self.parsed_judgments["context_precision"]
        if self.parsed_judgments.get("context_recall"):
            details["recall_classifications"] = self.parsed_judgments["context_recall"][-1]["classifications"]
        if self.parsed_judgments.get("faithfulness"):
            claims = [ClaimItem(statement=s["statement"], is_supported=s["verdict"] == 1, reasoning=s.get("reason"))
                      for s in self.parsed_judgments["faithfulness"][-1]["statements"]]
        return {"scores": scores, "claims": claims, "details": details}
