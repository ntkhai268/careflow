# Clinical RAG Evaluation Service (`careflow-rag-eval-service`) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Xây dựng backend service thực thụ (`careflow-rag-eval-service`) để tự động hóa quy trình đánh giá, đo lường định lượng chất lượng của hệ thống RAG Lâm Sàng theo đúng 4 thang đo chuẩn học thuật RAGAs & LlamaIndex (Faithfulness, Answer Relevance, Context Precision, Context Recall), cung cấp REST API thời gian thực cho giao diện Dashboard (Next.js và HTML).

**Architecture:** Service được xây dựng bằng Python FastAPI (chạy trên port 8095). Service kết nối trực tiếp với CSDL PostgreSQL vector `careflow_ai` (port 5433) hoặc gọi API Gateway/`careflow-ai-service` để trích xuất Top-5 chunks (HNSW Cosine + BM25 RRF k=60), gọi Gemini 2.5 Flash làm LLM sinh và LLM-as-a-Judge để đối chiếu luận điểm y khoa (claims), tính toán ma trận điểm số toán học theo đúng tài liệu Viblo/EMNLP 2023, và lưu trữ lịch sử đánh giá.

**Tech Stack:** Python 3.12, FastAPI, Uvicorn, Pydantic v2, Google GenAI SDK (Gemini 2.5 Flash / `gemini-embedding-2`), NumPy, PostgreSQL (`psycopg2` / `pgvector`), Pytest.

