# Kế Hoạch Triển Khai ARES (Stanford Future Data Lab - NAACL 2024) Cho Hệ Thống Kiểm Định RAG Lâm Sàng CareFlow

> **Tài liệu Kế hoạch Kiến trúc & Triển khai Kỹ thuật (Implementation Plan)**  
> **Cơ sở khoa học**: *ARES: An Automated Evaluation Framework for Retrieval-Augmented Generation Systems* — Jon Saad-Falcon, Omar Khattab, Christopher Potts, Matei Zaharia (Stanford University, UC Berkeley, Databricks — **NAACL 2024 / arXiv:2311.09476**)  
> **Kho mã nguồn gốc**: [`ARES/`](../../../ARES) (`stanford-futuredata/ARES`)  
> **Service mục tiêu**: `careflow-rag-eval-service` (FastAPI Port `8095`)  
> **Giao diện Dashboard**: [`docs/html/12-ares-evaluation-dashboard.html`](../../html/12-ares-evaluation-dashboard.html)

---

## 1. Bối Cảnh & Mục Tiêu Kiến Trúc

### 1.1. Tại sao cần bổ sung ARES bên cạnh RAGAs?
Hệ thống CareFlow hiện đã vận hành thành công bộ đo lường **RAGAs (EACL 2024)** tại [`docs/html/11-rag-evaluation-dashboard.html`](../../html/11-rag-evaluation-dashboard.html). Tuy nhiên, qua kiểm toán thực nghiệm và đối chiếu y văn 2024–2025, RAGAs thuần (Zero-shot LLM-as-a-Judge) bộc lộ 4 hạn chế khi áp dụng vào lâm sàng:
1. **Thiếu hiệu chuẩn thống kê (Uncalibrated Point Estimates)**: RAGAs chỉ trả về một con số trung bình đơn lẻ (ví dụ `Faithfulness = 0.853`), không cho biết sai số chuẩn hay **Khoảng tin cậy 95% ($95\%$ Confidence Interval)** khi đối chiếu với phán quyết của bác sĩ chuyên khoa.
2. **Thiên kiến của Judge đơn lẻ (Judge Biases)**: Zero-shot prompt dễ bị ảnh hưởng bởi độ dài câu trả lời (*Verbosity Bias*) hoặc cách trình bày.
3. **Điểm mù "Hard Negative" y khoa**: Các câu trả lời chứa đúng tên thuốc và thuật ngữ nhưng sai liều lượng hoặc chống chỉ định dễ đánh lừa các bộ đếm từ khóa thông thường.
4. **Không tự động bù trừ độ lệch (No Bias Rectification)**: Nếu mô hình LLM Judge có xu hướng chấm khắt khe hơn hoặc dễ dãi hơn bác sĩ thực tế một lượng $\Delta$, RAGAs không có cơ chế toán học để tự động hiệu chỉnh độ lệch này.

### 1.2. Giải pháp: Tích hợp Stanford ARES (Song hành cùng RAGAs)
Chúng ta **giữ nguyên RAGAs** làm bộ đo phân rã mệnh đề vi mô (*Claim-level Decomposition*), đồng thời xây dựng phân hệ **Stanford ARES** dựa trên 2 trụ cột lấy trực tiếp từ repo [`ARES/`](../../../ARES):
1. **IDP Few-Shot Judge (`ARES/ares/prompts.py` & `ues_idp.py`)**: Chấm điểm dựa trên các mẫu chuẩn y khoa trong miền (*In-Domain Prompts*) với phán quyết chuẩn hóa `[[Yes]]` / `[[No]]` kèm lý giải lâm sàng.
2. **Prediction-Powered Inference — PPI (`ARES/ares/RAG_Automatic_Evaluation/ppi.py`)**: Thuật toán thống kê kết hợp một tập nhỏ nhãn vàng của Bác sĩ ($n$ mẫu) với tập dự đoán của LLM Judge ($N$ mẫu) để **khử độ lệch ($\hat{\Delta}$)** và xuất ra **Khoảng tin cậy $95\%$ CI** có bảo chứng toán học.

---

## 2. Đối Chiếu Mã Nguồn Gốc Stanford ARES Sang CareFlow

