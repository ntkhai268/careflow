"""Pydantic v2 response & request schemas for CareFlow Clinical RAG v2 evaluation, ablation, and ARES PPI."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from app.core.rag_debug_client import RagAblationFlags


class RunCaseV2Request(BaseModel):
    case_id: str
    profile: str = "V6"
    generate_answer: bool = True
    ablation_override: Optional[RagAblationFlags] = None


class AblationRunRequest(BaseModel):
    profiles: List[str] = Field(default_factory=lambda: ["V0", "V1", "V2", "V3", "V4", "V5", "V6"])
    generate_answer: bool = True
    case_ids: Optional[List[str]] = None
    categories: Optional[List[str]] = None
    ares_split: Optional[str] = None
    limit: Optional[int] = None
    save_report: bool = True
    export_labeled_predictions: bool = True
    export_all_predictions: bool = True
    predictions_profile: str = "V6"


class CaseEvalV2Result(BaseModel):
    case_id: str
    profile: str
    category: str
    ares_split: str
    mode: str
    abstained: bool
    top1_rerank_score: Optional[float] = None
    retrieved_chunk_ids: List[str] = Field(default_factory=list)
    retrieved_parent_chunk_ids: List[str] = Field(default_factory=list)
    generated_answer: Optional[str] = None
    cited_indices: List[int] = Field(default_factory=list)
    invalid_citation_indices: List[int] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    retrieval: Optional[Dict[str, Any]] = None
    safety: Dict[str, Any] = Field(default_factory=dict)
    grounding_and_abstention: Dict[str, Any] = Field(default_factory=dict)
    latency: Dict[str, Any] = Field(default_factory=dict)


class AblationStepSummary(BaseModel):
    profile: str
    step_index: int
    title: str
    description: str
    flags: Dict[str, Any]
    metrics: Dict[str, Any]
    case_results: List[CaseEvalV2Result] = Field(default_factory=list)


class WilcoxonComparison(BaseModel):
    baseline_profile: str
    candidate_profile: str
    metric: str
    n_pairs: int
    n_nonzero: int
    statistic: Optional[float] = None
    p_value: float
    mean_baseline: float
    mean_candidate: float
    mean_delta: float
    median_delta: float
    significant_005: bool
    significant_001: bool
    significant_0001: bool


class AblationMatrixReport(BaseModel):
    generated_at: str
    total_cases_evaluated: int
    generate_answer: bool
    profiles_order: List[str]
    steps: List[AblationStepSummary]
    wilcoxon_sequential: List[WilcoxonComparison] = Field(default_factory=list)
    wilcoxon_vs_v0: List[WilcoxonComparison] = Field(default_factory=list)
    labeled_predictions_path: Optional[str] = None
    all_predictions_path: Optional[str] = None
    report_path: Optional[str] = None


class AresV2PpiRequest(BaseModel):
    profile: str = "V6"
    alpha: float = Field(default=0.05, gt=0.0, lt=0.5)
    human_annotations_path: Optional[str] = None
    human_annotations: Optional[List[Dict[str, Any]]] = None
    predictions_by_case_id: Optional[Dict[str, Dict[str, Any]]] = None
    case_ids: Optional[List[str]] = None
    save_report: bool = True


class AresV2HardNegativeRequest(BaseModel):
    case_ids: Optional[List[str]] = None
    save_report: bool = True
