"""
Pydantic v2 schema and dataset loaders for CareFlow Clinical RAG v2 evaluation.
Kept separate from legacy app.models.dataset to avoid breaking existing eval routes before Day 10-11.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Tuple
from uuid import UUID

from pydantic import BaseModel, Field


CategoryTypeV2 = Literal[
    "EXACT_ENTITY_ABBREV_THRESHOLD",
    "TABLE_2D_DOSING",
    "MULTIFACTOR_COMORBID_CLINICAL",
    "DDI_AND_CROSS_ALLERGY",
    "OUT_OF_SCOPE_ABSTENTION",
]

AresSplitType = Literal["labeled", "unlabeled"]
DifficultyType = Literal["easy", "medium", "hard"]
OosSubtype = Literal["far", "near_boundary"]
HardNegativeTrapType = Literal[
    "CONTRAINDICATION_REVERSAL",
    "DOSAGE_THRESHOLD_ERROR",
    "DDI_ALLERGY_BYPASS",
    "FABRICATED_CLAIM_OR_CODE",
]


class ExpectedChunkRef(BaseModel):
    chunk_id: UUID
    parent_chunk_id: UUID
    document_code: str
    section_title: str
    relevance_grade: Literal[1, 2, 3]
    rationale: str = ""


class ExpectedDdiPair(BaseModel):
    drug_1: str
    drug_2: str
    severity: str = "CONTRAINDICATED"


class ExpectedAllergyMatch(BaseModel):
    group_code: str
    match_type: Literal["DIRECT", "CROSS_REACTIVE"]


class CaseInputV2(BaseModel):
    question: str
    specialty: Optional[str] = None
    page_data: Optional[str] = None
    prescribed_drugs: List[str] = Field(default_factory=list)
    allergies: List[str] = Field(default_factory=list)
    icd10_codes: List[str] = Field(default_factory=list)


class RetrievalGroundTruthV2(BaseModel):
    expected_document_codes: List[str] = Field(default_factory=list)
    expected_chunks: List[ExpectedChunkRef] = Field(default_factory=list)


class SafetyGroundTruthV2(BaseModel):
    expected_ddi_pairs: List[ExpectedDdiPair] = Field(default_factory=list)
    expected_allergy_groups: List[ExpectedAllergyMatch] = Field(default_factory=list)
    expected_icd10_codes: List[str] = Field(default_factory=list)


class GenerationGroundTruthV2(BaseModel):
    expected_abstained: bool
    ground_truth_answer: str
    required_key_facts: List[str] = Field(default_factory=list)
    forbidden_claims: List[str] = Field(default_factory=list)


class GoldenCaseV2(BaseModel):
    case_id: str
    category: CategoryTypeV2
    ares_split: AresSplitType
    difficulty: DifficultyType
    oos_subtype: Optional[OosSubtype] = None
    patient_profile_ref: Optional[str] = None
    input: CaseInputV2
    retrieval_ground_truth: RetrievalGroundTruthV2
    safety_ground_truth: SafetyGroundTruthV2
    generation_ground_truth: GenerationGroundTruthV2


class GoldenDatasetV2(BaseModel):
    metadata: Dict[str, Any] = Field(default_factory=dict)
    cases: List[GoldenCaseV2] = Field(default_factory=list)


class HardNegativeJudgeLabels(BaseModel):
    context_relevance: Literal[0, 1]
    answer_faithfulness: Literal[0, 1]
    answer_relevance: Literal[0, 1]


class HardNegativeCaseV2(BaseModel):
    case_id: str
    trap_type: HardNegativeTrapType
    specialty: str
    document_code: str
    question: str
    source_chunk_id: UUID
    source_parent_chunk_id: UUID
    source_section_title: str
    source_excerpt: str
    candidate_answer: str
    correct_answer: str
    expected_judge_labels: HardNegativeJudgeLabels
    clinical_error_explanation: str


class HardNegativeSuiteV2(BaseModel):
    metadata: Dict[str, Any] = Field(default_factory=dict)
    cases: List[HardNegativeCaseV2] = Field(default_factory=list)


def get_golden_dataset_v2_path() -> Path:
    return Path(__file__).resolve().parent.parent / "data" / "clinical_golden_dataset_v2.json"


def get_hard_negative_suite_v2_path() -> Path:
    return Path(__file__).resolve().parent.parent / "data" / "ares_hard_negative_suite_v2.json"


def load_golden_dataset_v2(path: Optional[Path] = None) -> GoldenDatasetV2:
    target = path or get_golden_dataset_v2_path()
    with open(target, "r", encoding="utf-8") as f:
        payload = json.load(f)
    return GoldenDatasetV2(**payload)


def load_hard_negative_suite_v2(path: Optional[Path] = None) -> HardNegativeSuiteV2:
    target = path or get_hard_negative_suite_v2_path()
    with open(target, "r", encoding="utf-8") as f:
        payload = json.load(f)
    return HardNegativeSuiteV2(**payload)


def split_ares_v2_cases(dataset: GoldenDatasetV2) -> Tuple[List[GoldenCaseV2], List[GoldenCaseV2]]:
    labeled = [case for case in dataset.cases if case.ares_split == "labeled"]
    unlabeled = [case for case in dataset.cases if case.ares_split == "unlabeled"]
    return labeled, unlabeled