| Thành phần trong Repo `ARES/` (Stanford) | File nguồn tham chiếu | Module triển khai tại CareFlow (`careflow-rag-eval-service`) | Vai trò & Tinh chỉnh cho Y khoa Lâm sàng |
| :--- | :--- | :--- | :--- |
| **1. Hệ thống Prompt 3 trục** | [`ARES/ares/prompts.py`](../../../ARES/ares/prompts.py) | `app/core/ares_judge.py` | Áp dụng nguyên bản 3 System Prompts của Stanford (`Context Relevance`, `Answer Faithfulness`, `Answer Relevance`) kết hợp định dạng đầu ra `[[Yes]]` / `[[No]]` và phân tích lâm sàng. |
| **2. Few-Shot In-Domain Scoring (UES/IDP)** | [`ARES/ares/ues_idp.py`](../../../ARES/ares/ues_idp.py)<br>[`Evaluation_Functions.py`](../../../ARES/ares/RAG_Automatic_Evaluation/Evaluation_Functions.py) | `app/core/ares_judge.py`<br>`app/data/ares_clinical_dataset.json` | Bơm các cặp Few-Shot In-Domain Examples chuẩn phác đồ Bộ Y Tế vào trước câu hỏi cần chấm; dùng biểu thức chính quy `r"\[\s*\[?\s*(Yes|No)\s*\]?\s*\]"` để bóc tách nhãn. |
| **3. Thuật toán Thống kê PPI & CI Bounds** | [`ARES/ares/RAG_Automatic_Evaluation/ppi.py`](../../../ARES/ares/RAG_Automatic_Evaluation/ppi.py) (Dòng 14–86) | `app/core/ares_ppi.py` | Cài đặt nguyên bản hàm `pp_mean_iid_asymptotic`, `binomial_iid`, và `clt_iid` bằng `numpy` + `scipy.stats` (0 token overhead). |
| **4. So sánh 3 phương pháp Khoảng tin cậy** | [`LLMJudge_RAG_Compared_Scoring.py`](../../../ARES/ares/RAG_Automatic_Evaluation/LLMJudge_RAG_Compared_Scoring.py) (Dòng 264–294) | `app/core/ares_ppi.py`<br>`app/api/ares_routes.py` | Tính toán đồng thời 3 dải CI: **ARES PPI CI** (`avg_ci`), **Classical Gold-Only CI** (`ci_classical`), và **Imputed Raw LLM CI** (`ci_imputed`) để chứng minh ưu thế của PPI. |

---

## 3. Công Thức Toán Học Cốt Lõi Của ARES PPI

Dựa trên [`ARES/ares/RAG_Automatic_Evaluation/ppi.py`](../../../ARES/ares/RAG_Automatic_Evaluation/ppi.py) (hàm `pp_mean_iid_asymptotic`), với mỗi chỉ số đánh giá (Context Relevance, Answer Faithfulness, Answer Relevance):

1. **Tập dữ liệu**:
   - Tập hiệu chuẩn nhãn vàng có bác sĩ thẩm định ($n$ ca): Nhãn thật $Y_{\text{labeled}} = (Y_1, \dots, Y_n) \in [0, 1]^n$ và điểm dự đoán của LLM Judge trên cùng tập đó $\hat{Y}_{\text{labeled}} = (\hat{Y}_1, \dots, \hat{Y}_n) \in [0, 1]^n$.
   - Tập đánh giá mở rộng ($N$ ca truy vấn thực tế): Điểm dự đoán của LLM Judge $\hat{Y}_{\text{unlabeled}} = (\tilde{Y}_1, \dots, \tilde{Y}_N) \in [0, 1]^N$.

2. **Điểm trung bình thô của LLM (Imputed Estimate)**:
   $$\tilde{\theta}_f = \frac{1}{N} \sum_{i=1}^{N} \tilde{Y}_i$$

