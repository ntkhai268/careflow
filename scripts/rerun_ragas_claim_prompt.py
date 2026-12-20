#!/usr/bin/env python3
"""Re-score archived Q/A/contexts with old/new claim prompts; never overwrite history."""

import ast
import argparse
import copy
import hashlib
import json
import re
import subprocess
import sys
import time
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from types import MethodType
from typing import List, Optional

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "careflow-rag-eval-service"))

from app.core.exceptions import RagServiceUnavailableError
from app.core.judge_llm import JudgeLLMService
from app.core.metrics import (
    compute_answer_relevance,
    compute_context_precision,
    compute_context_recall,
    compute_faithfulness,
)
from app.api.eval_routes import _compute_lexical_relevance

SOURCE = ROOT / "docs/ai-service/03-benchmarks-and-data/clinical_rag_benchmark_results.json"
JUDGE_PATH = "careflow-rag-eval-service/app/core/judge_llm.py"
OUTPUT = ROOT / "docs/ai-service/03-benchmarks-and-data/ragas_claim_prompt_recheck_2026-12-20.json"
THRESHOLDS = dict(faithfulness=0.85, context_precision=0.8, context_recall=0.85, answer_relevance=0.8)


def extract_method(source):
    cls = next(n for n in ast.parse(source).body if isinstance(n, ast.ClassDef) and n.name == "JudgeLLMService")
    fn = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "extract_claims")
    return ast.get_source_segment(source, fn)


def old_method(source):
    namespace = dict(Optional=Optional, List=List, json=json, re=re, RagServiceUnavailableError=RagServiceUnavailableError)
    exec(compile(ast.parse(source), "archived_extract_claims", "exec"), namespace)
    return namespace["extract_claims"]


def make_judge(provider, model, diagnostic):
    judge = JudgeLLMService(provider=provider, model=model, strict=True, timeout_seconds=90, max_retries=1)
    if diagnostic:
        def call_gemini(prompt, temperature=0.0):
            response = requests.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                headers={"x-goog-api-key": judge.gemini_api_key},
                json={"contents": [{"parts": [{"text": prompt}]}],
                      "generationConfig": {"maxOutputTokens": 8192, "temperature": temperature,
                                           "thinkingConfig": {"thinkingBudget": 0}}}, timeout=90)
            if response.status_code != 200:
                return None
            candidates = response.json().get("candidates", [])
            if not candidates or candidates[0].get("finishReason") != "STOP":
                return None
            judge.last_used_provider = f"GEMINI ({model}; benchmark output=8192, thinking=0)"
            return "".join(p.get("text", "") for p in candidates[0].get("content", {}).get("parts", []))
        judge._call_gemini = call_gemini
    return judge


