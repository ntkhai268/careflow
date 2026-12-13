# Báo Cáo Kiểm Định Chất Lượng Chunking & Lộ Trình Tối Ưu Hóa Metrics RAG

> **Dự án**: CareFlow — Phân hệ Trợ lý AI Lâm Sàng & Clinical RAG  
> **Tài liệu tham chiếu**:  
> - Báo cáo video trình diễn: [`docs/ai-service/videos/careflow-chunking-evaluation-and-remediation.mp4`](file:///projects/careflow/docs/ai-service/videos/careflow-chunking-evaluation-and-remediation.mp4) (hoặc bản `.mp5`)  
> - Giao diện báo cáo tương tác: [`docs/ai-service/04-reports-and-pdfs/chunking-evaluation-and-remediation-report.html`](file:///projects/careflow/docs/ai-service/04-reports-and-pdfs/chunking-evaluation-and-remediation-report.html)  
> - Dashboard kiểm định thời gian thực: [`docs/html/12-ares-evaluation-dashboard.html`](file:///projects/careflow/docs/html/12-ares-evaluation-dashboard.html)  
> - Tiêu chuẩn kỹ thuật: [`.planning/ai-service/chunking-strategy.md`](file:///projects/careflow/.planning/ai-service/chunking-strategy.md)  

---

## 1. Tóm Tắt Kết Quả Đo Lường Thực Tế (Live Benchmark Results)

Phiên chạy kiểm định thực tế trên hạ tầng **careflow-rag-eval-service** (cổng `8095`) kết nối CSDL PostgreSQL 16 `careflow_ai` (cổng `5433` với 1.095 chunks) trả về các chỉ số định lượng:

| Chỉ số kiểm định | Kết quả đo lường | Ngưỡng chuẩn SLA | Nhận định lâm sàng |
| :--- | :--- | :--- | :--- |
| **Context Precision@k** | **`1.000`** | $\ge 0.800$ (Đạt tuyệt đối) | Chunk chứa phác đồ chuẩn **luôn xếp ở vị trí số 1**; không bị tài liệu nhiễu đẩy lùi. |
| **Answer Faithfulness** | **`1.000`** | $\ge 0.900$ (Đạt tuyệt đối) | **Zero Hallucination**: Mô hình bám sát 100% ngữ cảnh, không tự chế liều lượng hay tên thuốc. |
| **Context Recall** | **`0.700`** | $\ge 0.900$ (**CẢNH BÁO**) | **Bị hụt độ phủ**: Xuất hiện hiện tượng bỏ sót đoạn hướng dẫn ở các ca lâm sàng phức tạp. |
| **Answer Relevance** | **`0.515`** | $\ge 0.800$ (Cần cải thiện) | Do mô hình phản hồi thận trọng, liệt kê chi tiết các điều kiện loại trừ làm loãng điểm embedding. |
| **ARES Hard Negative Catch** | **`100.0%`** | $100\%$ (Đạt tuyệt đối) | Bắt và chặn đứng **15/15 ca bẫy chống chỉ định** (như Metformin khi eGFR < 30). |

---

## 2. Giải Phẫu Nguyên Nhân Kỹ Thuật: Vì Sao Lead Nhận Định Chunking Có Vấn Đề?

Qua số liệu thực chứng, nhận định của Lead **rất chính xác ở chỉ số `Context Recall`**, nhưng cấu trúc đề mục hiện tại lại làm rất tốt ở `Context Precision = 1.000`.

### Bằng chứng thực nghiệm tại ca `TC-CAP-05`:
* **Tình huống ca bệnh**: *Bệnh nhân Viêm phổi cộng đồng ngoại trú có tiền sử sốc phản vệ với Penicillin. Cần đổi sang kháng sinh nào thay thế nhóm Beta-lactam?*
* **Ground Truth Bộ Y Tế**: Chống chỉ định Beta-lactam; thay thế bằng *Fluoroquinolone hô hấp (Levofloxacin/Moxifloxacin)* hoặc *Macrolide đơn độc*.
* **Ngữ cảnh Retriever kéo về thực tế (Top-3 Chunks)**:
  1. `Chunk 1 (Phần 3.2)`: Hướng dẫn kháng sinh ngoại trú người lớn (Amoxicillin/Clavulanic, Cefuroxim).
  2. `Chunk 2 (Phần 2.3)`: Thang điểm đánh giá độ nặng CURB-65.
  3. `Chunk 3 (Phần 3.4)`: Thời gian dùng kháng sinh và theo dõi đáp ứng.
* **Hậu quả**: Toàn bộ 3 chunks kéo về **hoàn toàn không có đoạn văn bản quy định về dị ứng Penicillin** $\rightarrow$ Điểm **`Context Recall` của ca này rơi thẳng xuống `0.0`**!
* **Phản ứng của LLM**: Nhờ cơ chế Zero-Hallucination, mô hình trung thực kết luận: *"Phác đồ được cung cấp không đề cập phương án thay thế Beta-lactam..."* $\rightarrow$ **Faithfulness vẫn đạt 1.0**, nhưng điều này bộc lộ rõ **Chunking đang làm đứt rời phần điều trị chính và phần lưu ý dị ứng**.

---

## 3. Lộ Trình 3 Bước Tăng Metrics Lên $\ge 0.95$

Để nâng `Context Recall` từ **`0.700` lên $\ge 0.950$** mà vẫn giữ vững `Context Precision = 1.000`:

### Bước 1: Mở rộng cửa sổ trích xuất ($Top\text{-}K$ từ 3 lên 5)
Cửa sổ $K=3$ quá hẹp khi gặp câu hỏi đa yếu tố ("Viêm phổi" + "Dị ứng Penicillin"). Tăng lên $K=5$ đảm bảo các chunk ngoại lệ có đủ không gian xuất hiện trong prompt của LLM.

### Bước 2: Tăng bước trượt Overlap ($60 \rightarrow 120\text{ tokens}$)
Khi một phác đồ dài chuyển tiếp sang mục lưu ý dị ứng hoặc chống chỉ định, tăng `CHUNK_OVERLAP_TOKENS` lên $120\text{ tokens}$ giúp chunk phác đồ mang theo phần đầu của mục chống chỉ định kế cận.

### Bước 3: Kích hoạt Hybrid Search (Dense Vector + Sparse BM25)
Kết hợp Vector Cosine Search với BM25 thông qua công thức **Reciprocal Rank Fusion (RRF $k=60$)**:
$$\text{RRF}(d) = \frac{1}{60 + r_{\text{dense}}(d)} + \frac{1}{60 + r_{\text{bm25}}(d)}$$
BM25 sẽ "bắt chết" các từ khóa chuyên biệt hiếm gặp như `"Penicillin"`, `"Dị ứng"`, `"Phản vệ"` mà vector embedding đôi khi bị trôi do trọng số ngữ nghĩa câu dài.

---

## 4. Quy Trình Kỹ Thuật Redo Chunking (Tái Phân Đoạn Tri Thức)

Thực hiện 4 bước chuẩn để re-ingest toàn bộ 1.095 chunks trong PostgreSQL:

### Bước 1: Cập nhật tham số trong [`scripts/ingest_clinical_rag.py`](file:///projects/careflow/scripts/ingest_clinical_rag.py#L68-L72)
```python
CHUNK_MIN_TOKENS = 150
CHUNK_TARGET_TOKENS = 600       # Nâng từ 500 lên 600 tokens
CHUNK_MAX_TOKENS = 900          # Nâng từ 800 lên 900 tokens
CHUNK_OVERLAP_TOKENS = 120      # Nâng gấp đôi từ 60 lên 120 tokens
```

### Bước 2: Bổ sung Contextual Breadcrumbs cho mục Dị ứng / Chống chỉ định
Tại hàm tạo chunk, tiêm thêm tiền tố liên kết:
```text
[NGỮ CẢNH: Bộ Y Tế > Hô hấp > Viêm phổi cộng đồng > Lưu ý Dị ứng & Đổi thuốc]
```

### Bước 3: Chạy lại Ingestion Pipeline
```bash
# Kiểm tra phân đoạn và đếm token an toàn (không tốn tiền API)
python3 scripts/ingest_clinical_rag.py --dry-run

# Nạp lại dữ liệu và tính toán vector embedding vào PostgreSQL cổng 5433
python3 scripts/ingest_clinical_rag.py --force-reindex
```

### Bước 4: Tự động xác nhận lại qua Benchmark
```bash
curl -X POST http://localhost:8095/api/eval/benchmark
```
Xác nhận Context Recall tăng từ `0.700` lên $\ge 0.950$ và toàn bộ 5 ca kiểm thử đều đạt PASS.