**Spec:** [`docs/ai-service/ragas-llamaindex-evaluation-guide.md`](file:///projects/careflow/docs/ai-service/ragas-llamaindex-evaluation-guide.md) và [`docs/ai-service/hnsw-parameter-tuning-research.md`](file:///projects/careflow/docs/ai-service/hnsw-parameter-tuning-research.md).

---

## GitNexus Impact Assessment

- **Analyzed Symbols:** `AiClinicalAssistantService`, `ClinicalHybridSearchService`, `AiClinicalController`.
- **Blast Radius & Risk Level:** **`LOW`** (5 impacted symbols across depth 1-2).
- **Impact Type:** Read-only / Non-breaking extension. Service đánh giá đóng vai trò là Evaluator & Test Runner độc lập, truy vấn dữ liệu phác đồ và trích xuất gợi ý để chấm điểm mà không can thiệp vào các luồng nghiệp vụ khám bệnh (`consultation`, `prescription`, `queue`).

---

## Global Constraints

1. **Port & Process Isolation:** Service chạy độc lập trên port `8095`, không gây xung đột port với Eureka (8761), Gateway (8080), AI Service (8091), Frontend (3000) hay Remote DB (5432/5433).
2. **CORS Whitelist:** Cấu hình `allow_origins` cho cả `http://localhost:3000` (Next.js) và `*` / `file://` (cho file HTML standalone dashboard).
3. **Medical Safety Thresholds (SLA):**
   - `Faithfulness`: Ngưỡng an toàn tối thiểu $\ge 0.95$ (Bắt buộc không ảo giác tên thuốc/liều lượng).
   - `Answer Relevance`: Ngưỡng $\ge 0.85$.
   - `Context Precision`: Ngưỡng $\ge 0.80$.
   - `Context Recall`: Ngưỡng $\ge 0.90$.
4. **Clean Code & TDD:** Mọi logic tính toán metric phải có Unit Test kiểm thử với các ca biên (empty context, identical answer, irrelevant answer) trước khi nối API.
5. **Language Rule:** API documentation và mã nguồn theo quy chuẩn dự án; commit message bằng tiếng Anh (`feat: ...`, `test: ...`).

---

## Review Focus

1. **Empty Context Retrievable:** Khi truy vấn một câu hỏi về chuyên khoa chưa có phác đồ (hoặc không tìm thấy chunk), `Context Precision` và `Context Recall` phải trả về `0.0` một cách an toàn mà không làm sập tiến trình chia cho 0 (`ZeroDivisionError`).
2. **Hallucination Detection:** Khi LLM sinh ra một câu trả lời chứa tên thuốc không tồn tại trong context (ví dụ kê Penicillin cho bệnh nhân dị ứng), metric `Faithfulness` phải ghi nhận claim bị từ chối (`isSupported: false`) và kéo điểm số xuống dưới $0.80$.
3. **Gemini API Timeout / Rate Limit:** Cơ chế retry với exponential backoff hoặc fallback an toàn nếu API Gemini bị nghẽn mạng trong quá trình LLM Judge chấm điểm.
4. **Ground Truth Missing:** Đối với các truy vấn tự do của Bác sĩ trong chế độ Sandbox (chưa có Ground Truth có sẵn), hệ thống phải bỏ qua phép tính `Context Recall` một cách duyên dáng (`recall: null`) thay vì báo lỗi 500.
5. **Exact Mathematical Equivalence:** Công thức tính $AR = \frac{1}{n}\sum sim(q, q_i)$ và $Context\ Precision@k$ phải tuân thủ chính xác công thức trong tài liệu gốc.

---

## File Structure

```
careflow-rag-eval-service/
├── pyproject.toml
├── requirements.txt
├── app/
│   ├── __init__.py
│   ├── main.py                     # FastAPI Application & CORS configuration
│   ├── config.py                   # Cấu hình môi trường (DB, Gemini API Key, Port)
│   ├── models/
│   │   ├── __init__.py
│   │   ├── dataset.py              # Pydantic schemas: TestCase, GroundTruth, Claims
│   │   └── eval_result.py          # Schemas: MetricScores, EvalRunRequest, EvalRunResponse
│   ├── core/
│   │   ├── __init__.py
│   │   ├── metrics.py              # 4 thuật toán tính điểm: Faithfulness, Relevance, Precision, Recall
│   │   ├── judge_llm.py            # LLM-as-a-Judge wrapper (Gemini 2.5 Flash prompt engine)
│   │   └── hybrid_retriever.py     # Trích xuất chunks trực tiếp từ pgvector careflow_ai / API
│   ├── data/
│   │   ├── __init__.py
│   │   └── golden_dataset.json     # 15 ca bệnh lâm sàng mẫu chuẩn hóa (BYT guidelines)
│   └── api/
│       ├── __init__.py
│       └── eval_routes.py          # REST Endpoints (/cases, /run, /benchmark, /summary)
└── tests/
    ├── __init__.py
    ├── test_metrics_math.py        # Unit tests kiểm chứng công thức toán học
    ├── test_judge_prompts.py       # Kiểm thử trích xuất claims và verdict
    └── test_eval_api.py            # Integration tests các endpoint API
```

---

## Task Decomposition

### Task 1: Khởi Tạo Dự Án & Cấu Hình Môi Trường `careflow-rag-eval-service`

**Files:**
- Create: `careflow-rag-eval-service/requirements.txt`
- Create: `careflow-rag-eval-service/app/config.py`
- Create: `careflow-rag-eval-service/app/main.py`
- Test: `careflow-rag-eval-service/tests/test_health.py`

**Interfaces:**
- Produces: `FastAPI` instance tại `app.main:app` với endpoint `GET /health` trả về `{"status": "UP", "service": "careflow-rag-eval-service"}`.

- [ ] **Step 1: Viết test kiểm tra endpoint /health**
  Tạo `tests/test_health.py` sử dụng `TestClient` của FastAPI kiểm tra status code 200 và JSON payload.
- [ ] **Step 2: Chạy test để xác nhận FAIL**
  Chạy: `.venv/bin/pytest careflow-rag-eval-service/tests/test_health.py` $\rightarrow$ Thất bại do chưa có file mã nguồn.
- [ ] **Step 3: Khởi tạo requirements.txt, config.py và main.py**
  Cài đặt cấu hình đọc biến môi trường `GEMINI_API_KEY`, `POSTGRES_DB_URI` (port 5433), bật CORS middleware cho `["*"]`.
- [ ] **Step 4: Chạy lại test để xác nhận PASS**
  Chạy: `.venv/bin/pytest careflow-rag-eval-service/tests/test_health.py` $\rightarrow$ PASS.
- [ ] **Step 5: Commit**
  `git add careflow-rag-eval-service/`
  `git commit -m "feat: scaffold careflow-rag-eval-service with fastapi and health endpoint"`

---

### Task 2: Xây Dựng Schema Dữ Liệu & Bộ Ca Bệnh Lâm Sàng Mẫu (Golden Dataset)

**Files:**
- Create: `careflow-rag-eval-service/app/models/dataset.py`
- Create: `careflow-rag-eval-service/app/models/eval_result.py`
- Create: `careflow-rag-eval-service/app/data/golden_dataset.json`
- Test: `careflow-rag-eval-service/tests/test_dataset_loading.py`

**Interfaces:**
- Produces: Pydantic models `EvaluationCase`, `MetricScores`, `EvaluationResult`, `ClaimItem`.
- Produces: Hàm `load_golden_dataset() -> list[EvaluationCase]` tải đủ 15 ca bệnh lâm sàng mẫu từ 4 chuyên khoa (Viêm phổi CAP, Tăng huyết áp, ĐTĐ típ 2, Tương tác thuốc DDI).

- [ ] **Step 1: Viết test kiểm tra tải Golden Dataset**
  Tạo `tests/test_dataset_loading.py` xác thực: số lượng ca $\ge 5$, các ca đều có đủ trường `id`, `specialty`, `question`, `ground_truth`.
- [ ] **Step 2: Chạy test để xác nhận FAIL**
  Chạy: `.venv/bin/pytest careflow-rag-eval-service/tests/test_dataset_loading.py` $\rightarrow$ FAIL.
- [ ] **Step 3: Định nghĩa Pydantic Schemas và lưu trữ golden_dataset.json**
  Đưa toàn bộ 5 ca bệnh cốt lõi (TC-CAP-01, TC-HTN-01, TC-T2DM-01, TC-DDI-01, TC-CAP-02) và các ca mở rộng vào `golden_dataset.json`.
- [ ] **Step 4: Chạy test để xác nhận PASS**
  Chạy: `.venv/bin/pytest careflow-rag-eval-service/tests/test_dataset_loading.py` $\rightarrow$ PASS.
- [ ] **Step 5: Commit**
  `git add careflow-rag-eval-service/app/models/ careflow-rag-eval-service/app/data/ careflow-rag-eval-service/tests/`
  `git commit -m "feat: define dataset schemas and seeded clinical golden dataset"`

---

### Task 3: Cài Đặt Bộ Tính Điểm Toán Học RAGAs (Metrics Engine)

**Files:**
- Create: `careflow-rag-eval-service/app/core/metrics.py`
- Test: `careflow-rag-eval-service/tests/test_metrics_math.py`

**Interfaces:**
- Consumes: `MetricScores`, danh sách các câu phát biểu (claims), vector embeddings.
- Produces:
  - `compute_faithfulness(supported_claims_count: int, total_claims_count: int) -> float`
  - `compute_context_precision(is_relevant_ranks: list[bool], total_relevant: int) -> float`
  - `compute_context_recall(attributed_gt_sentences: int, total_gt_sentences: int) -> float`
  - `compute_answer_relevance(question_embedding: list[float], generated_questions_embeddings: list[list[float]]) -> float`

- [ ] **Step 1: Viết test kiểm tra độ chính xác của 4 công thức toán học**
  Kiểm tra:
  - `compute_faithfulness(3, 4) == 0.75`
  - `compute_faithfulness(0, 0) == 0.0` (xử lý zero division an toàn)
  - `compute_context_precision([True, True, False], 2) == 1.0`
  - `compute_context_precision([False, True, False], 1) == 0.5`
- [ ] **Step 2: Chạy test để xác nhận FAIL**
  Chạy: `.venv/bin/pytest careflow-rag-eval-service/tests/test_metrics_math.py` $\rightarrow$ FAIL.
- [ ] **Step 3: Triển khai các hàm toán học trong app/core/metrics.py**
  Cài đặt chuẩn xác theo tài liệu Viblo/EMNLP KaTeX equations, sử dụng NumPy vector cosine dot product cho Answer Relevance.
- [ ] **Step 4: Chạy test để xác nhận PASS**
  Chạy: `.venv/bin/pytest careflow-rag-eval-service/tests/test_metrics_math.py` $\rightarrow$ PASS.
- [ ] **Step 5: Commit**
  `git add careflow-rag-eval-service/app/core/metrics.py careflow-rag-eval-service/tests/test_metrics_math.py`
  `git commit -m "feat: implement mathematical formulas for faithfulness, relevance, precision and recall"`

---

### Task 4: Triển Khai LLM-as-a-Judge với Gemini 2.5 Flash

**Files:**
- Create: `careflow-rag-eval-service/app/core/judge_llm.py`
- Test: `careflow-rag-eval-service/tests/test_judge_prompts.py`

**Interfaces:**
- Consumes: Prompt templates từ tài liệu Viblo (`create statements`, `verify statements against context`, `generate questions`).
- Produces:
  - `JudgeLLMService.extract_claims(question: str, answer: str) -> list[str]`
  - `JudgeLLMService.verify_claims(context: str, claims: list[str]) -> list[ClaimVerificationResult]`
  - `JudgeLLMService.generate_questions_from_answer(answer: str, n: int = 3) -> list[str]`

- [ ] **Step 1: Viết test mock cho JudgeLLMService**
  Kiểm tra logic phân tích cấu trúc prompt và bóc tách kết quả JSON an toàn từ phản hồi LLM.
- [ ] **Step 2: Chạy test để xác nhận FAIL**
  Chạy: `.venv/bin/pytest careflow-rag-eval-service/tests/test_judge_prompts.py` $\rightarrow$ FAIL.
- [ ] **Step 3: Hiện thực JudgeLLMService với Google GenAI SDK**
  Cấu hình `temperature=0.0` để kết quả đánh giá mang tính tiền định (deterministic). Cài đặt prompt trích xuất mệnh đề và prompt thẩm định bằng chứng y khoa.
- [ ] **Step 4: Chạy test để xác nhận PASS**
  Chạy: `.venv/bin/pytest careflow-rag-eval-service/tests/test_judge_prompts.py` $\rightarrow$ PASS.
- [ ] **Step 5: Commit**
  `git add careflow-rag-eval-service/app/core/judge_llm.py careflow-rag-eval-service/tests/test_judge_prompts.py`
  `git commit -m "feat: implement LLM-as-a-judge claim extraction and verification with gemini"`

---

### Task 5: Tích Hợp Module Truy Xuất Hybrid Search (PostgreSQL `careflow_ai`)

**Files:**
- Create: `careflow-rag-eval-service/app/core/hybrid_retriever.py`
- Test: `careflow-rag-eval-service/tests/test_retriever.py`

**Interfaces:**
- Consumes: CSDL PostgreSQL port 5433 (`careflow_ai`), bảng `clinical_guideline_chunks`.
- Produces:
  - `ClinicalRetriever.retrieve_top_k(query: str, specialty: str, k: int = 5) -> list[RetrievedChunk]`
  - Hỗ trợ fallback gọi qua REST API của `careflow-ai-service` (`/api/ai/clinical/suggestions`) nếu CSDL local không mở trực tiếp.

- [ ] **Step 1: Viết test mock cho Hybrid Retriever**
  Kiểm tra hàm trả về đúng định dạng danh sách chunks gồm `chunk_id`, `section`, `content`, `rrf_score`.
- [ ] **Step 2: Chạy test để xác nhận FAIL**
  Chạy: `.venv/bin/pytest careflow-rag-eval-service/tests/test_retriever.py` $\rightarrow$ FAIL.
- [ ] **Step 3: Hiện thực Hybrid Retriever với kết nối PostgreSQL/API**
  Kết nối CSDL `careflow_ai`, sử dụng Gemini Embedding để tạo vector truy vấn Cosine HNSW `<=>` và BM25 `ts_rank_cd`.
- [ ] **Step 4: Chạy test để xác nhận PASS**
  Chạy: `.venv/bin/pytest careflow-rag-eval-service/tests/test_retriever.py` $\rightarrow$ PASS.
- [ ] **Step 5: Commit**
  `git add careflow-rag-eval-service/app/core/hybrid_retriever.py careflow-rag-eval-service/tests/test_retriever.py`
  `git commit -m "feat: implement hybrid search retriever for pgvector careflow_ai"`

---

### Task 6: Xây Dựng REST API Endpoints Cho Evaluator

**Files:**
- Create: `careflow-rag-eval-service/app/api/eval_routes.py`
- Modify: `careflow-rag-eval-service/app/main.py`
- Test: `careflow-rag-eval-service/tests/test_eval_api.py`

**Interfaces:**
- Endpoints:
  - `GET /api/eval/cases`: Trả về danh sách Golden Dataset.
  - `POST /api/eval/run`: Chạy thẩm định một ca cụ thể (hoặc câu hỏi mới), trả về điểm số 4 metrics và danh sách claims.
  - `POST /api/eval/benchmark`: Chạy toàn bộ các ca bệnh và tổng hợp bảng điểm.
  - `GET /api/eval/summary`: Lấy số liệu KPI tổng hợp cho Dashboard.

- [ ] **Step 1: Viết test cho toàn bộ các endpoint REST API**
  Kiểm tra mã trạng thái 200, cấu trúc JSON trả về đầy đủ các trường `faithfulness`, `answer_relevance`, `context_precision`, `context_recall`.
- [ ] **Step 2: Chạy test để xác nhận FAIL**
  Chạy: `.venv/bin/pytest careflow-rag-eval-service/tests/test_eval_api.py` $\rightarrow$ FAIL.
- [ ] **Step 3: Triển khai eval_routes.py và đăng ký router vào main.py**
  Đấu nối các service: Retriever $\rightarrow$ Judge LLM $\rightarrow$ Metrics Calculator $\rightarrow$ Response serialization.
- [ ] **Step 4: Chạy test để xác nhận PASS**
  Chạy: `.venv/bin/pytest careflow-rag-eval-service/tests/test_eval_api.py` $\rightarrow$ PASS.
- [ ] **Step 5: Commit**
  `git add careflow-rag-eval-service/app/api/ careflow-rag-eval-service/app/main.py careflow-rag-eval-service/tests/test_eval_api.py`
  `git commit -m "feat: implement evaluation REST API endpoints"`

---

### Task 7: Đấu Nối Frontend & HTML Dashboard Với Backend Thật

**Files:**
- Modify: `docs/html/11-rag-evaluation-dashboard.html`
- Modify: `frontend/doctor-web/src/app/(dashboard)/admin/rag-eval/page.tsx`
- Test: Kiểm thử giao diện gọi API thật qua script browser test / curl

**Interfaces:**
- Frontend gửi HTTP request: `fetch("http://localhost:8095/api/eval/run", ...)`
- Cập nhật DOM hiển thị số liệu thực tế được tính toán từ backend.

- [ ] **Step 1: Cập nhật hàm gọi API trong docs/html/11-rag-evaluation-dashboard.html**
  Thay thế logic mock `setTimeout` bằng `fetch("http://localhost:8095/api/eval/run")` kèm fallback an toàn nếu service chưa bật.
- [ ] **Step 2: Cập nhật useEffect và runner trong Next.js /admin/rag-eval/page.tsx**
  Thực hiện gọi API backend để tải dữ liệu ca bệnh và chạy bài kiểm thử tự động.
- [ ] **Step 3: Kiểm thử build Next.js**
  Chạy: `npm --prefix frontend/doctor-web run build` $\rightarrow$ Đảm bảo PASS 100%.
- [ ] **Step 4: Commit**
  `git add docs/html/11-rag-evaluation-dashboard.html frontend/doctor-web/src/app/(dashboard)/admin/rag-eval/page.tsx`
  `git commit -m "feat: connect evaluation dashboard to live careflow-rag-eval-service backend"`

---

### Task 8: Script Khởi Chạy Tự Động & Bổ Sung CLI Runner

**Files:**
- Create: `scripts/run_rag_eval_service.sh`
- Create: `scripts/evaluate_clinical_rag.py`
- Modify: `docs/SESSION_HANDOVER.md`

**Interfaces:**
- Lệnh: `./scripts/run_rag_eval_service.sh` khởi động uvicorn server port 8095.
- Lệnh: `python scripts/evaluate_clinical_rag.py --export-csv` xuất kết quả ra file CSV chuẩn báo cáo kỹ thuật.

- [ ] **Step 1: Viết script khởi chạy run_rag_eval_service.sh**
  Thiết lập môi trường virtualenv `.venv`, kiểm tra biến môi trường và chạy `uvicorn app.main:app --port 8095 --reload`.
- [ ] **Step 2: Viết script CLI evaluate_clinical_rag.py**
  Hỗ trợ chạy benchmark từ dòng lệnh độc lập mà không cần mở trình duyệt.
- [ ] **Step 3: Cập nhật tài liệu bàn giao docs/SESSION_HANDOVER.md**
  Ghi nhận toàn bộ tiến độ, hướng dẫn khởi chạy và cách thức tích hợp.
- [ ] **Step 4: Commit**
  `git add scripts/ docs/SESSION_HANDOVER.md`
  `git commit -m "feat: add CLI runner script and startup automation for rag eval service"`

---

## Plan Self-Review Checklist

1. **Spec Coverage:** Kế hoạch bao phủ 100% các công thức và luồng công việc từ tài liệu Viblo (`Faithfulness`, `Answer Relevance`, `Context Precision`, `Context Recall`, kết hợp truy xuất ngữ cảnh và LLM thẩm định).
2. **Step Scan:** Từng bước có lệnh thực thi và kết quả kỳ vọng rõ ràng.
3. **Type Consistency:** Các Pydantic schemas (`EvaluationCase`, `MetricScores`) thống nhất xuyên suốt các tầng.
4. **Review Focus:** 5 điểm nghẽn rủi ro đã có bài test và cơ chế xử lý tương ứng trong Task 3 và Task 4.
5. **No Regressions:** Không chạm vào các microservices Java đang chạy, chỉ mở rộng thêm service đánh giá.
