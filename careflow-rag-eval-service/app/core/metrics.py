import numpy as np
from typing import List

def compute_faithfulness(supported_claims_count: int, total_claims_count: int) -> float:
    """
    Công thức Faithfulness (Độ trung thực) theo chuẩn RAGAs:
    F = |V| / |S|
    - |V|: Số mệnh đề (claims) được xác thực là có bằng chứng hỗ trợ từ context
    - |S|: Tổng số mệnh đề bóc tách được từ câu trả lời của LLM
    """
    if total_claims_count <= 0:
        return 0.0
    score = supported_claims_count / total_claims_count
    return float(round(min(max(score, 0.0), 1.0), 4))

def compute_context_precision(is_relevant_ranks: List[bool], total_relevant: int) -> float:
    """
    Công thức Context Precision@k theo chuẩn RAGAs:
    Precision@k = (true positives@k) / k
    Context Precision = [ sum_{k=1..K} (Precision@k * is_relevant@k) ] / total_number_of_relevant_items
    """
    if not is_relevant_ranks or total_relevant <= 0:
        return 0.0
    
    cumulative_relevant = 0
    precision_sum = 0.0
    
    for k, is_rel in enumerate(is_relevant_ranks, start=1):
        if is_rel:
            cumulative_relevant += 1
            precision_at_k = cumulative_relevant / k
            precision_sum += precision_at_k
            
    if cumulative_relevant == 0:
        return 0.0
        
    score = precision_sum / total_relevant
    return float(round(min(max(score, 0.0), 1.0), 4))

def compute_context_recall(attributed_gt_sentences: int, total_gt_sentences: int) -> float:
    """
    Công thức Context Recall theo chuẩn RAGAs:
    Context Recall = |Ground truth sentences attributed to context| / |Total sentences in ground truth|
    """
    if total_gt_sentences <= 0:
        return 0.0
    score = attributed_gt_sentences / total_gt_sentences
    return float(round(min(max(score, 0.0), 1.0), 4))

def cosine_similarity(vec_a: List[float], vec_b: List[float]) -> float:
    """
    Tính Cosine Similarity giữa 2 vectors nhúng:
    sim(a, b) = (a . b) / (||a|| * ||b||)
    """
    a = np.array(vec_a, dtype=float)
    b = np.array(vec_b, dtype=float)
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return float(np.dot(a, b) / (norm_a * norm_b))

def compute_answer_relevance(question_embedding: List[float], generated_questions_embeddings: List[List[float]]) -> float:
    """
    Công thức Answer Relevance (AR) theo chuẩn RAGAs:
    AR = (1/n) * sum_{i=1..n} sim(q, q_i)
    - q: Vector nhúng câu hỏi gốc của Bác sĩ
    - q_i: Vector nhúng các câu hỏi tiềm năng được LLM sinh ngược lại từ câu trả lời
    """
    if not generated_questions_embeddings or not question_embedding:
        return 0.0
    
    similarities = [
        cosine_similarity(question_embedding, gen_vec)
        for gen_vec in generated_questions_embeddings
    ]
    avg_sim = sum(similarities) / len(similarities)
    return float(round(min(max(avg_sim, 0.0), 1.0), 4))
