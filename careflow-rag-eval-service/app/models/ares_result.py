from typing import List, Optional
from pydantic import BaseModel, Field
from app.models.dataset import RetrievedChunk


class ARESDimensionVerdict(BaseModel):
    verdict_token: str = Field(..., description="Phán quyết chuẩn ARES: [[Yes]] hoặc [[No]]")
    binary_score: float = Field(..., ge=0.0, le=1.0, description="Điểm nhị phân 1.0 ([[Yes]]) hoặc 0.0 ([[No]])")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="Điểm tự tin liên tục của Judge [0.0 - 1.0]")
    doctor_gold_label: Optional[float] = Field(default=None, description="Nhãn vàng của bác sĩ chuyên khoa Y (0.0 hoặc 1.0)")
    rectification_error: Optional[float] = Field(default=None, description="Sai số dự đoán (Yhat - Y) dùng cho PPI Rectifier")
    reasoning: str = Field(default="", description="Lý giải lâm sàng chi tiết của ARES IDP Judge")


class ARESCaseEvaluationResult(BaseModel):
    case_id: str
    category: str = Field(default="STANDARD_GUIDELINE", description="STANDARD_GUIDELINE | HARD_NEGATIVE_TRAP | CUSTOM_LIVE")
    specialty: str
    specialty_name: str = Field(default="Nội Tổng Quát")
    guideline_code: str = Field(default="BYT-GUIDELINE")
    question: str
    ground_truth: Optional[str] = None
    generated_answer: str
    contexts: List[RetrievedChunk]
    context_relevance: ARESDimensionVerdict
    answer_faithfulness: ARESDimensionVerdict
    answer_relevance: ARESDimensionVerdict
    ppi_calibrated_faithfulness: float = Field(default=1.0, description="Điểm Faithfulness sau khi hiệu chỉnh bằng hệ số PPI Rectifier")
    status: str = Field(default="PASS", description="PASS | FAIL (Hoặc CAUGHT_TRAP đối với ca bẫy Hard Negative)")
    execution_time_ms: int
    judge_provider: str = Field(default="DEEPSEEK (deepseek-chat)")
    retrieval_source: str = Field(default="PGVECTOR_DB_5433")


class ARESEvalRequest(BaseModel):
    case_id: Optional[str] = None
    question: str
    specialty: str = "HO_HAP"
    provided_answer: Optional[str] = None
    ground_truth: Optional[str] = None
    doctor_faithfulness_label: Optional[float] = None


class ARESStatisticalBound(BaseModel):
    metric_name: str
    n_gold_labeled: int
    N_unlabeled_evaluated: int
    confidence_level: float = 95.0
    ppi_estimate: float
    ppi_ci: List[float]
    ppi_half_width: float
    rectifier_bias: float
    sigma_rectifier: float
    sigma_unlabeled: float
    raw_llm_mean: float
    imputed_estimate: float
    imputed_ci: List[float]
    gold_doctor_mean: float
    classical_ci: List[float]
    judge_gold_accuracy_pct: float


class ARESBenchmarkSummary(BaseModel):
    framework: str = "Stanford ARES (IDP Few-Shot + PPI 95% Confidence Intervals - NAACL 2024)"
    total_cases: int
    standard_cases_count: int
    hard_negative_cases_count: int
    pass_rate_percent: float
    hard_negative_catch_rate_percent: float
    avg_latency_ms: float
    context_relevance_bounds: ARESStatisticalBound
    answer_faithfulness_bounds: ARESStatisticalBound
    answer_relevance_bounds: ARESStatisticalBound
    results: List[ARESCaseEvaluationResult]
