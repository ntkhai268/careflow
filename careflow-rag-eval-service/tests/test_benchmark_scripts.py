import json
import sys
from pathlib import Path

import httpx
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[2]
SCRIPTS_DIR = REPO_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import benchmark_embeddings_v2 as emb_bench  # noqa: E402
import benchmark_hnsw_pgvector as hnsw_bench  # noqa: E402
import compare_prefix_modes as prefix_comp  # noqa: E402
import run_ares_v2_evaluation as ares_runner  # noqa: E402
from app.core.ablation_runner import run_ablation_matrix  # noqa: E402
from app.core.rag_debug_client import RagDebugClient  # noqa: E402
from app.models.dataset_v2 import load_golden_dataset_v2  # noqa: E402


def test_embedding_benchmark_scoring_and_pending_merge() -> None:
    ds = load_golden_dataset_v2()
    in_scope = [
        c
        for c in ds.cases
        if not c.generation_ground_truth.expected_abstained
        and len(c.retrieval_ground_truth.expected_chunks) == 1
    ][:4]
    assert len(in_scope) == 4

    corpus_rows = []
    for idx, c in enumerate(in_scope):
        ch = c.retrieval_ground_truth.expected_chunks[0]
        corpus_rows.append(
            emb_bench.CorpusChunkRow(
                chunk_id=str(ch.chunk_id),
                parent_chunk_id=str(ch.parent_chunk_id),
                document_code=ch.document_code,
                specialty=c.input.specialty or "NOI_TONG_QUAT",
                section_title=ch.section_title,
                embedding_content=f"doc {idx}",
            )
        )

    # Diagonal orthogonal vectors so query i matches corpus i with cosine = 1.0
    vecs = np.eye(4, 8, dtype=np.float32)
    metrics = emb_bench.score_corpus_and_queries(
        corpus_rows=corpus_rows,
        corpus_vecs=vecs,
        query_cases=in_scope,
        query_vecs=vecs,
        query_latencies_ms=[10.0, 12.0, 14.0, 16.0],
    )
    assert metrics["evaluated_cases"] == 4
    assert metrics["child"]["mrr"] == 1.0
    assert metrics["child"]["ndcg@5"] == 1.0
    assert metrics["parent"]["recall@5"] > 0.0
    assert metrics["latency_ms"]["p50"] == 13.0

    initial = emb_bench.merge_embedding_reports(
        existing_report=None,
        new_results=[
            {
                "model_key": "bge_m3",
                "model_id": "BAAI/bge-m3",
                "display_name": "BAAI/bge-m3 (1024d)",
                "status": "COMPLETED",
                "metrics": metrics,
            },
            {
                "model_key": "gemini_no_task",
                "model_id": "gemini-embedding-2-preview",
                "display_name": "gemini-embedding-2 (no taskType)",
                "status": "PENDING_API_KEY",
                "metrics": None,
            },
        ],
        total_corpus_chunks=4,
        total_in_scope_queries=4,
    )
    assert initial["completed_count"] == 1
    assert initial["winner_among_completed"]["model_key"] == "bge_m3"

    merged = emb_bench.merge_embedding_reports(
        existing_report=initial,
        new_results=[
            {
                "model_key": "gemini_no_task",
                "model_id": "gemini-embedding-2-preview",
                "display_name": "gemini-embedding-2-preview (no taskType)",
                "status": "COMPLETED",
                "metrics": metrics,
            }
        ],
        total_corpus_chunks=4,
        total_in_scope_queries=4,
    )
    assert merged["completed_count"] == 2
    assert [m["model_key"] for m in merged["models"]] == ["bge_m3", "gemini_no_task"]
    assert merged["models"][1]["status"] == "COMPLETED"


def test_hnsw_scale_up_preserves_l2_norm_and_real_vectors() -> None:
    rng = np.random.default_rng(7)
    real_vecs = rng.normal(size=(20, 64)).astype(np.float32)
    real_ids = [f"00000000-0000-0000-0000-{i:012d}" for i in range(20)]
    real_specs = ["HO_HAP"] * 12 + ["TIM_MACH"] * 5 + ["CAP_CUU"] * 3

    scaled_ids, scaled_specs, scaled_vecs = hnsw_bench.generate_scaled_vectors(
        real_ids, real_specs, real_vecs, target_total=250, seed=42, noise_std=0.25
    )
    assert len(scaled_ids) == 250
    assert len(scaled_specs) == 250
    assert scaled_vecs.shape == (250, 64)
    assert scaled_ids[:20] == real_ids
    assert scaled_specs[:20] == real_specs

    norms = np.linalg.norm(scaled_vecs, axis=1)
    assert np.allclose(norms, 1.0, atol=1e-5)
    assert set(scaled_specs) == {"HO_HAP", "TIM_MACH", "CAP_CUU"}


