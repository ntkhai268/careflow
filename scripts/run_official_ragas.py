#!/usr/bin/env python3
"""Evaluate fixed archived inputs with pinned RAGAS; retain all successful metrics."""

import argparse
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "careflow-rag-eval-service"))

from app.config import settings
from app.core.judge_llm import JudgeLLMService
from app.core.ragas_evaluator import RagasEvaluator

SOURCE = ROOT / "docs/ai-service/03-benchmarks-and-data/clinical_rag_benchmark_results.json"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--resume-from", type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise SystemExit("Use a new output path; historical results are never overwritten.")
    thresholds = {"faithfulness": settings.SLA_FAITHFULNESS, "context_precision": settings.SLA_CONTEXT_PRECISION,
                  "context_recall": settings.SLA_CONTEXT_RECALL, "answer_relevance": settings.SLA_ANSWER_RELEVANCE}
    archived = json.loads(SOURCE.read_text())
    report = {"created_at": datetime.now(timezone.utc).isoformat(), "framework": "ragas", "version": version("ragas"),
              "dataset": str(SOURCE.relative_to(ROOT)), "dataset_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
              "scope": "Re-score five archived Q/A/context/reference cases, no live retrieval or new answer generation",
              "judge": {"provider": "gemini", "model": "gemini-2.5-flash", "temperature": 0,
                        "max_output_tokens": settings.GEMINI_JUDGE_MAX_OUTPUT_TOKENS, "thinking_budget": 0},
              "embedding_model": settings.RAGAS_EMBEDDING_MODEL, "thresholds": thresholds, "cases": []}
    report["context_serialization"] = "[section] content; preserve source metadata, no question appended to evidence"
    previous = json.loads(args.resume_from.read_text()) if args.resume_from else None
    if previous:
        for key in ("version", "dataset_sha256", "judge", "embedding_model", "thresholds", "context_serialization"):
            if previous[key] != report[key]:
                raise SystemExit(f"Resume configuration differs: {key}")
        report["resumed_from"] = str(args.resume_from)
    prior = {c["case_id"]: c for c in previous["cases"]} if previous else {}
    for case in archived["cases"]:
        case_id = case["case_id"]
        old = prior.get(case_id)
        if old and old.get("status") == "COMPLETE":
            report["cases"].append(old)
            continue
        judge = JudgeLLMService(provider="gemini", model="gemini-2.5-flash", strict=True, timeout_seconds=90)
        evaluator = RagasEvaluator(judge)
        result = {"case_id": case_id, "question": case["question"], "answer": case["generated_answer"],
                  "contexts": case["contexts"], "reference": case["ground_truth"]}
        if old:
            result["previous_failed_attempt"] = old
            evaluator.completed_scores = old.get("scores", {}).copy()
            evaluator.llm.calls = [c for c in old.get("judge_calls", []) if c["metric"] in evaluator.completed_scores]
        started = time.perf_counter()
        try:
            measured = evaluator.evaluate(case["question"], case["generated_answer"],
                                          [f"[{c['section']}] {c['content']}" for c in case["contexts"]], case["ground_truth"])
            result.update(status="COMPLETE", scores=measured["scores"], details=measured["details"],
                          claims=[c.model_dump() for c in measured["claims"]])
            result["passes_all_four"] = all(result["scores"][k] >= v for k, v in thresholds.items())
        except Exception as error:
            result.update(status="INCOMPLETE", scores=evaluator.completed_scores.copy(),
                          error_type=type(error).__name__, passes_all_four=None)
        result["judge_calls"] = evaluator.llm.calls
        result["embedding_calls"] = evaluator.embeddings.calls
        result["elapsed_seconds_this_attempt"] = round(time.perf_counter() - started, 3)
        report["cases"].append(result)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2))
        print(case_id, result["status"], result["scores"], flush=True)
    report["summary"] = {}
    for key in thresholds:
        values = [c["scores"][key] for c in report["cases"] if c["scores"].get(key) is not None]
        report["summary"][key] = {"completed": len(values), "total": 5,
                                  "mean": round(sum(values) / len(values), 4) if len(values) == 5 else None}
    complete = all(c["status"] == "COMPLETE" for c in report["cases"])
    report["status"] = "COMPLETE" if complete else "INCOMPLETE"
    report["passes_all_four"] = sum(c["passes_all_four"] for c in report["cases"]) if complete else None
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps({"status": report["status"], "summary": report["summary"], "passes_all_four": report["passes_all_four"]}), flush=True)


if __name__ == "__main__":
    main()
