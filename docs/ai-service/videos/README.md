# Video Demo: Quy Trình Kiểm Định RAG Lâm Sàng (RAGAs Evaluation Demo)

> **Video quay màn hình thao tác tự động quá trình kiểm định hệ thống Clinical RAG bằng bộ chỉ số RAGAs (Retrieval Augmented Generation Assessment) trên CSDL PostgreSQL 16 pgvector (1.095 chunks Bộ Y tế) và mô hình thẩm định DeepSeek-V3.**

---

## 1. Thông Tin Tệp Video

- **Tệp video chính**: [`careflow-ragas-evaluation-demo.mp4`](./careflow-ragas-evaluation-demo.mp4)
- **Ảnh Thumbnail Cover**: [`careflow-ragas-evaluation-thumbnail.png`](./careflow-ragas-evaluation-thumbnail.png)
- **Độ phân giải**: Full HD 1080p (`1920 x 1080`), 30 fps
- **Thời lượng**: 44.6 giây
- **Định dạng & Chuẩn nén**: MP4 H.264 (High Profile, YUV420p) — tương thích 100% mọi thiết bị và slide PowerPoint
- **Dung lượng**: ~1.79 MB (tối ưu hóa tải nhanh)

---

## 2. Kịch Bản Video & 5 Giai Đoạn Trình Diễn

Video được tích hợp sẵn **con trỏ chuột ảo (Virtual Cursor)** cùng **thanh phụ đề định hướng (Stepper Banner)** ở mép trên màn hình:

1. **Giây 0:00 – 0:08 (Bước 1 — Tổng quan 4 chỉ số RAGAs)**:
   - Giới thiệu giao diện Dashboard #11 và hạ tầng CSDL 1.095 chunks phác đồ Bộ Y tế.
   - Chuột di chuyển rà soát qua 4 KPI Cards: **Faithfulness (0.853)**, **Answer Relevance (0.437)**, **Context Precision@k (1.000)**, **Context Recall (0.900)**.
2. **Giây 0:08 – 0:17 (Bước 2 — Mô hình Tam giác RAG Triad)**:
   - Chuyển sang Tab *Tam Giác RAG Triad*.
   - Khám phá 3 thực thể *Query ⟷ Context ⟷ Response* và cơ chế kiểm định đa chiều (Retrieval Quality vs. Generation Quality).
3. **Giây 0:17 – 0:28 (Bước 3 — Bộ dữ liệu chuẩn Golden Dataset & Bóc tách mệnh đề)**:
   - Chuyển sang Tab *Ma Trận Ca Bệnh*.
   - Chọn ca bệnh viêm phổi / ĐTĐ Type 2, cuộn xem bảng đối chiếu chi tiết: bóc tách từng mệnh đề y khoa (*Claim-level Faithfulness*) và 5 chunks ngữ cảnh trích xuất từ pgvector HNSW.
4. **Giây 0:28 – 0:40 (Bước 4 — Thực thi Sandbox Kiểm định Live API)**:
   - Chuyển sang Tab *Sandbox Chạy Thử Nghiệm*.
   - Chuột chọn ca lâm sàng và bấm nút **"Bắt Đầu Chạy Đánh Giá RAGAs (Live)"**.
   - Hiển thị hiệu ứng chạy 3 bước (Truy vấn CSDL $\rightarrow$ Bóc tách claims $\rightarrow$ LLM Judge chấm điểm) và render kết quả live tức thì.
5. **Giây 0:40 – 0:44 (Bước 5 — Tổng kết & Khẳng định an toàn phác đồ)**:
   - Hiển thị bảng điểm tổng hợp, kết thúc với thông điệp bảo chứng độ tin cậy trước khi ứng dụng lâm sàng.

---

## 3. Mã Nguồn Tạo Video Tự Động
Toàn bộ video được render tự động bằng script Python kết hợp Playwright & FFmpeg tại:
[`docs/ai-service/scripts/record_ragas_demo_video.py`](../scripts/record_ragas_demo_video.py)
