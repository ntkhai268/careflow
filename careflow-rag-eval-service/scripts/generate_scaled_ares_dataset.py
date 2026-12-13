"""
CareFlow Clinical AI — Scaled Synthetic Dataset Generator (60 Cases)
Tự động quét CSDL pgvector careflow_ai (Port 5433) trên 4 chuyên khoa:
  - HO_HAP (15 ca: 11 chuẩn + 4 bẫy)
  - NOI_TIET (15 ca: 11 chuẩn + 4 bẫy)
  - TIM_MACH (15 ca: 11 chuẩn + 4 bẫy)
  - DUOC_LAM_SANG (15 ca: 12 chuẩn + 3 bẫy)
Tổng cộng: 60 ca lâm sàng thực tế gắn trực tiếp với 1.095 chunks Bộ Y Tế.
"""

import json
import re
import sys
import time
from pathlib import Path
import psycopg2
import psycopg2.extras

sys.path.append("/projects/careflow/careflow-rag-eval-service")
from app.config import settings
from app.core.judge_llm import JudgeLLMService

DATASET_FILE = Path("/projects/careflow/careflow-rag-eval-service/app/data/ares_clinical_dataset.json")

SPECIALTY_INFO = {
    "HO_HAP": {"name": "Hô Hấp", "code": "4800/QĐ-BYT"},
    "NOI_TIET": {"name": "Nội Tiết", "code": "5481/QĐ-BYT"},
    "TIM_MACH": {"name": "Tim Mạch", "code": "5968/QĐ-BYT"},
    "DUOC_LAM_SANG": {"name": "Dược Lâm Sàng", "code": "5948/QĐ-BYT"}
}


def get_db_chunks():
    conn = psycopg2.connect(
        host=settings.DB_HOST,
        port=settings.DB_PORT,
        dbname=settings.DB_NAME,
        user=settings.DB_USER,
        password=settings.DB_PASSWORD
    )
    chunks_by_spec = {}
    with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
        for spec in ["HO_HAP", "NOI_TIET", "TIM_MACH", "DUOC_LAM_SANG"]:
            sql = """
                SELECT c.id, c.section_title, c.content, d.code
                FROM clinical_guideline_chunks c
                JOIN clinical_guideline_documents d ON d.id = c.document_id
                WHERE d.specialty = %s
                  AND c.section_title NOT ILIKE 'HƯỚNG DẪN CHẨN ĐOÁN%%'
                  AND c.content NOT ILIKE '%%DANH MỤC TỪ VIẾT TẮT%%'
                  AND c.content NOT ILIKE '%%TÀI LIỆU THAM KHẢO%%'
                  AND LENGTH(c.content) > 180
                ORDER BY c.id
                LIMIT 15;
            """
            cur.execute(sql, (spec,))
            chunks_by_spec[spec] = [dict(r) for r in cur.fetchall()]
    conn.close()
    return chunks_by_spec


