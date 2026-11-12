import pytest
from app.core.hybrid_retriever import ClinicalRetriever

def test_retriever_fallback_to_golden_dataset():
    retriever = ClinicalRetriever()
    chunks = retriever.retrieve_top_k(
        query="Viêm phổi mắc phải cộng đồng CURB-65",
        specialty="HO_HAP",
        k=3
    )
    assert len(chunks) > 0
    assert chunks[0].rank == 1
    assert len(chunks[0].content) > 10
    assert chunks[0].score >= 0.0
