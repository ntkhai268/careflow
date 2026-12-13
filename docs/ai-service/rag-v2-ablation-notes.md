# Ghi Chú Thực Nghiệm Đánh Giá RAG v2 (Ablation Notes)

> **Mục đích**: Theo dõi các cấu hình biến thể đã được thiết kế sẵn tham số trong pipeline nạp dữ liệu để đo lường đối chứng khách quan ở **Ngày 12–14** (trên bộ `Clinical Golden Dataset v2` 100–120 ca).

---

## 1. So Sánh Chiến Lược Contextual Prefix (`--prefix-mode rule` vs `--prefix-mode ai`)

Phân hệ [`careflow-rag-indexing`](../../careflow-rag-indexing/README.md) (entrypoint [`cli.py`](../../careflow-rag-indexing/cli.py) hoặc wrapper mỏng [`scripts/ingest_clinical_rag_v2.py`](../../scripts/ingest_clinical_rag_v2.py)) hỗ trợ hai chế độ sinh `Contextual Prefix` cho cột `embedding_content`, trong khi giữ cố định 100% cách chia Parent/Child, cột `content`, `parent_content` và định danh `UUIDv5` (`document_id`, `parent_chunk_id`, `id` của chunk):

1. **Chế độ `rule` (Đang nạp mặc định ở Ngày 4–5)**:
   - Lệnh chạy:
     ```powershell
     .\.venv\Scripts\python.exe scripts/ingest_clinical_rag_v2.py --prefix-mode rule
     ```
   - Cơ chế: Ghép xác định từ Metadata tài liệu + Cây phân cấp ngữ nghĩa 6 tầng của Heading:
     `[Phác đồ: <Tên tài liệu> (<Số hiệu>) | Chuyên khoa: <Mã khoa> | Mục: <Đường dẫn Heading>]`
   - Ưu điểm: Tốc độ tức thì, chi phí 0 đồng, không phụ thuộc API ngoài, 0% rủi ro suy diễn sai lệch.

2. **Chế độ `ai` (Anthropic Contextual Retrieval — Đo đối chứng ở Ngày 12–14)**:
   - Lệnh chạy khi làm thực nghiệm báo cáo:
     ```powershell
     .\.venv\Scripts\python.exe scripts/ingest_clinical_rag_v2.py --prefix-mode ai
     ```
   - Biến môi trường hỗ trợ đa nhà cung cấp (không khóa cứng model):
     - `AI_PREFIX_API_KEY` *(fallback sang `DEEPSEEK_API_KEY` hoặc `OPENAI_API_KEY`)*
     - `AI_PREFIX_BASE_URL` *(mặc định `https://api.deepseek.com/v1`)*
     - `AI_PREFIX_MODEL` *(mặc định `deepseek-chat`)*
   - Cơ chế: Giữ nguyên Header cấu trúc của `rule`, nối thêm 1–2 câu ngữ cảnh lâm sàng (tối đa 45 từ) do LLM tóm tắt từ cặp `(Parent, Child)` để giải quyết hiện tượng đại từ thay thế (*"thuốc này"*, *"nhóm trên"*) và mục con khuyết tên bệnh trong sách tuyển tập (`361/QĐ-BYT`, `5643/QĐ-BYT`). Lưu cache tại `careflow-rag-indexing/.cache/ai_prefix_cache.json`.

### Quy trình đo đối chứng khi viết báo cáo (Ngày 12–14)
1. Hoàn thành bộ `Clinical Golden Dataset v2` (100–120 ca có gán `expected_chunk_ids`). Vì `chunk_id` sinh bằng `UUIDv5` cố định theo `(doc_code, parent_index, child_index)`, bộ nhãn Ground Truth giữ nguyên hiệu lực cho cả hai chế độ.
2. Đo `Recall@5`, `MRR`, `NDCG@5`, `Faithfulness` trên bản `--prefix-mode rule`.
3. Chạy lại `ingest_clinical_rag_v2.py --prefix-mode ai` và đo lại trên cùng 100–120 ca.
4. Đưa bảng so sánh `rule` vs `ai` (kèm chi phí token và thời gian nạp) vào mục **Ablation Study** của báo cáo đồ án; giữ lại cấu hình đạt hiệu quả cao nhất làm bản chốt.