def test_ablation_all_100_predictions_feeds_ares_ppi_request(tmp_path) -> None:
    ds = load_golden_dataset_v2()
    ds_by_id = {c.case_id: c for c in ds.cases}

    def _handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        cid = body["consultationId"].split("-", 2)[-1]
        case = ds_by_id[cid]
        is_oos = case.generation_ground_truth.expected_abstained
        return httpx.Response(
            200,
            json={
                "status": 200,
                "data": {
                    "interactionId": f"int-V6-{cid}",
                    "mode": "OUT_OF_SCOPE_ABSTENTION" if is_oos else "LLM_PROVIDER",
                    "abstained": is_oos,
                    "top1RerankScore": 0.08 if is_oos else 0.91,
                    "retrievedChunks": []
                    if is_oos
                    else [
                        {
                            "chunkId": str(case.retrieval_ground_truth.expected_chunks[0].chunk_id),
                            "parentChunkId": str(case.retrieval_ground_truth.expected_chunks[0].parent_chunk_id),
                            "documentCode": case.retrieval_ground_truth.expected_chunks[0].document_code,
                            "sectionTitle": case.retrieval_ground_truth.expected_chunks[0].section_title,
                            "childContent": "Nội dung phác đồ chuẩn",
                            "parentContent": "Nội dung parent chuẩn",
                            "rrfScore": 0.03,
                            "rerankScore": 0.91,
                        }
                    ],
                    "generatedAnswer": "Ngoài phạm vi" if is_oos else case.generation_ground_truth.ground_truth_answer + " [1]",
                    "citedIndices": [] if is_oos else [1],
                    "invalidCitationIndices": [],
                    "warnings": [],
                    "latencyBreakdown": {"totalMs": 200},
                },
            },
        )

    client = RagDebugClient(
        base_url="http://127.0.0.1:8092",
        bearer_token="test-token-32-chars-minimum-123456",
        http_client=httpx.Client(transport=httpx.MockTransport(_handler)),
    )
    report_path = tmp_path / "ablation.json"
    labeled_path = tmp_path / "preds_30.json"
    all_path = tmp_path / "preds_100.json"

    report = run_ablation_matrix(
        client=client,
        dataset=ds,
        profiles=["V6"],
        generate_answer=True,
        save_report=True,
        report_path=report_path,
        export_labeled_predictions=True,
        predictions_path=labeled_path,
        export_all_predictions=True,
        all_predictions_path=all_path,
    )
    assert report.all_predictions_path == str(all_path)
    raw_all = json.loads(all_path.read_text(encoding="utf-8"))
    assert len(raw_all["predictions"]) == 100
    assert sum(1 for r in raw_all["predictions"] if r["ares_split"] == "labeled") == 30
    assert sum(1 for r in raw_all["predictions"] if r["ares_split"] == "unlabeled") == 70

    req = ares_runner.build_ares_v2_ppi_request(
        profile="V6",
        predictions_all_path=all_path,
    )
    assert req.predictions_by_case_id is not None
    assert len(req.predictions_by_case_id) == 100


def test_ablation_checkpoint_resume_and_prefix_comparison(tmp_path) -> None:
    ds = load_golden_dataset_v2()
    ds_by_id = {c.case_id: c for c in ds.cases}
    call_count = {"n": 0}

    def _handler(request: httpx.Request) -> httpx.Response:
        call_count["n"] += 1
        body = json.loads(request.content.decode("utf-8"))
        cid = body["consultationId"].split("-", 2)[-1]
        case = ds_by_id[cid]
        is_oos = case.generation_ground_truth.expected_abstained
        return httpx.Response(
            200,
            json={
                "status": 200,
                "data": {
                    "interactionId": f"int-V6-{cid}",
                    "mode": "OUT_OF_SCOPE_ABSTENTION" if is_oos else "LLM_PROVIDER",
                    "abstained": is_oos,
                    "top1RerankScore": 0.10 if is_oos else 0.90,
                    "retrievedChunks": []
                    if is_oos
                    else [
                        {
                            "chunkId": str(case.retrieval_ground_truth.expected_chunks[0].chunk_id),
                            "parentChunkId": str(case.retrieval_ground_truth.expected_chunks[0].parent_chunk_id),
                            "documentCode": case.retrieval_ground_truth.expected_chunks[0].document_code,
                            "sectionTitle": case.retrieval_ground_truth.expected_chunks[0].section_title,
                            "childContent": "Nội dung",
                            "parentContent": "Nội dung parent",
                            "rrfScore": 0.03,
                            "rerankScore": 0.90,
                        }
                    ],
                    "generatedAnswer": "Ngoài phạm vi" if is_oos else case.generation_ground_truth.ground_truth_answer + " [1]",
                    "citedIndices": [] if is_oos else [1],
                    "invalidCitationIndices": [],
                    "warnings": [],
                    "latencyBreakdown": {"totalMs": 200},
                },
            },
        )

    client = RagDebugClient(
        base_url="http://127.0.0.1:8092",
        bearer_token="test-token-32-chars-minimum-123456",
        http_client=httpx.Client(transport=httpx.MockTransport(_handler)),
    )
    ckpt_dir = tmp_path / "ckpt"
    r1 = run_ablation_matrix(
        client=client,
        dataset=ds,
        profiles=["V6"],
        generate_answer=True,
        limit=10,
        save_report=False,
        export_labeled_predictions=False,
        checkpoint_dir=ckpt_dir,
    )
    assert call_count["n"] == 10
    assert (ckpt_dir / "checkpoint_V6.json").exists()

    # Second run with same checkpoint_dir must load cached checkpoint without HTTP calls
    r2 = run_ablation_matrix(
        client=client,
        dataset=ds,
        profiles=["V6"],
        generate_answer=True,
        limit=10,
        save_report=False,
        export_labeled_predictions=False,
        checkpoint_dir=ckpt_dir,
    )
    assert call_count["n"] == 10
    comp = prefix_comp.compare_rule_vs_ai(r1.model_dump(), r2.model_dump())
    assert comp["recommended_winner"] == "rule"
    assert comp["wilcoxon_signed_rank_ai_vs_rule"]["child_ndcg@5"]["p_value"] == 1.0

    r_conc = run_ablation_matrix(
        client=client,
        dataset=ds,
        profiles=["V6"],
        generate_answer=True,
        limit=10,
        save_report=False,
        export_labeled_predictions=False,
        concurrency=4,
    )
    assert [c.case_id for c in r_conc.steps[0].case_results] == [c.case_id for c in r1.steps[0].case_results]
