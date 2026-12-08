import pytest
from app.core.judge_llm import JudgeLLMService

def test_extract_claims_heuristic():
    judge = JudgeLLMService()
    answer = "CURB-65 được đánh giá là 1 điểm. Kháng sinh Amoxicillin 1g uống 2 lần mỗi ngày."
    claims = judge.extract_claims(question="Chẩn đoán thế nào?", answer=answer)
    assert len(claims) >= 2
    assert any("CURB-65" in c for c in claims)

def test_verify_claims_against_context():
    judge = JudgeLLMService()
    context = "Theo phác đồ, CURB-65 1 điểm thì điều trị ngoại trú. Amoxicillin liều 1g x 2 lần/ngày."
    claims = [
        "CURB-65 1 điểm điều trị ngoại trú",
        "Dùng thuốc ngủ Diazepam liều cao"  # Luận điểm không có trong context (Ảo giác)
    ]
    results = judge.verify_claims(context=context, claims=claims)
    assert len(results) == 2
    assert results[0].is_supported is True
    assert results[1].is_supported is False

def test_generate_questions_for_relevance():
    judge = JudgeLLMService()
    answer = "Paris là thủ đô của nước Pháp và nằm ở Tây Âu."
    questions = judge.generate_potential_questions(answer=answer, n=2)
    assert len(questions) == 2
    assert all(len(q) > 5 for q in questions)
