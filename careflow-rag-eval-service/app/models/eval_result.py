from typing import List, Optional
from pydantic import BaseModel, Field
from app.models.dataset import RetrievedChunk, ClaimItem

class MetricScores(BaseModel):
    faithfulness: float = Field(..., ge=0.0, le=1.0)
    answer_relevance: float = Field(..., ge=0.0, le=1.0)
    context_precision: float = Field(..., ge=0.0, le=1.0)
    context_recall: Optional[float] = Field(None, ge=0.0, le=1.0)

class EvaluationResult(BaseModel):
    case_id: str
    specialty: str
    question: str
    ground_truth: Optional[str] = None
    generated_answer: str
    contexts: List[RetrievedChunk]
    scores: MetricScores
    claims: List[ClaimItem] = Field(default_factory=list)
    metric_details: dict = Field(default_factory=dict)
    status: str = "PASS"  # PASS | WARN | FAIL
    execution_time_ms: int = 0
    judge_provider: str = "UNKNOWN"
    retrieval_source: str = "UNKNOWN"

class EvalRunRequest(BaseModel):
    case_id: Optional[str] = None
    question: str
    specialty: str = "HO_HAP"
    ground_truth: Optional[str] = None
    provided_answer: Optional[str] = None
    use_cached_golden: bool = False
    top_k: int = 5

class EvalRunResponse(BaseModel):
    result: EvaluationResult
    message: str = "Evaluation completed successfully"

class BenchmarkSummary(BaseModel):
    total_cases: int
    passed_cases: int
    pass_rate_percent: float
    avg_faithfulness: float
    avg_answer_relevance: float
    avg_context_precision: float
    avg_context_recall: float
    avg_latency_ms: float
    cases: List[EvaluationResult]
