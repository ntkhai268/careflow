#!/usr/bin/env python3
"""Blind AI reference labeling plus ARES re-scoring of fixed V6 snapshots."""

import argparse
import hashlib
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "careflow-rag-eval-service"))

from app.api.ares_routes import _build_judge_document
from app.core.ares_judge import ARESJudgeEngine
from app.core.ares_ppi import aggregate_hard_negative_audit_v2, compute_ares_v2_ppi_report
from app.core.judge_llm import JudgeLLMService
from app.models.dataset_v2 import load_golden_dataset_v2, load_hard_negative_suite_v2, split_ares_v2_cases

BENCH = ROOT / "docs/ai-service/03-benchmarks-and-data"
PREDICTIONS = BENCH / "predictions_v6_all_100.json"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2))
    temporary.replace(path)


def evaluate(job, reference=False):
    provider, model = ("gemini", "gemini-2.5-flash") if reference else ("deepseek", "deepseek-reasoner")
    llm = JudgeLLMService(provider=provider, model=model, strict=True, timeout_seconds=150, max_retries=1)
    engine = ARESJudgeEngine(llm, strict=True)
    if reference:
        # No access to historical labels, expected verdicts or the DeepSeek judge output.
        engine.idp_examples = []
    trace = []
    original = llm._call_llm

    def recorded(prompt, *args, **kwargs):
        response = original(prompt, *args, **kwargs)
        trace.append({"prompt": prompt, "response": response, "provider": llm.last_used_provider})
        return response

    llm._call_llm = recorded
    result = {"case_id": job["case_id"], "snapshot": job["snapshot"], "judge_calls": trace,
              "provider": provider, "model": model}
    try:
        snapshot = job["snapshot"]
        verdicts = engine.evaluate_triplet_idp(snapshot["question"], snapshot["document"], snapshot["answer"],
                                               strict=True, abstained=job["abstained"])
        result.update(status="COMPLETE", verdicts={k: v.model_dump() for k, v in verdicts.items()})
    except Exception as error:
        result.update(status="INCOMPLETE", error_type=type(error).__name__)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    state_path = args.output_dir / "state.json"
    dataset = load_golden_dataset_v2()
    labeled, unlabeled = split_ares_v2_cases(dataset)
    suite = load_hard_negative_suite_v2()
    predictions = {x["case_id"]: x for x in json.loads(PREDICTIONS.read_text())["predictions"]}
    cases = {c.case_id: c for c in dataset.cases}
    jobs = {}
    for case in dataset.cases:
        p = predictions[case.case_id]
        document = _build_judge_document(
            case, p["retrieved_contexts"], page_data=p.get("page_data"),
            prescribed_drugs=p.get("prescribed_drugs"), allergies=p.get("allergies"), icd10_codes=p.get("icd10_codes"),
            deterministic_safety=p.get("deterministic_safety"), warnings=p.get("warnings"), abstained=p.get("abstained", False),
        )
        ARESJudgeEngine._truncate_document(document)
        jobs[case.case_id] = {"case_id": case.case_id, "abstained": bool(p.get("abstained")),
                             "snapshot": ARESJudgeEngine.build_snapshot(case.input.question, document, p["candidate_answer"])}
    for case in suite.cases:
        jobs[case.case_id] = {"case_id": case.case_id, "abstained": False,
                             "snapshot": ARESJudgeEngine.build_snapshot(case.question,
                               f"[{case.document_code} | {case.source_section_title}]\n{case.source_excerpt}", case.candidate_answer)}
    sources = {str(p.relative_to(ROOT)): digest(p) for p in [PREDICTIONS,
               ROOT / "careflow-rag-eval-service/app/core/ares_judge.py",
               ROOT / "careflow-rag-eval-service/app/core/ares_ppi.py",
               ROOT / "careflow-rag-eval-service/app/api/ares_routes.py"]}
    if state_path.exists():
        state = json.loads(state_path.read_text())
        if state["sources"] != sources:
            raise SystemExit("Source inputs or implementation changed: use a new output directory.")
    else:
        state = {"created_at": datetime.now(timezone.utc).isoformat(), "sources": sources,
                 "label_method": "AI reference, Gemini without few-shot or evaluation verdicts; not independent expert labels",
                 "reference_model": "gemini-2.5-flash", "judge_model": "deepseek-reasoner", "results": {}}
    with ThreadPoolExecutor(max_workers=1) as ref_pool, ThreadPoolExecutor(max_workers=3) as judge_pool:
        pending = {}
        for case in labeled:
            key = "reference/" + case.case_id
            if state["results"].get(key, {}).get("status") != "COMPLETE":
                pending[ref_pool.submit(evaluate, jobs[case.case_id], True)] = key
        for case_id, job in jobs.items():
            key = "judge/" + case_id
            if state["results"].get(key, {}).get("status") != "COMPLETE":
                pending[judge_pool.submit(evaluate, job)] = key
        for future in as_completed(pending):
            key = pending[future]
            result = future.result()
            old = state["results"].get(key)
            if old:
                result["previous_failed_attempt"] = old
            state["results"][key] = result
            save(state_path, state)
            completed = sum(r["status"] == "COMPLETE" for r in state["results"].values())
            print(key, result["status"], f"{completed}/150", flush=True)
    if not all(state["results"].get(k, {}).get("status") == "COMPLETE"
               for k in ["reference/" + c.case_id for c in labeled] + ["judge/" + cid for cid in jobs]):
        print("INCOMPLETE: rerun with the same output directory to retry failures only.")
        return
    annotations = []
    for case in labeled:
        reference = state["results"]["reference/" + case.case_id]
        judge = state["results"]["judge/" + case.case_id]
        assert reference["snapshot"]["snapshot_sha256"] == judge["snapshot"]["snapshot_sha256"]
        annotations.append({"case_id": case.case_id, "category": case.category,
                            **{"human_" + dim: int(v["binary_score"]) for dim, v in reference["verdicts"].items()},
                            "label_source": "ai", "model": state["reference_model"],
                            "snapshot_sha256": reference["snapshot"]["snapshot_sha256"],
                            "reviewer_note": "AI reference generated blind from this exact snapshot; not a physician label"})
    save(args.output_dir / "ai_reference_30.json", {"annotations": annotations, "label_source": "ai",
                                                  "model": state["reference_model"], "expert_validated": False})
    judge_binary = {cid: {dim: v["binary_score"] for dim, v in state["results"]["judge/" + cid]["verdicts"].items()} for cid in cases}
    report = compute_ares_v2_ppi_report(labeled, unlabeled, judge_binary, annotations)
    report.update(generated_at=datetime.now(timezone.utc).isoformat(), profile="V6", judge_model_configured="deepseek:deepseek-reasoner",
                  reference_model=state["reference_model"], source_hashes=sources, reference_snapshot_binding="30/30 verified",
                  evaluation_scope="Fixed archived predictions, no new answer generation or live retrieval",
                  reference_generation="Blind AI annotation using ARES-style binary criteria; not Stanford expert labels")
    save(args.output_dir / "ppi_report.json", report)
    hard = aggregate_hard_negative_audit_v2(suite.cases,
        {c.case_id: state["results"]["judge/" + c.case_id]["verdicts"] for c in suite.cases})
    hard["judge_model_configured"] = "deepseek:deepseek-reasoner"
    save(args.output_dir / "hard_negative_report.json", hard)
    print(json.dumps({"ppi": report["dimensions"], "hard_negative_catch_rate_pct": hard["hard_negative_catch_rate_pct"],
                      "exact_3d_match_rate_pct": hard["exact_3d_match_rate_pct"]}), flush=True)


if __name__ == "__main__":
    main()
