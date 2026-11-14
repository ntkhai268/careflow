# CareFlow Clinical AI & RAG Service — Trung Tâm Tài Liệu Kỹ Thuật

> **Thư mục quản lý tập trung toàn bộ tài liệu kiến trúc, nghiên cứu học thuật, dữ liệu benchmark và báo cáo kiểm định của phân hệ AI Lâm Sàng (Clinical RAG, RAGAs & Stanford ARES).**

---

## Cấu Trúc Thư Mục Đã Chuẩn Hóa

```text
docs/ai-service/
├── README.md                                                 # Trang mục lục điều hướng trung tâm
├── 01-architecture-and-plans/                                # Kiến trúc hệ thống & Kế hoạch triển khai
│   ├── ares-stanford-evaluation-implementation-plan.md       # Kế hoạch tích hợp Stanford ARES (IDP + PPI 95% CI)
│   ├── clinical-ai-architecture-and-rag-implementation-plan.md
│   ├── clinical-ai-technical-report.md
│   ├── clinical-rag-mechanism.md
│   └── manual-rag-import.md
├── 02-evaluation-and-research/                               # Nghiên cứu học thuật (RAGAs, ARES, HNSW)
│   ├── ragas-llamaindex-evaluation-guide.md                  # Phân tích RAGAs (EACL 2024) & LlamaIndex
│   └── hnsw-parameter-tuning-research.md                     # Nghiên cứu tối ưu chỉ mục HNSW pgvector
├── 03-benchmarks-and-data/                                   # Dữ liệu kết quả chạy Benchmark thực tế (JSON)
│   ├── clinical_rag_benchmark_results.json                   # Kết quả Live Benchmark RAGAs
│   └── clinical_ares_benchmark_results.json                  # Kết quả Live Benchmark Stanford ARES (PPI 95% CI)
├── 04-reports-and-pdfs/                                      # Các bản xuất PDF & HTML báo cáo nghiệm thu
│   ├── ragas-evaluation-verification-report.pdf
│   ├── careflow-clinical-rag-evaluation-manual.pdf
│   ├── careflow-clinical-rag-evaluation-manual.html
│   ├── hnsw-parameter-tuning-research.html
│   ├── clinical-ai-technical-report-section-2.pdf
│   ├── clinical-rag-mechanism.pdf
│   ├── reciprocal-rank-fusion-guide.pdf
│   ├── sparse-bm25-and-dense-search-implementation.pdf
│   └── RAGAs-2.pdf
└── images/                                                   # Tài nguyên hình ảnh sơ đồ kiến trúc
    ├── rag-basic-architecture.png
    ├── ragas-evaluation-metrics-table.png
    ├── ragas-evaluation-triad.png
    └── ragas-llamaindex-workflow.png
```

---

## Bảng Điều Hướng Nhanh

### 1. Kiến Trúc & Kế Hoạch Triển Khai (`01-architecture-and-plans/`)
* **[Kế Hoạch Triển Khai Stanford ARES (NAACL 2024)](./01-architecture-and-plans/ares-stanford-evaluation-implementation-plan.md)**: Kiến trúc tích hợp In-Domain Prompts (IDP) Few-Shot Judge và Prediction-Powered Inference (PPI) tính khoảng tin cậy $95\%$ CI từ kho mã nguồn [`ARES/`](../../ARES).
* **[Kiến Trúc Tổng Thể Clinical AI & RAG](./01-architecture-and-plans/clinical-ai-architecture-and-rag-implementation-plan.md)**: Thiết kế CSDL `pgvector` (1.095 chunks), Hybrid Search (HNSW Cosine + GIN BM25 RRF $k=60$) và tích hợp Bác sĩ.
* **[Báo Cáo Kỹ Thuật Clinical AI](./01-architecture-and-plans/clinical-ai-technical-report.md)**: Đặc tả kỹ thuật chi tiết của microservice AI.
* **[Cơ Chế Hoạt Động Clinical RAG](./01-architecture-and-plans/clinical-rag-mechanism.md)**: Luồng xử lý truy vấn và trích dẫn bằng chứng y khoa.

### 2. Nghiên Cứu & Phương Pháp Đánh Giá (`02-evaluation-and-research/`)
* **[Hướng Dẫn Đánh Giá RAG Với RAGAs & LlamaIndex](./02-evaluation-and-research/ragas-llamaindex-evaluation-guide.md)**: Cơ sở lý thuyết 4 chỉ số RAGAs (*Faithfulness, Answer Relevance, Context Precision, Context Recall*).
* **[Nghiên Cứu Tinh Chỉnh Tham Số HNSW](./02-evaluation-and-research/hnsw-parameter-tuning-research.md)**: Phân tích thực nghiệm `m`, `ef_construction`, `ef_search` trên PostgreSQL `pgvector`.

### 3. Giao Diện Live Dashboards (`docs/html/`)
* **[Dashboard #11 — Đánh Giá RAG Lâm Sàng (RAGAs & LlamaIndex)](../html/11-rag-evaluation-dashboard.html)**: Trực quan hóa tam giác RAG Triad, bóc tách từng mệnh đề (Claim-level verification) và đối chiếu Viblo.
* **[Dashboard #12 — Kiểm Định Thống Kê Stanford ARES (IDP & PPI 95% CI)](../html/12-ares-evaluation-dashboard.html)**: Trực quan hóa khoảng tin cậy thống kê $95\%$ CI (PPI vs. Classical vs. Imputed), hệ số hiệu chỉnh sai số $\hat{\Delta}$, và kiểm thử bẫy *Hard Negative* y khoa.
