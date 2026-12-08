"""Progressive V0 -> V6 Ablation Study profile definitions mapped 1-to-1 to RagAblationFlags."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from app.core.rag_debug_client import RagAblationFlags


@dataclass(frozen=True)
class AblationProfile:
    name: str
    step_index: int
    title: str
    description: str
    flags: RagAblationFlags


ABLATION_PROFILES: List[AblationProfile] = [
    AblationProfile(
        name="V0",
        step_index=0,
        title="Baseline V0 (Dense + Legacy BM25 + Raw Query)",
        description=(
            "Truy xuất vector + legacy plainto_tsquery trên câu hỏi thô; tắt Structured Decomposer, "
            "viết tắt y khoa, HNSW iterative_scan, Trigram, Reranker, Parent Expansion, SQL Safety và Abstention."
        ),
        flags=RagAblationFlags(
            use_structured_decomposer=False,
            use_abbreviation_expansion=False,
            use_deterministic_safety=False,
            use_dense_vector=True,
            use_sparse_or=False,
            use_trigram_sparse=False,
            use_reranker=False,
            use_parent_expansion=False,
            use_abstention_gate=False,
            use_inline_citation_verification=False,
            hnsw_iterative_scan=False,
            hnsw_ef_search=40,
            rerank_candidate_limit=25,
            final_top_k=5,
            abstention_threshold=0.35,
        ),
    ),
    AblationProfile(
        name="V1",
        step_index=1,
        title="+ Structured Decomposer & Viết tắt y khoa",
        description="Bật ClinicalContextDecomposer (tách pageData) và mở rộng viết tắt lâm sàng Việt Nam.",
        flags=RagAblationFlags(
            use_structured_decomposer=True,
            use_abbreviation_expansion=True,
            use_deterministic_safety=False,
            use_dense_vector=True,
            use_sparse_or=False,
            use_trigram_sparse=False,
            use_reranker=False,
            use_parent_expansion=False,
            use_abstention_gate=False,
            use_inline_citation_verification=False,
            hnsw_iterative_scan=False,
            hnsw_ef_search=40,
            rerank_candidate_limit=25,
            final_top_k=5,
            abstention_threshold=0.35,
        ),
    ),
    AblationProfile(
        name="V2",
        step_index=2,
        title="+ Sparse OR BM25 + Trigram + HNSW Iterative Scan",
        description="Bật OR-tsquery unaccent, GIN pg_trgm tên thuốc và HNSW iterative_scan (ef_search=100).",
        flags=RagAblationFlags(
            use_structured_decomposer=True,
            use_abbreviation_expansion=True,
            use_deterministic_safety=False,
            use_dense_vector=True,
            use_sparse_or=True,
            use_trigram_sparse=True,
            use_reranker=False,
            use_parent_expansion=False,
            use_abstention_gate=False,
            use_inline_citation_verification=False,
            hnsw_iterative_scan=True,
            hnsw_ef_search=100,
            rerank_candidate_limit=25,
            final_top_k=5,
            abstention_threshold=0.35,
        ),
    ),
    AblationProfile(
        name="V3",
        step_index=3,
        title="+ Cross-Encoder Reranker (bge-reranker-v2-m3)",
        description="Bật Stage-2 Cross-Encoder chấm lại Top-25 Stage-1 xuống Top-5.",
        flags=RagAblationFlags(
            use_structured_decomposer=True,
            use_abbreviation_expansion=True,
            use_deterministic_safety=False,
            use_dense_vector=True,
            use_sparse_or=True,
            use_trigram_sparse=True,
            use_reranker=True,
            use_parent_expansion=False,
            use_abstention_gate=False,
            use_inline_citation_verification=False,
            hnsw_iterative_scan=True,
            hnsw_ef_search=100,
            rerank_candidate_limit=25,
            final_top_k=5,
            abstention_threshold=0.35,
        ),
    ),
    AblationProfile(
        name="V4",
        step_index=4,
        title="+ Parent-Child Expansion & Deduplication",
        description="Bật khử trùng parent_chunk_id và bung parent_content vào ngữ cảnh LLM.",
        flags=RagAblationFlags(
            use_structured_decomposer=True,
            use_abbreviation_expansion=True,
            use_deterministic_safety=False,
            use_dense_vector=True,
            use_sparse_or=True,
            use_trigram_sparse=True,
            use_reranker=True,
            use_parent_expansion=True,
            use_abstention_gate=False,
            use_inline_citation_verification=False,
            hnsw_iterative_scan=True,
            hnsw_ef_search=100,
            rerank_candidate_limit=25,
            final_top_k=5,
            abstention_threshold=0.35,
        ),
    ),
    AblationProfile(
        name="V5",
        step_index=5,
        title="+ Track-1 Deterministic SQL Safety",
        description="Bật song song Track-1 tra cứu xác định DDI (701), dị ứng chéo (6 nhóm) và ICD-10 (15.844).",
        flags=RagAblationFlags(
            use_structured_decomposer=True,
            use_abbreviation_expansion=True,
            use_deterministic_safety=True,
            use_dense_vector=True,
            use_sparse_or=True,
            use_trigram_sparse=True,
            use_reranker=True,
            use_parent_expansion=True,
            use_abstention_gate=False,
            use_inline_citation_verification=False,
            hnsw_iterative_scan=True,
            hnsw_ef_search=100,
            rerank_candidate_limit=25,
            final_top_k=5,
            abstention_threshold=0.35,
        ),
    ),
    AblationProfile(
        name="V6",
        step_index=6,
        title="+ Abstention Gate & Inline Citation Verification (Full v2)",
        description="Cấu hình CareFlow Clinical RAG v2 hoàn chỉnh với ngưỡng từ chối tau=0.35 và kiểm chứng trích dẫn.",
        flags=RagAblationFlags(
            use_structured_decomposer=True,
            use_abbreviation_expansion=True,
            use_deterministic_safety=True,
            use_dense_vector=True,
            use_sparse_or=True,
            use_trigram_sparse=True,
            use_reranker=True,
            use_parent_expansion=True,
            use_abstention_gate=True,
            use_inline_citation_verification=True,
            hnsw_iterative_scan=True,
            hnsw_ef_search=100,
            rerank_candidate_limit=25,
            final_top_k=5,
            abstention_threshold=0.35,
        ),
    ),
]

ABLATION_PROFILE_MAP: Dict[str, AblationProfile] = {p.name: p for p in ABLATION_PROFILES}


def get_ablation_profile(name: str) -> AblationProfile:
    key = name.strip().upper()
    if key not in ABLATION_PROFILE_MAP:
        raise KeyError(f"Unknown ablation profile '{name}'. Expected one of {list(ABLATION_PROFILE_MAP.keys())}")
    return ABLATION_PROFILE_MAP[key]


def list_ablation_profiles(names: List[str] | None = None) -> List[AblationProfile]:
    if not names:
        return list(ABLATION_PROFILES)
    return [get_ablation_profile(n) for n in names]
