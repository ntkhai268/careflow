import pytest
from app.core.metrics import (
    compute_faithfulness,
    compute_context_precision,
    compute_context_recall,
    compute_answer_relevance,
    cosine_similarity
)

def test_compute_faithfulness_normal():
    # 3 trên 4 luận điểm có căn cứ
    assert compute_faithfulness(3, 4) == 0.75
    # 4 trên 4 luận điểm có căn cứ
    assert compute_faithfulness(4, 4) == 1.0

def test_compute_faithfulness_zero_division():
    # Trường hợp không bóc tách được luận điểm nào
    assert compute_faithfulness(0, 0) == 0.0

def test_compute_context_precision_perfect_ranking():
    # 2 chunks liên quan đều nằm ở Rank 1 và Rank 2
    # Precision@1 = 1/1 = 1.0
    # Precision@2 = 2/2 = 1.0
    # Context Precision = (1.0 + 1.0) / 2 = 1.0
    is_relevant = [True, True, False]
    assert compute_context_precision(is_relevant, total_relevant=2) == 1.0

def test_compute_context_precision_degraded_ranking():
    # Chunk liên quan bị tụt xuống Rank 2
    # Precision@1 = 0/1 = 0
    # Precision@2 = 1/2 = 0.5
    # Context Precision = 0.5 / 1 = 0.5
    is_relevant = [False, True, False]
    assert compute_context_precision(is_relevant, total_relevant=1) == 0.5

def test_compute_context_precision_empty():
    assert compute_context_precision([], 0) == 0.0
    assert compute_context_precision([False, False], 0) == 0.0

def test_compute_context_recall():
    # 3 câu trong Ground Truth có dữ kiện trong context trên tổng số 4 câu
    assert compute_context_recall(3, 4) == 0.75
    assert compute_context_recall(0, 0) == 0.0

def test_cosine_similarity():
    vec_a = [1.0, 0.0, 0.0]
    vec_b = [1.0, 0.0, 0.0]
    vec_c = [0.0, 1.0, 0.0]
    assert pytest.approx(cosine_similarity(vec_a, vec_b), 0.001) == 1.0
    assert pytest.approx(cosine_similarity(vec_a, vec_c), 0.001) == 0.0

def test_compute_answer_relevance():
    q_vec = [1.0, 0.0, 0.0]
    gen_vecs = [
        [1.0, 0.0, 0.0],
        [0.8, 0.6, 0.0],
    ]
    # sim(q, g1) = 1.0, sim(q, g2) = 0.8 -> AR = (1.0 + 0.8) / 2 = 0.9
    assert pytest.approx(compute_answer_relevance(q_vec, gen_vecs), 0.001) == 0.9
