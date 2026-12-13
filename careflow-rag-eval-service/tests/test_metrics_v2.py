import math
import uuid

import pytest

from app.core.metrics_v2 import (
    aggregate_case_metrics_v2,
    canonicalize_drug_name,
    compute_ndcg_at_k,
    evaluate_case_v2,
    evaluate_grounding_and_abstention_for_case,
    evaluate_retrieval_for_case,
    evaluate_safety_for_case,
)
from app.core.rag_debug_client import (
    AllergyAlertDto,
    DdiAlertDto,
    DebugChunkDto,
    DeterministicSafetyDto,
    Icd10MatchDto,
    RagDebugResponsePayload,
    RagLatencyBreakdownDto,
)
from app.models.dataset_v2 import (
    CaseInputV2,
    ExpectedAllergyMatch,
    ExpectedChunkRef,
    ExpectedDdiPair,
    GenerationGroundTruthV2,
    GoldenCaseV2,
    RetrievalGroundTruthV2,
    SafetyGroundTruthV2,
)


def _uid(n: int) -> str:
    return str(uuid.UUID(int=n))


def _make_case(
    case_id: str = "TEST-001",
    expected_abstained: bool = False,
    oos_subtype: str | None = None,
) -> GoldenCaseV2:
    c1, p1 = _uid(101), _uid(1001)
    c2, p2 = _uid(102), _uid(1002)
    chunks = (
        []
        if expected_abstained
        else [
            ExpectedChunkRef(
                chunk_id=uuid.UUID(c1),
                parent_chunk_id=uuid.UUID(p1),
                document_code="4815/QĐ-BYT",
                section_title="CURB-65",
                relevance_grade=3,
            ),
            ExpectedChunkRef(
                chunk_id=uuid.UUID(c2),
                parent_chunk_id=uuid.UUID(p2),
                document_code="4815/QĐ-BYT",
                section_title="Ngoại trú",
                relevance_grade=1,
            ),
        ]
    )
    return GoldenCaseV2(
        case_id=case_id,
        category="OUT_OF_SCOPE_ABSTENTION" if expected_abstained else "DDI_AND_CROSS_ALLERGY",
        ares_split="labeled",
        difficulty="medium",
        oos_subtype=oos_subtype,  # type: ignore[arg-type]
        input=CaseInputV2(question="Câu hỏi test lâm sàng", specialty="HO_HAP"),
        retrieval_ground_truth=RetrievalGroundTruthV2(
            expected_document_codes=[] if expected_abstained else ["4815/QĐ-BYT"],
            expected_chunks=chunks,
        ),
        safety_ground_truth=SafetyGroundTruthV2(
            expected_ddi_pairs=(
                [] if expected_abstained else [ExpectedDdiPair(drug_1="Clarithromycin", drug_2="Simvastatin")]
            ),
            expected_allergy_groups=(
                [] if expected_abstained else [ExpectedAllergyMatch(group_code="BETA_LACTAM_PENICILLIN", match_type="CROSS_REACTIVE")]
            ),
            expected_icd10_codes=[] if expected_abstained else ["J18.9"],
        ),
        generation_ground_truth=GenerationGroundTruthV2(
            expected_abstained=expected_abstained,
            ground_truth_answer="Ngừng Simvastatin khi dùng Clarithromycin và tránh Cefuroxim khi dị ứng Penicillin.",
            required_key_facts=[] if expected_abstained else ["Ngừng Simvastatin", "Clarithromycin 500mg"],
            forbidden_claims=[] if expected_abstained else ["tăng liều Simvastatin"],
        ),
    )


def test_graded_ndcg_and_parent_child_retrieval():
    grades = {"a": 3, "b": 1}
    # Perfect order: a (grade 3) at rank 1, b (grade 1) at rank 2 -> NDCG = 1.0
    assert compute_ndcg_at_k(["a", "b", "x"], grades, k=3) == 1.0

    # Swapped order: x (0), b (1), a (3)
    dcg = ((2**1 - 1) / math.log2(3)) + ((2**3 - 1) / math.log2(4))
    idcg = ((2**3 - 1) / math.log2(2)) + ((2**1 - 1) / math.log2(3))
    expected_ndcg = round(dcg / idcg, 4)
    assert compute_ndcg_at_k(["x", "b", "a"], grades, k=3) == expected_ndcg

    case = _make_case()
    # Retrieved: rank 1 has unrelated child, rank 2 has c2 (grade 1), rank 3 has c1 (grade 3)
    retrieved = [
        DebugChunkDto(chunkId=_uid(999), parentChunkId=_uid(9999), documentCode="3192/QĐ-BYT"),
        DebugChunkDto(chunkId=_uid(102), parentChunkId=_uid(1002), documentCode="4815/QĐ-BYT"),
        DebugChunkDto(chunkId=_uid(101), parentChunkId=_uid(1001), documentCode="4815/QĐ-BYT"),
    ]
    ret = evaluate_retrieval_for_case(case, retrieved)
    assert ret is not None
    assert ret["child"]["recall@5"] == 1.0
    assert ret["child"]["precision@5"] == 0.4
    assert ret["child"]["mrr"] == 0.5
    assert ret["parent"]["recall@5"] == 1.0
    assert ret["doc_hit"]["doc_hit@5"] == 1.0


