from typing import List, Optional
from pydantic import BaseModel, Field
from pathlib import Path
import json

class RetrievedChunk(BaseModel):
    id: str
    section: str
    content: str
    rank: int
    score: float
    is_relevant: bool = True

class ClaimItem(BaseModel):
    statement: str
    is_supported: bool
    citation: Optional[str] = None
    reasoning: Optional[str] = None

class EvaluationCase(BaseModel):
    id: str
    specialty: str
    specialty_name: str
    guideline_code: str
    guideline_name: str
    question: str
    ground_truth: str
    contexts: List[RetrievedChunk] = Field(default_factory=list)
    initial_answer: Optional[str] = None

def get_golden_dataset_path() -> Path:
    return Path(__file__).resolve().parent.parent / "data" / "golden_dataset.json"

def load_golden_dataset() -> List[EvaluationCase]:
    dataset_file = get_golden_dataset_path()
    if not dataset_file.exists():
        return []
    with open(dataset_file, "r", encoding="utf-8") as f:
        raw_data = json.load(f)
    return [EvaluationCase(**item) for item in raw_data]
