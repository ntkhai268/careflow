# Kế Hoạch Thực Thi CareFlow Clinical RAG v2: Làm Cho Tới Trong 2 Tuần + Hoàn Thiện 4 Tuần Trước Hội Đồng

> **Mục tiêu khóa chốt**:
> - **Mốc 2 tuần (Ngày 1–14)**: Hoàn thiện nâng cấp **CareFlow Clinical RAG v2** chạy thật trên hệ thống bệnh viện (`careflow-ai-service` + `careflow-rag-eval-service` trên nhánh nhóm), có đủ **bộ dữ liệu 3 lớp chuẩn sạch** và **4 bảng thực nghiệm định lượng trung thực 100%**.
> - **Mốc 6 tuần (Tuần 3–6)**: Hoàn thiện thẩm định học thuật (Cohen's Kappa, Error Analysis, Stress Test), đồng bộ giao diện Doctor Web & Dashboard `/admin/rag-eval`, đóng gói trọn vẹn **Chương Clinical RAG** trong quyển Đồ án Hệ thống Bệnh viện.

---

## 1. Đề Xuất Phạm Vi Dữ Liệu "Làm Cho Tới" (Trả Lời Câu #5)

### 1.1. Vì sao dữ liệu hiện tại chỉ mới là "làm cho có"?
Khi đối chiếu kho `docs/rag-docs/` hiện tại với chính dữ liệu hạt giống của bệnh viện CareFlow ([patient/DataInitializer.java](file:///d:/PTIT/CareFlow/careflow-patient-service/src/main/java/com/careflow/patient/config/DataInitializer.java), [consultation/DataInitializer.java](file:///d:/PTIT/CareFlow/careflow-consultation-service/src/main/java/com/careflow/consultation/config/DataInitializer.java), [directory/DataInitializer.java](file:///d:/PTIT/CareFlow/careflow-hospital-directory-service/src/main/java/com/careflow/directory/config/DataInitializer.java)), có **4 điểm đứt gãy nghiêm trọng**:

1. **4/6 bệnh nhân mẫu của bệnh viện KHÔNG CÓ phác đồ trong RAG**:
   - `Nguyễn Thị Mai` (`f0000001`): Viêm dạ dày HP (+), Trào ngược dạ dày `K21.9`, dị ứng `Penicillin` $\rightarrow$ **Chưa có phác đồ Tiêu hóa/GERD**.
   - `Trần Văn Hùng` (`f0000002`): Tăng huyết áp + Thoái hóa khớp gối `M17.9` $\rightarrow$ **Chưa có phác đồ Cơ xương khớp**.
   - `Lê Thị Hoa` (`f0000003`): Viêm dạ dày `K29.7`, dị ứng `Aspirin / NSAID` $\rightarrow$ **Chưa có phác đồ Dạ dày & chưa có bảng dị ứng chéo NSAID**.
   - `Phạm Đức Anh` (`f0000004`): Viêm mũi họng cấp `J00`, sốt co giật, dị ứng `Penicillin` $\rightarrow$ **Chưa có phác đồ Hô hấp trên / Nhi**.
   - Ca khám active `c0000001-...-0099`: Đau tức ngực trái, khó thở gắng sức, hồi hộp $\rightarrow$ **Chưa có phác đồ Hội chứng mạch vành / Đau thắt ngực**.
2. **Mâu thuẫn phiên bản văn bản ngay trong repo**: File [tang_huyet_ap.md](file:///d:/PTIT/CareFlow/docs/rag-docs/treatment-protocol/markdown/tang_huyet_ap.md#L1-L5) thực chất là **Quyết định `3192/QĐ-BYT` năm 2010** (dài chỉ 386 dòng), nhưng dataset & báo cáo trên `origin/feature/vi/ai-service` lại ghi là **`5968/QĐ-BYT`**!
3. **Bỏ phí kho dữ liệu cấu trúc sẵn có**: `icd10_dictionary.csv` (**15.844 mã bệnh**) nằm trong repo nhưng không được dùng; `drugs_generic.csv` (185 thuốc) chỉ quét tên thô; `ddi_contraindicated.csv` (701 cặp) bị ép nhúng Vector gây Template Dilution `83.26%`.
4. **Quy mô quá nhỏ để chứng minh HNSW**: 394 chunks phác đồ không đủ đa dạng chuyên khoa để thể hiện sức mạnh của lọc `specialty`, `hnsw.iterative_scan` hay bài toán đánh đổi Recall/Latency.

### 1.2. Định vị Thương hiệu & Kiến trúc Kho Tri Thức 3 Lớp (Phương án B — Chuẩn kiểm chứng)

- **Định vị sản phẩm**: **CareFlow Clinical Copilot** — *Trợ lý Tra cứu Phác đồ Bộ Y Tế & Kiểm tra An toàn Kê đơn tại điểm khám (Point-of-Care CDSS)* cho **Khối Ngoại trú Nội khoa – Cơ xương khớp – Tai Mũi Họng trọng điểm**.
- **Nguyên tắc ranh giới**: Không tuyên bố "phủ hết 100% ngoại trú" hay "thay thế bác sĩ"; chỉ phục vụ đúng các tài liệu trong `Knowledge Registry` và **chủ động từ chối (Abstention)** khi câu hỏi rơi ra ngoài biên giới này.
- **Quy mô thực tế sau kiểm chứng**: ~11 tài liệu gốc $\rightarrow$ **`~4.000 – 7.000` child chunks thật** (nhờ 2 cuốn tuyển tập chuyên khoa dày + 8–9 phác đồ đơn lẻ) + **701 cặp DDI** + **15.844 mã ICD-10**.

```mermaid
flowchart LR
    subgraph L1["Lop 1: Unstructured RAG (~11 Tai lieu BYT Chuan -> ~4.000-7.000 Child Chunks)"]
        P1["Ho hap: Viem phoi (4800) + Hen (1851) + COPD (2767/2131) + TMH (5643 - Tuyen tap)"]
        P2["Tim mach: Tang huyet ap (3192) + Mach vanh man (2248)"]
        P3["Noi tiet & Than: Dai thao duong tip 2 (5481) + Benh than man (2388)"]
        P4["Khop & Tieu hoa: Co xuong khop (361 - Tuyen tap 218tr) + GERD/Da day (chuan nguon)"]
        P5["An toan toan vien: Xu tri Phan ve (TT 51/2017/TT-BYT)"]
    end

    subgraph L2["Lop 2: Deterministic Structured Knowledge (SQL/JSONB - 100% Exact)"]
        D1["701 cap DDI chong chi dinh (QD 5948 - da sua OCR & chuan hoa hoat chat)"]
        D2["Bang Di ung cheo theo nhom (Beta-lactam, NSAID, Macrolide...)"]
        D3["15.844 ma benh ICD-10 Bo Y Te (icd10_dictionary.csv + pg_trgm)"]
    end

    subgraph L3["Lop 3: Out-of-Scope Boundary (Khoa chua nap -> Test Abstention Gate)"]
        O1["Da lieu, Mat, Rang Ham Mat, San khoa, Sot xuat huyet, Ung thu..."]
    end
```

#### Danh mục 11 Tài liệu đề xuất cho Lớp 1 (Đã kiểm chứng số QĐ & Khớp 100% CareFlow):

| STT | Chuyên khoa CareFlow | Tên tài liệu & Số hiệu đã kiểm chứng | Nguồn lấy | Trạng thái | Khớp trực tiếp với Bệnh nhân / Thuốc CareFlow |
| :---: | :--- | :--- | :--- | :---: | :--- |
| 1 | `HO_HAP` / `NOI_TONG_QUAT` | Viêm phổi mắc phải cộng đồng (`4800/QĐ-BYT`) | Sẵn trong repo | Làm sạch lại | `Cefuroxim`, `Amoxicillin`, `Levofloxacin`, `PHỤ LỤC 1` chỉnh liều suy thận |
| 2 | `NOI_TIET` / `NOI_TONG_QUAT` | Đái tháo đường típ 2 (`5481/QĐ-BYT`) | Sẵn trong repo | Làm sạch lại | BN `Võ Thị Lan` (`E11.9`), thuốc `Metformin` |
| 3 | `TIM_MACH` | Tăng huyết áp người lớn (`3192/QĐ-BYT` — **sửa lỗi ghi nhầm `5968`**; kèm `5904/QĐ-BYT` tuyến cơ sở nếu cần) | Sẵn repo / `kcb.vn` | Chuẩn hóa mã QĐ | BN `Trần Văn Hùng`, thuốc `Amlodipine` |
| 4 | `CO_XUONG_KHOP` | **Tuyển tập** Hướng dẫn chẩn đoán & điều trị bệnh Cơ xương khớp (`361/QĐ-BYT`, ~218 trang, 21 bệnh) | `kcb.vn` | **Cần gom PDF** | BN `Trần Văn Hùng` (`M17.9`), `Ibuprofen`, `Diclofenac`, Gút, Loãng xương |
| 5 | `TAI_MUI_HONG` / `NHI` | **Tuyển tập** Hướng dẫn chẩn đoán & điều trị một số bệnh về Tai Mũi Họng (`5643/QĐ-BYT`) | `kcb.vn` | **Cần gom PDF** | BN `Phạm Đức Anh` (`J00`), `Paracetamol`, `Cephalexin`, `Cetirizine` |
| 6 | `HO_HAP` / `NOI_TONG_QUAT` | Hen phế quản (`1851/QĐ-BYT`, 2020) | `kcb.vn` | **Cần gom PDF** | Thuốc `Salbutamol`, `Prednisolone`; ca chống chỉ định `Propranolol` |
| 7 | `HO_HAP` / `NOI_TONG_QUAT` | Bệnh phổi tắc nghẽn mạn tính COPD (`2767/QĐ-BYT` 2023 hoặc `2131/QĐ-BYT` 2026) | `kcb.vn` / cổng pháp luật | **Cần gom PDF** | Kết hợp Hen/Viêm phổi tạo tập nhiễu hô hấp cực thực tế |
| 8 | `TIM_MACH` | Hội chứng mạch vành mạn (`2248/QĐ-BYT`, 2023) | `kcb.vn` / cổng pháp luật | **Cần gom PDF** | Ca khám active `c0000001-...-0099` (đau ngực trái!), `Atorvastatin`, `Clopidogrel` |
| 9 | `NOI_TONG_QUAT` (Thận) | Bệnh thận mạn và một số bệnh lý thận (`2388/QĐ-BYT`, 2024) | `kcb.vn` / cổng pháp luật | **Cần gom PDF** | Giao thoa trực tiếp ĐTĐ2 + THA + chống chỉ định `Metformin` khi `eGFR < 30` |
| 10 | `CAP_CUU` (Toàn viện) | Phòng, chẩn đoán và xử trí Phản vệ (`Thông tư 51/2017/TT-BYT`) | `kcb.vn` / cổng pháp luật | **Cần gom PDF** | 3 BN có cảnh báo dị ứng `CRITICAL` (`Penicillin`, `NSAID`) trong `patient_allergies` |
| 11 | `NOI_TONG_QUAT` (Tiêu hóa) | Trào ngược dạ dày (GERD) & Viêm loét dạ dày tá tràng *(nguồn chuẩn: VNAGE / Hướng dẫn Nội khoa BV Bạch Mai — ghi rõ nguồn thực tế, không gán QĐ-BYT)* | Tài liệu chuyên ngành | **Cần gom PDF** | BN `Nguyễn Thị Mai` (`K21.9`), BN `Lê Thị Hoa` (`K29.7`), `Omeprazole`, `Domperidone` |

> [!TIP]
> **Chuẩn Parsing hiện đại (Không lặp lại lỗi vỡ bảng PDF cũ)**: Toàn bộ 7 file PDF phác đồ mới + 3 file cũ sẽ được chuyển đổi sang Markdown sạch bằng **Docling (IBM) hoặc Marker trên Cloud GPU**, kết hợp script hậu kiểm tự động để bảo đảm **100% bảng biểu 2D nguyên vẹn cấu trúc cột**, **0% rác quốc hiệu/mục lục**, và **0% lỗi OCR tên thuốc**.

---

## 2. Kiến Trúc Hạ Tầng Tối Ưu Với Cloud GPU + DeepSeek API

Với lợi thế bạn sẵn sàng thuê Cloud GPU và có **DeepSeek API**, ta áp dụng mô hình **Hybrid Cloud-SelfHost chuẩn bệnh viện** (chi phí cực thấp nhưng tốc độ và chất lượng ở mức SOTA):

| Thành phần | Công nghệ đề xuất | Chạy ở đâu? | Lý do chọn (Ăn điểm trước Hội đồng) |
| :--- | :--- | :--- | :--- |
| **Document Parsing** | `Docling` / `Marker` | Cloud GPU (chạy 1 lần lúc nạp) | Giữ nguyên cấu trúc Heading + Bảng 2D từ PDF Bộ Y Tế, trị tận gốc lỗi vỡ bảng `PHỤ LỤC 1`. |
| **Embedding Service** | Benchmark 4 model, dự kiến chốt **`BAAI/bge-m3`** (1024d) hoặc đối chiếu với `gemini-embedding-2` (`taskType`) & `Vietnamese_Embedding` | Cloud GPU (`FastAPI /embed`, < 15ms/query) | Hỗ trợ tiếng Việt xuất sắc; có sẵn **Dense + Sparse Lexical Weights**; self-host giúp **bảo mật dữ liệu y tế** & không bao giờ chết quota API! |
| **Stage-2 Reranker** | **`BAAI/bge-reranker-v2-m3`** (Cross-Encoder) | Cloud GPU (`FastAPI /rerank`, ~20–40ms cho Top-25) | Diệt tận gốc lỗi Rank Flip do Mean Pooling (`Cefuroxim` vs `Ceftriaxon`, `J18.0` vs `J18.1`, `SpO2 87%` vs `96%`). |
| **Vector + Fulltext + Structured DB** | **PostgreSQL 16 + `pgvector 0.8.7` + `unaccent` + `pg_trgm`** | Docker/VPS hiện tại | Tận dụng tối đa `hnsw.iterative_scan`, `unaccent` cho tiếng Việt không dấu, `pg_trgm` chịu lỗi gõ tên thuốc, và SQL Exact Lookup cho 701 DDI + 15.844 ICD-10. |
| **LLM Generation (Online)** | **`deepseek-chat` (DeepSeek-V3)** | DeepSeek API | Rẻ, nhanh, bám sát ngữ cảnh tiếng Việt y khoa tốt, dễ cấu hình strict grounding. |
| **LLM Judge (Offline Eval)** | **`deepseek-reasoner` (R1)** (hoặc đối chứng chéo với Gemini/OpenAI) | DeepSeek API | **Tách model chấm điểm khỏi model sinh câu trả lời** (dùng model reasoning chấm model chat + đối chiếu Human-labeled $n=30$ đo Cohen's $\kappa$) để chống thiên lệch *Self-Bias*! |

> [!NOTE]
> **Ước tính chi phí thực tế cực nhẹ**: Thuê 1 GPU RTX 4090 / L4 trên RunPod hoặc Vast.ai (`\$0.25–\$0.45/giờ`) chỉ cần bật lúc chạy Docling parsing, nhúng Benchmark 4 Embedding Models, chạy Ablation Study và lúc demo (tổng 20–30 giờ $\approx$ **\$8–\$15**, khoảng 200k–400k VNĐ). Lúc chạy dev/demo nhẹ trên máy cá nhân vẫn có thể dùng bản ONNX/CPU hoặc bật pod GPU khi bảo vệ.

---

## 3. Lộ Trình Chi Tiết: Đợt 1 — Sprint 2 Tuần Ra Kết Quả Thực Chứng (Ngày 1–14)

### Tuần 1 (Ngày 1–7): Nền Tảng Dữ Liệu 3 Lớp + Core RAG v2 Chạy Thật

#### Ngày 1: Đồng bộ Git, Hạ tầng Cloud & Khóa mốc Baseline V0
- **Git vệ sinh**: Lưu gọn các thay đổi đang dở trên `feature/khai/doctor-web-ui-ux`, kéo mới nhất `origin/develop` và checkout/sync nhánh `feature/vi/ai-service` (kiểm tra với Vĩ để không đè commit đang làm).
- **Hạ tầng**: Khởi chạy PostgreSQL `pgvector 0.8.7` (port `5433`), cài extension `unaccent` và `pg_trgm`; dựng 1 Python Inference Worker nhỏ (`careflow-rag-inference` hoặc tích hợp endpoint `/embed`, `/rerank` vào service Python) kết nối Cloud GPU chạy `BAAI/bge-m3` và `BAAI/bge-reranker-v2-m3`.
- **Khóa Baseline V0**: Sửa tạm script đo trực tiếp `careflow-ai-service` hiện tại (tắt mọi fallback giả) để lưu file `baseline_v0_snapshot.json` làm mốc đối chứng trước khi thay đổi bất kỳ thứ gì.

#### Ngày 2–3: Gom PDF Chuẩn (`kcb.vn`), Parse bằng Docling & Làm Sạch 11 Tài Liệu + Dữ Liệu Cấu Trúc
- **Gom đủ 8 tài liệu còn thiếu** vào `docs/rag-docs/treatment-protocol/pdf/` (từ `kcb.vn` / cổng văn bản pháp luật + tài liệu Tiêu hóa VNAGE/Bạch Mai): `361/QĐ-BYT` (Cơ xương khớp 218 trang), `5643/QĐ-BYT` (Tai Mũi Họng), `1851/QĐ-BYT` (Hen), `2767/QĐ-BYT` hoặc `2131/QĐ-BYT` (COPD), `2248/QĐ-BYT` (Mạch vành mạn), `2388/QĐ-BYT` (Bệnh thận mạn), `TT 51/2017/TT-BYT` (Phản vệ), và tài liệu GERD/Viêm loét dạ dày.
- Chạy **Docling / Marker** trên Cloud GPU xuất Markdown sạch; kiểm soát kỹ các bảng chỉnh liều (`PHỤ LỤC 1`, bảng phân độ THA, bảng liều Adrenalin phản vệ, bảng chỉnh liều CKD, phụ lục thuốc khớp `361/QĐ-BYT`).
- Làm sạch triệt để 3 file cũ (cắt 287 dòng rác hành chính `viem_phoi_cong_dong.md`, phục hồi heading `###`, đồng bộ đúng số hiệu `3192/QĐ-BYT` cho `tang_huyet_ap.md`).
- Tiền xử lý `ddi_contraindicated.csv` (khử 100% lỗi OCR tách chữ tên thuốc + chuẩn hóa ánh xạ tên hoạt chất VN/EN) và tạo file `allergy_cross_reactivity.json` (nhóm `Beta-lactam`, `NSAID`, `Sulfonamide`, `Macrolide`, `Quinolone`...).

#### Ngày 4–5: Nâng cấp Schema DB & Pipeline `ingest_clinical_rag_v2.py`
- Migration Flyway mới trên `careflow_ai`:
  - Mở rộng bảng `clinical_guideline_chunks`: thêm cột `embedding_content` (tách riêng chuỗi nhúng với `content` hiển thị), `parent_chunk_id` / `parent_content` (Parent-Child Retrieval), `content_unaccent` (cho tìm kiếm tiếng Việt không dấu), và cập nhật kiểu vector phù hợp model thắng giải (giữ hỗ trợ benchmark song song 768d / 1024d).
  - Tạo 3 bảng Structured Lookup mới: `clinical_ddi_rules` (701 cặp chuẩn hóa), `clinical_allergy_groups` (dị ứng chéo), `clinical_icd10_dictionary` (15.844 mã từ `icd10_dictionary.csv` + GIN `pg_trgm`).
- Viết `scripts/ingest_clinical_rag_v2.py`:
  - Áp dụng **Parent-Child Chunking** (Child `220–350 tokens`, Parent `650–900 tokens`, Overlap `60 tokens`, fix triệt để bug merge `< 150 tokens`).
  - Áp dụng **Anthropic Contextual Retrieval (2024)**: Dùng DeepSeek-V3 sinh 1–2 câu ngữ cảnh cô đọng gắn đầu `embedding_content` cho từng chunk (chi phí cho ~4.000 chunks chỉ dưới `\$0.50`!).
  - Biến mọi bảng 2D sang **Row-wise Key-Value Serialization** cho `embedding_content`, giữ bảng Markdown đẹp ở `content`.
- Chạy kiểm toán tự động sau nạp: xác nhận `0` chunk rác hành chính, `0` chunk cụt header, `0` chunk mất heading, nạp đủ 701 DDI + 15.844 ICD-10.

#### Ngày 6–7: Nâng cấp Core RAG Engine (`careflow-ai-service` Spring Boot)
- **Tách Query & Structured Router** trong [AiClinicalAssistantService.java](file:///d:/PTIT/CareFlow/careflow-ai-service/src/main/java/com/careflow/ai/service/AiClinicalAssistantService.java):
  - Không còn nối bãi text UI `pageData` vào câu truy vấn tìm kiếm.
  - Trích xuất có cấu trúc từ `pageData`: `(1) Thuốc đang kê`, `(2) Tiền sử dị ứng`, `(3) Mã ICD-10 / Triệu chứng`.
  - Chạy song song **Deterministic Engine** (check 100% Exact DDI từ `clinical_ddi_rules` + check 100% Dị ứng chéo từ `clinical_allergy_groups` + xác thực `clinical_icd10_dictionary`) và **Clinical RAG Engine**.
  - Thêm bộ **Vietnamese Clinical Abbreviation Expander** (`THA`, `ĐTĐ2`, `VPCĐ`, `CKD`, `GERD`, `ClCr`...).
- **Sửa triệt để Sparse Search & HNSW** trong [ClinicalGuidelineChunkRepository.java](file:///d:/PTIT/CareFlow/careflow-ai-service/src/main/java/com/careflow/ai/repository/ClinicalGuidelineChunkRepository.java):
  - Bỏ `plainto_tsquery` (`&`); xây truy vấn `OR` có lọc stopword tiếng Việt + `unaccent` + tăng trọng số `section_title` + hỗ trợ `pg_trgm` cho tên thuốc.
  - Chạy `SET LOCAL hnsw.ef_search = 100` và `SET LOCAL hnsw.iterative_scan = relaxed_order` trong transaction truy vấn Vector.
- **Tích hợp Stage-2 Reranker, Abstention Gate & Verified Citations** trong [ClinicalHybridSearchService.java](file:///d:/PTIT/CareFlow/careflow-ai-service/src/main/java/com/careflow/ai/service/ClinicalHybridSearchService.java):
  - Hybrid RRF kéo Top-25 $\rightarrow$ gọi `bge-reranker-v2-m3` chấm lại $\rightarrow$ cắt Top-5 kèm `rerank_score` $\rightarrow$ bung `parent_content`.
  - **Abstention Gate**: Nếu `top1.rerankScore < τ` (và không phải ca DDI/ICD-10), trả thông báo ngoài phạm vi phác đồ thay vì bịa đặt.
  - **Inline Citation Verification**: Bắt buộc DeepSeek-V3 gắn `[1]`, `[2]` theo đúng nguồn sử dụng; Java lọc lại `citations` & `evidenceRefs` chỉ giữ những nguồn thực sự được trích dẫn.
  - Expose thêm 1 endpoint nội bộ `/api/ai/internal/rag-debug` (chỉ bật ở profile `dev/eval`) trả về đầy đủ `(retrieved_chunks, rrf_scores, rerank_scores, deterministic_ddi, generated_answer, verified_citations, latency_breakdown)` để **Eval Service chấm đúng hệ thống Java thật**!

---

### Tuần 2 (Ngày 8–14): Golden Dataset 100 Ca + Sửa Sạch Eval Service + Chạy 4 Bảng Vàng

#### Ngày 8–9: Xây Dựng `Clinical Golden Dataset v2` (100–120 Ca Kiểm Duyệt Tay)
Phân bổ khoa học trải đều 10 phác đồ + Dữ liệu cấu trúc + Bẫy an toàn:
- **25 ca Exact Entity, Threshold & Viết tắt**: Thuốc gần tên (`Cefuroxim`/`Ceftriaxon`), mã ICD-10 kế cận, ngưỡng `SpO2`/`eGFR`/`HA`, viết tắt `THA`/`ĐTĐ2`/`GERD`.
- **20 ca Bảng 2D & Chỉnh liều**: `PHỤ LỤC 1` suy thận, phân độ THA, liều Adrenalin phản vệ theo cân nặng/đường tiêm, mục tiêu HbA1c.
- **25 ca Lâm sàng đa yếu tố & Bệnh đồng mắc**: Viêm phổi + dị ứng Penicillin, ĐTĐ2 + CKD, THA + Hen phế quản (chống chỉ định Propranolol), đau ngực + trào ngược.
- **15 ca DDI & Dị ứng chéo**: 10 cặp DDI chống chỉ định từ 701 dòng + 5 ca dị ứng chéo (`Beta-lactam`, `NSAID`).
- **15 ca Bẫy Ngoài Phạm Vi (Out-of-Scope / Unanswerable)**: Ung thư phổi di căn, tiền sản giật, viêm màng não mủ sơ sinh, sốt rét ác tính... $\rightarrow$ đo **Abstention Accuracy**.
- **15–20 ca Adversarial Hard Negative** (riêng cho kiểm định bộ Judge của Stanford ARES).
- *Chuẩn gán nhãn*: Mỗi ca có `expected_chunk_ids` kèm điểm liên quan 4 bậc (`0/1/2/3` để tính **`NDCG@K` chuẩn**) + `ground_truth_answer` trích thẳng từ phác đồ BYT.

#### Ngày 10–11: Đại Phẫu `careflow-rag-eval-service` (Xóa Sạch 4 Lỗ Hổng)
- **Xóa triệt để `GOLDEN_DATASET_FALLBACK`** trong chế độ benchmark (mất kết nối DB / Java service $\rightarrow$ fail fast báo lỗi 503).
- **Chuyển nguồn đánh giá sang hệ thống thật**: `eval_routes.py` và `ares_routes.py` gọi trực tiếp `/api/ai/internal/rag-debug` của `careflow-ai-service` (có cấu hình cờ bật/tắt từng module để chạy Ablation V0 $\rightarrow$ V6 tự động!).
- **Sửa đúng toán học Stanford ARES PPI**:
  - Tách rạch ròi **Tập Labeled ($n = 30$ ca)** và **Tập Unlabeled ($N = 70$ ca)** — **0% chồng lấn**, cùng phân phối lâm sàng!
  - Tách riêng phần test **Hard Negative Catch Rate** thành một báo cáo kiểm định Judge độc lập (không trộn làm méo `y_labeled` của PPI!).
  - Nâng cấp Judge sang **`deepseek-reasoner` (R1)** (khác model với `deepseek-chat` đang sinh câu trả lời để giảm Self-Bias).

#### Ngày 12–14: Chạy Toàn Bộ 4 Ma Trận Thực Nghiệm & Chốt Kết Quả Mốc 2 Tuần!
1. **Thực nghiệm 1 — Embedding Benchmark (4 models trên 100 ca)**:
   - `gemini-embedding-2` (no `taskType`) vs `gemini-embedding-2` (`taskType`) vs `BAAI/bge-m3` vs `AITeamVN/Vietnamese_Embedding` (hoặc `multilingual-e5-large`).
   - Chọn model có `Recall@5`, `MRR`, `NDCG@5` tốt nhất + độ trễ tối ưu làm mặc định cho CareFlow v2.
2. **Thực nghiệm 2 — HNSW Parameter Tuning & Filtered Search (`pgvector 0.8.7`)**:
   - Chạy trực tiếp trên DB thật (~4.000–7.000 child chunks) **và** bản scale-up 25.000 vectors; đối chứng Exact Scan (`enable_indexscan = off`).
   - Đo 2 bảng: Build Grid `(m, ef_construction)` và Query Grid `ef_search` + **Có/Không `hnsw.iterative_scan`** khi lọc `WHERE specialty`. Xuất biểu đồ Pareto Recall–Latency.
3. **Thực nghiệm 3 — 7-Step Ablation Study (V0 $\rightarrow$ V6) + Kiểm định Thống kê**:
   - Chạy tự động 7 cấu hình V0 $\rightarrow$ V6 trên cùng 100 ca; xuất đầy đủ `Recall@5`, `Precision@5`, `MRR`, `NDCG@5`, `Faithfulness`, `Answer Correctness`, `Citation Accuracy`, `Abstention Accuracy`, `Latency p95`.
   - Chạy **Wilcoxon Signed-Rank Test** chứng minh mức tăng từ V0 $\rightarrow$ V6 có ý nghĩa thống kê ($p < 0.001$).
4. **Thực nghiệm 4 — RAGAS + Stanford ARES PPI 95% CI**:
   - Xuất bảng ước lượng điểm RAGAS song song với Khoảng tin cậy 95% ARES PPI chuẩn xác (không còn nghịch lý `raw=0.12` mà `PPI=0.99`!).

> [!IMPORTANT]
> **Kết quả bàn giao cuối Ngày 14**: Toàn bộ hệ thống CareFlow Clinical RAG v2 chạy sống E2E trên Doctor Web + Bộ 4 bảng số liệu thực chứng + Biểu đồ tự động + `careflow-rag-eval-service` sạch 100% không fallback.

---

## 4. Lộ Trình Hoàn Thiện Tới Nơi Tới Chốn: Đợt 2 (Tuần 3–6 Trước Hội Đồng)

| Tuần | Trọng tâm | Công việc tạo khác biệt "Điểm Tuyệt Đối" | Đầu ra bàn giao |
| :--- | :--- | :--- | :--- |
| **Tuần 3** | **Thẩm định con người & Error Analysis** | 1. Bạn tự soát nhãn tay độc lập 30 ca Labeled $\rightarrow$ tính **Cohen's Kappa ($\kappa$)** & tỷ lệ đồng thuận với LLM Judge (`deepseek-reasoner`).<br>2. Tối ưu ngưỡng Abstention $\tau$ bằng biểu đồ Precision–Recall.<br>3. Phân tích sâu **Error Analysis** (mổ xẻ 5–8 ca khó mà hệ thống V6 vẫn còn yếu và phân loại nguyên nhân). | Bảng Human Agreement ($\kappa$), Biểu đồ tối ưu ngưỡng $\tau$, Mục Error Analysis trung thực. |
| **Tuần 4** | **Tích hợp UI/UX Bệnh viện & Stress Test** | 1. Nâng cấp `AiClinicalTab.tsx` & `ClinicalCitations.tsx`: hiển thị tách bạch **3 khối**: *(a) Cảnh báo DDI/Dị ứng chéo xác định 100%*, *(b) Gợi ý Phác đồ BYT có Inline Citations bấm xem nguyên đoạn*, *(c) Banner Ngoài phạm vi tri thức*.<br>2. Cập nhật `/admin/rag-eval` hiển thị trực quan kết quả Ablation V0–V6 + HNSW Pareto + ARES PPI thật.<br>3. Demo chạy thử mượt **cả 6 bệnh nhân mẫu** của CareFlow + đo tải đồng thời (Latency p50/p95). | UI Doctor Web + Dashboard Eval đồng bộ, kịch bản demo 6 BN mẫu 100% PASS. |
| **Tuần 5** | **Viết Chương Clinical RAG trong Luận văn** | Viết trọn vẹn Chương RAG theo chuẩn bài báo nghiên cứu ứng dụng (~20–30 trang): Đặt vấn đề & Kiểm toán Baseline $\rightarrow$ Kiến trúc 3 Lớp & Two-Stage Retrieval $\rightarrow$ Thiết kế thực nghiệm $\rightarrow$ 4 Bảng Vàng + Biểu đồ 300 DPI $\rightarrow$ Error Analysis & Limitations. | Bản thảo hoàn chỉnh Chương RAG + Bộ hình vẽ SVG/PNG 300 DPI + Phụ lục Prompt & Dataset. |
| **Tuần 6** | **Đóng gói Demo & Luyện Phản biện** | 1. Đóng băng bản dựng Docker/Cloud ổn định (kèm SQL dump sạch 100% nạp trong 5 giây).<br>2. Soạn Slide báo cáo riêng phần RAG (tối đa 6–8 slide cô đọng, toàn số liệu đắt giá).<br>3. Diễn tập Q&A 15 câu hỏi xoáy Hội đồng (từ HNSW, RRF, Cross-Encoder, PPI đến an toàn y khoa & giới hạn nghiên cứu). | Slide + Bản demo chống lỗi + Bộ Q&A phòng thủ Hội đồng. |

---

## 5. Checklist Quyết Định Nhanh Trước Khi Bắt Đầu Ngày 1

1. **Đã chốt Phương án B (11 tài liệu Lớp 1 + 3 Kho Cấu trúc Lớp 2 + Biên giới Out-of-Scope Lớp 3)** — bước đầu tiên là gom đủ 8 file PDF còn thiếu từ `kcb.vn` và nguồn Tiêu hóa.
2. **Chốt xử lý nhánh Git hiện tại**: Máy bạn đang ở `feature/khai/doctor-web-ui-ux` có sẵn `scripts/benchmark_gemini_embedding_weakness.py`, `scripts/embedding_weakness_report.json` và 4 file modified (`SESSION_HANDOVER.md` + 3 ảnh UI) — ta nên cất gọn (stash/commit) chúng rồi đồng bộ sang `feature/vi/ai-service` (hoặc tạo nhánh `feature/khai/rag-v2-upgrade` tách từ `origin/feature/vi/ai-service` rồi PR ngược về `feature/vi/ai-service` để không giẫm chân với Vĩ).
3. **Chốt cách triển khai Cloud GPU**: Bạn dự định thuê trên nền tảng nào (RunPod, Vast.ai, Google Colab Pro, hay VPS GPU khác) để mình viết sẵn file `Dockerfile` + `docker-compose` 1 lệnh chạy ngay `bge-m3` + `bge-reranker-v2-m3` + `Docling`?