3. **Hệ số hiệu chỉnh sai số của LLM (Rectifier / Bias Estimate $\hat{\Delta}$)**:
   $$\hat{\Delta} = \frac{1}{n} \sum_{j=1}^{n} \left( \hat{Y}_j - Y_j \right)$$
   *(Nếu $\hat{\Delta} > 0$: LLM Judge đang chấm dễ dãi hơn bác sĩ $\rightarrow$ cần trừ bớt. Nếu $\hat{\Delta} < 0$: LLM Judge đang chấm khắt khe hơn bác sĩ $\rightarrow$ cần cộng bù).*

4. **Điểm ước lượng chuẩn xác ARES PPI ($\hat{\theta}^{\text{PPI}}$)**:
   $$\hat{\theta}^{\text{PPI}} = \tilde{\theta}_f - \hat{\Delta}$$

5. **Phương sai hợp phần & Khoảng tin cậy $(1 - \alpha) = 95\%$ ($\alpha = 0.05$)**:
   $$\sigma_{\tilde{f}} = \text{std}(\hat{Y}_{\text{unlabeled}}), \quad \sigma_{\Delta} = \text{std}(\hat{Y}_{\text{labeled}} - Y_{\text{labeled}})$$
   $$\text{hw} = z_{1 - \alpha/2} \cdot \sqrt{\frac{\sigma_{\tilde{f}}^2}{N} + \frac{\sigma_{\Delta}^2}{n}} \quad \left(\text{với } z_{0.975} \approx 1.96\right)$$
   $$\text{CI}_{95\%}^{\text{PPI}} = \left[ \max(0, \hat{\theta}^{\text{PPI}} - \text{hw}), \, \min(1, \hat{\theta}^{\text{PPI}} + \text{hw}) \right]$$

---

## 4. Kiến Trúc Chi Tiết Các Tệp Sẽ Xây Dựng

### 4.1. Cấu trúc thư mục Backend (`careflow-rag-eval-service`)
```text
careflow-rag-eval-service/
├── app/
│   ├── api/
│   │   ├── eval_routes.py               # (Hiện có) Endpoints RAGAs
│   │   └── ares_routes.py               # (Mới) Endpoints ARES (/api/ares/cases, /evaluate, /benchmark, /summary)
│   ├── core/
│   │   ├── ares_ppi.py                  # (Mới) Thuật toán PPI, Binomial IID, CLT IID từ Stanford ARES
│   │   ├── ares_judge.py                # (Mới) Engine chấm điểm Few-Shot IDP [[Yes]]/[[No]] + Hard Negative check
│   │   ├── hybrid_retriever.py          # (Hiện có) Kết nối CSDL pgvector 5433 (1.095 chunks)
│   │   ├── judge_llm.py                 # (Hiện có) Kết nối DeepSeek / OpenAI / Gemini
│   │   └── metrics.py                   # (Hiện có) Công thức RAGAs
│   ├── data/
│   │   ├── golden_dataset.json          # (Hiện có) 5 ca chuẩn RAGAs
│   │   └── ares_clinical_dataset.json   # (Mới) Few-Shot IDP Prompts + Gold Calibration Set (gồm cả ca chuẩn & Hard Negatives)
│   ├── models/
│   │   ├── eval_result.py               # (Hiện có)
│   │   └── ares_result.py               # (Mới) Pydantic Schemas cho ARES PPI & IDP Evaluation
│   └── main.py                          # Đăng ký thêm ares_router
└── tests/
    ├── test_metrics.py                  # (Hiện có) 18 tests RAGAs
    └── test_ares_ppi.py                 # (Mới) Unit & Integration tests cho ARES PPI & API
```

### 4.2. Cấu trúc Giao diện Dashboard mới (`docs/html/12-ares-evaluation-dashboard.html`)
Tệp HTML độc lập tuân thủ chuẩn thiết kế **Soft Bento Minimalism** (hỗ trợ **Light / Dark Mode Toggle**):
1. **Header & Bento KPI Cards (6 Thẻ)**:
   - Hiển thị 3 chỉ số trụ cột của ARES (`Context Relevance`, `Answer Faithfulness`, `Answer Relevance`) kèm **Khoảng tin cậy $95\%$ CI** (`[L, U]`), **Hệ số hiệu chỉnh Rectifier ($\hat{\Delta}$)**, kích thước tập Calibration ($n$) / Evaluation ($N$), và nguồn CSDL thực tế (`PGVECTOR_DB_5433`).