def score_case(case, baseline, provider, model, diagnostic, previous=None):
    started = time.perf_counter()
    result = dict(case_id=case["case_id"], question=case["question"], answer=case["generated_answer"],
                  ground_truth=case["ground_truth"], contexts=case["contexts"], stages={})
    if previous is not None:
        result = copy.deepcopy(previous)
    q, a, gt = case["question"], case["generated_answer"], case["ground_truth"]
    context = "\n\n".join(f"[{c['section']}] {c['content']}" for c in case["contexts"])
    reference_tokens = set(w for w in f"{q} {gt} {a}".lower().split() if len(w) > 3)
    relevant = [sum(w in c["content"].lower() for w in reference_tokens) >= 3 for c in case["contexts"]]
    sentences = [s.strip() for s in gt.split(".") if len(s.strip()) > 10]
    attributed = []
    for sentence in sentences:
        words = [w for w in sentence.lower().split() if len(w) > 3]
        attributed.append(bool(words) and sum(w in context.lower() for w in words) / len(words) >= 0.4)
    result["context_precision_labels"] = relevant
    result["context_recall_labels"] = attributed
    result.setdefault("scores", {}).update(context_precision=compute_context_precision(relevant, sum(relevant)),
                                           context_recall=compute_context_recall(sum(attributed), len(sentences)))
    for variant in ("old", "new"):
        if result["stages"].get(variant, {}).get("faithfulness") is not None:
            continue
        judge = make_judge(provider, model, diagnostic)
        if variant == "old":
            judge.extract_claims = MethodType(baseline, judge)
        trace = []
        original = judge._call_llm

        def recorded(prompt, *args, **kwargs):
            response = original(prompt, *args, **kwargs)
            trace.append(dict(prompt=prompt, response=response, provider=judge.last_used_provider))
            return response

        judge._call_llm = recorded
        stage = dict(calls=trace)
        try:
            claims = judge.extract_claims(q, a, strict=True)
            verified = judge.verify_claims(context, claims, question=q, strict=True)
            stage.update(claims_extracted=claims, claims_verified=[c.model_dump() for c in verified],
                         faithfulness=compute_faithfulness(sum(c.is_supported for c in verified), len(verified)))
        except Exception as error:
            stage["error_type"] = type(error).__name__
        if variant in result["stages"]:
            stage["previous_failed_attempt"] = result["stages"][variant]
        result["stages"][variant] = stage
        print(f"{case['case_id']} {variant}: {stage.get('faithfulness', stage.get('error_type'))}", flush=True)
    if result.get("answer_relevance_method") != "embedding_cosine":
        judge = make_judge(provider, model, diagnostic)
        try:
            questions = judge.generate_potential_questions(a, n=2, strict=True)
            result["reverse_questions"] = questions
            embeddings = []
            for text in [q] + questions:
                # Match the current judge's embedding provider order and record provenance.
                embedding, embedding_provider = None, None
                getters = [("gemini/text-embedding-004", judge._get_gemini_embedding),
                           ("openai/text-embedding-3-small", judge._get_openai_embedding)]
                if judge.effective_provider == "openai":
                    getters.reverse()
                if diagnostic:
                    response = requests.post(
                        "https://generativelanguage.googleapis.com/v1beta/models/gemini-embedding-001:embedContent",
                        headers={"x-goog-api-key": judge.gemini_api_key},
                        json={"model": "models/gemini-embedding-001", "content": {"parts": [{"text": text[:2000]}]}}, timeout=30)
                    if response.status_code == 200:
                        embedding = response.json().get("embedding", {}).get("values")
                        embedding_provider = "gemini/gemini-embedding-001"
                else:
                    for name, getter in getters:
                        candidate = getter(text)
                        if candidate:
                            embedding, embedding_provider = candidate, name
                            break
                embeddings.append(embedding)
                result.setdefault("embedding_trace", []).append(dict(provider=embedding_provider, dimensions=len(embedding) if embedding else 0))
            if diagnostic and not all(embeddings):
                raise RagServiceUnavailableError("Diagnostic embedding unavailable; lexical fallback prohibited")
            if embeddings[0] and any(embeddings[1:]):
                result["scores"]["answer_relevance"] = compute_answer_relevance(embeddings[0], [e for e in embeddings[1:] if e])
                result["answer_relevance_method"] = "embedding_cosine"
            else:
                result["scores"]["answer_relevance"] = _compute_lexical_relevance(q, questions, a)
                result["answer_relevance_method"] = "LEXICAL_FALLBACK_NOT_EMBEDDING_RAGAS"
        except Exception as error:
            result["relevance_error_type"] = type(error).__name__
    for variant, stage in result["stages"].items():
        scores = dict(result["scores"], faithfulness=stage.get("faithfulness"))
        complete = all(scores.get(k) is not None for k in THRESHOLDS)
        stage["passes_all_four_slide_thresholds"] = all(scores[k] >= v for k, v in THRESHOLDS.items()) if complete else None
    result["elapsed_seconds"] = round(time.perf_counter() - started, 3)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--provider", choices=["deepseek", "openai", "gemini"], default="deepseek")
    parser.add_argument("--model", default="deepseek-chat")
    parser.add_argument("--output", type=Path, default=OUTPUT)
    parser.add_argument("--gemini-diagnostic", action="store_true", help="Benchmark-only: 8192 output tokens, thinking=0, gemini-embedding-001; no lexical fallback")
    parser.add_argument("--resume-from", type=Path, help="Retain successful judgments; retry only missing results, preserving failed attempts")
    parser.add_argument("--workers", type=int, choices=[1, 2], default=2)
    args = parser.parse_args()
    if args.gemini_diagnostic and (args.provider != "gemini" or args.model != "gemini-2.5-flash"):
        raise SystemExit("Diagnostic transport supports gemini-2.5-flash only")
    output = args.output
    if output.exists():
        raise SystemExit(f"Refusing to overwrite {output}")
    archived = json.loads(SOURCE.read_text())
    old_source = subprocess.check_output(["git", "show", f"HEAD:{JUDGE_PATH}"], cwd=ROOT, text=True)
    baseline_source = extract_method(old_source)
    current_source = extract_method((ROOT / JUDGE_PATH).read_text())
    if baseline_source == current_source:
        raise SystemExit("No prompt change relative to HEAD; choose an explicit baseline revision.")
    report = dict(created_at=datetime.now(timezone.utc).isoformat(),
                  scope="Archived-answer re-scoring, not live retrieval or a new clinical validation",
                  dataset=str(SOURCE.relative_to(ROOT)), dataset_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
                  baseline_revision=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
                  judge_provider=args.provider, judge_model=args.model, judge_strict=True, thresholds=THRESHOLDS,
                  benchmark_transport_override=dict(max_output_tokens=8192, thinking_budget=0, embedding_model="gemini-embedding-001", embedding_dimensions=3072) if args.gemini_diagnostic else None,
                  precision_method="Current keyword heuristic >=3 substring hits",
                  recall_method="Current reference-sentence keyword coverage >=0.4",
                  old_extract_claims_source=baseline_source, new_extract_claims_source=current_source,
                  historical_summary={k: v for k, v in archived.items() if k != "cases"}, cases=[])
    previous = json.loads(args.resume_from.read_text()) if args.resume_from else None
    if previous:
        assert previous["dataset_sha256"] == report["dataset_sha256"]
        assert previous["judge_model"] == args.model and previous["judge_provider"] == args.provider
        assert previous["benchmark_transport_override"] == report["benchmark_transport_override"]
        assert previous["old_extract_claims_source"] == baseline_source and previous["new_extract_claims_source"] == current_source
        report["resumed_from"] = str(args.resume_from)
    previous_cases = {c["case_id"]: c for c in previous["cases"]} if previous else {}
    baseline = old_method(baseline_source)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        jobs = {pool.submit(score_case, c, baseline, args.provider, args.model, args.gemini_diagnostic, previous_cases.get(c["case_id"])): c["case_id"] for c in archived["cases"]}
        for job in as_completed(jobs):
            report["cases"].append(job.result())
            output.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    report["cases"].sort(key=lambda c: c["case_id"])
    report["summary"] = {}
    for variant in ("old", "new"):
        values = {}
        for key in THRESHOLDS:
            observed = [c["stages"][variant].get(key) if key == "faithfulness" else c["scores"].get(key) for c in report["cases"]]
            values[key] = dict(mean=round(sum(v for v in observed if v is not None) / len([v for v in observed if v is not None]), 4) if any(v is not None for v in observed) else None,
                               completed=sum(v is not None for v in observed), total=len(observed))
        decisions = [c["stages"][variant]["passes_all_four_slide_thresholds"] for c in report["cases"]]
        values["fully_evaluated_cases"] = sum(v is not None for v in decisions)
        values["passes_all_four"] = sum(v is True for v in decisions) if any(v is not None for v in decisions) else None
        report["summary"][variant] = values
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps(report["summary"], ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