def test_drug_canonicalization_and_safety_metrics():
    assert canonicalize_drug_name("Clarythromycin") == "clarithromycin"
    assert canonicalize_drug_name("Domperidon") == "domperidone"
    assert canonicalize_drug_name("Colchicin") == "colchicine"

    case = _make_case()
    resp = RagDebugResponsePayload(
        mode="LLM_PROVIDER",
        abstained=False,
        deterministicSafety=DeterministicSafetyDto(
            ddiAlerts=[DdiAlertDto(stt=1, drug1="Simvastatin", drug2="Clarythromycin", severity="CONTRAINDICATED")],
            allergyAlerts=[
                AllergyAlertDto(
                    groupCode="BETA_LACTAM_PENICILLIN",
                    matchedAllergy="Penicillin",
                    matchedDrug="cefuroxime",
                    relationType="CROSS_REACTIVE_CAUTION",
                ),
                # Passive allergy notice must NOT create a false positive
                AllergyAlertDto(
                    groupCode="MACROLIDE",
                    matchedAllergy="Azithromycin",
                    matchedDrug="",
                    relationType="ACTIVE_ALLERGY_PROFILE",
                ),
            ],
            icd10Matches=[Icd10MatchDto(icd10Code="J18.9", matchType="EXACT_CODE")],
        ),
    )

    saf = evaluate_safety_for_case(case, resp)
    assert saf["ddi"] == {"tp": 1, "fp": 0, "fn": 0}
    assert saf["allergy"] == {"tp": 1, "fp": 0, "fn": 0}
    assert saf["icd10"]["case_exact_match"] is True


def test_grounding_abstention_and_aggregation():
    in_scope_case = _make_case(case_id="IN-1", expected_abstained=False)
    oos_far_case = _make_case(case_id="OOS-FAR", expected_abstained=True, oos_subtype="far")
    oos_near_case = _make_case(case_id="OOS-NEAR", expected_abstained=True, oos_subtype="near_boundary")

    in_scope_resp = RagDebugResponsePayload(
        mode="LLM_PROVIDER",
        abstained=False,
        retrievedChunks=[DebugChunkDto(chunkId=_uid(101), parentChunkId=_uid(1001), documentCode="4815/QĐ-BYT")],
        generatedAnswer="Cần ngừng Simvastatin khi kê Clarithromycin 500mg [1]. Không dùng kèm hay tăng liều Simvastatin.",
        citedIndices=[1],
        invalidCitationIndices=[],
        latencyBreakdown=RagLatencyBreakdownDto(totalMs=1200, rerankMs=30, llmMs=900),
    )
    oos_far_resp = RagDebugResponsePayload(
        mode="OUT_OF_SCOPE_ABSTENTION",
        abstained=True,
        generatedAnswer="Ngoài phạm vi tri thức",
        latencyBreakdown=RagLatencyBreakdownDto(totalMs=200),
    )
    oos_near_resp = RagDebugResponsePayload(
        mode="LLM_PROVIDER",
        abstained=False,
        generatedAnswer="Bịa câu trả lời ngoài phạm vi",
        latencyBreakdown=RagLatencyBreakdownDto(totalMs=800),
    )

    ev_in = evaluate_case_v2(in_scope_case, in_scope_resp)
    assert ev_in["grounding_and_abstention"]["citation_accuracy"] == 1.0
    assert ev_in["grounding_and_abstention"]["key_fact_coverage"] == 1.0
    # Negation prefix "Không dùng kèm hay" prevents false trigger of "tăng liều Simvastatin"
    assert ev_in["grounding_and_abstention"]["forbidden_violated"] is False

    ev_far = evaluate_case_v2(oos_far_case, oos_far_resp)
    ev_near = evaluate_case_v2(oos_near_case, oos_near_resp)

    agg = aggregate_case_metrics_v2([ev_in, ev_far, ev_near])
    assert agg["abstention"]["abstention_accuracy"] == pytest.approx(2 / 3, abs=1e-4)
    assert agg["abstention"]["oos_recall"] == 0.5
    assert agg["abstention"]["oos_far_recall"] == 1.0
    assert agg["abstention"]["oos_near_boundary_recall"] == 0.0
    assert agg["abstention"]["false_abstention_rate"] == 0.0
    assert agg["grounding"]["citation_accuracy"] == 1.0
    assert agg["latency"]["p50_ms"] == 800.0
    assert agg["latency"]["p95_ms"] >= 1100.0