2. **Tab 1 — Thống Kê PPI & Biểu Đồ Khoảng Tin Cậy 95% (Statistical Bounds Comparison)**:
   - Biểu đồ ngang trực quan hóa và so sánh 3 phương pháp ước lượng của Stanford ARES:
     1. **ARES PPI ($95\%$ CI)**: Đã khử độ lệch $\hat{\Delta}$ và thu hẹp phương sai.
     2. **Classical Gold-Only ($95\%$ CI)**: Khoảng tin cậy truyền thống khi chỉ dùng nhãn bác sĩ.
     3. **Imputed Uncalibrated LLM ($95\%$ CI)**: Điểm thô chưa khử thiên kiến của LLM.
   - Bảng phân tích toán học trực tiếp từ dữ liệu chạy thực tế.
3. **Tab 2 — Ma Trận Kiểm Định ARES (Gold Calibration & Hard Negative Matrix)**:
   - Hiển thị toàn bộ các ca kiểm định (bao gồm các ca chuẩn phác đồ Bộ Y Tế và các ca bẫy *Hard Negative* — đúng tên thuốc nhưng sai liều/chống chỉ định).
   - Đối chiếu trực tiếp từng ca: **Nhãn Bác sĩ ($Y$)** vs. **Phán quyết ARES IDP ($\hat{Y}$: `[[Yes]]` / `[[No]]`)** vs. **Độ lệch ($Y - \hat{Y}$)**.
4. **Tab 3 — Sandbox Kiểm Định Thực Tế ARES (Live IDP + PPI Runner)**:
   - Kết nối trực tiếp `POST http://localhost:8095/api/ares/evaluate`.
   - Truy xuất 5 chunks thực tế từ `pgvector` (port 5433), chạy Few-Shot IDP Judge (`[[Yes]]` / `[[No]]`) cho từng chunk và câu trả lời, đồng thời tính ngay điểm hiệu chuẩn PPI dựa trên sai số nền của hệ thống.
   - Hỗ trợ nút **"Nạp Ca Bẫy Hard Negative Y Khoa"** để kiểm chứng khả năng bắt lỗi liều lượng/chống chỉ định tinh vi của ARES IDP.
5. **Tab 4 — Kiến Trúc Stanford ARES & Đối Chiếu Mã Nguồn (`stanford-futuredata/ARES`)**:
   - Giải thích toàn diện quy trình hoạt động sau 1 cú click, công thức toán học KaTeX của PPI, và bảng ánh xạ 1-kèm-1 với các file trong thư mục [`ARES/`](../../../ARES).

---

## 5. Quy Trình Kiểm Thử & Nghiệm Thu (Verification Plan)

1. **Kiểm thử Toán học PPI (`pytest tests/test_ares_ppi.py`)**:
   - Xác minh `pp_mean_iid_asymptotic` tính đúng `thetahatPP = tildethetaf - rechat` và bán kính `hw` khớp 100% với [`ARES/ares/RAG_Automatic_Evaluation/ppi.py`](../../../ARES/ares/RAG_Automatic_Evaluation/ppi.py).
   - Xác minh khi LLM chấm quá tay ($\hat{\Delta} > 0$), PPI tự động kéo điểm xuống đúng bằng mức lệch so với nhãn bác sĩ.
2. **Kiểm thử Live Backend (`POST /api/ares/benchmark` & `/api/ares/evaluate`)**:
   - Chạy thực tế với CSDL `pgvector` cổng `5433` và `DEEPSEEK (deepseek-chat)`.
   - Lưu kết quả thật vào [`docs/ai-service/03-benchmarks-and-data/clinical_ares_benchmark_results.json`](../03-benchmarks-and-data/clinical_ares_benchmark_results.json).
3. **Kiểm thử Giao diện HTML (`docs/html/12-ares-evaluation-dashboard.html`)**:
   - Kiểm tra hiển thị ở cả 2 chế độ **Sáng (Light Mode)** và **Tối (Dark Mode)** qua Chrome Headless.
   - Cập nhật mục lục tại [`docs/html/index.html`](../../html/index.html) (Card #12) và [`docs/ai-service/README.md`](../README.md).
