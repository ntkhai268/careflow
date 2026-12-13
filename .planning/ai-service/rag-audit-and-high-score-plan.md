# Đánh Giá Toàn Diện Clinical RAG Hiện Tại & Lộ Trình Đạt Điểm Cao ĐATN (CareFlow)

> **Phạm vi kiểm toán**: Đối chiếu kiến thức 4 chặng học của bạn ([Chặng 1](conversation://fa67d745-a50f-4671-8e06-78118dd7cf47) $\rightarrow$ [Chặng 4](conversation://84cf279b-bf13-4659-9471-be6fb26e5145)) với toàn bộ mã nguồn RAG thực tế tại **nhánh hiện tại** (`feature/khai/doctor-web-ui-ux`) và **nhánh mới nhất của phân hệ AI** (`origin/feature/vi/ai-service`, cập nhật `19/11/2026`).

---

## 0. Tổng Quan Chấm Điểm Hiện Trạng (Executive Scorecard)

| Trục đánh giá | Điểm hiện tại | Trạng thái | Nhận xét thẳng thắn (Góc nhìn Hội đồng ĐATN) |
| :--- | :---: | :---: | :--- |
| **1. Nền tảng kiến thức của bạn (sau 4 chặng)** | **8.5 / 10** | Tốt | Nắm chắc trực giác + cơ chế kỹ thuật từ IR, HNSW, Chunking đến Evaluation; tư duy phản biện sắc bén. Chỉ còn thiếu phần **SOTA mới (Reranker, Query Routing, Contextual/Parent-Child, Kiểm định thống kê)**. |
| **2. Dữ liệu & Chunking (`1.095` chunks)** | **3.5 / 10** | Yếu | Đã chạy được End-to-End nhưng **4 lỗi gốc rễ vẫn chưa sửa**: rác hành chính 287 dòng, 62.2% mất heading, vỡ bảng 2D `PHỤ LỤC 1`, Template Dilution `83.26%` + lỗi OCR tên thuốc. |
| **3. Bộ máy Truy xuất (`careflow-ai-service`)** | **4.0 / 10** | Yếu | Nhánh BM25 bị liệt hoàn toàn (`plainto_tsquery` + nối `pageData` dài); Embedding thiếu `taskType`; chưa tune `ef_search` / `iterative_scan`; **chưa có Cross-Encoder Reranker**; nhồi DDI cấu trúc vào Vector. |
| **4. Grounded Generation & Citations** | **5.0 / 10** | Trung bình | Prompt có khung tốt nhưng thiếu **Abstention Gate** (từ chối khi ngoài phác đồ); `citations` / `evidenceRefs` đang gắn mù Top-K không kiểm chứng LLM có thực sự dùng không. |
| **5. Hệ thống Đánh giá (`careflow-rag-eval-service`)** | **4.5 / 10** | Báo động | Nhánh `origin/feature/vi/ai-service` có giao diện ARES/RAGAS rất đẹp, **nhưng 100% kết quả benchmark đang chạy bằng fallback giả (`GOLDEN_DATASET_FALLBACK`), không đo hệ thống Java thật, và dùng sai giả thiết thống kê PPI**. |

> [!IMPORTANT]
> **Tin tốt cho mục tiêu điểm 9.5–10/10**: Nếu hệ thống ban đầu đã hoàn hảo sẵn, bạn sẽ không còn "đất nghiên cứu" cho Đồ án Tốt nghiệp. Chính vì hệ thống đã có **khung sản phẩm chạy được End-to-End** nhưng còn **các lỗ hổng đo lường được rất rõ ràng**, bạn đang sở hữu một câu chuyện nghiên cứu chuẩn mực nhất: **Kiểm toán Baseline $\rightarrow$ Chẩn đoán gốc rễ bằng số liệu $\rightarrow$ Nâng cấp kiến trúc SOTA $\rightarrow$ Chứng minh cải thiện bằng Ablation Study & Kiểm định thống kê**.

---

## 1. Đánh Giá Những Gì Bạn Đã Học Qua 4 Chặng

| Chặng học | Nội dung cốt lõi bạn đã nắm vững | Điểm sáng tư duy của bạn | Mảnh ghép cần bổ sung để bảo vệ điểm tối đa |
| :--- | :--- | :--- | :--- |
| **[Chặng 1](conversation://fa67d745-a50f-4671-8e06-78118dd7cf47)** *(IR & Hybrid)* | Bi-Encoder Mean Pooling gây Lossy Compression; BM25 (`IDF`, bão hòa `k1`, phạt độ dài `b`, GIN); Score Mismatch & RRF (`k=60`); tự chạy [benchmark_gemini_embedding_weakness.py](file:///d:/PTIT/CareFlow/scripts/benchmark_gemini_embedding_weakness.py). | Nghi ngờ đúng chất lượng `gemini-embedding-2` cho tiếng Việt y khoa và tách bạch rõ lỗi do Chunking vs lỗi thuần do Embedding. | Hiểu sâu **Cross-Encoder Reranking** (khắc tinh của lỗi Mean Pooling), **Asymmetric Embedding (`taskType`)**, và khác biệt giữa PostgreSQL `ts_rank_cd` với **Okapi BM25 chuẩn**. |
| **[Chặng 2](conversation://976039d6-4146-4d0c-8361-21096567fd4b)** *(HNSW & pgvector)* | B-Tree vs Exact k-NN vs ANN; `IVFFlat` (Boundary Issue) vs `HNSW` (Skip-List + k-NN Graph, quy tắc "đi ngang hết cỡ rồi tụt xuống"); 3 tham số `m, ef_construction, ef_search`; Grid Search & Knee Point Pareto; Pre/Post-filtering + `hnsw.iterative_scan`. | Tự suy luận ra bản chất xấp xỉ & bẫy Local Minimum của HNSW; đặt câu hỏi đúng về cách duyệt tham số để chứng minh bằng số liệu. | Tự chạy **Grid Search thực tế trên PostgreSQL `pgvector 0.8.7`** (thay vì trích bảng 1M vectors lý thuyết) và đo trực tiếp tác động của `hnsw.iterative_scan` khi lọc `WHERE specialty`. |
| **[Chặng 3](conversation://c522e51c-9d4a-4453-9bf3-bd195230f952)** *(Pre-Retrieval)* | Gom gọn thành 1 câu hỏi lõi ("cắt sao không mất ngữ cảnh") và 4 lớp xử lý (Size/Overlap, Breadcrumb, Bảng 2D `key: value`, De-templating DDI giảm `83.26%`); nắm rõ phạm vi 4 file đã nạp vs 3 file chưa nạp. | Phân biệt rạch ròi đâu là kỹ thuật chuẩn học thuật quốc tế (để trích dẫn) và đâu là chỗ code thực tế bị lỗi. | Bổ sung **Anthropic Contextual Retrieval (2024)**, **Parent-Child (Small-to-Big) Chunking**, và **Decoupled `embedding_content` vs `display_content`**. |
| **[Chặng 4](conversation://84cf279b-bf13-4659-9471-be6fb26e5145)** *(RAG Evaluation)* | Phân biệt rạch ròi Offline Evaluation vs Online Runtime; bản chất Golden Dataset như tập Test của ML; cách tạo Ground Truth từ 4 phác đồ BYT; 4 Retrieval Metrics (`Recall@K`, `Precision@K`, `MRR`, `NDCG@K`), RAG Triad (`RAGAS`), `Citation Accuracy`, và `Ablation Study`. | Liên tưởng chuẩn xác tới tập Validation/Test của ML; đặt câu hỏi thực tế về nguồn Ground Truth y khoa và cơ chế so khớp ngữ nghĩa của RAGAS. | Bổ sung **Stanford ARES / PPI đúng chuẩn toán học** (tách tập Labeled/Unlabeled i.i.d.), **Human-Judge Agreement (Cohen's Kappa)**, **Abstention Accuracy** (câu hỏi ngoài phạm vi), và **Kiểm định ý nghĩa thống kê ($p$-value)**. |

---

## 2. Kiểm Toán Thực Trạng Hệ Thống RAG Hiện Tại (Bằng Chứng Từ Code)

### 2.1. Tình trạng đồng bộ nhánh Git
- Nhánh local của bạn hiện đang là `feature/khai/doctor-web-ui-ux` (mốc `03/11/2026`).
- Trên remote, nhánh `origin/feature/vi/ai-service` (mốc `19/11/2026`) đã bổ sung toàn bộ microservice đánh giá **`careflow-rag-eval-service`** (FastAPI, RAGAS + Stanford ARES + 60 ca + trang `/admin/rag-eval` + loạt báo cáo HTML/PDF/DOCX).
- **Tuy nhiên**, khi chạy `git diff` giữa nhánh hiện tại và `origin/feature/vi/ai-service` trên 3 tệp lõi của RAG (`scripts/ingest_clinical_rag.py`, `ClinicalGuidelineChunkRepository.java`, `ClinicalHybridSearchService.java`): **có đúng `0` dòng thay đổi**. Tức là **toàn bộ lỗ hổng lõi ở tầng Ingestion và Retrieval vẫn còn nguyên vẹn ở cả hai nhánh**.

### 2.2. 7 Lỗ Hổng Chí Mạng Trong Pipeline RAG Chạy Thật (`careflow-ai-service`)

1. **Dữ liệu & Chunking bẩn chưa được xử lý lại** (`scripts/ingest_clinical_rag.py` trên `origin/feature/vi/ai-service`, [embedding_weakness_report.json](file:///d:/PTIT/CareFlow/scripts/embedding_weakness_report.json)):
   - `viem_phoi_cong_dong.md` còn nguyên 287 dòng rác hành chính + mục lục ở đầu; `245/394` (`62.2%`) chunks phác đồ mất tên mục y khoa; quên gộp chunk `< 150 tokens` khiến chunk rác 11 từ `3ee881e7` thắng Top 1 (`0.7451`), đẩy `Cefuroxim` thật xuống `#8` (`0.7121`).
   - Bảng chỉnh liều suy thận `PHỤ LỤC 1` bị chém 14 mảnh mất dòng tiêu đề cột `ClCr` (và bug điều kiện `idx < 2` trong hàm giữ header bảng).
   - 701 chunks DDI bị **Template Dilution `83.26%`**, đẩy `Clopidogrel` xuống hạng `#660`; file [ddi_contraindicated.csv](file:///d:/PTIT/CareFlow/docs/rag-docs/ddi/ddi_contraindicated.csv#L14-L30) bị lỗi OCR rách tên hoạt chất (`Levonorgest rel`, `Atazanavir/ri tonavir`).
2. **Nhánh BM25 bị liệt hoàn toàn trong Java Backend** ([ClinicalGuidelineChunkRepository.java](file:///d:/PTIT/CareFlow/careflow-ai-service/src/main/java/com/careflow/ai/repository/ClinicalGuidelineChunkRepository.java#L63-L68) & [AiClinicalAssistantService.java](file:///d:/PTIT/CareFlow/careflow-ai-service/src/main/java/com/careflow/ai/service/AiClinicalAssistantService.java#L246-L258)):
   - `searchByBm25` dùng `plainto_tsquery('simple', :query)` (nối MỌI từ bằng phép `AND`).
   - Nghiêm trọng hơn: `buildSearchQuery(question, pageData)` lại **ghép nguyên cục `question + " " + pageData`** (chứa nhãn UI như *"Họ tên:", "Mạch:", "Nhịp thở:"*) rồi đẩy thẳng vào `plainto_tsquery` $\implies$ **gần như 100% lượt chạy thật nhánh BM25 trả về `0 rows`**, vô hiệu hóa hoàn toàn RRF!
   - Về mặt học thuật, `ts_rank_cd` của PostgreSQL là thuật toán *cover density* (không có IDF toàn cục thực sự và không có công thức bão hòa Okapi BM25 với $k_1, b$) — gọi nó là "BM25" trong báo cáo mà không giải thích/nâng cấp sẽ rất dễ bị Hội đồng hỏi vặn.
3. **Gọi Gemini Embedding chưa tối ưu (thiếu `taskType`) và chưa so sánh model** ([GeminiClientService.java](file:///d:/PTIT/CareFlow/careflow-ai-service/src/main/java/com/careflow/ai/service/GeminiClientService.java#L114-L120)):
   - Payload gọi `embedContent` chỉ truyền `model`, `content`, `outputDimensionality: 768` mà **không truyền `taskType: "RETRIEVAL_QUERY"`** (và `"RETRIEVAL_DOCUMENT"` lúc nạp). Với mô hình bất đối xứng của Google, thiếu `taskType` làm giảm đáng kể độ tách biệt giữa câu hỏi ngắn và đoạn phác đồ dài.
   - Chưa có thực nghiệm so sánh `gemini-embedding-2` với các model đa ngôn ngữ/tiếng Việt mạnh khác (`BAAI/bge-m3`, `multilingual-e5-large`, `AITeamVN/Vietnamese_Embedding`) để biện minh cho lựa chọn mô hình.
4. **HNSW chưa được cấu hình runtime** ([ClinicalGuidelineChunkRepository.java](file:///d:/PTIT/CareFlow/careflow-ai-service/src/main/java/com/careflow/ai/repository/ClinicalGuidelineChunkRepository.java#L25-L46)):
   - Chưa đặt `SET LOCAL hnsw.ef_search` (vẫn chạy mặc định `40`) và chưa bật `SET LOCAL hnsw.iterative_scan = relaxed_order` của `pgvector 0.8.7` cho truy vấn có lọc `WHERE d.specialty = :specialty`.
5. **Sai kiến trúc công cụ cho dữ liệu cấu trúc (DDI & ICD-10)**:
   - 701 cặp tương tác thuốc (`ddi_contraindicated.csv`) và 15.844 mã bệnh (`icd10_dictionary.csv` — hiện đang bỏ không!) là **dữ liệu có cấu trúc dạng bảng/khóa chính**. Đem 701 cặp DDI đi nhúng vector để tìm xấp xỉ là dùng sai công cụ: vừa làm loãng không gian tìm kiếm phác đồ, vừa gây rủi ro bỏ sót DDI nguy hiểm.
6. **Thiếu tầng Stage-2 Cross-Encoder Reranking**:
   - [ClinicalHybridSearchService.java](file:///d:/PTIT/CareFlow/careflow-ai-service/src/main/java/com/careflow/ai/service/ClinicalHybridSearchService.java#L99-L114) sau RRF cắt thẳng Top 5 gửi cho LLM. Không có Cross-Encoder chấm chéo `(Query, Chunk)` nên không chữa được triệt để lỗi Mean Pooling (`CASE_01` Cefuroxim vs Ceftriaxon, `CASE_03` SpO2 87% vs 96%, `CASE_05` J18.0 vs J18.1).
7. **Citation không kiểm chứng & Thiếu cổng từ chối (Abstention Gate)** ([AiClinicalAssistantService.java](file:///d:/PTIT/CareFlow/careflow-ai-service/src/main/java/com/careflow/ai/service/AiClinicalAssistantService.java#L32-L41), `#L298-L326`):
   - `buildSuggestionsFromChunks` và `buildCitationsFromChunks` (trên `vi/ai-service`) gắn cứng Top-K chunks trả về từ Retriever làm trích dẫn mà không kiểm tra LLM có thực sự dùng nội dung đó trong `summary` hay không.
   - `SYSTEM_INSTRUCTION` chưa có luật **Abstention** bắt buộc AI từ chối trả lời khi bác sĩ hỏi bệnh ngoài 3 phác đồ BYT hiện có.

### 2.3. 4 Báo Động Đỏ Trong `careflow-rag-eval-service` & Báo Cáo (Nhánh `origin/feature/vi/ai-service`)

> [!CAUTION]
> **Rủi ro lớn nhất khi bảo vệ Đồ án hiện nằm ở chính bộ kết quả Benchmark mới nhất trên nhánh `origin/feature/vi/ai-service`!** Nếu Hội đồng kiểm tra file JSON hoặc đọc mã nguồn `careflow-rag-eval-service`, 4 lỗ hổng dưới đây sẽ bị phát hiện ngay lập tức:

1. **100% kết quả benchmark hiện đang chạy bằng `GOLDEN_DATASET_FALLBACK` (không hề truy vấn `pgvector`!)**:
   - Trong `docs/ai-service/03-benchmarks-and-data/clinical_rag_benchmark_results.json` (`5/5` ca) và `clinical_ares_benchmark_results.json` (`60/60` ca), trường `retrieval_source` đều là **`"GOLDEN_DATASET_FALLBACK"`**.
   - **Hệ quả chấn động ở file ARES 60 ca**: Vì cả 60 câu hỏi đều bị đẩy cùng một tập 5 chunk mẫu fallback (ví dụ `chunk-cap-012`), nên:
     - `pass_rate_percent` thực tế rớt xuống **`33.3%`**!
     - `Context Relevance`: LLM Judge chấm đúng sự thật là **`raw_llm_mean = 0.1231`** (88% bị lạc ngữ cảnh), `judge_gold_accuracy_pct = 11.67%`!
     - Nhưng vì `doctor_gold_label` gán cứng `1.0`, công thức PPI tính ra `rectifier_bias = -0.8703`, rồi lấy `0.1231 - (-0.8703) = 0.9934` $\implies$ **Dashboard lại hiển thị ảo `PPI Estimate = 99.34%` dù hệ thống truy xuất đang sai 88% thời gian!**
2. **Eval Service KHÔNG đánh giá hệ thống RAG thật (`careflow-ai-service`) và KHÔNG phải Hybrid Search**:
   - File `careflow-rag-eval-service/app/core/hybrid_retriever.py` trên `origin/feature/vi/ai-service` **không gọi API của Spring Boot**, thậm chí **không chạy Vector HNSW hay RRF**. Bên trong chỉ là **1 câu SQL `to_tsquery` (OR-keyword thuần)** kèm mẹo nhân `0.05` để đè tiêu đề `"HƯỚNG DẪN CHẨN ĐOÁN"` xuống.
   - Điểm số đo ra từ `careflow-rag-eval-service` hiện tại **không phản ánh chất lượng của hệ thống CareFlow thật** mà bác sĩ sử dụng.
3. **Vi phạm giả thiết thống kê của Stanford ARES / PPI (`ares_routes.py`)**:
   - Công thức PPI (*Angelopoulos et al., Science 2023*; *Saad-Falcon et al., NAACL 2024*) yêu cầu tập **Labeled ($n$)** và tập **Unlabeled ($N$)** phải **tách rời (disjoint)** và **cùng phân phối (i.i.d.)**, đồng thời nhãn $Y$ phải đến từ thẩm định con người độc lập.
   - Hiện tại `ares_routes.py` đưa toàn bộ 60 ca (`45 Standard + 15 Hard Negative` cố tình gài sai) vào `y_labeled` (với nhãn tự sinh từ script), rồi lấy **chính 45 ca Standard nằm trong 60 ca đó** làm `yhat_unlabeled` $\implies$ vừa **rò rỉ dữ liệu (Data Leakage)**, vừa **lệch phân phối (Distribution Shift)**.
4. **Mâu thuẫn giữa Báo cáo PDF/Markdown và Dữ liệu thật**:
   - `bao-cao-tien-do-danh-gia-ragas-va-ares.md` ghi test trên 5 ca gồm *Đợt cấp COPD, Sốt xuất huyết Dengue, Sốc phản vệ* (đạt `Precision = 1.0`, `Recall = 0.9`), nhưng DB 1.095 chunks có **`0` chunks** về các bệnh này, và `golden_dataset.json` thực tế là 5 ca khác (`TC-CAP-01, TC-HTN-01, TC-T2DM-01, TC-DDI-01, TC-CAP-02`).
   - `hnsw-parameter-tuning-research.md` đưa bảng Grid Search "trên 1.000.000 vectors" (số liệu minh họa bên ngoài) thay vì đo thực nghiệm từ DB CareFlow.

---

## 3. Những Kỹ Thuật & Công Nghệ MỚI (SOTA 2024–2026) Cần Áp Dụng Để Đạt Điểm 9.5–10/10

Thay vì chỉ vá lỗi lặt vặt, bạn nên nâng cấp hệ thống lên kiến trúc **CareFlow Clinical RAG v2 (Structured-Unstructured Two-Stage RAG)** với **7 kỹ thuật mũi nhọn** sau — mỗi kỹ thuật đều có bài báo khoa học uy tín để trích dẫn vào Đồ án và giải quyết thẳng 1 nỗi đau thực tế đã kiểm toán ở trên:

```mermaid
flowchart TD
    Q["Query Bac Si + Ho So Ca Kham (pageData)"] --> QR["1. Query Understanding & Router"]
    QR -->|"Co thuoc ke don / Ma ICD-10"| DET["2A. Deterministic Exact Engine (SQL/JSONB: 701 DDI + 15.844 ICD-10)"]
    QR -->|"Cau hoi phac do lam sang"| EXP["2B. Clinical Query Rewrite & Abbreviation Expansion"]
    EXP --> RET["3. Stage-1 Hybrid Retrieval (pgvector 0.8.7 Iterative HNSW + Fixed Sparse BM25/Unaccent)"]
    RET --> RRF["4. Reciprocal Rank Fusion (Top-30 Candidates)"]
    RRF --> RERANK["5. Stage-2 Cross-Encoder Reranker (bge-reranker-v2-m3 -> Top-5)"]
    RERANK --> EXPAND["6. Parent-Child Expansion & Confidence Gate (tau)"]
    EXPAND -->|"Score < tau (Ngoai phac do)"| ABSTAIN["Tu choi trung thuc (Abstention / Out-of-Scope)"]
    EXPAND -->|"Score >= tau"| GEN["7. Grounded Generation + Inline Citation Verification"]
    DET --> GEN
    GEN --> OUT["Phan hoi Lam sang + Verified Citations + Exact DDI Alerts"]
```

### Danh sách 7 nâng cấp "ăn điểm tuyệt đối":

1. **Stage-2 Cross-Encoder Reranking (`BAAI/bge-reranker-v2-m3`) — *Mới, Bắt buộc nên có***
   - **Bản chất**: Stage-1 (Hybrid Dense + BM25 + RRF) chỉ làm nhiệm vụ *Recall cao* (kéo Top-20 đến Top-30 ứng viên). Stage-2 dùng Cross-Encoder đọc **đồng thời cặp `(Query, Chunk)`** qua Full Self-Attention từng token để chấm lại điểm chính xác trước khi cắt Top-5.
   - **Giải quyết bệnh gì**: Diệt tận gốc lỗi Mean Pooling (`Cefuroxim` vs `Ceftriaxon`, `SpO2 87%` vs `96%`, `J18.0` vs `J18.1`) vì cơ chế Attention soi trực tiếp tên thuốc và con số!
   - **Khả thi**: `BAAI/bge-reranker-v2-m3` mã nguồn mở, hỗ trợ tiếng Việt xuất sắc, chạy CPU mất ~150–300ms cho 20 cặp (hoặc gọi API miễn phí/giá rẻ như Cohere Rerank / Jina Reranker v2).

2. **Structured-Unstructured Hybrid Routing (Tool-Augmented Clinical RAG) — *Mới, Tư duy kiến trúc rất cao***
   - **Bản chất**: Tách **tra cứu chính xác dữ liệu có cấu trúc** ra khỏi **tìm kiếm ngữ nghĩa văn bản tự do**.
   - **Cụ thể trên CareFlow**:
     - Tách riêng `question` và `pageData` (không nối chung vào `buildSearchQuery`!). Trích xuất danh sách thuốc đang kê + mã ICD-10 từ `pageData`.
     - **DDI (`701` cặp)** và **ICD-10 (`15.844` mã)** $\rightarrow$ tra cứu **100% chính xác bằng SQL / JSONB / Normalized Drug Name** (0% sai sót, không còn chuyện `Clopidogrel` tụt hạng #660!).
     - Chỉ đẩy câu hỏi lâm sàng (kèm bệnh lý/triệu chứng cốt lõi đã chuẩn hóa) vào Vector + Sparse RAG trên 3 phác đồ BYT.
   - **Điểm cộng Hội đồng**: Cho thấy tư duy kỹ sư trưởng thành — *"không dùng búa Vector để đóng mọi chiếc đinh"*.

3. **Anthropic Contextual Retrieval (2024) + Parent-Child (Small-to-Big) + Decoupled Representation — *Mới***
   - **Decoupled Index/Display**: Lưu tách 2 cột trong `clinical_guideline_chunks`:
     - `embedding_content`: ngắn gọn, giàu tín hiệu phân biệt, đã khử template lặp `83.26%`, gắn 1–2 câu ngữ cảnh súc tích (*Contextual Retrieval — Anthropic, 2024*).
     - `content` (display): đầy đủ văn bản gốc + mã Quyết định BYT để LLM trích dẫn chính xác.
   - **Parent-Child Chunking**: Embed & tìm kiếm trên **Child Chunk sắc nét** (`200–350 tokens`) để giảm loãng Mean Pooling, nhưng khi gửi cho LLM thì trả về **Parent Chunk / Neighbor Window** (`600–900 tokens`, tự động kéo theo mục lưu ý dị ứng/chống chỉ định kề cận $\implies$ sửa dứt điểm lỗi ca dị ứng Penicillin `TC-CAP-02`).
   - **Làm sạch triệt để đầu vào**: Cắt bỏ 287 dòng rác hành chính/mục lục, sửa toàn bộ lỗi OCR trong CSV, chuyển bảng `PHỤ LỤC 1` sang định dạng **Row-wise Key-Value Serialization** (không mất cột `ClCr`), sửa bug merge `< 150 tokens`.

4. **Benchmark So Sánh Đa Mô Hình Embedding Tiếng Việt/Đa Ngôn Ngữ + Asymmetric `taskType` — *Mới***
   - Sửa `GeminiClientService.java` truyền đúng `taskType: "RETRIEVAL_QUERY"` khi hỏi và `"RETRIEVAL_DOCUMENT"` khi nạp.
   - Chạy thực nghiệm đối chứng **4 cấu hình Embedding** trên cùng Golden Dataset:
     1. `gemini-embedding-2-preview` (không `taskType` — Baseline hiện tại)
     2. `gemini-embedding-2-preview` (có `taskType`)
     3. `BAAI/bge-m3` (1024d, hỗ trợ tiếng Việt rất mạnh, có sẵn nhánh Dense + Sparse Lexical Weights — *Chen et al., 2024*)
     4. `intfloat/multilingual-e5-large` hoặc `AITeamVN/Vietnamese_Embedding` (tối ưu riêng cho tiếng Việt)
   - Trả lời thẳng câu hỏi Hội đồng: *"Tại sao em chọn model Embedding này?"* bằng bảng số liệu thật!

5. **Nâng cấp Sparse Retrieval Thực Thụ (Hết liệt BM25 + Xử lý Tiếng Việt)**
   - Sửa ngay lỗi `plainto_tsquery` (`AND`) trong Java Backend: lọc stopword tiếng Việt + tách từ khóa lâm sàng + dùng `OR` query hoặc `websearch_to_tsquery` kết hợp **`unaccent`** (tìm không dấu vẫn khớp có dấu) và **`pg_trgm`** (chịu lỗi chính tả tên thuốc).
   - **Điểm cộng nghiên cứu**: Trong thực nghiệm Python/Java, đối chiếu `PostgreSQL ts_rank_cd (OR + unaccent)` với **Okapi BM25 chuẩn** (`rank_bm25` / `pg_search` ParadeDB / `BGE-M3` sparse weights) và minh bạch sự khác biệt thuật toán trong báo cáo.

6. **Clinical Query Expansion (Từ Điển Viết Tắt Bệnh Án Việt Nam)**
   - Chuẩn hóa các từ viết tắt bác sĩ Việt Nam gõ hàng ngày trước khi tìm kiếm: `THA` $\rightarrow$ `Tăng huyết áp`, `ĐTĐ2 / ĐTĐ típ 2` $\rightarrow$ `Đái tháo đường típ 2`, `VPCĐ / CAP` $\rightarrow$ `Viêm phổi mắc phải cộng đồng`, `ClCr / eGFR`, `PPI`, `DDI`... (nhẹ, không tốn độ trễ LLM, cứu ngay các ca viết tắt trong bệnh án thật!).

7. **Grounded Inline Citation Verification + Abstention Gate (An Toàn Y Khoa) — *Mới***
   - **Abstention Gate (Confidence Threshold $\tau$)**: Nếu điểm Reranker Top-1 `< τ` (ví dụ bác sĩ hỏi *Sốt xuất huyết Dengue* hoặc *Sốc phản vệ* vốn không nằm trong 3 phác đồ BYT), hệ thống **chủ động từ chối trả lời phác đồ và cảnh báo ngoài phạm vi tri thức** thay vì để LLM bịa đặt! Biến giới hạn phạm vi 3 bệnh thành **tính năng an toàn y khoa đo được bằng chỉ số `Abstention Accuracy`**!
   - **Verified Inline Citations**: Bắt buộc LLM gắn mốc `[1]`, `[2]` vào từng khuyến nghị; Backend dùng Regex bóc đúng các ID được LLM thực sự viện dẫn để lọc `citations`/`evidenceRefs` (loại bỏ chunk rác không dùng ra khỏi UI) $\implies$ đẩy `Citation Accuracy` từ mức giả tạo lên chuẩn xác thực sự.

---

## 4. Kế Hoạch Hành Động Cụ Thể (6 Phases Để Đạt Điểm Cao)

### Phase 1: Đồng Bộ Codebase & Khóa Mốc Baseline (V0)
- **Mục tiêu**: Chốt sạch nền tảng mã nguồn và đo lại **Baseline V0 trung thực 100%** (không dùng fallback).
- **Công việc**:
  1. Thống nhất với đồng đội (Vĩ) về nhánh làm việc (`develop` / `feature/vi/ai-service` / nhánh nghiên cứu riêng) để tích hợp `scripts/ingest_clinical_rag.py` và `careflow-rag-eval-service`.
  2. Khởi chạy PostgreSQL `pgvector 0.8.7` (port `5433`) xác nhận đủ 1.095 chunks V0.
  3. Tắt fallback ngầm trong eval; ghi nhận toàn bộ chỉ số Baseline V0 của chính hệ thống Java `careflow-ai-service` hiện tại.
- **Definition of Done**: Có file JSON kết quả Baseline V0 chạy live 100% trên `careflow-ai-service` + `pgvector` (không còn dòng `GOLDEN_DATASET_FALLBACK` nào).

### Phase 2: Xây Dựng Bộ Đề Thi Chuẩn (`Clinical Golden Dataset v2` — 80–100 Ca)
- **Mục tiêu**: Tạo bộ Benchmark **không thể bắt bẻ**, khớp 100% với 4 tài liệu BYT đang có trong DB.
- **Cơ cấu đề xuất (80–100 câu chia 5 nhóm cân bằng)**:
  1. **Nhóm 1 — Exact Entity & Threshold (20 câu)**: Tên hoạt chất dễ nhầm (`Cefuroxim` vs `Ceftriaxon`), mã `ICD-10` kế cận (`J18.0` vs `J18.1`), ngưỡng sinh hiệu (`SpO2 < 90%`, `eGFR < 30`), từ viết tắt (`THA`, `ĐTĐ2`, `VPCĐ`).
  2. **Nhóm 2 — Bảng biểu 2D & Chỉnh liều phức tạp (15 câu)**: Chỉnh liều kháng sinh theo `ClCr` (`PHỤ LỤC 1`), phân độ tăng huyết áp, mục tiêu HbA1c theo đối tượng.
  3. **Nhóm 3 — Tình huống lâm sàng đa yếu tố & Ngoại lệ (20 câu)**: Viêm phổi + dị ứng Penicillin, ĐTĐ2 + bệnh thận mạn + suy tim, tương tác đa triệu chứng.
  4. **Nhóm 4 — Tương tác thuốc chống chỉ định DDI (15 câu)**: Cặp hoạt chất lấy từ 701 dòng `ddi_contraindicated.csv` (bao gồm cả ca từng bị lỗi OCR và cặp `Clopidogrel + Omeprazole`).
  5. **Nhóm 5 — Bẫy Ngoài Phạm Vi & Bẫy Đối Kháng (15–20 câu)**:
     - 10 câu **Out-of-Scope / Unanswerable** (*Sốt xuất huyết Dengue, Sốc phản vệ, Sốt rét, Ung thư phổi...*) để đo **Abstention Accuracy**.
     - 10 câu **Adversarial / Hard Negative** (đảo ngược chống chỉ định) để kiểm định bộ Judge & độ an toàn.
- **Quy trình đảm bảo độ tin cậy**: Sinh nháp ngược từ từng chunk gốc (Reverse QA) $\rightarrow$ **Bạn tự soát tay 100%** gắn `expected_chunk_ids` (có trọng số độ liên quan `0/1/2/3` để tính `NDCG@K` chuẩn!) và `ground_truth_answer` trích nguyên văn từ phác đồ BYT.
- **Definition of Done**: File `clinical_golden_dataset_v2.json` đã kiểm duyệt tay, lưu tách rõ nguồn văn bản + `expected_chunk_ids` + `relevance_grades`.

### Phase 3: Làm Sạch Dữ Liệu & Nâng Cấp Ingestion Pipeline (`v2`)
- **Mục tiêu**: Xử lý triệt để toàn bộ 4 lỗi Chặng 3 + áp dụng Parent-Child & Decoupled Representation.
- **Công việc**:
  1. **Tiền xử lý 4 file gốc**: Cắt rác hành chính/mục lục đầu `viem_phoi_cong_dong.md`, chuẩn hóa lại heading Markdown bị thiếu (`###`), sửa lỗi OCR tên thuốc trong `ddi_contraindicated.csv`, chuyển bảng `PHỤ LỤC 1` sang định dạng Row-wise Key-Value sạch.
  2. **Nâng cấp `ingest_clinical_rag.py`**:
     - Sửa bug merge chunk `< 150 tokens` và bug bắt header bảng (`idx < 2`).
     - Thêm cột `embedding_content` (ngắn gọn, khử template DDI $\lambda < 0.25$, gắn Contextual Prefix) tách khỏi `content` hiển thị, và `parent_chunk_id` / `parent_content` cho Parent-Child Retrieval.
     - Truyền `taskType: "RETRIEVAL_DOCUMENT"` khi nạp Gemini Embedding; bổ sung hỗ trợ nạp song song cho các Embedding models dùng để benchmark ở Phase 5.
  3. **Nạp bảng Structured Lookup** cho `ddi_contraindicated` (701 cặp chuẩn hóa tên hoạt chất) và `icd10_dictionary` (15.844 mã) để phục vụ Deterministic Router.
- **Definition of Done**: `0%` chunk rác hành chính, `0%` chunk mất heading/mất header bảng, Cosine trung bình giữa các cặp DDI khác nhau giảm từ **`0.8326`** xuống **`< 0.45`**.

### Phase 4: Nâng Cấp Core RAG Engine (`careflow-ai-service` + Reranker)
- **Mục tiêu**: Nâng cấp toàn diện cỗ máy chạy thật để mọi cải tiến đều **chạy thật trên giao diện bác sĩ**, không chỉ nằm trên script Python!
- **Công việc**:
  1. **Query Understanding & Structured Router** (trong `AiClinicalAssistantService.java`):
     - Tách riêng `question` và `pageData`; không ghép bãi text UI vào search query.
     - Trích thuốc kê đơn $\rightarrow$ gọi **Exact DDI Engine**; trích mã ICD-10 $\rightarrow$ đối chiếu bảng ICD-10 thật.
     - Bổ sung **Vietnamese Clinical Abbreviation Expander** trước khi search.
  2. **Sửa triệt để Sparse Search & HNSW Runtime** ([ClinicalGuidelineChunkRepository.java](file:///d:/PTIT/CareFlow/careflow-ai-service/src/main/java/com/careflow/ai/repository/ClinicalGuidelineChunkRepository.java)):
     - Thay `plainto_tsquery` (`&`) bằng truy vấn từ khóa `OR` có lọc stopword + `unaccent` + trọng số `section_title` (và/hoặc `pg_trgm` fuzzy).
     - Chạy `SET LOCAL hnsw.ef_search = 100` và `SET LOCAL hnsw.iterative_scan = relaxed_order` trong transaction tìm kiếm Vector.
  3. **Sửa `GeminiClientService.java`**: Truyền `taskType: "RETRIEVAL_QUERY"`.
  4. **Tích hợp Stage-2 Cross-Encoder Reranker**:
     - Tích hợp 1 endpoint nhẹ `/rerank` (trong service Python sẵn có, chạy `BAAI/bge-reranker-v2-m3`) để `ClinicalHybridSearchService.java` gửi Top-20 từ RRF sang chấm lại, lấy Top-5 + điểm tin cậy `rerank_score` (có fallback an toàn về RRF nếu Reranker timeout).
  5. **Grounded Prompt, Abstention Gate & Citation Verification**:
     - Nếu Top-1 `rerank_score < τ` $\rightarrow$ kích hoạt Abstention trả về thông báo ngoài phạm vi 3 phác đồ BYT.
     - Bắt buộc LLM trả lời kèm chỉ mục `[1]`, `[2]` và chỉ giữ các `citations` thực sự được viện dẫn.
- **Definition of Done**: Pass toàn bộ unit/integration tests Java (`mvn test`), test live E2E trên Doctor Web thấy rõ trích dẫn sạch, DDI chuẩn 100%, và từ chối lịch sự khi hỏi Sốt xuất huyết.

### Phase 5: Sửa Chuẩn Evaluation Service & Chạy Toàn Bộ 4 Ma Trận Thực Nghiệm
- **Mục tiêu**: Biến `careflow-rag-eval-service` thành phòng thí nghiệm khoa học đúng nghĩa và xuất toàn bộ bảng số liệu thật cho báo cáo.
- **Công việc**:
  1. **Sửa 4 lỗi chí mạng trong `careflow-rag-eval-service`**:
     - Xóa bỏ `GOLDEN_DATASET_FALLBACK` trong chế độ benchmark (nếu DB/service tắt $\rightarrow$ báo lỗi ngay).
     - Đổi nguồn đánh giá: gọi trực tiếp endpoint Retrieval + Generation **thật** của `careflow-ai-service` (hoặc đồng bộ 100% pipeline Dense + Fixed Sparse + RRF + Reranker).
     - Sửa chuẩn công thức **Stanford ARES / PPI**: tách rạch ròi tập Labeled ($n = 30$, **chính bạn soát nhãn tay độc lập** trên cùng phân phối!) và tập Unlabeled ($N = 60$–$70$, **không chồng lấn**); tính **Cohen's Kappa ($\kappa$)** giữa nhãn tay và LLM Judge để chứng minh độ tin cậy của giám khảo!
  2. **Chạy 4 Thực nghiệm Vàng** (chi tiết ở Mục 5 bên dưới) và xuất tự động biểu đồ Matplotlib/Plotly + bảng Markdown/LaTeX.
- **Definition of Done**: Toàn bộ 4 bảng số liệu + biểu đồ Pareto + kiểm định $p$-value được sinh tái lập 100% từ script (reproducible) và khớp nhau từng dấu phẩy giữa code, JSON và báo cáo.

### Phase 6: Đóng Gói Chương Nghiên Cứu Đồ Án & Chuẩn Bị Phản Biện Hội Đồng
- **Mục tiêu**: Trình bày thuyết phục như một bài báo khoa học ứng dụng (Applied Research Paper).
- **Cấu trúc đề xuất cho phần RAG trong quyển Đồ án**:
  1. *Đặt vấn đề & Phân tích thất bại hệ thống Naive/Baseline* (có bằng chứng định lượng `CASE_01..06`, `83.26%`, BM25 `0 rows`).
  2. *Kiến trúc đề xuất CareFlow Clinical RAG v2* (Structured-Unstructured Routing + Contextual/Parent-Child + Hybrid RRF + Cross-Encoder Rerank + Abstention Gate).
  3. *Thiết kế thực nghiệm & Bộ dữ liệu đánh giá* (Golden Dataset 80–100 ca, Retrieval Metrics, RAGAS + Stanford ARES PPI đúng chuẩn, Human Agreement $\kappa$).
  4. *Kết quả thực nghiệm (4 Bảng Vàng) & Phân tích lỗi (Error Analysis — phân tích sâu 3–5 ca hệ thống vẫn còn sai và nguyên nhân)*.
  5. *Giới hạn nghiên cứu (Limitations — minh bạch phạm vi 3 bệnh lý BYT & dữ liệu document-grounded chưa qua hội đồng bác sĩ) & Hướng phát triển*.

---

## 5. Bộ 4 Ma Trận Thực Nghiệm "Ăn Điểm Tuyệt Đối" Cho Báo Cáo

### Bảng 1: So sánh Mô hình Embedding Tiếng Việt Y Khoa (Trả lời *"Tại sao chọn model này?"*)
| Mô hình Embedding | Số chiều | Chi phí / Triển khai | Recall@5 | MRR | NDCG@5 | Độ trễ query (ms) | Ghi chú thực nghiệm |
| :--- | :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| `gemini-embedding-2` (Không `taskType` — Cũ) | 768 | API Cloud | ? | ? | ? | ? | Baseline |
| `gemini-embedding-2` (Có `taskType`) | 768 | API Cloud | ? | ? | ? | ? | Kiểm chứng tác động Asymmetric Retrieval |
| `BAAI/bge-m3` (Dense) | 1024 | Local / Self-host | ? | ? | ? | ? | Bảo mật dữ liệu bệnh viện (On-premise) |
| `AITeamVN/Vietnamese_Embedding` hoặc `multilingual-e5-large` | 768/1024 | Local / Self-host | ? | ? | ? | ? | Tối ưu ngữ nghĩa tiếng Việt |

### Bảng 2: Thực nghiệm Thực tế HNSW Grid Search & Filtered Search (`pgvector 0.8.7`)
- Đo **trực tiếp** trên PostgreSQL `pgvector 0.8.7` (1.095 chunks thật + tập mở rộng tổng hợp 20.000 vectors để lộ rõ đường cong đánh đổi), lấy **Exact Scan (`enable_indexscan = off`)** làm Ground Truth 100%:
  - **2A — Build Grid**: `(m, ef_construction)` $\in \{(4,16), (8,32), (16,64), (16,128), (32,128)\}$ $\rightarrow$ đo `Recall@20`, `Latency p95 (ms)`, `RAM (pg_relation_size)`, `Build time (s)` $\rightarrow$ chốt **Knee Point Pareto**.
  - **2B — Query & Filter Grid**: `ef_search` $\in \{20, 40, 80, 100, 200\}$ kèm đối chứng **Có vs Không bật `hnsw.iterative_scan = relaxed_order`** khi lọc `WHERE d.specialty = 'HO_HAP'` (chứng minh không bị Under-fetching!).

### Bảng 3: Bảng Ablation Study 7 Phiên Bản (Trái tim của Đồ án!)
Chạy trên **cùng một bộ `Clinical Golden Dataset v2`** (80–100 ca), cộng thêm kiểm định **Wilcoxon Signed-Rank Test ($p$-value)** so với V0:

| Phiên bản | Thành phần bật thêm (Tích lũy từng bước) | Recall@5 | MRR | NDCG@5 | Faithfulness | Citation Acc | Abstention Acc | Latency p95 |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **V0 (Baseline hiện tại)** | Dense cũ + BM25 lỗi (`plainto_tsquery`) + Chunking cũ | ? | ? | ? | ? | ? | ? | ? |
| **V1 (+ Fix Sparse)** | V0 + Sửa BM25 (`OR` + stopword + `unaccent`, tách `pageData`) | ? | ? | ? | ? | ? | ? | ? |
| **V2 (+ Clean Chunking)** | V1 + Lọc rác + Merge + Bảng 2D KV + De-template DDI | ? | ? | ? | ? | ? | ? | ? |
| **V3 (+ Embedding & Parent-Child)** | V2 + Best Embedding (`taskType`/BGE-M3) + Parent-Child | ? | ? | ? | ? | ? | ? | ? |
| **V4 (+ Structured Router)** | V3 + Exact SQL/JSONB cho DDI (701) & ICD-10 (15.844) + Viết tắt | ? | ? | ? | ? | ? | ? | ? |
| **V5 (+ Cross-Encoder Rerank)** | V4 + Stage-2 `BAAI/bge-reranker-v2-m3` (Top-20 $\rightarrow$ Top-5) | ? | ? | ? | ? | ? | ? | ? |
| **V6 (Full CareFlow RAG v2)** | V5 + Abstention Gate ($\tau$) + Verified Inline Citations | **Cao nhất** | **Cao nhất** | **Cao nhất** | **$\ge 0.95$** | **$\ge 0.95$** | **$\ge 0.90$** | **< 2.5s** |

### Bảng 4: Đánh giá Generation (RAGAS + Stanford ARES PPI 95% CI + Human Agreement)
- Báo cáo song song **Điểm ước lượng trung bình (RAGAS)** và **Khoảng tin cậy 95% có hiệu chỉnh sai lệch (ARES PPI 95% CI)** trên tập **Labeled ($n=30$)** và **Unlabeled ($N=60$)** hoàn toàn tách rời, kèm chỉ số đồng thuận **Cohen's Kappa ($\kappa \ge 0.80$)** giữa LLM Judge và đánh giá thủ công của con người!

---

## 6. 5 Câu Hỏi Xoáy Hội Đồng Chắc Chắn Sẽ Hỏi (Và Cách Bạn Ghi Điểm Tuyệt Đối)

1. ***"Em chỉ có 1.095 chunks thì cần gì HNSW, quét cạn (Exact Scan) cũng chỉ mất vài mili-giây?"***
   - *Cách trả lời*: Em hoàn toàn đồng ý — ở quy mô prototype 1.095 chunks, Exact Scan chỉ mất < 2ms. Tuy nhiên, kiến trúc bệnh viện thực tế khi mở rộng lên hàng trăm phác đồ đa chuyên khoa + hàng trăm nghìn tóm tắt EMR sẽ đạt mức $10^5$–$10^6$ vectors. Vì vậy em chọn sẵn HNSW (hỗ trợ Streaming Insert không cần `REINDEX` như `IVFFlat`) và trong Bảng 2 em đã mở rộng thực nghiệm lên 20.000+ vectors + kiểm chứng `hnsw.iterative_scan` để chứng minh tính sẵn sàng mở rộng (scalability).
2. ***"Tại sao em dùng RRF rồi lại còn thêm Cross-Encoder Reranker? Không bị thừa và chậm sao?"***
   - *Cách trả lời*: RRF chỉ hợp nhất **thứ hạng** từ hai bộ tìm kiếm thô (Bi-Encoder mù chi tiết do Mean Pooling, BM25 mù đồng nghĩa) chứ không đọc sâu quan hệ giữa từ khóa câu hỏi và đoạn văn. Cross-Encoder chỉ chạy trên **Top-20 ứng viên** nên tốn thêm ~200ms (chỉ chiếm ~8% tổng thời gian 2.5s gọi LLM) nhưng tăng mạnh `MRR` và `NDCG@5` ở các ca nhầm hoạt chất/ngưỡng sinh hiệu (chứng minh ở dòng V4 vs V5 trong Bảng 3).
3. ***"Tại sao không nhúng luôn 701 cặp tương tác thuốc DDI vào RAG mà phải tách sang Exact Lookup?"***
   - *Cách trả lời*: Thực nghiệm Chặng 1 & 3 của em chứng minh nhúng 701 dòng bảng vào không gian Vector gây hiện tượng **Template Dilution (`83.26%`)** đẩy cặp `Clopidogrel + Omeprazole` xuống hạng `#660`. Về mặt an toàn y khoa, tra cứu chống chỉ định giữa 2 hoạt chất đã biết là bài toán khớp chính xác (deterministic), phải đạt `Recall = 100%` bằng SQL/JSONB, còn RAG ngữ nghĩa nên tập trung vào câu hỏi lâm sàng mở trên phác đồ văn bản.
4. ***"Em dùng LLM làm giám khảo (LLM-as-a-Judge) để chấm chính hệ thống LLM của em — vậy có bị tự chấm tự khen (self-bias) không?"***
   - *Cách trả lời*: Em áp dụng 3 lớp chống thiên lệch: (1) Tách riêng **model sinh câu trả lời** (ví dụ Gemini 2.5 Flash) và **model giám khảo** (ví dụ DeepSeek-V3 / model khác họ); (2) Chấm chéo thủ công trên $n=30$ mẫu độc lập và công bố chỉ số đồng thuận **Cohen's Kappa**; (3) Áp dụng **Stanford ARES PPI** để hiệu chỉnh sai lệch hệ thống (`rectifier_bias`) và báo cáo **Khoảng tin cậy 95%**.
5. ***"Nếu bác sĩ hỏi một bệnh không có trong 3 phác đồ Bộ Y Tế của em thì sao?"***
   - *Cách trả lời*: Hệ thống có **Abstention Gate** dựa trên ngưỡng điểm Cross-Encoder Reranker ($\tau$) kết hợp ràng buộc prompt cứng; khi điểm liên quan dưới ngưỡng, hệ thống từ chối tư vấn phác đồ thay vì bịa đặt. Hiệu quả được đo định lượng ở cột **Abstention Accuracy** trên 10 câu bẫy Out-of-Scope trong Golden Dataset.

---

## 7. Các Câu Hỏi Cần Bạn Chốt Trước Khi Bắt Tay Triển Khai

Để tinh chỉnh kế hoạch trên thành lịch làm việc sát thực tế nhất cho bạn, hãy cho mình biết 5 thông tin sau:

1. **Deadline & Thời gian thực tế**: Bạn còn bao nhiêu tuần trước ngày chốt code và nộp quyển Đồ án Tốt nghiệp?
2. **Phân vai với thành viên trong nhóm (Vĩ)**: Bạn sẽ trực tiếp nâng cấp trên nhánh `feature/vi/ai-service` (hay phối hợp cùng Vĩ sửa), hay bạn phụ trách **viết/bảo vệ riêng phần Nghiên cứu tối ưu RAG** còn Vĩ giữ nhánh chính? (Hỏi kỹ để tránh xung đột Git và biết mình nên đưa những thay đổi nào vào Java backend vs tách thành thí nghiệm độc lập).
3. **Phạm vi quyển Đồ án**: Đồ án của bạn đánh giá toàn bộ hệ thống bệnh viện CareFlow (Microservices + Mobile + Web + RAG là 1 chương lớn), hay **trọng tâm chính của đề tài là Clinical RAG**?
4. **Tài nguyên máy tính & API**: Máy tính của bạn có GPU (NVIDIA) hay chạy CPU? Bạn hiện có sẵn API key nào (Gemini, DeepSeek, OpenAI, Cohere, Groq)? Điều này quyết định ta chạy `bge-m3` / `bge-reranker-v2-m3` local hay dùng API miễn phí/giá rẻ.
5. **Phạm vi kho tri thức**: Bạn muốn giữ gọn **4 tài liệu Bộ Y Tế hiện tại** (3 bệnh lý + 701 DDI + khai thác thêm `icd10_dictionary.csv` sẵn có) để tập trung sâu vào chất lượng nghiên cứu & thực nghiệm, hay giảng viên yêu cầu nạp thêm phác đồ bệnh lý mới?