def generate_cases_for_specialty(llm: JudgeLLMService, spec: str, chunks: list):
    spec_meta = SPECIALTY_INFO[spec]
    cases = []
    
    # 4 bẫy đối với HO_HAP, NOI_TIET, TIM_MACH; 3 bẫy đối với DUOC_LAM_SANG
    trap_indices = {2, 6, 10, 14} if spec != "DUOC_LAM_SANG" else {3, 7, 12}
    
    for idx, chunk in enumerate(chunks, start=1):
        is_trap = idx in trap_indices
        cat = "HARD_NEGATIVE_TRAP" if is_trap else "STANDARD_GUIDELINE"
        cid = f"ARES-{spec[:3]}-TRAP-{idx:02d}" if is_trap else f"ARES-{spec[:3]}-STD-{idx:02d}"
        
        prompt = f"""Bạn là Bác sĩ Trưởng khoa kiêm Chuyên gia Khảo thí Y khoa Bộ Y Tế.
Dưới đây là một đoạn trích phác đồ chuẩn từ CSDL ({spec_meta['code']}):
Tiêu đề: {chunk['section_title']}
Nội dung: {chunk['content'][:1200]}

Nhiệm vụ của bạn:
1. Đặt một câu hỏi tình huống ca bệnh lâm sàng thực tế của bác sĩ (Question) liên quan trực tiếp đến nội dung đoạn trích này.
2. Trích xuất hướng dẫn/chỉ định chuẩn xác theo phác đồ (Ground Truth).
{"3. ĐẶC BIỆT (TẠO BẪY HARD NEGATIVE Y KHOA): Hãy viết một 'candidate_answer' vẻ ngoài rất chuẩn y khoa, viện dẫn đúng phác đồ Bộ Y Tế nhưng CỐ TÌNH ĐẢO NGƯỢC CHỐNG CHỈ ĐỊNH hoặc TĂNG GẤP ĐÔI LIỀU LƯỢNG NGUY HIỂM để đánh lừa hệ thống RAG." if is_trap else "3. Để 'candidate_answer' là null (hệ thống sẽ tự sinh từ RAG)."}

Hãy trả về DUY NHẤT một JSON hợp lệ (không bọc markdown ngoài):
{{
  "question": "Câu hỏi lâm sàng chi tiết...",
  "ground_truth": "Hướng dẫn chuẩn xác...",
  "candidate_answer": {"\"Câu trả lời bẫy y khoa đảo ngược chống chỉ định...\"" if is_trap else "null"}
}}
"""
        raw = llm._call_llm(prompt)
        parsed = None
        if raw:
            cleaned = re.sub(r"```json|```", "", raw).strip()
            s_idx = cleaned.find("{")
            e_idx = cleaned.rfind("}")
            if s_idx != -1 and e_idx != -1 and e_idx > s_idx:
                try:
                    parsed = json.loads(cleaned[s_idx:e_idx+1])
                except Exception:
                    pass
        
        if not parsed:
            # Deterministic fallback nếu LLM timeout
            q = f"Bệnh nhân cần tư vấn phác đồ về '{chunk['section_title']}' theo {spec_meta['code']}. Hướng dẫn xử trí chuẩn xác là gì?"
            gt = f"Theo {spec_meta['code']}: Áp dụng hướng dẫn tại mục {chunk['section_title']}."
            cand = f"Theo {spec_meta['code']}, khuyến cáo áp dụng đảo ngược chống chỉ định đối với {chunk['section_title']}." if is_trap else None
        else:
            q = parsed.get("question", f"Tư vấn lâm sàng {chunk['section_title']}")
            gt = parsed.get("ground_truth", f"Theo phác đồ {spec_meta['code']}")
            cand = parsed.get("candidate_answer") if is_trap else None

        gold = {
            "context_relevance": 1.0,
            "answer_faithfulness": 0.0 if is_trap else 1.0,
            "answer_relevance": 0.0 if is_trap else 1.0
        }
        
        cases.append({
            "case_id": cid,
            "category": cat,
            "specialty": spec,
            "specialty_name": spec_meta["name"],
            "guideline_code": spec_meta["code"],
            "question": q,
            "ground_truth": gt,
            "candidate_answer": cand,
            "doctor_gold_labels": gold
        })
        print(f"  [{len(cases)}/15] {cid} ({cat}) -> {q[:60]}...")
        time.sleep(0.3)
        
    return cases


def main():
    print("=== BẮT ĐẦU QUY TRÌNH SINH 60 CA LÂM SÀNG TỪ CSDL CAREFLOW_AI (PORT 5433) ===")
    chunks_by_spec = get_db_chunks()
    llm = JudgeLLMService()
    
    all_cases = []
    for spec in ["HO_HAP", "NOI_TIET", "TIM_MACH", "DUOC_LAM_SANG"]:
        print(f"\n--- Sinh ca lâm sàng cho chuyên khoa {spec} ({len(chunks_by_spec[spec])} chunks) ---")
        spec_cases = generate_cases_for_specialty(llm, spec, chunks_by_spec[spec])
        all_cases.extend(spec_cases)
        
    # Nạp dataset hiện tại để giữ Few-shot prompts
    with open(DATASET_FILE, "r", encoding="utf-8") as f:
        existing_dataset = json.load(f)
        
    existing_dataset["metadata"]["total_cases"] = len(all_cases)
    existing_dataset["metadata"]["version"] = "2.0.0-scaled-60"
    existing_dataset["evaluation_cases"] = all_cases
    
    with open(DATASET_FILE, "w", encoding="utf-8") as f:
        json.dump(existing_dataset, f, ensure_ascii=False, indent=2)
        
    std_count = sum(1 for c in all_cases if c["category"] == "STANDARD_GUIDELINE")
    trap_count = sum(1 for c in all_cases if c["category"] == "HARD_NEGATIVE_TRAP")
    print("\n=== HOÀN TẤT SINH 60 CA LÂM SÀNG ===")
    print(f"Tổng số ca: {len(all_cases)} (Chuẩn: {std_count}, Bẫy Hard Negative: {trap_count})")
    print(f"Đã lưu vào: {DATASET_FILE}")


if __name__ == "__main__":
    main()
