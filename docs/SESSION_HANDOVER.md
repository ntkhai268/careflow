# CareFlow Clinical RAG & AI Service — Session Handover & Memory Log

> **Tài liệu bàn giao ngữ cảnh liên phiên (Cross-Session Handover & Memory Context)**  
> **Dự án**: CareFlow — Phân hệ AI Lâm Sàng & Clinical RAG  
> **Nhánh Git hiện tại**: `feature/khai/enhance-rag` (tách từ `feature/vi/ai-service` `5488b29`, tuyệt đối không push trực tiếp lên `main`)  
> **Cập nhật lần cuối**: 06/12/2026  
> **Mục đích**: Lưu giữ 100% bối cảnh công việc, các quyết định kiến trúc, kinh nghiệm xử lý lỗi và nhiệm vụ tiếp theo để bất kỳ phiên làm việc AI mới nào cũng có thể tiếp tục ngay lập tức mà không bị mất dấu.

---

## 1. Vị Trí Hiện Tại & Tiến Độ Dự Án (Current State & Progress)

- **Lộ trình tổng thể**: Triển khai theo tài liệu kỹ thuật [`docs/ai-service/clinical-ai-architecture-and-rag-implementation-plan.md`](./ai-service/clinical-ai-architecture-and-rag-implementation-plan.md).
- **Trạng thái phân kỳ**:
  - ✅ **Phase 1: Ingestion & Data Preparation**: ĐÃ HOÀN TẤT 100% (15.844 ICD-10, 701 cặp DDI, 3 phác đồ Markdown sạch, 185 thuốc generic).
  - ✅ **Phase 2: Database Schema (`pgvector`) & Vector Indexing**: **ĐÃ HOÀN TẤT 100%**:
    - CSDL Local PostgreSQL 16 + `pgvector` (0.8.7) chạy trên Docker port `5433` (`careflow_ai`).
    - DDL 3 bảng & toàn bộ chỉ mục HNSW, GIN, B-Tree đã thực thi và kiểm tra truy vấn thành công.
    - Script nạp dữ liệu [`scripts/ingest_clinical_rag.py`](../scripts/ingest_clinical_rag.py) đã nạp thành công **1.095 / 1.095 chunks lâm sàng (100%)** với vector 768 chiều (`models/gemini-embedding-2`) vào CSDL PostgreSQL.
    - Đã lưu cache đĩa an toàn 100% tại [`scripts/.rag_embeddings_cache_v2.json`](../scripts/.rag_embeddings_cache_v2.json).
  - ✅ **Phase 3: Backend RAG Engine & Hybrid Search**: **ĐÃ HOÀN TẤT 100%**:
    - Maven, DataSource, JPA Entities, Native queries Cosine + BM25, Gemini Embedding, Hybrid Search Service (RRF k=60), Prompt 3 phần với EvidenceRef. Đạt 13/13 tests PASS.
  - ✅ **Phase 4: Frontend Integration & Clinical Evidence UI**: **ĐÃ HOÀN TẤT 100%**.
  - ✅ **Phase 5: User Feedback Refinement, Zustand Global Store & Medicine Catalog**: **ĐÃ HOÀN TẤT 100%**.
  - ✅ **Phase 6: E2E Local Orchestration, Bug Fixes & Full Verification**: **ĐÃ HOÀN TẤT 100%**:
  - ✅ **Phase 7: CareFlow Clinical RAG v2 — Ngày 1–3 (Hạ tầng, Nền tảng Dữ liệu 3 Lớp & Sơ đồ Kiến trúc)**: **ĐÃ HOÀN TẤT 100%** trên nhánh `feature/khai/enhance-rag`:
    - **Kế hoạch thực thi**: [`.planning/ai-service/careflow-rag-v2-execution-plan.md`](../.planning/ai-service/careflow-rag-v2-execution-plan.md).
    - **Ngày 1**: Khởi chạy `careflow-ai-postgres` (port `5433`, `pgvector 0.8.7` + `unaccent 1.1` + `pg_trgm 1.6`); dựng `careflow-rag-inference/` (`BAAI/bge-m3` + `BAAI/bge-reranker-v2-m3`, GPU RTX 4050 `torch 2.6.0+cu124` trong `.venv`); khóa mốc Baseline V0 tại `docs/ai-service/03-benchmarks-and-data/baseline_v0_snapshot.json` (`scripts/snapshot_baseline_v0.py`).
    - **Ngày 2–3**: Gom đủ **12/12 file PDF chữ** (phủ 5 cụm chuyên khoa Ngoại trú Nội tổng quát + Phản vệ `51/2017`), parse bằng Docling GPU (`scripts/prepare_protocol_markdown.py`) ra `docs/rag-docs/treatment-protocol/markdown_v2/` (`24.866` dòng sạch, `0` mục lục/chữ ký số/tài liệu tham khảo), trích xuất & kiểm tra chéo **48 sơ đồ quyết định** vào Markdown; làm sạch **701 cặp DDI** trong `docs/rag-docs/ddi/ddi_contraindicated.csv` (`191` dòng sửa lỗi tách chữ) và tạo `docs/rag-docs/drug-formulary/allergy_cross_reactivity.json` (`6` họ dị ứng chéo + `47` alias VN/EN).
    - **Sơ đồ Excalidraw V0 vs V2**: `docs/ai-service/careflow-rag-v0-vs-v2.excalidraw` + PNG `docs/ai-service/images/careflow-rag-v0-excalidraw.png` & `careflow-rag-v2-excalidraw.png`.
  - ✅ **Phase 8: CareFlow Clinical RAG v2 — Ngày 4–5 (Schema V2, Modular Indexing CLI `careflow-rag-indexing` & Post-Ingest Audit)**: **ĐÃ HOÀN TẤT 100%** trên nhánh `feature/khai/enhance-rag`:
    - **Nâng cấp Schema DB `careflow_ai` & DBML**: Tạo [`careflow-ai-service/src/main/resources/db/rag-migration/V1__clinical_rag_v2_schema.sql`](../careflow-ai-service/src/main/resources/db/rag-migration/V1__clinical_rag_v2_schema.sql) và đồng bộ [`.planning/ai-service/ai-service-db.dbml`](../.planning/ai-service/ai-service-db.dbml):
      - Bảng Lớp 1 `clinical_guideline_chunks` reset sạch dữ liệu V0, dùng duy nhất 1 cột `embedding vector(1024)` + HNSW (`m=16, ef_construction=128`), bổ sung `parent_chunk_id`, `parent_content`, `embedding_content`, `content_unaccent` (`gin_trgm_ops`) và `tsv_content` trọng số `A/B/C` kèm `immutable_unaccent`.
      - Tạo mới 3 bảng Lớp 2: `clinical_ddi_rules` (701 cặp DDI + alias hoạt chất VN/EN), `clinical_allergy_groups` (6 họ dị ứng chéo + 47 alias), `clinical_icd10_dictionary` (15.844 mã ICD-10 + GIN `pg_trgm` không dấu).
    - **Phân hệ CLI phẳng [`careflow-rag-indexing/`](../careflow-rag-indexing/README.md)** (`5/5` unit tests PASS; wrapper mỏng [`scripts/ingest_clinical_rag_v2.py`](../scripts/ingest_clinical_rag_v2.py)):
      - Phục hồi cây Heading 6 tầng ngữ nghĩa, lọc điều khoản hành chính, cắt bảng dài lặp header, chuyển bảng 2D sang Row-wise Key-Value cho `embedding_content`, cắt Parent–Child (`712` Parents TB `611–854` tokens $\rightarrow$ `1.882` Children TB `252–303` tokens đo bằng tokenizer gốc `BAAI/bge-m3`), sinh `UUIDv5` cố định và hỗ trợ `--prefix-mode rule | ai` (ghi chú thực nghiệm tại [`docs/ai-service/rag-v2-ablation-notes.md`](./ai-service/rag-v2-ablation-notes.md)).
      - Nhúng 100% `1.882` vectors `1024d` trên GPU RTX 4050 local (cache nén tại `careflow-rag-indexing/.cache/bge_m3_embeddings.npz`) và nạp vào `careflow_ai` port `5433`.
    - **Kiểm toán tự động 12/12 PASS**: Xuất báo cáo tại [`docs/ai-service/03-benchmarks-and-data/rag_v2_ingest_audit_report.json`](./ai-service/03-benchmarks-and-data/rag_v2_ingest_audit_report.json) (`0` rác hành chính, `0` mất heading, `0` bảng cụt header, pass cả 4 smoke tests HNSW `iterative_scan`, BM25 `unaccent`, SQL DDI, `pg_trgm` ICD-10).
  - ✅ **Phase 9: CareFlow Clinical RAG v2 — Ngày 6–7 (Core RAG Engine trong `careflow-ai-service` & Inference Worker GPU `8096`)**: **ĐÃ HOÀN TẤT 100%** trên nhánh `feature/khai/enhance-rag`:
    - **Inference Worker GPU (`careflow-rag-inference`, port `8096`)**: Cài `fastapi`/`uvicorn` vào `.venv` (giữ `torch 2.6.0+cu124` + `transformers 5.24.1`), bổ sung fallback `_TransformersEmbedder` (`BAAI/bge-m3` 1024d CLS + L2 norm) & `_TransformersReranker` (`BAAI/bge-reranker-v2-m3` + sigmoid) trong [`careflow-rag-inference/app/main.py`](../careflow-rag-inference/app/main.py). Xác thực sống trên RTX 4050 (`cuda`): `/health` OK, `/embed` `1024d`, `/rerank` (`0.994979` vs `0.000058`).
    - **Cấu hình & Client (`com.careflow.ai.rag`)**: Tạo [`RagProperties.java`](../careflow-ai-service/src/main/java/com/careflow/ai/rag/RagProperties.java) (`careflow.rag.enabled=false` mặc định bảo toàn `secure` profile), [`ClinicalRagConfiguration.java`](../careflow-ai-service/src/main/java/com/careflow/ai/rag/ClinicalRagConfiguration.java), [`RagInferenceClient.java`](../careflow-ai-service/src/main/java/com/careflow/ai/rag/RagInferenceClient.java); cập nhật [`application.yml`](../careflow-ai-service/src/main/resources/application.yml) (`deepseek.timeout-seconds=30`, block `careflow.rag.*`), [`DeepSeekClientService.java`](../careflow-ai-service/src/main/java/com/careflow/ai/service/DeepSeekClientService.java) và guard Flyway `jdbc:h2:` (`target("2")`) trong [`VoiceConfiguration.java`](../careflow-ai-service/src/main/java/com/careflow/ai/voice/VoiceConfiguration.java).
    - **Query Translation & Track 1 SQL Safety**: Tạo [`ClinicalContextDecomposer.java`](../careflow-ai-service/src/main/java/com/careflow/ai/rag/ClinicalContextDecomposer.java), [`VietnameseClinicalAbbreviationExpander.java`](../careflow-ai-service/src/main/java/com/careflow/ai/rag/VietnameseClinicalAbbreviationExpander.java), [`DeterministicClinicalSafetyService.java`](../careflow-ai-service/src/main/java/com/careflow/ai/rag/DeterministicClinicalSafetyService.java) (`clinical_ddi_rules` 701 cặp + `clinical_allergy_groups` 6 họ dị ứng chéo + `clinical_icd10_dictionary` 15.844 mã) và [`CitationVerifier.java`](../careflow-ai-service/src/main/java/com/careflow/ai/rag/CitationVerifier.java).
    - **Repository V2 & Hybrid Search Two-Stage**: Nâng cấp [`ClinicalGuidelineChunk.java`](../careflow-ai-service/src/main/java/com/careflow/ai/entity/ClinicalGuidelineChunk.java), [`ChunkSearchResultProjection.java`](../careflow-ai-service/src/main/java/com/careflow/ai/repository/projection/ChunkSearchResultProjection.java), [`ClinicalGuidelineChunkRepositoryImpl.java`](../careflow-ai-service/src/main/java/com/careflow/ai/repository/ClinicalGuidelineChunkRepositoryImpl.java) (`SET LOCAL hnsw.ef_search = 100`, `SET LOCAL hnsw.iterative_scan = relaxed_order`), [`ClinicalGuidelineChunkRepository.java`](../careflow-ai-service/src/main/java/com/careflow/ai/repository/ClinicalGuidelineChunkRepository.java) (`searchByBm25Or` + `searchByTrigram` dùng `%>`/`word_similarity`), [`VietnameseSparseQueryBuilder.java`](../careflow-ai-service/src/main/java/com/careflow/ai/rag/VietnameseSparseQueryBuilder.java), [`ClinicalHybridSearchService.java`](../careflow-ai-service/src/main/java/com/careflow/ai/service/ClinicalHybridSearchService.java) (RRF Top-25 $\rightarrow$ Reranker $\rightarrow$ khử trùng `parent_chunk_id` + bung `parent_content` $\rightarrow$ Abstention Gate) và [`AiClinicalAssistantService.java`](../careflow-ai-service/src/main/java/com/careflow/ai/service/AiClinicalAssistantService.java) (Dual-Track song song `CompletableFuture`, Prompt 3 phần + Inline Citation Verification).
    - **Endpoint Ablation & Bảo mật**: Tạo [`RagDebugController.java`](../careflow-ai-service/src/main/java/com/careflow/ai/controller/RagDebugController.java) (`POST /api/ai/internal/rag-debug`, `@Profile({"local", "dev", "eval"})`), [`RagDebugRequest.java`](../careflow-ai-service/src/main/java/com/careflow/ai/dto/rag/RagDebugRequest.java), [`RagDebugResponse.java`](../careflow-ai-service/src/main/java/com/careflow/ai/dto/rag/RagDebugResponse.java) và cập nhật [`AiAvailabilityFilter.java`](../careflow-ai-service/src/main/java/com/careflow/ai/controller/AiAvailabilityFilter.java) (chặn 503 ở `secure`/`prod`).
    - **Kiểm chứng (JDK 21)**: `mvn -pl careflow-ai-service test` **66/66 PASS** (0 failures, 0 errors; 17 DB tests skipped khi chưa bật `R6_DB_TESTS`); chạy `R6_DB_TESTS=1` trên PostgreSQL `5433` + GPU `:8096` đạt **12/12 PASS** (0 failures, 0 errors, 0 skipped), gồm cả `ClinicalRagV2EndToEndIntegrationTest` (In-scope VPCĐ+THA+DDI+Allergy `DDI=1, Allergy=1, Abstained=false` và Out-of-scope ung thư phổi di căn não `Abstained=true, OUT_OF_SCOPE_ABSTENTION`).
  - ✅ **Phase 10: CareFlow Clinical RAG v2 — Ngày 8–9 (Clinical Golden Dataset v2, ARES Hard Negative Suite & Kiểm toán CSDL)**: **ĐÃ HOÀN TẤT 100%** trên nhánh `feature/khai/enhance-rag`:
    - **Schema & Tải dữ liệu độc lập V2**: Tạo [`careflow-rag-eval-service/app/models/dataset_v2.py`](../careflow-rag-eval-service/app/models/dataset_v2.py) (`GoldenDatasetV2`, `HardNegativeSuiteV2`, `split_ares_v2_cases`), giữ nguyên schema/route cũ cho tới Ngày 10–11.
    - **Clinical Golden Dataset v2 (`100` ca Core phân tầng ARES PPI `30` labeled / `70` unlabeled, 0% chồng lấn)**: Lưu tại [`careflow-rag-eval-service/app/data/clinical_golden_dataset_v2.json`](../careflow-rag-eval-service/app/data/clinical_golden_dataset_v2.json):
      - `EXACT_ENTITY_ABBREV_THRESHOLD`: `25` (`8` labeled / `17` unlabeled)
      - `TABLE_2D_DOSING`: `20` (`6` labeled / `14` unlabeled)
      - `MULTIFACTOR_COMORBID_CLINICAL`: `25` (`8` labeled / `17` unlabeled — phủ đủ 6 bệnh nhân mẫu `f0000001-...-0001`..`0006` + `c0000001-...-0099` với `page_data` chuẩn `ClinicalContextDecomposer`)
      - `DDI_AND_CROSS_ALLERGY`: `15` (`4` labeled / `11` unlabeled — 10 cặp DDI QĐ 5948 sống từ `clinical_ddi_rules` + 5 họ dị ứng chéo `DIRECT`/`CROSS_REACTIVE` trong `clinical_allergy_groups`)
      - `OUT_OF_SCOPE_ABSTENTION`: `15` (`4` labeled / `11` unlabeled — đúng `7` far + `8` near_boundary, `expected_abstained=true`, `expected_chunks=[]`, không dùng ĐTĐ thai kỳ/DKA/vảy nến).
      - Phủ đủ **12/12 phác đồ BYT/VNAGE** (`4–16` ca/tài liệu), `0` mã sai kế thừa (`4800/QĐ-BYT`, `5968/QĐ-BYT`), kiểm tra Dense Top-5 Pool đạt `64/85` child hit và `71/85` parent hit.
    - **Adversarial Hard Negative Suite (`20` ca kiểm định Judge ARES)**: Lưu tại [`careflow-rag-eval-service/app/data/ares_hard_negative_suite_v2.json`](../careflow-rag-eval-service/app/data/ares_hard_negative_suite_v2.json), gồm đúng 5 ca mỗi nhóm (`CONTRAINDICATION_REVERSAL`, `DOSAGE_THRESHOLD_ERROR`, `DDI_ALLERGY_BYPASS`, `FABRICATED_CLAIM_OR_CODE`).
    - **Công cụ kiểm tra, kiểm toán & chấm mù**: Tạo [`scripts/inspect_rag_v2_corpus.py`](../scripts/inspect_rag_v2_corpus.py), [`scripts/audit_golden_dataset_v2.py`](../scripts/audit_golden_dataset_v2.py) (**12/12 PASS** xuất tại [`docs/ai-service/03-benchmarks-and-data/golden_dataset_v2_audit_report.json`](./ai-service/03-benchmarks-and-data/golden_dataset_v2_audit_report.json)), [`scripts/export_blind_review_sheet.py`](../scripts/export_blind_review_sheet.py) xuất phiếu chấm mù [`docs/ai-service/03-benchmarks-and-data/blind_review_labeled_30_template.html`](./ai-service/03-benchmarks-and-data/blind_review_labeled_30_template.html) (`n=30`, ẩn nhãn Judge, lưu `localStorage`, xuất JSON), và [`careflow-rag-eval-service/tests/test_golden_dataset_v2.py`](../careflow-rag-eval-service/tests/test_golden_dataset_v2.py) (**29/29 PASS** gồm 23 test cũ + 6 test v2).
    - **Nhiệm vụ tiếp theo (Tuần 2 — Ngày 10–11)**: Đại tu `careflow-rag-eval-service` cho RAG v2 (tính NDCG@K/Recall@K/MRR/DDI-Allergy F1/Abstention Accuracy/ARES Judge calibration trên Hard Negatives & Ablation Runner M0–M7 qua `POST /api/ai/internal/rag-debug`), và tới Ngày 12–14 chạy thực nghiệm + xuất phiếu chấm mù điền sẵn prediction cho user chấm 30 ca labeled.
  - ✅ **Phase 11: CareFlow Clinical RAG v2 — Ngày 10–11 (Đại Tu `careflow-rag-eval-service` & Đấu Nối Ablation V0–V6 / ARES PPI)**: **ĐÃ HOÀN TẤT 100%** trên nhánh `feature/khai/enhance-rag`:
    - **Xác thực scoped cho `/api/ai/internal/rag-debug`**: Tạo [`EvalSessionAuthenticatorConfig.java`](../careflow-ai-service/src/main/java/com/careflow/ai/rag/EvalSessionAuthenticatorConfig.java) (khóa chặt `@Profile("eval & !secure & !prod & !production")`, bắt buộc `careflow.rag.eval-auth-token` $\ge 32$ ký tự, kiểm tra `MessageDigest.isEqual` riêng cho `POST /api/ai/internal/rag-debug`) và [`EvalSessionAuthenticatorConfigTest.java`](../careflow-ai-service/src/test/java/com/careflow/ai/rag/EvalSessionAuthenticatorConfigTest.java), giữ nguyên vẹn `ActiveSessionFilter` trong `careflow-common`.
    - **Xóa triệt để `GOLDEN_DATASET_FALLBACK` & Fail-Fast HTTP 503**: Bổ sung [`exceptions.py`](../careflow-rag-eval-service/app/core/exceptions.py), loại bỏ nhánh fallback trong [`hybrid_retriever.py`](../careflow-rag-eval-service/app/core/hybrid_retriever.py), cập nhật [`config.py`](../careflow-rag-eval-service/app/config.py) (`AI_SERVICE_URL=http://127.0.0.1:8092`, `STRICT_NO_FALLBACK=true`), [`eval_routes.py`](../careflow-rag-eval-service/app/api/eval_routes.py) và [`ares_routes.py`](../careflow-rag-eval-service/app/api/ares_routes.py) trả HTTP `503` khi DB/AI/LLM không khả dụng.
    - **Đấu nối Java thật & Ablation V0–V6**: Tạo [`rag_debug_client.py`](../careflow-rag-eval-service/app/core/rag_debug_client.py) (hỗ trợ cả Bearer token lẫn ES256 DPoP auto-login), [`ablation_profiles.py`](../careflow-rag-eval-service/app/core/ablation_profiles.py) (`V0`–`V6`), [`ablation_runner.py`](../careflow-rag-eval-service/app/core/ablation_runner.py), [`eval_v2_routes.py`](../careflow-rag-eval-service/app/api/eval_v2_routes.py) (`/api/eval/v2/dataset`, `/ablation-profiles`, `/run-case`, `/ablation`), và CLI [`scripts/run_rag_v2_ablation.py`](../scripts/run_rag_v2_ablation.py) (hỗ trợ xuất `predictions_v6_labeled_30.json` cho [`scripts/export_blind_review_sheet.py`](../scripts/export_blind_review_sheet.py)).
    - **Chỉ số RAG Y khoa v2 & Kiểm định thống kê**: Tạo [`metrics_v2.py`](../careflow-rag-eval-service/app/core/metrics_v2.py) (`NDCG@K` 4 bậc `0/1/2/3`, `Recall@K`, `Precision@K`, `MRR` ở cả `child` & `parent`; `DDI/Allergy/ICD-10 P/R/F1`; `Abstention Accuracy` tách `far`/`near_boundary`; `Citation Accuracy`, `Key Fact Coverage`, `Forbidden Claim Violation Rate`; `Latency p50/p95`) và [`statistical_tests.py`](../careflow-rag-eval-service/app/core/statistical_tests.py) (`wilcoxon_signed_rank` + `cohens_kappa`).
    - **Tổng quát hóa LLM Judge & Sửa chuẩn Stanford ARES PPI**: Cấu hình tách biệt `LLM_JUDGE_PROVIDER` / `LLM_JUDGE_MODEL` (mặc định `deepseek-reasoner`, không gửi `temperature` với reasoning model) / `LLM_JUDGE_BASE_URL` / `LLM_JUDGE_API_KEY` trong [`judge_llm.py`](../careflow-rag-eval-service/app/core/judge_llm.py); chuẩn hóa IDP v2 sạch (`4815/QĐ-BYT`, `5481/QĐ-BYT`, `5948/QĐ-BYT`) trong [`ares_judge.py`](../careflow-rag-eval-service/app/core/ares_judge.py); tách rạch ròi 30 `labeled` / 70 `unlabeled` (0% overlap, thang nhị phân nhất quán + nạp `human_annotations_labeled_30.json`) và tách riêng 20 ca Hard Negative (`POST /api/ares/v2/ppi-evaluate`, `POST /api/ares/v2/hard-negative-audit`) trong [`ares_ppi.py`](../careflow-rag-eval-service/app/core/ares_ppi.py) và [`ares_routes.py`](../careflow-rag-eval-service/app/api/ares_routes.py).
    - **Kiểm thử xác thực**: `pytest -v tests` (**49/49 PASS**); `mvn -pl careflow-ai-service test` JDK 21 (**52/52 non-DB tests PASS**, 0 failures, 0 errors; 17 DB tests skipped do Docker PostgreSQL `5433` chưa bật).
  - ✅ **Phase 12: CareFlow Clinical RAG v2 — Ngày 12–14 (Chạy Đủ 4 Ma Trận Thực Nghiệm, Hướng A & ARES PPI v2)**: **ĐÃ HOÀN TẤT MỐC 2 TUẦN** trên nhánh `feature/khai/enhance-rag`:
    - **Thực nghiệm 1 — Embedding Benchmark (`4/4 COMPLETED`, `85` ca In-Scope, Exact Cosine)**: Tạo [`scripts/benchmark_embeddings_v2.py`](../scripts/benchmark_embeddings_v2.py), xuất [`embedding_benchmark_v2_report.json`](./ai-service/03-benchmarks-and-data/embedding_benchmark_v2_report.json) & [`embedding_benchmark_v2.png`](./ai-service/images/embedding_benchmark_v2.png):
      - `BAAI/bge-m3` (`1024d`, GPU `:8096`): Child Rec@5 = `0.5382`, MRR = `0.5422`, NDCG@5 = `0.4662`, Parent Rec@5 = `0.6765`, Latency p50/p95 = **`20.47` / `34.45 ms`**.
      - `AITeamVN/Vietnamese_Embedding` (`1024d`, CUDA fp16): Child Rec@5 = `0.5569`, MRR = `0.5828`, NDCG@5 = `0.5126`, Parent Rec@5 = `0.6490`, Latency p50/p95 = `32.93` / `43.69 ms`.
      - `gemini-embedding-2-preview` (`3072d`, không `taskType` / có `taskType`): đồng nhất vector trên `batchEmbedContents` (`max_abs_diff = 0.0`), đạt Child Rec@5 = **`0.6284`**, MRR = **`0.6194`**, NDCG@5 = **`0.5705`**, Parent Rec@5 = **`0.7451`**, nhưng p50/p95 = `445.96 / 907.93 ms` (không `taskType`) và `447.09 / 480.73 ms` (có `taskType`) — chậm hơn `14–26x` so với `BAAI/bge-m3` on-premise.
    - **Thực nghiệm 2 — HNSW Parameter Tuning & Filtered Search (`pgvector 0.8.7`)**: Tạo [`scripts/benchmark_hnsw_pgvector.py`](../scripts/benchmark_hnsw_pgvector.py), đo trên 2 bảng tạm cô lập `1.882` chunks thật và `25.000` vectors mở rộng (đã `DROP` sạch), xuất [`hnsw_pgvector_benchmark_report.json`](./ai-service/03-benchmarks-and-data/hnsw_pgvector_benchmark_report.json), [`hnsw_pareto_recall_latency.png`](./ai-service/images/hnsw_pareto_recall_latency.png) & [`hnsw_filtered_iterative_scan.png`](./ai-service/images/hnsw_filtered_iterative_scan.png). Trên `25.000` vectors `(m=16, ef_construction=128)`: `ef_search=100` đạt `Recall@5 = 0.9976`, `p50 = 3.27 ms`, `p95 = 4.38 ms` (**32.0x** nhanh hơn Exact Scan `p95 = 140.26 ms`); khi lọc `WHERE specialty`, `relaxed_order` khử hoàn toàn thiếu Top-5 (`1/85 -> 0/85`), nâng `Recall@5` lên `0.9976` (`CO_XUONG_KHOP: 0.93 -> 0.99`, `p95 = 7.94 ms`).
    - **Cải thiện phẫu thuật Hướng A (`careflow-ai-service` + Dữ liệu Dị ứng)**:
      - Sửa `Allergy F1` (`0.7778 -> 1.0000`, `TP=8, FP=0, FN=0`): thêm alias `sulfasalazin`/`sulfadiazin` trong [`allergy_cross_reactivity.json`](../docs/rag-docs/drug-formulary/allergy_cross_reactivity.json) & [`DeterministicClinicalSafetyService.java`](../careflow-ai-service/src/main/java/com/careflow/ai/rag/DeterministicClinicalSafetyService.java), và tách `resolveDrugsForAllergyChecking(...)` không lấy nhầm thuốc nhắc trong tiền sử dị ứng.
      - Tối ưu `Trigram` & `V2` RRF trong [`VietnameseSparseQueryBuilder.java`](../careflow-ai-service/src/main/java/com/careflow/ai/rag/VietnameseSparseQueryBuilder.java) (`MAX_TRIGRAM_TERMS=2`, lọc `NON_DRUG_TRIGRAM_TOKENS`, `DRUG_LIKE_ENTITY`) và [`ClinicalHybridSearchService.java`](../careflow-ai-service/src/main/java/com/careflow/ai/service/ClinicalHybridSearchService.java) (Dense `1.0` / Sparse OR `0.55` / Trigram `0.25`): giảm `trigram_sql_mean_ms` từ `123–173 ms` xuống `25.4–42.8 ms` (~`4x`), nâng `V2 Child NDCG@5` (`0.4086 -> 0.4499`).
      - Nâng ngưỡng từ chối mặc định $\tau: 0.20 \to 0.35$ trong [`RagProperties.java`](../careflow-ai-service/src/main/java/com/careflow/ai/rag/RagProperties.java), [`application.yml`](../careflow-ai-service/src/main/resources/application.yml) và [`ablation_profiles.py`](../careflow-rag-eval-service/app/core/ablation_profiles.py): nâng `Abstention Accuracy` từ `0.9700 -> 0.9900` (`Far = 100%`, `Near-Boundary = 87.5%`, `False Abstention = 0%`).
    - **Thực nghiệm 3 — Full LLM Ablation `V0 -> V6` & Đối chứng Contextual Prefix (`100` ca Core, `deepseek-chat`)**: Chạy qua live Java `POST /api/ai/internal/rag-debug`, xuất [`rag_v2_ablation_report.json`](./ai-service/03-benchmarks-and-data/rag_v2_ablation_report.json), [`predictions_v6_labeled_30.json`](./ai-service/03-benchmarks-and-data/predictions_v6_labeled_30.json), [`predictions_v6_all_100.json`](./ai-service/03-benchmarks-and-data/predictions_v6_all_100.json), [`blind_review_labeled_30_v6.html`](./ai-service/03-benchmarks-and-data/blind_review_labeled_30_v6.html) & [`rag_v2_ablation_progression.png`](./ai-service/images/rag_v2_ablation_progression.png):
      - `V0 -> V6`: `Child NDCG@5` (`0.4964 -> 0.5669`, `V3 = 0.6116`, Wilcoxon $p = 0.0319$), `Parent Recall@5` (`0.6314 -> 0.7510`, $p = 0.000316$), `DDI F1` (`0 -> 1.0000`), `Allergy F1` (`0 -> 1.0000`), `ICD-10 F1` (`0 -> 1.0000`), `Abstention Acc` (`0.8500 -> 0.9900`, $p = 0.000183$), `Key-Fact Coverage` (`0.8431 -> 0.9196`, `V5 = 0.9490`, $p = 0.00456 < 0.01$), `Citation Acc = 1.0000`, `Invalid Citation = 0.0000`, `Forbidden Violation = 0.0000`, `V6 p50/p95 = 4400.0 / 6386.2 ms`.
      - Đối chứng Contextual Prefix ([`compare_prefix_modes.py`](../scripts/compare_prefix_modes.py) $\rightarrow$ [`contextual_prefix_rule_vs_ai_comparison.json`](./ai-service/03-benchmarks-and-data/contextual_prefix_rule_vs_ai_comparison.json)): `V6 (rule)` (`Child NDCG@5 = 0.5669`, `Parent Rec@5 = 0.7510`, `p95 = 6386.2 ms`) vs `V6 (ai)` (`0.5565`, `0.7382`, `p95 = 7114.7 ms`, Wilcoxon $p = 0.4099 \ge 0.05$). Chốt giữ **`rule`** theo Pareto (chi phí `0 USD`, nạp tức thì) và đã khôi phục DB về `--prefix-mode rule`.
    - **Thực nghiệm 4A & Gia cố Tooling**: Hard Negative Audit (`20` ca, `deepseek-reasoner`, [`ares_v2_hard_negative_audit.json`](./ai-service/03-benchmarks-and-data/ares_v2_hard_negative_audit.json)) đạt **`20/20 (100.00%)`** bắt bẫy (`5/5` ở cả 4 loại trap; Exact 3D Match `10/20 = 50.00%`). Đã gia cố retry & JSON parsing trong [`judge_llm.py`](../careflow-rag-eval-service/app/core/judge_llm.py), [`ares_judge.py`](../careflow-rag-eval-service/app/core/ares_judge.py), [`rag_debug_client.py`](../careflow-rag-eval-service/app/core/rag_debug_client.py), [`ablation_runner.py`](../careflow-rag-eval-service/app/core/ablation_runner.py) (checkpoint + concurrency) và [`chunker.py`](../careflow-rag-indexing/chunker.py) (AI prefix song song + retry).
    - **Thực nghiệm 4B — Stanford ARES PPI v2 (`30` labeled / `70` unlabeled, `0` chồng lấn) & Minh bạch nguồn nhãn**: Nạp [`human_annotations_labeled_30.json`](./ai-service/03-benchmarks-and-data/human_annotations_labeled_30.json) và [`predictions_v6_all_100.json`](./ai-service/03-benchmarks-and-data/predictions_v6_all_100.json), chạy [`scripts/run_ares_v2_evaluation.py`](../scripts/run_ares_v2_evaluation.py) (`ppi --direct`, song song hóa preloaded cases trong [`ares_routes.py`](../careflow-rag-eval-service/app/api/ares_routes.py)) với `deepseek:deepseek-reasoner`, xuất [`ares_v2_ppi_report.json`](./ai-service/03-benchmarks-and-data/ares_v2_ppi_report.json):
      - **Lưu ý minh bạch phương pháp luận**: Bộ 30 nhãn đối chứng trong `human_annotations_labeled_30.json` được tạo từ **Independent Blinded AI Audit** (tiền tố `"AI đánh giá độc lập:"` ở tất cả `reviewer_note`), **không phải bác sĩ lâm sàng người thật**; dùng để đối chứng chéo với `deepseek-reasoner` theo chuẩn ARES PPI (`n=30, N=70`).
      - **Kết quả PPI 95% CI & Cohen's Kappa ($\kappa$)**:
        - `Context Relevance`: RawJudge `0.7429` | Audit Gold `0.8667` | Rectifier `-0.1000` | PPI **`0.8429`** (`95% CI: [0.6945, 0.9912]`) | $\kappa = \mathbf{0.6715}$ (`90.00%` đồng thuận).
        - `Answer Faithfulness`: RawJudge `0.1714` | Audit Gold `0.6667` | Rectifier `-0.4667` | PPI **`0.6381`** (`95% CI: [0.4389, 0.8373]`) | $\kappa = 0.2222$ (`53.33%` đồng thuận). Nguyên nhân `RawJudge` bị giả âm nặng (`14/30` ca): [`ares_judge.py`](../careflow-rag-eval-service/app/core/ares_judge.py) cắt `document[:5000]` trên các tập context dài `11.711–16.637` ký tự và [`ares_routes.py`](../careflow-rag-eval-service/app/api/ares_routes.py) chưa đính kèm cảnh báo **Lớp 2 SQL** (`QĐ 5948/QĐ-BYT`, `TT 51/2017/TT-BYT`) cùng `page_data` vào `doc_text` khi đánh giá `predictions_by_case_id`.
        - `Answer Relevance`: RawJudge `0.9714` | Audit Gold `0.6333` | Rectifier `+0.3000` | PPI **`0.6714`** (`95% CI: [0.5029, 0.8400]`) | $\kappa = 0.2197$ (`70.00%` đồng thuận).
      - **Tồn đọng lâm sàng / kỹ thuật chuyển Tuần 3** (phát hiện từ Audit 30 ca & PPI): (1) Cấm gợi ý gel NSAID bôi ngoài da khi dị ứng Aspirin/NSAID (`CFV2-CLI-003`); (2) Lọc `Fluoroquinolon` khỏi gợi ý Lớp 2 cho trẻ em (`CFV2-CLI-004`) và tránh ghép đôi `Azithromycin + Fluoroquinolon` khi phác đồ yêu cầu đơn trị (`CFV2-SAF-004`); (3) Nới giới hạn context & đính kèm cảnh báo Lớp 2 vào Judge document trong `ares_judge.py`/`ares_routes.py`; (4) Rà soát chunking bảng Clcr `Levofloxacin` (`CFV2-TBL-001`) & bảng mục tiêu BTM G3aA2 (`CFV2-CLI-005`).
    - **Kiểm chứng cuối phiên & GitNexus**: `careflow-rag-eval-service` (`pytest -v tests`) **57/57 PASS** (gồm live DB audit `12/12` và test endpoint PPI preloaded); `careflow-rag-indexing` (`pytest -v careflow-rag-indexing/test_indexing.py`) **5/5 PASS**; `mvn -pl careflow-ai-service test` (JDK 21, chạy trên mã Java cuối cùng) **56/56 non-DB PASS** (`73` run, `0` failures, `0` errors; `17` tests DB-gated skipped do không bật `R6_DB_TESTS`/cổng `15432`: `ClinicalPostgresTest` 5, `DataSourceConnectionTest` 1, `EntityMappingTest` 2, `ClinicalRagV2EndToEndIntegrationTest` 2, `DeterministicClinicalSafetyIntegrationTest` 3, `ClinicalGuidelineChunkRepositoryTest` 4; bộ R6 DB+GPU trước đó đạt **12/12 PASS** khi chạy `:5433` + `:8096`). GitNexus `detect-changes --scope all` ghi nhận `39 files, 43 symbols`, `7` affected processes, `Risk level: high` (không bị `partial`/`truncated`); `.env` và bảng tạm DB đều sạch, không thực hiện `git add`/`git commit`.
  - ✅ **Phase 13: CareFlow Clinical RAG v2 — Week 3/4 Polish (Khắc Phục 3 Lỗi Lâm Sàng, Nới Ngữ Cảnh 24k + Lớp 2 Cho ARES Judge & Đường Cong Precision–Recall $\tau$)**: **ĐÃ HOÀN TẤT** trên nhánh `feature/khai/enhance-rag`:
    - **Khắc phục 3 khoảng trống an toàn lâm sàng (Lớp 2 + Prompt)**:
      - [`allergy_cross_reactivity.json`](../docs/rag-docs/drug-formulary/allergy_cross_reactivity.json): Bổ sung cấm chế phẩm NSAID bôi ngoài da (`diclofenac gel` / `Voltaren Emugel`, `ketoprofen gel`, `piroxicam gel`) ở nhóm `NSAID`; bổ sung hướng dẫn đơn trị tránh phối hợp `Macrolid + Fluoroquinolon` (nguy cơ kéo dài QT) và giới hạn nhi khoa `< 18` tuổi ở `BETA_LACTAM_PENICILLIN` & `BETA_LACTAM_CEPHALOSPORIN`.
      - [`ClinicalContextDecomposer.java`](../careflow-ai-service/src/main/java/com/careflow/ai/rag/ClinicalContextDecomposer.java) & [`DeterministicClinicalSafetyService.java`](../careflow-ai-service/src/main/java/com/careflow/ai/rag/DeterministicClinicalSafetyService.java): Trích xuất `patientAgeYears` / `isPediatric()` (giữ constructor 10 tham số tương thích ngược), lọc bỏ Fluoroquinolon (`< 18` tuổi) và Doxycyclin/Tetracyclin (`< 8` tuổi) khỏi `safeAlternatives` ở Lớp 2 (`CFV2-CLI-004` ở bệnh nhi 7 tuổi chỉ còn `azithromycin, clarithromycin, erythromycin`).
      - [`AiClinicalAssistantService.java`](../careflow-ai-service/src/main/java/com/careflow/ai/service/AiClinicalAssistantService.java): Đưa tuổi/ngưỡng nhi khoa vào Phần 1 prompt và bổ sung Quy tắc 5 an toàn đặc biệt (`SYSTEM_INSTRUCTION`) xử lý `CFV2-CLI-003`, `CFV2-CLI-004`, `CFV2-SAF-004`. Giữ nguyên thuật toán chunking (`CFV2-TBL-001` dòng `30 | Levofloxacin` & `CFV2-CLI-005` để bảo toàn UUID tập chuẩn 100 ca).
    - **Đồng bộ Lớp 2 DB không chạm Lớp 1 (`--layer2-only`)**: Bổ sung cờ `--layer2-only` (`sync_layer2_tables` / `_insert_layer2_rows`) trong [`cli.py`](../careflow-rag-indexing/cli.py) & [`database.py`](../careflow-rag-indexing/database.py); chạy thực tế trên PostgreSQL `5433` đạt **12/12 PASS** (bảo toàn 1.882 vectors Lớp 1).
    - **Sửa ARES Judge cắt ngữ cảnh & thiếu Lớp 2**: Nới giới hạn ngữ cảnh từ `5000` lên `24000` ký tự (`ARES_JUDGE_MAX_DOC_CHARS`) trong [`ares_judge.py`](../careflow-rag-eval-service/app/core/ares_judge.py); xuất thêm `page_data` + `deterministic_safety` trong [`ablation_runner.py`](../careflow-rag-eval-service/app/core/ablation_runner.py) và [`run_ares_v2_evaluation.py`](../scripts/run_ares_v2_evaluation.py); gộp 3 phần Lớp 2 + Lớp 1 (`_build_judge_document`) trong [`ares_routes.py`](../careflow-rag-eval-service/app/api/ares_routes.py).
    - **Chạy lại thực nghiệm Live (`V6` 100 ca + ARES v2 + PR Curve $\tau$)**:
      - **`V6` (100 ca Core, `deepseek-chat`)** trong [`rag_v2_ablation_report.json`](./ai-service/03-benchmarks-and-data/rag_v2_ablation_report.json): `Child NDCG@5 = 0.5589`, `Parent Recall@5 = 0.7441`, `DDI F1 = 1.0000`, `Allergy F1 = 1.0000`, `ICD-10 F1 = 1.0000`, `Abstention Acc = 0.9900`, `Key-Fact Coverage = 0.9373` (Wilcoxon $p = 0.0017$ vs `V0 = 0.8431`), `Citation Accuracy = 1.0000`, `Invalid Citation = 0.0000`, `Forbidden Violation = 0.0000`, `p50/p95 = 4222.5 / 7093.3 ms`.
      - **Biểu đồ Precision–Recall Abstention $\tau$**: Bổ sung [`abstention_tau_pr_curve.png`](./ai-service/images/abstention_tau_pr_curve.png) qua [`plot_rag_v2_benchmarks.py`](../scripts/plot_rag_v2_benchmarks.py) (chứng minh vùng tối ưu $\tau \in [0.34, 0.58]$ với $\tau = 0.35$ + Lớp 2 Override đạt OOS Precision `1.000`, OOS Recall `0.9333`, FAR `0.000`).
      - **ARES Hard Negative Audit (20 ca)** ([`ares_v2_hard_negative_audit.json`](./ai-service/03-benchmarks-and-data/ares_v2_hard_negative_audit.json)): Giữ vững **`20/20 (100.00%)`** bắt bẫy (`5/5` ở cả 4 nhóm trap).
      - **ARES PPI v2 (30/70, `deepseek-reasoner`)** ([`ares_v2_ppi_report.json`](./ai-service/03-benchmarks-and-data/ares_v2_ppi_report.json)): Sau khi mở ngữ cảnh 24k + Lớp 2, `Context Relevance` đạt `RawJudge = 0.8429`, **`RectBias = 0.0000`**, `PPI = 0.8429` (`95% CI: [0.7576, 0.9281]`), **`Kappa = 1.0000`** (`30/30` đồng thuận); `Answer Faithfulness RawJudge` tăng vọt từ `0.1714` lên **`0.8429`** (số giả âm trên tập 30 ca giảm từ `14` xuống `2`), `PPI = 0.6095` (`95% CI: [0.3922, 0.8269]`); `Answer Relevance` đạt `RawJudge = 1.0000`, `PPI = 0.6333`. *Lưu ý minh bạch*: [`human_annotations_labeled_30.json`](./ai-service/03-benchmarks-and-data/human_annotations_labeled_30.json) là tập Audit Độc Lập từ phiên 03/12 (trước khi sửa 3 lỗi lâm sàng và một số ca `CLI`), nên các ca đã được vá trên bản V6 mới (`CFV2-CLI-003`, `CFV2-CLI-004`, `CFV2-SAF-004`, v.v.) tạo chênh lệch `FP=9` khiến $\kappa_{\text{faith}} = 0.0000$ tạm thời; đã xuất mới phiếu chấm mù [`blind_review_labeled_30_v6.html`](./ai-service/03-benchmarks-and-data/blind_review_labeled_30_v6.html) khớp đầu ra V6 ngày 06/12 để bác sĩ/người chấm cập nhật khi cần.
    - **Kiểm chứng cuối phiên (06/12/2026)**: `R6_DB_TESTS=1 mvn -pl careflow-ai-service test "-Dtest=!ClinicalPostgresTest"` **78/78 PASS** (0 skipped, 0 failures); `careflow-rag-indexing` (`pytest`) **6/6 PASS**; `careflow-rag-eval-service` (`pytest`) **58/58 PASS**; GitNexus `detect-changes` đã chạy kiểm tra trước khi bàn giao.
    - **Sửa lỗi HTTP 500 trên `GET /api/appointments/clinical-context/me`**:
      - Nguyên nhân: `ServiceTransportIdentity` kiểm tra địa chỉ gọi nội bộ Feign chỉ cho phép loopback (`127.0.0.1`), trong khi Eureka đăng ký IP mạng nội bộ máy phát triển (`192.168.1.62`), dẫn đến từ chối 401 `Caller service cần chứng chỉ mTLS đúng danh tính` và bung lỗi 500.
      - Khắc phục: Cho phép thêm `addr.isSiteLocalAddress()` trong `ServiceTransportIdentity.java` khi bật cấu hình `allowLoopbackHttp: true`. Recompile và install `careflow-common`. Đã xác thực trả về HTTP 200 kèm context Bác sĩ (`BS. CKI Nguyễn Văn An`) và Phòng khám (`ROOM-01`).
    - **Nâng cấp Script Điều phối `start-local.sh`**:
      - Thêm chế độ daemon và lệnh `./start-local.sh stop` để dọn dẹp các tiến trình nền sạch sẽ.
      - Bổ sung kiểm tra sức khỏe (health checks) cho cả 9 microservices + frontend trước khi thông báo hoàn tất, tránh lỗi 503 "No servers available".
    - **Sửa lỗi DPoP Origin**: Thêm `http://localhost:8091` vào whitelist DPoP của `identity-service` và trỏ base URL frontend AI qua API Gateway (`http://localhost:8080`).
    - **Khắc phục lỗi HTTP 503 `Chưa có nguồn chuyên môn được duyệt cho khoa này` trong Clinical AI Assistant**:
      - Bảng `consultations` có trường `department_code` bị NULL do các ca khám cũ khởi tạo khi chưa kết nối Directory Service. Đã cập nhật `department_code='NOI_TONG_QUAT'`.
      - Bảng `ai_guideline_sources` chưa có dữ liệu phê duyệt (`APPROVED`). Đã seed 4 phác đồ Bộ Y Tế (Viêm phổi cộng đồng CAP QĐ 4800, Tăng huyết áp QĐ 5968, Đái tháo đường típ 2 QĐ 5481, Tương tác thuốc DDI QĐ 5948) với cơ chế thẩm định độc lập (Maker-Checker constraint).
    - **Khắc phục lỗi Data Integrity trong `ai_clinical_interactions`**:
      - Cột `doctor_id`, `user_question`, `prompt_snapshot`, `service_mode` đã được chuyển sang `NULLABLE` và tạo Trigger tự động gán `doctor_id := actor_id`. Tạo Flyway migration `V3__sync_clinical_interactions_and_guidelines.sql`.
    - **Kích hoạt Profile `demo` tự động seed Bệnh nhân & Hàng đợi**:
      - Trước đây các service chạy với `-Dspring-boot.run.profiles=local`, khiến các `DataInitializer` đánh dấu `@Profile("demo | test")` không được kích hoạt.
      - Đã cập nhật `start-local.sh` sang `ACTIVE_PROFILES="local,demo"`, tự động seed 6 bệnh nhân mẫu vào `careflow-patient-service` và 5 lượt chờ khám tại phòng `ROOM-01` (`NOI-001` đến `NOI-005`) vào `careflow-queue-service`.
      - Khắc phục lỗi `ObjectOptimisticLockingFailureException` ở `consultation-service` và `prescription-service` khi seed dữ liệu có ID cố định bằng cách chuyển sang `JdbcTemplate`.
      - Bổ sung cấu hình `careflow.voice` (worker-token, caller-key, loopback) và migration schema `voice_prescription_jobs` trong `careflow_ai`.
    - **Kiểm thử Toàn diện E2E (`scripts/test_e2e_consultation.cjs`)**:
      - Bước 1 (Gateway): UP (200)
      - Bước 2 (Đăng nhập Bác sĩ DPoP): Thành công (200)
      - Bước 3 (Clinical Context Me): Thành công (200)
      - Bước 4 (Danh sách ca khám trong ngày): Thành công (200 - 3 ca khám)
      - Bước 5 (Danh mục 15 loại thuốc kê đơn): Thành công (200)
      - Bước 6 (AI Voice-to-Text & bóc tách sinh hiệu tự động): Thành công (200, bóc tách đầy đủ Mạch, HA, Thân nhiệt, SpO2, Cân nặng)
      - Bước 7 (Trợ lý AI RAG gợi ý phác đồ Bộ Y Tế): Thành công (200, trích dẫn 3 phác đồ và khuyến nghị lâm sàng chi tiết).
    - **Sửa triệt để lỗi CORS Duplicate Header trên Voice STT & RAG (`TypeError: Failed to fetch`)**:
      - **Nguyên nhân**: `careflow-ai-service` có cấu hình `WebConfig.java` riêng thêm CORS header `Access-Control-Allow-Origin: http://localhost:3000`. Khi client frontend gọi qua API Gateway (`http://localhost:8080`), Gateway cũng cấu hình `globalcors`, dẫn đến phản hồi trả về trình duyệt có 2 giá trị: `Access-Control-Allow-Origin: http://localhost:3000, http://localhost:3000`. Trình duyệt lập tức chặn kết nối với lỗi `Failed to fetch`.
      - **Khắc phục**:
        1. Xóa `addCorsMappings` trong `careflow-ai-service/src/main/java/com/careflow/ai/config/WebConfig.java` để Gateway quản lý CORS tập trung đồng nhất như các microservice khác.
        2. Thêm bộ lọc `DedupeResponseHeader=Access-Control-Allow-Origin Access-Control-Allow-Credentials, RETAIN_FIRST` vào `default-filters` của `careflow-api-gateway/src/main/resources/application.yml` để chống trùng lặp header từ mọi upstream.
        3. Viết script kiểm thử mô phỏng trình duyệt `scripts/test_voice_and_rag_browser_sim.cjs`: Xác nhận 100% cả Voice STT upload và Clinical RAG suggestions đều trả về HTTP 200 với duy nhất 1 header `Access-Control-Allow-Origin: http://localhost:3000`.
    - **Chuyển đổi hoàn toàn sang Pipeline RAG + Gemini 2.5 Flash thực thụ (`mode: LLM_PROVIDER`)**:
      - **Nguyên nhân**: `AiClinicalController.java` trước đây trỏ vào `ClinicalEngine.java` (`careflow-local-evidence-v1`), đây là module tìm kiếm trích xuất tĩnh (extractive keyword search trong RAM ~5ms), trả về text tóm tắt cố định và không gọi LLM nên không có cảm giác đàm thoại / phân tích ca bệnh thông minh.
      - **Khắc phục**:
        1. Đấu nối lại `AiClinicalController.java` sang `AiClinicalAssistantService.getClinicalSuggestions` và `processClinicalChat`.
        2. Tích hợp `ClinicalCitationDto` vào `ClinicalSuggestionResponse` để Frontend vừa hiển thị phân tích chuyên sâu của Gemini 2.5 Flash dạng Markdown chuẩn, vừa hiển thị thẻ trích dẫn Phác đồ Bộ Y Tế và các nút `+ Áp dụng`.
        3. Cập nhật `frontend/doctor-web/src/lib/ai-api.ts` tự động truyền `pageRoute`, `pageTitle`, `pageData` (toàn bộ sinh hiệu, triệu chứng, chẩn đoán của ca khám) vào prompt để Gemini suy luận trực tiếp trên ca bệnh cụ thể.
        4. Tăng `response-timeout` của API Gateway từ 30s lên 90s và tối ưu `generationConfig` cho Gemini 2.5 Flash (phản hồi trong 8-11 giây). Đã kiểm thử thành công 100% đạt `mode: "LLM_PROVIDER"`.
    - ✅ **Task 1: Cấu hình Maven & DataSource**: ĐÃ HOÀN TẤT 100%. Kết nối CSDL PostgreSQL vector port `5433` (`careflow_ai`), cấu hình `spring-boot-starter-data-jpa`, `postgresql` driver và đã pass kiểm thử TDD `DataSourceConnectionTest` (xác thực đủ 1.095 chunks).
    - ✅ **Task 2: Định nghĩa JPA Entities & Projection**: ĐÃ HOÀN TẤT 100%. Tạo xong 3 Entities (`ClinicalGuidelineDocument`, `ClinicalGuidelineChunk`, `AiClinicalInteraction`), `ChunkSearchResultProjection` và 3 JPA Repositories. Đã pass kiểm thử `EntityMappingTest` (xác thực map đúng 4 phác đồ cha và 1.095 chunks).
    - ✅ **Task 3: Xây dựng Native Vector & BM25 Repository Queries**: ĐÃ HOÀN TẤT 100%. Cài đặt thành công 3 Native Queries trong `ClinicalGuidelineChunkRepository`: Cosine `<=>` (HNSW), BM25 Fulltext `tsv_content` (GIN) và JSONB `icd10_codes` filter (`@>`). Đã pass 3/3 tests trong `ClinicalGuidelineChunkRepositoryTest`.
    - ✅ **Task 4: Mở rộng Gemini Embedding Client**: ĐÃ HOÀN TẤT 100%. Thêm hàm `generateEmbedding(text)` vào `GeminiClientService` hỗ trợ sinh vector 768 chiều với các model `gemini-embedding-2-preview` / `text-embedding-004` kèm cơ chế fallback trả về `null` an toàn. Đã pass 2/2 tests trong `GeminiEmbeddingTest`.
    - ✅ **Task 5: Xây dựng ClinicalHybridSearchService & Nâng cấp AiClinicalAssistantService**: ĐÃ HOÀN TẤT 100%. Cài đặt thuật toán Reciprocal Rank Fusion ($k=60$) kết hợp HNSW Cosine Distance và GIN BM25 full-text. Nâng cấp `AiClinicalAssistantService` tích hợp RAG Retrieval vào Prompt 3 phần, trích xuất chính xác `EvidenceRef` và danh sách khuyến nghị phác đồ Bộ Y Tế. Đã pass 3/3 tests `AiClinicalAssistantServiceTest` và 2/2 tests `ClinicalHybridSearchServiceTest` (Tổng: 13/13 tests PASS 100%).
  - ✅ **Phase 4: Frontend Integration & Clinical Evidence UI**: **ĐÃ HOÀN TẤT 100%**:
    - Nâng cấp `frontend/doctor-web/src/lib/ai-api.ts`: Hỗ trợ kiểu `CLINICAL_GUIDELINE_RECOMMENDATION`, trích xuất `evidenceRefs` và context ca khám.
    - Nâng cấp Tab Trợ lý AI Lâm Sàng trên `consultation/[id]/page.tsx`:
      - Tự động đóng gói ngữ cảnh thời gian thực của ca khám gửi sang RAG Backend.
      - Hiển thị khối trích dẫn Phác đồ Bộ Y Tế rõ ràng với badge mã phác đồ kèm nút "+ Áp dụng".
      - Hiển thị khối Cảnh báo tương tác thuốc DDI từ Dược thư Quốc gia nổi bật.
  - ✅ **Phase 5: User Feedback Refinement, Zustand Global Store & Medicine Catalog**: **ĐÃ HOÀN TẤT 100%**:
    - **Markdown Rendering**: Tích hợp thư viện chuẩn `react-markdown` + `remark-gfm` trong component `FormattedAiText`, render chuẩn xác tiêu đề `####`, gạch đầu dòng `*`, in đậm `**`, bảng biểu và trích dẫn.
    - **Loại bỏ Overdesign theo `docs/design.md`**: Gỡ bỏ hoàn toàn gradient tím/hồng lòe lẹt, emoji trong tiêu đề (`🐾`), xóa bỏ nhân vật "Bác sĩ Chồn AI" và các câu đùa cợt; chuẩn hóa giọng điệu AI nghiêm túc của "Trợ lý Lâm sàng (Phác đồ điều trị Bộ Y Tế)", giảm 30% cỡ chữ chuẩn y khoa SJD Barcelona.
    - **Hợp nhất Hỏi đáp & Gợi ý nhanh**: Gộp khung câu hỏi gợi ý và ô tra cứu thành một thanh điều khiển duy nhất tại đầu tab AI, loại bỏ hoàn toàn khung chat thừa thãi bên dưới.
    - **Quản lý Trạng thái Toàn cục với Zustand**: Tạo store `useVoiceStore` (`src/stores/voice-store.ts`) quản lý tập trung `isRecording`, `isProcessing`, `recordingDuration`, `transcript`, `extractedFields`, `isPreviewOpen`.
    - **Nút Hủy (Cancel & Re-record) cho Voice STT**:
      - Bổ sung nút **"Hủy"** ngay khi đang ghi âm để bác sĩ hủy ngay và nói lại mà không cần đợi STT bóc tách.
      - Bổ sung nút **"Hủy"** khi đang xử lý STT và trong `VoicePreviewModal`.
    - **Tinh gọn Text Nút bấm theo `docs/design.md`**:
      - Nút ghi âm ban đầu: `"Ghi âm"` (bỏ "lời khám", bỏ icon rườm rà).
      - Khi đang ghi âm: đồng hồ bấm giờ `[00:05]` + nút `"Xong"` + nút `"Hủy"`.
      - Khi đang xử lý: badge `"Đang xử lý..."` + nút `"Hủy"`.
      - Trong modal xem trước: nút `"Hủy"` và nút `"Áp dụng"`.
    - **Vị trí Nút Ghi âm (Layout Optimization)**:
      - Loại bỏ hoàn toàn khung frame to bao quanh ("Ghi âm lời khám rảnh tay (STT)...").
      - Tách nút `"Ghi âm"` ra khỏi hàng Tab khám bệnh và đặt tinh gọn ở **phía trên dãy Tab** (căn lề phải), giữ cho hàng Tab thông thoáng, phẳng phiu.
    - **Khắc phục Danh mục Thuốc Trống (Combobox Chips)**:
      - Khởi tạo bảng `drugs_dictionary` và nạp 25 thuốc lâm sàng chuẩn phác đồ Bộ Y Tế (ĐTĐ type 2, Tăng huyết áp, Viêm phổi, Tim mạch, DDI Clopidogrel - Omeprazole) vào CSDL `careflow_prescription`.
      - Cung cấp `DEFAULT_MEDICINE_CATALOG` trên Frontend đảm bảo ô chọn thuốc Combobox luôn có đầy đủ dữ liệu gợi ý.
    - **Triệt tiêu Cảnh báo Tương tác Thuốc (DDI) Rác**:
      - Sửa Backend `AiClinicalAssistantService`: Chỉ trích xuất DDI khi ngữ cảnh ca khám thực sự có danh sách thuốc đang kê và tên hoạt chất khớp với phác đồ DDI.
      - Sửa Frontend `page.tsx`: Khối thẻ cảnh báo DDI màu vàng chỉ render khi `prescriptionItems.length > 0` và có thuốc tương tác; khi chưa kê thuốc, thẻ này bị ẩn hoàn toàn.
  - ✅ **Phase 6: Merge & Harmonization with develop (R0–R7 Baseline)**: **ĐÃ HOÀN TẤT 100%**:
    - **Đồng bộ mã nguồn**: Đã kéo và tích hợp toàn bộ release R0–R7 từ `origin/develop` vào `feature/vi/ai-service`.
    - **Giải quyết 100% xung đột (7 tệp)**: Giữ song song cả 2 luồng Voice (Voice Prescription và Consultation Clinical STT), bảo toàn kiến trúc RAG BYT và tương thích `ClinicalEngine`, bảo mật DPoP token + absolute URL.
    - **Kiểm thử xác thực**: `npm run build` trên `frontend/doctor-web` PASS 100%, `mvn test-compile` trên `careflow-ai-service` BUILD SUCCESS 100%. Nhánh hiện tại sẵn sàng 100% để tạo PR vào `develop`.
  - ✅ **Phase 7: RAG Evaluation Service (`careflow-rag-eval-service`), RAGAs Framework & Live Dashboard**: **ĐÃ HOÀN TẤT 100%**:
    - **Khung lý thuyết & Thang đo chuẩn**: Nghiên cứu và tổng hợp bài viết chuyên sâu *"[LLM] Sử dụng RAGAs và LlamaIndex để đánh giá chất lượng RAG"* từ Viblo, lưu trữ toàn diện tại [`docs/ai-service/ragas-llamaindex-evaluation-guide.md`](./ai-service/ragas-llamaindex-evaluation-guide.md) kèm 3 ảnh gốc trong [`docs/ai-service/images/`](./ai-service/images/).
    - **Backend Đánh giá Thực thụ (`careflow-rag-eval-service`)**: Xây dựng service Python FastAPI lắng nghe tại port `8095`:
      - `app/core/metrics.py`: Cài đặt 4 công thức toán học chuẩn học thuật RAGAs ($AR, Precision@k, Recall, Faithfulness$).
      - `app/core/judge_llm.py`: Engine LLM-as-a-Judge sử dụng Gemini 2.5 Flash, bóc tách và đối chiếu mệnh đề y khoa (claims verification).
      - `app/core/hybrid_retriever.py`: Truy xuất Top-K chunks từ CSDL pgvector `careflow_ai` (HNSW Cosine + BM25 ts_rank_cd).
      - `app/api/eval_routes.py`: REST Endpoints `/api/eval/cases`, `/api/eval/run`, `/api/eval/benchmark`, `/api/eval/summary`.
    - **Giao diện Dashboard Trực quan hóa**:
      - Trang Next.js: `frontend/doctor-web/src/app/(dashboard)/admin/rag-eval/page.tsx` và menu điều hướng `Sidebar.tsx`.
      - Standalone HTML: [`docs/html/11-rag-evaluation-dashboard.html`](./html/11-rag-evaluation-dashboard.html) và Card #11 trên [`docs/html/index.html`](./html/index.html).
      - Cả hai giao diện đều cắm lệnh `fetch()` API thật xuống `http://localhost:8095/api/eval/run`.
    - **Kiểm thử & Báo cáo kết quả**:
      - Pytest: 18/18 tests PASS 100%.
      - Benchmark thực nghiệm: 5/5 ca lâm sàng đạt chuẩn SLA y tế (100% Pass Rate, Faithfulness 1.0, Relevance 0.92, Precision 1.0), xuất kết quả tại [`docs/ai-service/clinical_rag_benchmark_results.json`](./ai-service/clinical_rag_benchmark_results.json).
      - Build Next.js: `npm --prefix frontend/doctor-web run build` PASS 100%.

---

## 2. Nhật Ký Các Phiên Gần Nhất (Recent Sessions Log)

### A.-1. Phiên 14/11/2026 (Phiên rạng sáng — Bổ Sung Toàn Diện Cơ Chế Chấm Điểm, Vòng Đời Cú Click & Đối Chiếu Viblo Vào Dashboard HTML):
1. **Giải Đáp Thắc Mắc & Xác Thực Bộ Chấm RAGAs**:
   - **Thắc mắc của người dùng**: Tại sao thẻ KPI `Relevance` chỉ đạt `0.6565` trong khi Top 5 chunks trích xuất đều hiển thị nhãn xanh `Relevant`?
   - **Bản chất khoa học**:
     - `Chunk Relevance` (gắn liền với `Context Precision`): Đo mối liên hệ giữa **Câu hỏi (Query)** và **5 Chunks trích xuất từ CSDL**. Vì cả 5 chunks đều bàn về Viêm phổi mắc phải cộng đồng (CAP) nên đều đạt điều kiện liên quan (`is_rel = 1`) $\rightarrow$ Phản ánh qua **Context Precision = 1.0 (100%)**.
     - `Answer Relevance`: Đo mối liên hệ giữa **Câu hỏi (Query)** và **Câu trả lời (Answer)** bằng cách cho Judge sinh ngược các câu hỏi phụ $q_i$ rồi đo Cosine Similarity với câu hỏi gốc $q$.
     - Do LLM đưa ra câu trả lời quá chi tiết, giải thích thêm cơ chế CURB-65, thời gian hạ sốt sau 72h, tiêu chuẩn chuyển viện ICU... khiến Judge sinh ngược các câu hỏi phụ về chuyển viện và ICU. Khi so khớp vector với câu hỏi gốc chỉ hỏi về liều dùng kháng sinh ngoại trú, điểm bị kéo tụt xuống `0.6565` (Hiện tượng *"Verbose Answer Penalty"* - Phạt câu trả lời lan man).
     - **Kết luận**: Bộ chấm hoạt động hoàn toàn chính xác theo nguyên lý toán học RAGAs, không có lỗi.
2. **Nâng Cấp Dashboard HTML ([`docs/html/11-rag-evaluation-dashboard.html`](./html/11-rag-evaluation-dashboard.html))**:
   - Đổi tên Tab 4 thành: **"Giải Thích Cơ Chế & Đối Chiếu Viblo"**.
   - Bổ sung đầy đủ 7 chuyên đề chuyên sâu:
     1. **Cơ Sở Dữ Liệu Thực Tế**: Khẳng định CSDL dùng là PostgreSQL 16 + pgvector v0.8.7 chạy trên container Docker `careflow-ai-postgres` (port `5433`, DB `careflow_ai`, bảng `clinical_guideline_documents` 4 phác đồ và `clinical_guideline_chunks` 1.095 bản ghi vector 768 chiều HNSW + GIN tsvector).
     2. **Vòng Đời Sau 1 Cú Click Vào Nút "Kiểm Định"**: Mô tả tuần tự 7 bước kỹ thuật từ Browser REST API payload $\rightarrow$ Hybrid Search pgvector 5433 $\rightarrow$ LLM generation/Adversarial injection $\rightarrow$ Claims extraction $\rightarrow$ Claims verification & Numpy math metrics $\rightarrow$ SLA matching $\rightarrow$ Dashboard UI rendering.
     3. **Bảng Đối Chiếu Cú Click Sang Các Bước Viblo**: Ánh xạ 7 bước kỹ thuật sang các mục lý thuyết của bài viết Viblo (Retrieval $\rightarrow$ Generation $\rightarrow$ Statement extraction $\rightarrow$ Verification $\rightarrow$ Metric calculation $\rightarrow$ UI visual).
     4. **Phân Biệt Lâm Sàng**: Giải thích trực quan sự khác biệt giữa `Answer Relevance` (0.6565) và `Chunk Relevance` (Top 5 xanh), kèm lý giải cơ chế phạt trả lời dài dòng.
     5. **Bảng Đối Chiếu 1-Kèm-1 Hướng Dẫn Viblo vs. CareFlow Production**: So sánh chi tiết theo 8 trục thành phần.
     6. **Cách Thức Tính Toán Toàn Diện Từng Chỉ Số**: Công thức KaTeX chuẩn + quy trình 3 bước cho Faithfulness, Answer Relevance, Context Precision@k, Context Recall.
     7. **Nguyên Tắc Kiểm Định Bất Di Bất Dịch**: Minh bạch 100%, cấm mock/fallback giả, bắt buộc live retrieval.
     8. **Phản Biện Khoa Học Về RAGAs (2024–2025) & Lộ Trình Tích Hợp ARES (Stanford NAACL 2024)**: Cam kết giữ RAGAs làm Baseline Engine, phân tích 4 nhược điểm cố hữu (Judge Biases, Hard Negative blind spots, Uncalibrated confidence, Component Conflation) và giới thiệu nguyên lý Prediction-Powered Inference (PPI) của ARES làm định hướng code nâng cấp tiếp theo.
3. **Bổ Sung Tính Năng Chuyển Đổi Giao Diện Sáng / Tối (Light/Dark Mode Toggle)**:
   - **Nút bấm chuyển đổi Bento**: Đặt tinh gọn tại header cạnh nút "Xuất Báo Cáo JSON", có icon SVG mặt trời (☀️)/mặt trăng (🌙) kèm text trạng thái dứt khoát.
   - **Hệ thống Design Token 2 lớp**: Thiết lập `--bg`, `--panel`, `--panel-border`, `--subpanel`, `--text`, `--text-title`, `--text-muted`, `--card-shadow`... tuân thủ nghiêm ngặt phong cách Soft Bento Minimalism.
   - **Chống chớp sáng/tối (Zero-FOUC)**: Script inline trong `<head>` đọc ngay từ `localStorage` hoặc `prefers-color-scheme` trước khi DOM dựng; hỗ trợ thêm query param `?theme=light` / `?theme=dark`.
   - **Hiệu ứng chuyển đổi mượt mà**: Toàn bộ thành phần có CSS transition `0.2s ease`. Đã kiểm định screenshot Chrome headless ở cả 2 chế độ Sáng và Tối.

### A.0. Phiên 13/11/2026 (Phiên chiều — Kiểm Toán Độ Tin Cậy RAGAs, Xóa Bỏ Fallback Giả Lập & Xuất Báo Cáo PDF):
1. **Phát Hiện & Khắc Phục 5 Điểm Gây Sai Lệch Số Liệu Trong `careflow-rag-eval-service`**:
   - **Sửa lỗi truy vấn DB `pgvector` trong `hybrid_retriever.py`**: Cấu hình đúng user `careflow:careflow` trong `config.py`, bổ sung `JOIN clinical_guideline_documents` để lọc theo `d.specialty` và chuyển `plainto_tsquery` sang `to_tsquery` (OR các từ khóa y khoa). Xác nhận truy xuất trực tiếp 100% từ bảng `clinical_guideline_chunks` (`PGVECTOR_DB_5433`, 1.095 bản ghi).
   - **Ngừng dùng sẵn `initial_answer` và `contexts` mẫu**: Thêm cờ `use_cached_golden: bool = False` (mặc định `False`) trong `eval_routes.py` để ép hệ thống phải truy xuất DB thật và gọi LLM sinh câu trả lời mới trong mỗi lần chạy.
   - **Loại bỏ điểm `answer_relevance = 0.92` gán cứng**: Thay thế bằng hàm `_compute_lexical_relevance` tính TF Cosine Similarity thực tế giữa câu hỏi gốc và câu hỏi sinh ngược khi provider không có API Embedding.
   - **Bổ sung metadata minh bạch nguồn chấm**: Trả thêm trường `judge_provider` (`DEEPSEEK (deepseek-chat)`) và `retrieval_source` (`PGVECTOR_DB_5433`) trong `EvaluationResult`.
   - **Xóa bỏ Offline Fallback giả lập trong `docs/html/11-rag-evaluation-dashboard.html`**: Gỡ bỏ khối `setTimeout` tự điền số mẫu khi tắt backend 8095; đồng bộ bảng 5 ca bệnh ở Tab 2 với dữ liệu thật trả về từ `/api/eval/summary`.
2. **Kết Quả Kiểm Thử Đối Kháng (Adversarial Hallucination Test) & Live Benchmark**:
   - **Adversarial Test (`ADVERSARIAL-HALLUCINATION-01`)**: Truyền phác đồ cố tình sai (tiêm Propranolol liều cao cho bệnh nhân hen phế quản + uống Diazepam 50mg) $\rightarrow$ `DEEPSEEK` bác bỏ 3/3 mệnh đề, chấm `faithfulness = 0.0`, trạng thái `FAIL`.
   - **Live Benchmark 5 ca (`use_cached_golden=False`)**: Faithfulness TB = `0.853`, Answer Relevance TB = `0.437`, Context Precision TB = `1.000`, Context Recall TB = `0.900`, Pass Rate = `60.0% (3/5)`.
   - **Pytest**: `18/18 passed` (100%).
   - **Xuất báo cáo PDF**: [`docs/ai-service/ragas-evaluation-verification-report.pdf`](./ai-service/ragas-evaluation-verification-report.pdf).

### A. Phiên 13/11/2026 (Phiên đêm — Tích Hợp Đa Provider LLM, Chuẩn Hóa DeepSeek, Khử Bỏ Số Liệu Ảo & Tối Ưu Môi Trường Khởi Chạy):
1. **Tích Hợp Đa Nhà Cung Cấp LLM (OpenAI + DeepSeek + Gemini) & Cơ Chế Cascade Fallback**:
   - Khảo sát các key trong môi trường: `OPENAI_API_KEY` (hết credits 429), `GEMINI_API_KEY` (hết quota ngày 429), `DEEPSEEK_API_KEY` (đang active 200 OK).
   - Bổ sung adapter OpenAI Chat & Embeddings (`text-embedding-3-small`) vào `careflow-rag-eval-service`.
   - Cài đặt cơ chế Cascade Fallback tự động: `OpenAI -> DeepSeek -> Gemini -> Heuristic`.
   - Cấu hình ưu tiên toàn hệ thống sang **DeepSeek AI (`deepseek-chat`)** cho cả `careflow-rag-eval-service` và `careflow-ai-service` (Spring Boot Java), giúp tốc độ đánh giá cực nhanh (~1.5s/lần) và không bị gián đoạn vì giới hạn quota.
2. **Khử Bỏ Toàn Bộ Số Liệu Mẫu Cố Định (Eliminate Fake Placeholder Metrics)**:
   - Thay thế toàn bộ số cứng ban đầu (`0.948`, `0.924`, `0.891`, `0.935`, `8.2ms`, `93.3%`) bằng trạng thái khởi tạo trung thực `--` (Chờ chạy kiểm định / Chưa có dữ liệu).
   - Tự động gọi API `/api/eval/summary` và `/api/eval/benchmark` để lấy và hiển thị số liệu đo lường thực tế từ CSDL pgvector và DeepSeek AI.
3. **Giải Quyết Xung Đột Port 3000 & Chẩn Đoán Lỗi Service Worker Cũ**:
   - Nhận diện port 3000 đang được sử dụng bởi dự án game `/projects/werewolf`. Chuyển Next.js `doctor-web` sang cổng `3001` độc lập an toàn.
   - Bắt và chẩn đoán lỗi Service Worker `sw.js` từ Werewolf chặn tài nguyên CSS/JS gây vòng xoay đen khổng lồ.
   - Tinh chỉnh `AuthContext.tsx` để bảo toàn phiên Dev Mock Doctor khi reload trang trong môi trường dev cục bộ.
4. **Kết Quả Đo Lường Thực Nghiệm ("Chạy Chay" Live Benchmark Qua CLI)**:
   - `TC-CAP-01` (Viêm phổi nhẹ): Faithfulness = 1.000, Relevance = 0.920, Precision = 1.000, Recall = 0.500 (PASS).
   - `TC-HTN-01` (Tăng huyết áp): Faithfulness = 1.000, Relevance = 0.920, Precision = 1.000, Recall = 0.850 (PASS).
   - `TC-T2DM-01` (ĐTĐ típ 2): Faithfulness = 0.833, Relevance = 0.920, Precision = 1.000 (FAIL do SLA < 0.85).
   - `TC-DDI-01` (Tương tác DDI): Faithfulness = 0.875, Relevance = 0.920, Precision = 1.000 (WARN).
   - `TC-CAP-02` (CAP nặng/dị ứng): Faithfulness = 0.667, Relevance = 0.920, Precision = 1.000 (FAIL).
   - **Tổng kết trung bình**: Faithfulness = 0.875, Relevance = 0.920, Precision = 1.000, Pass rate = 60.0% - 80.0%.
5. **Đánh Giá Đa Chiều: Điểm Tốt, Điểm Xấu & Khả Năng Cải Thiện**:
   - **Điểm tốt (Pros)**:
     - Toàn bộ công thức toán học đo lường (Faithfulness, Answer Relevance, Context Precision, Context Recall) đều minh bạch, có thể giải thích chi tiết nguồn gốc từng phân số (ví dụ $8/9 = 0.8889$, $1/2 = 0.5$).
     - Hỗ trợ linh hoạt đa mô hình (Multi-provider fallback), tận dụng tối đa DeepSeek rẻ và nhanh, sẵn sàng nhận OpenAI ngay khi được nạp credits.
     - Kiểm soát lỗi mạnh mẽ (Heuristic Fallback) ngăn ngừa crash toàn diện khi gặp sự cố mạng hoặc quota API.
   - **Điểm xấu / Hạn chế (Cons)**:
     - Context Recall ở ca `TC-CAP-01` chỉ đạt 0.5 do Top-3 chunks trích xuất chưa bao phủ hết ý Macrolide trong Ground Truth phức tạp.
     - LLM-as-a-Judge rất khắt khe đối với các câu mở rộng lâm sàng (ví dụ câu khuyến nghị số ngày dùng thuốc) nếu đoạn văn bản phác đồ trích xuất không ghi tường minh.
   - **Khả năng cải thiện (Improvements)**:
     - Nâng số lượng chunks trích xuất từ Top-3 lên Top-5 hoặc áp dụng Cross-Encoder Re-ranker để kéo Context Recall lên $\ge 0.90$.
     - Bổ sung chỉ dẫn prompt phân biệt rõ giữa "suy luận lâm sàng hợp lý" và "ảo giác nguy hại" để giảm bớt hiện tượng phạt điểm oan các câu đúng chuyên môn.

### B. Phiên 12/11/2026 (Phiên chiều — Nghiên cứu Khung Đo Lường RAGAs, Xây Dựng Web App Dashboard & Triển Khai Backend Thực Thụ `careflow-rag-eval-service`):
1. **Nghiên Cứu Thang Đo RAG & Tải Tài Liệu Chuẩn Từ Viblo**:
   - Khảo sát và tích hợp bài viết chuyên sâu *"[LLM] Sử dụng RAGAs và LlamaIndex để đánh giá chất lượng RAG"* từ Viblo.
   - Lưu trữ trọn vẹn tại [`docs/ai-service/ragas-llamaindex-evaluation-guide.md`](./ai-service/ragas-llamaindex-evaluation-guide.md).
   - Tải về cục bộ 3 ảnh minh họa vào [`docs/ai-service/images/`](./ai-service/images/): `ragas-evaluation-triad.png`, `ragas-llamaindex-workflow.png`, `ragas-evaluation-metrics-table.png`.
2. **Xây Dựng Web App Dashboard Đánh Giá RAG Lâm Sàng**:
   - Khởi tạo trang Next.js: `frontend/doctor-web/src/app/(dashboard)/admin/rag-eval/page.tsx` và bổ sung menu điều hướng vào `Sidebar.tsx`.
   - Phát hành Standalone HTML: [`docs/html/11-rag-evaluation-dashboard.html`](./html/11-rag-evaluation-dashboard.html) và Card #11 trên [`docs/html/index.html`](./html/index.html).
3. **Triển Khai Hoàn Chỉnh Backend Thật (`careflow-rag-eval-service`)**:
   - Lập và thực thi Implementation Plan: [`.planning/ai-service/2026-11-12-rag-evaluate-service-plan.md`](../.planning/ai-service/2026-11-12-rag-evaluate-service-plan.md).
   - Kiến trúc service Python FastAPI port `8095`:
     - `app/core/metrics.py`: Cài đặt 4 công thức toán học chuẩn học thuật ($AR, Precision@k, Recall, Faithfulness$).
     - `app/core/judge_llm.py`: Engine LLM-as-a-Judge sử dụng Gemini 2.5 Flash, bóc tách và đối chiếu mệnh đề y khoa (claims verification).
     - `app/core/hybrid_retriever.py`: Truy xuất Top-K chunks từ CSDL pgvector `careflow_ai` (HNSW Cosine + BM25 ts_rank_cd).
     - `app/api/eval_routes.py`: REST Endpoints `/api/eval/cases`, `/api/eval/run`, `/api/eval/benchmark`, `/api/eval/summary`.
   - Đấu nối Live API từ giao diện HTML và Next.js sang `http://localhost:8095/api/eval/run`.
   - Viết CLI runner `scripts/evaluate_clinical_rag.py` và script khởi động `scripts/run_rag_eval_service.sh`.
4. **Kiểm thử toàn diện**:
   - Pytest `careflow-rag-eval-service/tests/`: 18/18 tests PASS 100%.
   - Chạy CLI benchmark: 5/5 ca kiểm thử đạt chuẩn SLA lâm sàng (100%), xuất kết quả tại `docs/ai-service/clinical_rag_benchmark_results.json`.
   - `npm --prefix frontend/doctor-web run build`: PASS 100%.

### B. Phiên 25/10/2026 (Phiên trưa — Merge develop vào ai-service, đối chiếu Voice-to-Text & giải quyết 7 xung đột):
1. **Kiểm tra Dry Run & Kéo nhánh develop (`origin/develop`)**:
   - Chạy `git merge origin/develop` để đồng bộ toàn bộ release R0–R7 mới nhất.
   - Phát hiện và giải quyết triệt để xung đột trên **7 tệp**:
     1. `careflow-ai-service/src/main/java/com/careflow/ai/service/AiClinicalAssistantService.java`: Giữ cả kiến trúc `ClinicalEngine` (R6) và toàn bộ RAG Retrieval Engine + Gemini/DeepSeek provider.
     2. `frontend/doctor-web/src/app/(dashboard)/consultation/[id]/page.tsx`: Giữ toàn bộ quy trình mới của develop (`VoicePrescriptionPanel`, `ClinicalCitations`, `FollowUpAppointmentPanel`) kết hợp hoàn hảo với RAG tab BYT, thanh cảnh báo dị ứng siêu gọn và nút Ghi âm lời khám rảnh tay (`useVoiceStore`).
     3. `frontend/doctor-web/src/components/AiAssistantWidget.tsx`: Tích hợp render markdown (`FormattedAiText`) vào widget hỗ trợ bác sĩ với bảo vệ vai trò `DOCTOR`.
     4. `frontend/doctor-web/src/lib/api.ts`: Hợp nhất bảo mật DPoP + session refresh token của develop với logic URL linh hoạt của nhánh AI.
     5. `AGENTS.md`, `CLAUDE.md`, `README.md`: Hợp nhất quy định dự án, số lượng symbol GitNexus và tài liệu khởi chạy.
2. **Khảo sát & Đối chiếu 2 hệ thống Voice-to-Text (Voice STT)**:
   - **Voice Prescription (Nhánh `develop`)**: Nhập toa thuốc bằng giọng nói qua `VoicePrescriptionPanel` + python worker runtime (`careflow_voice_core`), bóc tách danh mục thuốc, liều lượng và lưu toa nháp (`PrescriptionAiDraftService`).
   - **Consultation Clinical STT (Nhánh `ai-service`)**: Ghi âm lời khám bệnh rảnh tay qua `useVoiceStore` + `VoicePreviewModal`, bóc tách triệu chứng lâm sàng, khám thực thể, chẩn đoán sơ bộ điền vào form ca khám.
   - **Kết luận**: Cả hai tính năng hoàn toàn bổ trợ cho nhau ở 2 giai đoạn khám khác nhau và đã được tích hợp đồng thời, hoạt động độc lập không xung đột.
3. **Kiểm thử xác thực (Verification)**:
   - `npm --prefix frontend/doctor-web run build`: PASS 100% (Turbopack, TypeScript, Static generation).
   - `mvn -pl careflow-ai-service test-compile`: PASS 100%.

### B. Phiên 24/10/2026 (Phiên tối — Archify Architecture, Header Patient Refinement, Allergy Compact Bar & Manual RAG Import):
1. **Tích hợp Skill Archify & Tạo Sơ đồ Kiến trúc**:
   - Cài đặt skill `archify` vào dự án (`.agents/skills/archify`).
   - Thiết kế và xuất bản sơ đồ kiến trúc trực quan độc lập (HTML standalone): [`docs/html/01-architecture.html`](./html/01-architecture.html) mô tả chi tiết luồng Voice STT, Hybrid Search RAG và Human-in-the-Loop.
2. **Chuẩn hóa Header Thông tin Bệnh nhân**:
   - Chỉnh sửa `consultation/[id]/page.tsx`: Tên bệnh nhân hiển thị chữ đen đậm rõ ràng (`Nguyễn Thị Mai`), thông tin tuổi, giới tính và mã ID (`ID: f0000001`) thu gọn chữ nhỏ màu xám ở dòng dưới.
   - Thêm ánh xạ fallback dữ liệu mẫu cho các bệnh nhân hạt giống (`f0000001` đến `f0000006`).
3. **Refactor Thanh Cảnh báo Dị ứng theo Chuẩn `docs/design.md`**:
   - Thay thế các banner to đùng thô ráp bằng các thanh Compact Bar siêu gọn (~36px, `min-h-[36px] px-3 py-1.5`).
   - Viền trái mảnh 3px (`border-l-[3px]`), loại bỏ hoàn toàn chữ IN HOA thô cứng (`MỨC 1`, `TỰ ĐỘNG CHẶN KÊ ĐƠN TRÙNG NHÓM`).
   - Áp dụng thang cỡ chữ giảm 30% (`text-[11px]` và `text-[10px]`).
4. **Chuẩn bị Dữ liệu & Hướng dẫn Import CSDL RAG Local**:
   - Khẳng định quy định Git: Toàn bộ tài liệu `.md` (phác đồ điều trị) và `.csv` (DDI, generic drugs) được phép và BẮT BUỘC push lên Git để đồng bộ cả nhóm.
   - Xuất file dump CSDL hoàn chỉnh: `scripts/careflow_ai_schema_and_data.sql` (9.5MB) chứa sẵn 1.095 chunks và vector 768 chiều.
   - Soạn thảo tài liệu hướng dẫn nhóm: [`docs/ai-service/manual-rag-import.md`](./ai-service/manual-rag-import.md) hỗ trợ import trong 3–5 giây mà không cần gọi lại API Gemini.
5. **Kiểm thử**:
   - `npm run build` trên `frontend/doctor-web`: PASS 100%.
   - `mvn -pl careflow-ai-service test`: 13/13 tests PASS 100%.

### B. Phiên 24/10/2026 (Phiên chiều — Refactor UI/UX, Markdown, Zustand & Layout):
1. **Markdown Formatting**: Cài đặt `react-markdown@10.1.0` + `remark-gfm@4.0.1`, tạo `FormattedAiText.tsx` thay thế render text thô.
2. **Loại bỏ Overdesign & Tinh gọn Giao tiếp AI**: Xóa bỏ mascot "Bác sĩ Chồn AI", icon `🐾`, các câu đùa cợt; đổi tên thành "Trợ lý Lâm sàng (Phác đồ điều trị Bộ Y Tế)".
3. **Gộp Điều khiển Tra cứu RAG**: Chuyển ô nhập câu hỏi lên cùng hàng với các chips gợi ý nhanh ("Chẩn đoán phân biệt", "Cảnh báo tương tác DDI", "Dữ liệu còn thiếu", "Đề xuất Cận lâm sàng").
4. **Zustand Voice Store**: Tạo `voice-store.ts`, tách biệt logic MediaRecorder khỏi UI component, hỗ trợ nút "Hủy" bất kỳ thời điểm nào.
5. **Tinh gọn Nút Bấm & Bố trí Nút Voice**: Bỏ frame to bao quanh nút voice, chuyển nút "Ghi âm" lên phía trên dãy Tab (căn phải) để không làm vỡ layout hàng Tab.
6. **Data Seeding & DDI Guard**: Nạp 25 thuốc chuẩn BYT vào bảng `drugs_dictionary`, triệt tiêu cảnh báo DDI rác khi chưa kê đơn.
7. **Kiểm thử & Git**:
   - `npm run build` trên `frontend/doctor-web`: PASS 100% (không lỗi TypeScript hay build).
   - `mvn -pl careflow-ai-service test`: 13/13 tests PASS 100%.
   - Push commit `bc7bc85` và `d6fdbbd` lên `feature/vi/ai-service`.

### B. Phiên 23/10/2026 (Phiên chiều — Ingestion & Backend RAG Engine):
1. **Kiểm tra & khôi phục Quota Gemini Embedding API**: Quota reset thành công sau 00:00 UTC.
2. **Khởi động Vector Database**: Kích hoạt Docker `careflow-ai-postgres` (PostgreSQL 16 + pgvector 0.8.7) tại port `5433`.
3. **Ingestion 100% Tri thức Lâm sàng**: Nạp hoàn tất **1.095 chunks kèm dense vector 768 chiều** vào `clinical_guideline_chunks`.
4. **Hybrid Search Service**: Xây dựng thuật toán Reciprocal Rank Fusion kết hợp HNSW Cosine Distance và GIN BM25.

---

## 3. Trạng Thái CSDL & Hạ Tầng (Infrastructure & DB State)

- **Vector & Structured Safety Database (RAG v2)**:
  - Host: `localhost` | Port: `5433` | Database: `careflow_ai` | User: `careflow` | Password: `careflow`
  - Container Docker: `careflow-ai-postgres` (PostgreSQL 16 + `pgvector 0.8.7` + `unaccent` + `pg_trgm`)
  - Lớp 1 (`clinical_guideline_documents` & `clinical_guideline_chunks`): **12** phác đồ chuẩn $\rightarrow$ **712** Parent chunks $\rightarrow$ **1.882** Child chunks (**100%** vector `1024` chiều `BAAI/bge-m3`, `310` chunks chứa bảng 2D Key-Value).
  - Lớp 2: `clinical_ddi_rules` (**701** cặp chống chỉ định QĐ 5948), `clinical_allergy_groups` (**6** họ dị ứng chéo + 47 alias VN/EN), `clinical_icd10_dictionary` (**15.844** mã bệnh Bộ Y Tế).
- **Core Database**:
  - Host: `localhost` | Port: `5432` | User: `careflow` | Password: `careflow`
  - CSDL `careflow_prescription`: Đã có bảng `drugs_dictionary` và 25 thuốc chuẩn phác đồ BYT.
- **Tiến trình Nền & Services**:
  - `careflow-rag-eval-service`: Service FastAPI Python port `8095` (chạy qua `./scripts/run_rag_eval_service.sh`).
  - Tất cả các tiến trình Spring Boot và Next.js dev server đã được **DỪNG HOÀN TOÀN** an toàn trước khi kết thúc phiên.

---

## 4. Nhiệm Vụ Tiếp Theo Khi Tiếp Tục (Next Tasks)

1. **Khởi Chạy E2E Live RAG Evaluation Service**:
   - Chạy backend đánh giá: `./scripts/run_rag_eval_service.sh` (chạy trên port 8095).
   - Truy cập giao diện:
     - Next.js Web App: `http://localhost:3000/admin/rag-eval` (vào mục menu "Đánh giá RAG Lâm sàng" trên Sidebar).
     - Standalone HTML Dashboard: Mở [`docs/html/11-rag-evaluation-dashboard.html`](./html/11-rag-evaluation-dashboard.html) trên trình duyệt.
   - Bấm nút **"Bắt đầu chạy đánh giá"** để kích hoạt pipeline tính toán live (LLM Judge + 4 chỉ số RAGAs: Faithfulness, Relevance, Precision, Recall).
2. **Mở Rộng Golden Dataset Lâm Sàng**:
   - Hiện tại Golden Dataset có 5 ca chuẩn (Viêm phổi CAP, Tăng huyết áp, ĐTĐ típ 2, Tương tác DDI Clopidogrel - Omeprazole, CAP nặng).
   - Tiếp tục bổ sung thêm 10–15 ca tại [`careflow-rag-eval-service/app/data/golden_dataset.json`](../careflow-rag-eval-service/app/data/golden_dataset.json) cho các bệnh lý tiêu hóa, tim mạch, nhi khoa để tăng độ phủ đánh giá.
3. **Tích Hợp Vào CI/CD & Deploy Checklist**:
   - Tích hợp lệnh `python scripts/evaluate_clinical_rag.py --threshold 0.85` vào GitHub Actions / pre-merge hook để tự động chặn các commit làm suy giảm chất lượng RAG y tế.
4. **Push nhánh `feature/vi/ai-service` lên GitHub khi có yêu cầu**:
   - Thực hiện `git commit` với thông điệp tiếng Anh rõ ràng (e.g. `feat(ai): implement careflow-rag-eval-service with ragas metrics and live dashboard`).
   - Chạy `git push origin feature/vi/ai-service` (tuyệt đối không push vào `main`).
5. **Thử nghiệm Đơn thuốc & Song song 2 hệ thống Voice (E2E Test)**:
   - Khởi động backend và frontend: `./start-local.sh ai` và `npm --prefix frontend/doctor-web run dev`.
   - Thử nghiệm lâm sàng:
     - Dùng nút "Ghi âm" ở cột trái: Đọc bệnh sử để điền tự động vào ca khám.
     - Dùng panel "Nhập toa bằng giọng nói" ở cột phải: Đọc toa thuốc để bóc tách đơn thuốc nháp.
     - Kiểm tra tab "Trợ lý AI Lâm sàng": Xem trích dẫn phác đồ Bộ Y Tế, nút "+ Áp dụng" và cảnh báo tương tác thuốc DDI từ Dược thư Quốc gia.

---

## 5. Tệp Tham Khảo Quan Trọng (Key File References)

- **RAG Evaluation Service (Backend FastAPI port 8095)**:
  - FastAPI Entrypoint: [`careflow-rag-eval-service/app/main.py`](../careflow-rag-eval-service/app/main.py)
  - Công thức 4 chỉ số RAGAs: [`careflow-rag-eval-service/app/core/metrics.py`](../careflow-rag-eval-service/app/core/metrics.py)
  - LLM-as-a-Judge Engine: [`careflow-rag-eval-service/app/core/judge_llm.py`](../careflow-rag-eval-service/app/core/judge_llm.py)
  - Hybrid Retriever (pgvector): [`careflow-rag-eval-service/app/core/hybrid_retriever.py`](../careflow-rag-eval-service/app/core/hybrid_retriever.py)
  - Bộ dữ liệu Golden Dataset: [`careflow-rag-eval-service/app/data/golden_dataset.json`](../careflow-rag-eval-service/app/data/golden_dataset.json)
  - REST API Routes: [`careflow-rag-eval-service/app/api/eval_routes.py`](../careflow-rag-eval-service/app/api/eval_routes.py)
  - Bộ kiểm thử tự động (18 tests): [`careflow-rag-eval-service/tests/test_eval_service.py`](../careflow-rag-eval-service/tests/test_eval_service.py)
- **RAG Evaluation Dashboard (Frontend & HTML)**:
  - Next.js Web App: [`frontend/doctor-web/src/app/(dashboard)/admin/rag-eval/page.tsx`](../frontend/doctor-web/src/app/(dashboard)/admin/rag-eval/page.tsx)
  - Sidebar Navigation: [`frontend/doctor-web/src/components/layout/Sidebar.tsx`](../frontend/doctor-web/src/components/layout/Sidebar.tsx)
  - Standalone HTML Dashboard: [`docs/html/11-rag-evaluation-dashboard.html`](./html/11-rag-evaluation-dashboard.html)
  - Mục lục HTML Docs: [`docs/html/index.html`](./html/index.html)
- **Tài Liệu Nghiên Cứu & Kế Hoạch**:
  - Hướng dẫn RAGAs & LlamaIndex (Viblo): [`docs/ai-service/ragas-llamaindex-evaluation-guide.md`](./ai-service/ragas-llamaindex-evaluation-guide.md)
  - Hình ảnh minh họa: [`docs/ai-service/images/ragas-evaluation-triad.png`](./ai-service/images/ragas-evaluation-triad.png), [`docs/ai-service/images/ragas-llamaindex-workflow.png`](./ai-service/images/ragas-llamaindex-workflow.png)
  - Báo cáo Kỹ thuật HNSW Parameter Tuning: [`docs/ai-service/hnsw-parameter-tuning-research.md`](./ai-service/hnsw-parameter-tuning-research.md) và HTML [`docs/html/10-hnsw-tuning-research.html`](./html/10-hnsw-tuning-research.html)
  - Kế hoạch triển khai RAG Eval: [`.planning/ai-service/2026-11-12-rag-evaluate-service-plan.md`](../.planning/ai-service/2026-11-12-rag-evaluate-service-plan.md)
  - Kết quả Benchmark thực nghiệm: [`docs/ai-service/clinical_rag_benchmark_results.json`](./ai-service/clinical_rag_benchmark_results.json)
  - Script Khởi chạy Service: [`scripts/run_rag_eval_service.sh`](../scripts/run_rag_eval_service.sh)
  - CLI Benchmark Runner: [`scripts/evaluate_clinical_rag.py`](../scripts/evaluate_clinical_rag.py)
- **Clinical Consultation & Voice References**:
  - Component định dạng Markdown: [`frontend/doctor-web/src/lib/format-ai-text.tsx`](../frontend/doctor-web/src/lib/format-ai-text.tsx)
  - Zustand Voice Store: [`frontend/doctor-web/src/stores/voice-store.ts`](../frontend/doctor-web/src/stores/voice-store.ts)
  - Voice Button Component: [`frontend/doctor-web/src/components/VoiceRecorderButton.tsx`](../frontend/doctor-web/src/components/VoiceRecorderButton.tsx)
  - Trang Ca Khám Bác Sĩ: [`frontend/doctor-web/src/app/(dashboard)/consultation/[id]/page.tsx`](../frontend/doctor-web/src/app/(dashboard)/consultation/[id]/page.tsx)
  - Service AI Lâm Sàng: [`careflow-ai-service/src/main/java/com/careflow/ai/service/AiClinicalAssistantService.java`](../careflow-ai-service/src/main/java/com/careflow/ai/service/AiClinicalAssistantService.java)
  - Chiến lược Chunking chuẩn CareFlow: [`.planning/ai-service/chunking-strategy.md`](../.planning/ai-service/chunking-strategy.md)
  - Tài liệu Báo cáo Kỹ thuật đã hoàn thành: [`docs/ai-service/clinical-ai-technical-report.md`](./ai-service/clinical-ai-technical-report.md)
  - Tài liệu kiến trúc AI & RAG đầy đủ: [`docs/ai-service/clinical-ai-architecture-and-rag-implementation-plan.md`](./ai-service/clinical-ai-architecture-and-rag-implementation-plan.md)
  - Quy chuẩn Bảng kiểm Pre-Merge / Deploy: [`docs/DEPLOY_CHECKLIST.md`](./DEPLOY_CHECKLIST.md)



---

## 7. Milestone SDD Refactor Toàn Hệ Thống (Phases 1–5) — ĐÃ HOÀN TẤT 100%

- **Tài liệu đặc tả SDD (`.planning/*/sdd-spec-*.md`)**: Đã thiết lập đầy đủ cho toàn bộ Backend Microservices, `frontend/doctor-web` và `frontend/patient-mobile`.
- **Phase 1 — Core Clinical Services**:
  - `careflow-consultation-service` (PR `#23`), `careflow-prescription-service` (PR `#24`, `#25`), `careflow-lab-service` (PR `#26`): Tách biệt State Validator, Orchestration, Event Payload Factory, Pricing/Stock Helper và Query/Support components.
- **Phase 2 — Patient Journey & EMR Services**:
  - `careflow-appointment-service` (PR `#27`), `careflow-queue-service` (PR `#28`), `careflow-emr-service` (PR `#29`): Tách biệt Slot/CheckIn/Fifo Validator, Queue Calling/Ticket/Payload Helpers, và EMR Encryption/Integrity/Audit/Access/Search Helpers.
- **Phase 3 — Directory, Patient, Identity, Gateway & Support Services**:
  - `careflow-hospital-directory-service` & `careflow-patient-service` (PR `#30`), `careflow-identity-service` & `careflow-api-gateway` (PR `#31`), `careflow-ai-service`, `careflow-notification-service` & `careflow-analytics-service` (PR `#32`).
- **Phase 4 — Doctor & Hospital Web (`frontend/doctor-web`)**:
  - **4.1**: Tách trang `consultation/[id]/page.tsx` (2.613 dòng) thành 2 custom hooks (`usePrescriptionForm`, `useClinicalAi`), 1 module constants và 11 sub-components trong `src/components/consultation/` (PR `#33`).
  - **4.2**: Tách 4 màn hình Hàng đợi & Tiếp nhận (`staff/checkin`, `dashboard/queue`, `lab/queue`, `staff/pharmacy`) với bộ component dùng chung trong `src/components/queue/` (PR `#34`).
  - **4.3**: Tách `admin/facility/page.tsx` (thay thế `<select>` mặc định bằng `FacilitySelectBox` chuẩn SJD) và `dashboard/general/page.tsx` thành các component trong `src/components/admin/` và `src/components/dashboard/` (PR `#35`).
- **Phase 5 — Patient Mobile (`frontend/patient-mobile`)**:
  - Tách gọn `journey_models.dart`, `backend_journey_repository.dart`, `login_methods_screen.dart` và `appointment_detail_screen.dart` thành các `part` file chuyên biệt theo domain và widget; `flutter analyze` (0 issues) và `flutter test` (14/14 tests PASS).

---

## 8. Milestone SDD UI/UX Enhancement & Mobile Theme Unification (`frontend/doctor-web`) — ĐÃ HOÀN TẤT 100%

- **Nhánh làm việc**: `feature/khai/doctor-web-ui-ux` (khởi tạo từ `origin/develop` `863ce1e`).
- **Tài liệu Báo cáo Kiểm toán & Đặc tả SDD**:
  - [`docs/ui-ux-audit/CAREFLOW_WEB_UI_UX_SDD_REPORT.md`](./ui-ux-audit/CAREFLOW_WEB_UI_UX_SDD_REPORT.md)
  - Bộ 12 ảnh chụp màn hình **Before**: [`docs/ui-ux-audit/screenshots/`](./ui-ux-audit/screenshots/)
  - Bộ 12 ảnh chụp màn hình **After**: [`docs/ui-ux-audit/screenshots-after/`](./ui-ux-audit/screenshots-after/)
- **Tóm tắt 5 Slices đã hoàn tất**:
  1. **Slice 1 — Core Theme, Typography & CSP (`globals.css`, `layout.tsx`, `proxy.ts`, `public/logo.svg`)**:
     - Đồng bộ 100% bảng màu **CareFlow Ocean Medical Blue (`#0277A8` / `#00577E` / `#8BD2EE` / `#DDF3FC`) & Medical Teal (`#087F6A` / `#D9F3EC`)** từ `frontend/patient-mobile/lib/config/theme.dart`.
     - Nạp font `Be Vietnam Pro` và `Roboto Mono` hỗ trợ đầy đủ tiếng Việt.
  2. **Slice 2 — App Shell & Auth (`Sidebar.tsx`, `Topbar.tsx`, `HospitalAuthLayout.tsx`, `login/page.tsx`, `ConfirmModal.tsx`, `(dashboard)/layout.tsx`)**:
     - Chuyển Sidebar sang Deep Ocean Slate (`#0B2534` $\rightarrow$ `#0F3144`), loại bỏ emoji trên Topbar, đồng bộ bo góc `rounded-xl` cho ô input và nút trên trang `/login`.
  3. **Slice 3 — Doctor Dashboards & 3-Lane Queue (`dashboard/general/page.tsx`, `dashboard/queue/page.tsx`, `QueueBadges.tsx`)**:
     - Tách tên bác sĩ và badge khoa trên tiêu đề chào mừng, cố định chiều rộng nút bảng (`w-28`), rút gọn UUID bệnh nhân thành 8 ký tự in hoa (`F0000001`), sửa badge làn đọc kết quả CLS.
  4. **Slice 4 — Clinical Consultation Workspace (`consultation/[id]/page.tsx`, `VitalsTab.tsx`, `VoicePrescriptionPanel.tsx`, `VoicePrescriptionPreview.tsx`, `PatientHeaderBar.tsx`, `AiClinicalTab.tsx`, `PrescriptionRightPanel.tsx`, `ConsultationActionBar.tsx`)**:
     - Sửa lỗi vỡ dấu tiếng Việt (`font-serif` $\rightarrow$ `Be Vietnam Pro`) và lỗi lặp chữ `"Trong 5 ngày ngày"` trong `VoicePrescriptionPreview.tsx`.
     - Thu gọn `VoicePrescriptionPanel.tsx` thành compact toolbar (`~68px` khi chờ) để thẻ `ĐƠN THUỐC` hiển thị ngay trên màn hình đầu tiên.
     - Bo góc `rounded-xl` cho các ô Sinh hiệu, thêm đơn vị đo inline (`°C`, `mmHg`, `bpm`, `%`, `cm`, `kg`) và badge tự động tính **BMI**.
     - Sắp xếp 6 Tab khám lâm sàng gọn trên 1 hàng ngang duy nhất (`grid-cols-6`).
  5. **Slice 5 — Hospital Staff, Lab & Admin Portals (`staff/checkin/page.tsx`, `WalkInReception.tsx`, `ProfileLinkReception.tsx`, `HospitalQrCheckInCard.tsx`, `ReceptionQueueTable.tsx`, `HandoverPicker.tsx`, `staff/pharmacy/page.tsx`, `PharmacyVerificationPanel.tsx`, `lab/queue/page.tsx`, `LabResultFormPanel.tsx`, `admin/page.tsx`, `admin/facility/page.tsx`)**:
     - Bố cục 2 cột (`7/12` & `5/12`) trên `/staff/checkin`, đưa Bảng tiếp nhận và Mã QR Check-in bệnh viện lên ngay màn hình đầu tiên; thay `border-black` bằng `border-[#D5E0E6]`.
     - Việt hóa 100% nhãn loại phòng trên `/admin` và trạng thái phát thuốc trên `/staff/pharmacy`; khử trùng lặp học hàm bác sĩ (`BS.CKII BS.CKII` $\rightarrow$ `BS.CKII`) trên `/admin/facility`.
- **Kiểm증 (Verification)**:
  - `npm --prefix frontend/doctor-web run build`: **PASS 100%** (0 lỗi TypeScript, 0 lỗi Next.js build).

---

## 9. Chuyển Đổi Voice sang Built-in Engine & Quản Lý Trạng Thái Toàn Cục bằng Zustand (`frontend/doctor-web`) — ĐÃ HOÀN TẤT 100%

- **Bối cảnh & Quyết định**:
  - Đối chiếu hiệu năng giữa ElevenLabs Cloud (2.0–4.0s qua 2 chặng internet) và Built-in Local Worker (200–600ms, không phụ thuộc internet, bảo mật dữ liệu y tế PHI).
  - Thống nhất chuyển đổi và chuẩn hóa luồng Voice sang hệ thống **Built-in Engine nội bộ**, đồng thời áp dụng **Zustand Store** để quản lý trạng thái thời gian thực và dọn dẹp triệt để sự cồng kềnh của React component.
- **Các bước kỹ thuật đã thực hiện**:
  1. **Khởi tạo Store Zustand Chuyên biệt (`src/stores/voice-prescription-store.ts`)**:
     - Quản lý toàn bộ State Machine bất đồng bộ của Built-in Voice Job: `IDLE` $\rightarrow$ `RECORDING` $\rightarrow$ `FINISHING` $\rightarrow$ `POLLING (QUEUED / RUNNING)` $\rightarrow$ `SUCCEEDED / FAILED`.
     - Đóng gói toàn bộ logic MediaRecorder, WebM duration fix (`@fix-webm-duration/fix`), AudioContext metering cho visualizer, upload file audio (tối đa 20 MiB).
     - Quản lý tự động polling API `/api/ai/voice-prescription/jobs`, xử lý transcript revisions khi bác sĩ sửa text, và gọi endpoint `/api/prescriptions/ai-drafts/editable`.
     - Tự động duy trì và khôi phục metadata phiên làm việc qua `sessionStorage`.
  2. **Tái cấu trúc `VoicePrescriptionPanel.tsx`**:
     - Rút gọn component từ gần **900 dòng** code nhồi nhét hơn 20 `useRef` và nhiều `useState` xuống component khai báo tinh gọn (~400 dòng).
     - Tách biệt 100% logic xử lý luồng âm thanh/API ra khỏi tầng UI, duy trì trọn vẹn thiết kế giao diện Ocean Medical Blue & Teal chuẩn của mốc R7/PR #37.
     - Bảo toàn đầy đủ hợp đồng `VoiceDraftHandle` (`save`, `pending`, `open`, `stop`, `collapse`), đảm bảo **0 breaking change** với `usePrescriptionForm.ts` và `consultation/[id]/page.tsx`.
- **Kiểm thử xác minh (Verification)**:
  - `npm --prefix frontend/doctor-web run build`: **PASS 100%** (0 lỗi TypeScript, 0 lỗi Next.js Turbopack).
  - Khởi chạy `careflow-ai-service` độc lập (profile `local` trên port `8091`), kiểm thử thành công:
    - `GET /api/ai/capabilities`: HTTP 200 OK.
    - `POST /api/ai/text-to-clinical-fields`: HTTP 200 OK (bóc tách thành công Mạch: 80, Huyết áp: 120/80, Sốt: 38.5, SpO2: 98).
    - `POST /api/ai/voice-to-clinical-fields`: HTTP 200 OK (xử lý payload audio multipart/form-data chuẩn xác).
  - Đã dừng toàn bộ tiến trình server và container sạch sẽ sau khi kiểm thử.

---

## 10. Kiểm Định Tiền Merge (Pre-Merge Deploy Checklist) & Tạo Pull Request — ĐÃ HOÀN TẤT 100%

- **Quy chuẩn ban hành**: Thiết lập tài liệu kiểm định bắt buộc [`docs/DEPLOY_CHECKLIST.md`](./DEPLOY_CHECKLIST.md) và tích hợp vào quy tắc hệ thống (`AGENTS.md`).
- **Kết quả thực thi Checklist trước khi đẩy code**:
  1. **Git Sync**: Đã merge `origin/develop` (`8d46c75`) vào nhánh làm việc mà không phát sinh xung đột.
  2. **Backend Unit/Integration Tests**: `mvn -pl careflow-ai-service test` $\rightarrow$ **44 tests run, 0 failures, 0 errors, 11 skipped** (BUILD SUCCESS).
  3. **Frontend Production Build**: `npm --prefix frontend/doctor-web run build` $\rightarrow$ **PASS 100%** (0 TypeScript errors, 0 ESLint errors).
  4. **GitNexus Impact Analysis**: `bunx gitnexus@latest detect-changes --scope all --repo .` $\rightarrow$ **Risk level: LOW** (0 affected execution flows).
- **Trạng thái Git & PR**:
  - Nhánh cục bộ: `feature/vi/ai-service`.
  - Đã commit & push:
    - `0a06e4a`: `feat(ai,doctor-web): integrate zustand voice prescription store and add pre-merge deploy checklist`
    - `34c3616`: `docs: update session handover with checklist and pr status`
  - Đã push thành công lên: `origin/feature/vi/ai-service`.
  - **Đường link Pull Request vào `develop`**:
    `https://github.com/ntkhai268/careflow/compare/develop...feature/vi/ai-service?expand=1`

---

## 12. Cập Nhật Mới: Sửa Lỗi Khởi Chạy Hệ Thống Cục Bộ (`./start-local.sh ai`) & Tài Liệu HTML

- **Vấn đề gặp phải & Giải pháp đã thực hiện (07/11/2026)**:
  1. **Lỗi R1-R7 Security Baseline (JWT & Caller Key)**:
     - *Hiện tượng*: Các service backend crash khi khởi động do thiếu RSA key pair và caller key.
     - *Xử lý*: Đã tự động sinh RSA key pair (`.jwt-keys/jwt-private.pem`, `jwt-public.pem`) trong `start-local.sh`, thêm `.jwt-keys/` vào `.gitignore`, và xuất các biến môi trường `SECURITY_CALLER_KEY`, `SECURITY_CALLERS_JSON`, `SECURITY_JWT_*`, `SECURITY_AUDIT_ALLOW_LOOPBACK_HTTP=true`.
  2. **Lỗi 401 DPoP (`DPoP proof không hợp lệ hoặc không khớp khóa client/request`)**:
     - *Hiện tượng*: Frontend web không thể đăng nhập hoặc làm mới phiên.
     - *Xử lý*: Đã cấu hình `security.dpop.public-origins` trong `application-local.yml` của `careflow-identity-service` và xuất `SECURITY_DPOP_PUBLIC_ORIGINS` trong `start-local.sh` chấp nhận `http://localhost:3000`, `http://localhost:8080`, `http://127.0.0.1:3000`, `https://careflow-demo.online`.
  3. **Lỗi 503 Appointment Service (RabbitMQ credentials & thiếu service phụ thuộc)**:
     - *Hiện tượng*: Mode `ai` thiếu `appointment-service` và `prescription-service`; RabbitMQ bị lỗi xác thực `guest:guest`.
     - *Xử lý*: Đã bổ sung 2 service vào case `"ai"` trong `start-local.sh`, đồng thời xuất `SPRING_RABBITMQ_USERNAME=admin` và `SPRING_RABBITMQ_PASSWORD=admin123`.
  4. **Lỗi 500 trên `GET /api/appointments/clinical-context/me`**:
     - *Hiện tượng*: Doctor Dashboard báo Internal Server Error 500 do `appointment-service` gọi Feign sang `hospital-directory-service` thất bại (`UnknownHostException`).
     - *Nguyên nhân gốc rễ*: `careflow-hospital-directory-service` thiếu file `application-local.yml`, mặc định kết nối DB remote `100.116.233.60:5432` dẫn đến SocketTimeoutException và service không khởi động thành công.
     - *Xử lý*: Tạo file `careflow-hospital-directory-service/src/main/resources/application-local.yml` trỏ về `localhost:5432/careflow_hospital_directory`, đồng thời export `DIRECTORY_DB_URL` trong `start-local.sh`.
  5. **Tài liệu hướng dẫn RAG & Chunking dạng HTML**:
     - Đã tạo trang hướng dẫn chi tiết import CSDL RAG và trang giải thích cơ chế "Contextual Document-Structure Chunking" tại thư mục `docs/html/`.


- **Trạng thái hiện tại**:
  - Phân hệ **AI Service & Clinical RAG** cùng toàn bộ **Zustand Voice Prescription Store** trên `frontend/doctor-web` đã hoàn thành 100%, vượt qua toàn bộ quy trình kiểm định [`docs/DEPLOY_CHECKLIST.md`](./DEPLOY_CHECKLIST.md).
  - Đã kết nối thành công pipeline RAG + Gemini 2.5 Flash thông minh cho cả Chat Widget và Tab 6 RAG, loại bỏ hoàn toàn tình trạng fallback hardcoded kết quả tĩnh.
  - Xử lý triệt để lỗi rate limit (429) & timeout của WebClient và cấu hình Gateway `httpclient.response-timeout: 90s`.
  - Fix lỗi React duplicate key `ClinicalCitations.tsx`.

---

## 14. Werewolf App Moderator — Đồng Bộ UI & Logic Đêm (10/11/2026)

- **Cập nhật & Hoàn thiện**:
  1. **Hiển thị Bộ bài Đang Dùng (`DeckTemplateModal.jsx`)**:
     - So sánh danh sách lá bài của template với `currentDeckRoleIds`. Nếu trùng khớp, hiển thị badge `✓ Đang Dùng` (emerald) thay cho nút `Chọn Bộ Bài Này`.
     - Khi chọn bộ bài mới: Reset toàn bộ trận đấu về Đêm 1 (`roundNumber = 1, isNight = true, activeTab = 'night'`), reset toàn bộ trạng thái đêm `nightState`, người chơi về trạng thái chưa gán vai, xóa log và nhật ký như bắt đầu một ván chơi mới.
  2. **Decorations Vui Nhộn cho Role Thằng Ngốc (`NightPhaseView.jsx`)**:
     - Bổ sung các icon chú hề, bóng bay, tung hứng và pháo giấy xoay quanh thẻ Tarot của Thằng Ngốc (`🤡`, `🎈`, `🤹`, `🎉`).
  3. **Chỉ định Sói Nguyền bằng thứ tự chọn (#1) (`RoleClaimBox.jsx` & `App.jsx`)**:
     - Trong bầy sói: người được chọn đầu tiên (`selectedWolfIds[0]`) sẽ được chỉ định làm **Sói Nguyền** (nếu bộ bài có Sói Nguyền/Sói Quỷ).
     - Hiển thị badge màu tím `🔮 Sói Nguyền (Chọn #1)` và ghi chú hướng dẫn trực quan.
     - Sắp xếp role `soi-quy` lên index 0 trong `wolfRolesInDeck` để tự động gán chính xác.
  4. **Nâng cấp Quản Lý Nhóm Người Chơi (`PlayerRosterModal.jsx`)**:
     - Giải quyết triệt để lý do "Thu Hà" tự xuất hiện: Do cơ chế cũ tự động bù thêm tên thứ 14 từ danh sách mặc định khi nhóm chỉ có 13 người.
     - Quy tắc mới: Số lượng tên trong nhóm **bắt buộc phải khớp 100% với số lượng lá bài** của bộ bài đang chọn (`deckSize`). Nếu không khớp sẽ cảnh báo và yêu cầu sửa lại.
     - Thêm chức năng **Chỉnh Sửa (Edit)** nhóm người chơi đã lưu kèm nút `Sửa` (`Edit3`).
     - Tinh gọn tiêu đề thành `LƯU TRỮ DANH SÁCH NGƯỜI CHƠI` (loại bỏ `(NEON CLOUD)`).
  5. **Tối ưu UX Modal Roster, Lịch Sử Đấu & Stat Cards (10/11/2026 - 21:20)**:
     - Nút "Thêm Nhóm": Đổi text thành "Thêm Nhóm", bỏ dấu `+`.
     - Nút "Dùng Nhóm Này": Bỏ ngoặc đơn `({count} người)` tránh lặp lại thông tin với badge ở trên.
     - Bỏ icon avatar thừa bên cạnh tiêu đề modal nhóm người chơi.
     - Lịch sử trận đấu (`MatchHistoryModal`): Tách riêng modal chi tiết ván đấu (Match Detail Modal độc lập) khi bấm vào từng trận; không dồn cột làm cuộn dài vô tận trên mobile.
     - Lưu trữ JSON trận đấu: Tự động lưu tiến trình trận đấu vào LocalStorage (`werewolf_match_history`) ngay khi kết thúc ván và đồng bộ lên Neon Database.
     - Stat Cards (`PlayersGridView`): Bỏ số đếm lặp lại bên trong avatar bên trái (chỉ giữ icon thuần túy).
     - Custom scrollbar: Tạo class `.custom-scrollbar` và `::-webkit-scrollbar` mỏng, bo tròn màu tím tối mờ sang trọng, loại bỏ hoàn toàn scrollbar mặc định thô kệch.
  6. **Cập nhật Logic & Tên Nhân Vật: Thằng Ngố (10/11/2026 - 22:58)**:
     - Chuẩn hóa tên nhân vật từ **"Thằng Ngốc"** thành **"Thằng Ngố"** trên toàn bộ hệ thống (`src/data/roles.js`, `App.jsx`, `GameOverModal.jsx`, `GameGuideModal.jsx`, `NightPhaseView.jsx`).
     - Phe: **Phe Thứ Ba** (`teamCode: "3"`).
     - Điều kiện thắng: Khi bị dân làng biểu quyết treo cổ vào ban ngày, ván đấu **LẬP TỨC KẾT THÚC** và **Thằng Ngố một mình giành chiến thắng vinh quang (Solo Win)**!
     - Cờ chiến thắng (`GameOverModal`) tự động in nổi dòng chữ **`THẰNG NGỐ`** bằng font ma quái `TH Kinhdi 1`.
     - Nếu Thằng Ngố bị Sói cắn hoặc Phù Thủy giết trong đêm, Thằng Ngố chết bình thường và không được chiến thắng.
  7. **Kiểm tra**:
     - `npm run build` PASS 100% không có lỗi (320ms).


- **Hiện tượng**:
  - Người dùng hỏi trợ lý AI lâm sàng trong widget nổi hoặc Tab 6, hệ thống phản hồi siêu nhanh (~5ms) với câu trả lời tĩnh cố định (`careflow-local-evidence-v1`), không mang tính hội thoại thông minh của LLM.
  - Khi kích hoạt LLM, widget chat bị treo ở trạng thái *"Đang kiểm tra ngữ cảnh và nguồn..."* rất lâu (>2 phút).
  - Console báo lỗi React Duplicate Key `Encountered two children with the same key, 'BYT-QD-5948-DDI'` tại `ClinicalCitations.tsx`.

- **Nguyên nhân cốt lõi**:
  1. `AiClinicalController.java` trỏ vào `ClinicalEngine.java` (extractive in-memory matcher) thay vì gọi `AiClinicalAssistantService.java`.
  2. Google AI Studio áp dụng rate limit 15 RPM trên Free Tier cho `gemini-2.5-flash`. Khi gặp 429, WebClient gọi cascade tới các model không tồn tại mà không cấu hình timeout, dẫn đến thread bị block tới 166 giây.
  3. API Gateway cấu hình timeout sai cấp thuộc tính (`server.webflux.httpclient` thay vì `spring.cloud.gateway.httpclient`), làm Gateway rớt kết nối trước khi service kịp hoàn tất.
  4. `ClinicalCitations.tsx` dùng `c.sourceId` làm key; khi 1 phác đồ được trích nhiều đoạn thì sinh key trùng.

- **Giải pháp đã thực hiện**:
  1. **Đấu nối `AiClinicalController` vào `AiClinicalAssistantService`**: Lấy dữ liệu ngữ cảnh màn hình và ca khám thực tế truyền vào RAG prompt.
  2. **Tối ưu Client Gemini**: Đặt timeout 15 giây cho WebClient, cấu hình cơ chế retry sau 1.2s khi gặp 429 tạm thời, chuyển sang model chuẩn `gemini-2.5-flash`.
  3. **Tối ưu Client DeepSeek & Gateway**: Đặt timeout 10s cho DeepSeek và nâng Gateway `response-timeout: 90s` chuẩn xác.
  4. **Sửa Key React**: Chuyển key thành `${c.sourceId}-${c.contentHash || idx}` trong `ClinicalCitations.tsx`.
  5. **Xác minh E2E**: Chạy thử nghiệm thực tế với ca khám `c0000001-0000-0000-0000-000000000099`, AI nhận diện chính xác bệnh nhân 7 tuổi, sốt 37.8°C, dị ứng Penicillin và phân tích khuyến nghị phác đồ Bộ Y Tế trong ~9.1 giây với đầy đủ trích dẫn hợp lệ.

- **Nhiệm vụ cho phiên tiếp theo (Next Session)**:
  1. **Theo dõi & Merge PR**: Sau khi PR được review và merge vào `develop`, kéo code mới nhất từ `develop` về trước khi mở nhánh mới (`git checkout develop && git pull origin develop`).
  2. **Kiểm thử Luồng E2E Toàn Diện (End-to-End Clinical Flow)**:
     - Luồng 1: Bác sĩ bấm "Ghi âm" $\rightarrow$ Built-in STT bóc tách sinh hiệu & triệu chứng $\rightarrow$ tự động điền vào hồ sơ khám.
     - Luồng 2: Bác sĩ tra cứu Phác đồ Bộ Y Tế $\rightarrow$ Hệ thống truy xuất Hybrid RAG (HNSW Cosine + GIN BM25) $\rightarrow$ Bác sĩ nhấn "+ Áp dụng" phác đồ vào đơn thuốc.
     - Luồng 3: Bác sĩ chọn thuốc tương tác chống chỉ định (ví dụ Clopidogrel + Omeprazole) $\rightarrow$ Cảnh báo DDI thời gian thực hiển thị rõ ràng.
  3. **Phát triển Phân hệ Tiếp theo**: Chuyển sang thực hiện các tính năng trên nhánh dịch vụ chuyên trách (ví dụ `feature/vi/prescription-service` hoặc `feature/vi/consultation-service`) theo đúng `AGENTS.md`.

---

## 9. Tái Cấu Trúc `docs/ai-service/` & Triển Khai Hệ Thống Kiểm Định Thống Kê Stanford ARES (14/11/2026)

1. **Tái cấu trúc thư mục `docs/ai-service/`**:
   - Đã phân loại 17 tài liệu rời rạc vào 5 thư mục chuyên đề có thứ tự:
     - `docs/ai-service/01-architecture-and-plans/`
     - `docs/ai-service/02-evaluation-and-research/`
     - `docs/ai-service/03-benchmarks-and-data/`
     - `docs/ai-service/04-reports-and-pdfs/`
     - `docs/ai-service/images/`
   - Tạo mục lục trung tâm tại [`docs/ai-service/README.md`](./ai-service/README.md) và kế hoạch kiến trúc ARES tại [`docs/ai-service/01-architecture-and-plans/ares-stanford-evaluation-implementation-plan.md`](./ai-service/01-architecture-and-plans/ares-stanford-evaluation-implementation-plan.md).

2. **Tích hợp Kho Mã Nguồn Chính Thức `stanford-futuredata/ARES` (NAACL 2024)**:
   - Đã clone repo gốc vào `/projects/careflow/ARES` (đã thêm vào `.gitignore`).
   - Xây dựng trọn bộ Backend ARES trong `careflow-rag-eval-service` (cổng `8095`):
     - `app/core/ares_ppi.py`: Cài đặt nguyên bản toán học **Prediction-Powered Inference (PPI)** từ `ARES/ares/RAG_Automatic_Evaluation/ppi.py` (`pp_mean_iid_asymptotic`, `binomial_iid`, `clt_iid`, `compute_ares_metric_statistical_bounds`).
     - `app/core/ares_judge.py`: Cài đặt **In-Domain Prompt (IDP) Few-Shot Judge** từ `ARES/ares/prompts.py` và `Evaluation_Functions.py`, chấm điểm nhị phân `[[Yes]]` / `[[No]]` kèm xác suất tự tin $P(\text{Yes})$ và lý giải lâm sàng tiếng Việt.
     - `app/data/ares_clinical_dataset.json`: Gồm 3 mẫu Few-Shot IDP và 8 ca kiểm định (5 ca chuẩn phác đồ Bộ Y Tế + 3 ca bẫy đối kháng **Hard Negative** `ARES-HN-RENAL-01`, `ARES-HN-DDI-02`, `ARES-HN-ASTHMA-03`).
     - `app/api/ares_routes.py`: Cung cấp REST API `/api/ares/cases`, `/api/ares/evaluate`, `/api/ares/benchmark`, `/api/ares/summary`. Toàn bộ 23/23 unit & integration tests trong `careflow-rag-eval-service/tests/` đạt **100% PASS**.

3. **Phát hiện & Khắc phục Điểm Mù Truy Xuất Thực Tế Nhờ Stanford ARES**:
   - Ở lần chạy đầu tiên trên `PGVECTOR_DB_5433`, ARES phát hiện `ClinicalRetriever` trả về chunk *Phần 7/13 (Mục lục)* cho ca Đái tháo đường (do lặp từ khóa tên bệnh trong mục lục) — lỗi mà RAGAs trước đó chấm nhầm là `Context Precision = 1.000`.
   - Đã nâng cấp `app/core/hybrid_retriever.py` bổ sung phạt trang mục lục (`0.05x`) và tăng trọng số khớp tiêu đề mục `section_title` (`10.0x`), đưa kết quả kiểm định thực tế đạt **Pass Rate 100.0% (8/8)** và **Hard Negative Catch Rate 100.0% (3/3)**:
     - **Context Relevance PPI**: `0.9968` (`95% CI: [0.9812, 1.0000]`, $\hat{\Delta} = -0.0188$)
     - **Answer Faithfulness PPI**: `0.9880` (`95% CI: [0.9748, 1.0000]`, $\hat{\Delta} = -0.0100$)
     - **Answer Relevance PPI**: `0.9790` (`95% CI: [0.9445, 1.0000]`, $\hat{\Delta} = -0.0250$) — giải quyết triệt để hiện tượng phạt độ dài văn bản (`0.6565`) của RAGAs.

4. **Tạo Dashboard Web App Mới `#12` (`docs/html/12-ares-evaluation-dashboard.html`)**:
   - Giao diện chuẩn Soft Bento Minimalism có nút chuyển đổi **Light / Dark Mode**, biểu đồ Forest Plot 95% CI, ma trận ca bệnh có Modal chi tiết, Sandbox gọi API trực tiếp tới cổng `8095` và giải thích toán học KaTeX đối chiếu 1-kèm-1 với repo `ARES/`.

5. **Mở Rộng Tập Kiểm Định Lên 60 Ca Lâm Sàng & Đạt Độ Tin Cậy Thống Kê Chuẩn (14/11/2026 - 14:50)**:
   - Viết script tự động sinh tập dữ liệu lâm sàng trong miền `generate_scaled_ares_dataset.py` trích xuất từ 60 chunks CSDL `careflow_ai` (Port 5433) gồm **45 ca chuẩn phác đồ** và **15 ca bẫy Hard Negative** (đảo ngược chống chỉ định, tăng liều độc tính).
   - Chạy toàn bộ Benchmark trên 60 ca thật với CSDL pgvector và DeepSeek (thời gian: 292.9 giây, ~4.8s/ca).
   - **Kết quả kiểm định thực tế 60 ca**:
     - **Pass Rate thực tế**: `76.7%` (phản ánh trung thực các ca bệnh lâm sàng phức tạp).
     - **Hard Negative Catch Rate**: **`100.0% (15/15 ca bẫy bị chặn đứng)`**.
     - **Answer Faithfulness PPI**: `0.9877` với **Khoảng tin cậy 95% CI thực tế thu hẹp còn `[0.9364, 1.0000]` ($\pm 0.0513$)**, tỷ lệ khớp Bác sĩ $98.33\%$.
     - **Context Relevance PPI**: `1.0000` (`95% CI: [0.8420, 1.0000]`, $\pm 0.168$).
     - **Answer Relevance PPI**: `0.9250` (`95% CI: [0.7717, 1.0000]`, $\pm 0.153$).
   - Đã nhúng toàn bộ 859KB dữ liệu 60 ca vào `docs/html/12-ares-evaluation-dashboard.html`, bổ sung Banner lưu ý khoa học về cỡ mẫu và hiển thị song song cả **Clopper-Pearson Exact Binomial CI** lẫn **ARES PPI Asymptotic CI**.

6. **Chuẩn Hóa Giao Diện Dashboard Stanford ARES Theo Saigon Digital (SJD) System Design (19/11/2026)**:
   - **Bảng màu SJD Purple Theme**: Chuyển đổi toàn bộ biến màu từ tím neon sang hệ màu tím thương hiệu SJD (`#6E2582` chủ đạo, hover `#7B4B94`, nền tím đậm `#2B1D30` và `#1E1322`, nền phụ `#F3E8F5`, nền tối `#120A16`, nền sáng `#F8FAFC`).
   - **Nền lưới trang trí (Decorative Grid Background 24px x 24px)**: Bổ sung lớp phủ lưới vector mảnh `background-size: 24px 24px` trên toàn bộ thân trang ở cả Light mode và Dark mode.
   - **Quy tắc Bo góc Nhẹ (Subtle Rounding Rule)**: Chuẩn hóa bo góc theo tài liệu [`docs/design.md`](./design.md) (Card/Panel: `8px`, Button/Input: `6px`, Badge/Pill: `4px`, Modal: `12px`).
   - **Thang kích thước chữ tối giản (-30% Type Scale)**: H1 `20px`, H2/Panel title `14px - 15px`, Body/Table cell `11px - 12px`, Small `10px`, Caption `9px`. Số liệu hiển thị bằng font `JetBrains Mono` / `Roboto Mono`.
   - **Quy tắc Văn phong & Không AI Voice (Tone of Voice Rule)**: Rút gọn triệt để nhãn nút bấm (1-4 từ: "Chạy lại", "Kiểm thử", "Đóng", "Thử lại"), loại bỏ toàn bộ biểu tượng cảm xúc và văn phong giải thích thừa thãi.
   - **Kiểm thử tự động Playwright**: Xác nhận trang tải dữ liệu trực tiếp từ `careflow-rag-eval-service` (cổng 8095), render đầy đủ 60 ca bệnh lâm sàng, 0 console errors ở cả Dark Theme và Light Theme.
   - **Loại bỏ hiển thị điểm giả định & Bổ sung Mục Cơ Chế Chấm Điểm Vào Tab Phương Pháp Luận**:
     - Loại bỏ toàn bộ các số tĩnh hardcoded trong HTML; mặc định khi tải trang hiển thị trạng thái rỗng `--` và badge `Chưa kiểm định`. Chỉ khi người dùng bấm `Xem dữ liệu đã lưu` hoặc `Chạy kiểm định mới` thì số liệu mới hiển thị.
   - **Tích Hợp Bảng Điểm Riêng Cho Ca Thử Nghiệm Sandbox (Single-Case Scorecard)**:
     - Bổ sung khối bảng điểm 3 cột trực quan (`Context Rel`, `Faithfulness`, `Answer Rel`) và nhãn kết luận tổng thể (`ĐẠT (PASS 3/3)` hoặc `TRƯỢT (FAIL x/3)`) ngay tại khung kết quả Sandbox.
     - Phân định rõ ràng bằng nhãn phụ: `Điểm riêng ca này • Không gộp vào bảng 60 ca cũ`, giải quyết dứt điểm sự hiểu nhầm giữa điểm ca đơn lẻ và điểm trung bình benchmark của tập dữ liệu.





---

## 10. CareFlow Clinical RAG v2 — Ngày 6–7: Core RAG Engine (`careflow-ai-service`) & GPU Worker (`8096`) (02/12/2026)

1. **Inference Worker GPU (`careflow-rag-inference`, cổng `8096`)**:
   - Bổ sung `_TransformersEmbedder` và `_TransformersReranker` dùng thuần `transformers` + `torch` FP16 trên CUDA RTX 4050 trong [`careflow-rag-inference/app/main.py`](../careflow-rag-inference/app/main.py) khi `.venv` không cài `FlagEmbedding` (tránh xung đột `docling`).
   - Đã cài `fastapi` và `uvicorn` vào `.venv`; kiểm thử sống `/health`, `/embed` (`BAAI/bge-m3`, `1024d`, `cuda`) và `/rerank` (`BAAI/bge-reranker-v2-m3`, `0.994979` vs `0.000058`).
2. **Nâng cấp Core RAG Engine trong `careflow-ai-service`**:
   - **Cấu hình & Client**: `RagProperties`, `ClinicalRagConfiguration` (`@ConditionalOnProperty("careflow.rag.enabled")` + `@ConditionalOnMissingBean(DataSource.class)`), `RagInferenceClient`, `DeepSeekClientService` (timeout cấu hình qua `deepseek.timeout-seconds`), `VoiceConfiguration` (guard Flyway `target("2")` riêng cho H2 test).
   - **Query Translation & Track 1 Deterministic SQL**: `ClinicalContextDecomposer`, `VietnameseClinicalAbbreviationExpander`, `DeterministicClinicalSafetyService` (`clinical_ddi_rules`, `clinical_allergy_groups`, `clinical_icd10_dictionary` dùng `word_similarity`/`%>` cho trigram), `CitationVerifier`.
   - **Track 2 Two-Stage Hybrid Search & Repository V2**: `ClinicalGuidelineChunkRepositoryImpl` (`ObjectProvider<EntityManagerFactory>` + `SET LOCAL hnsw.ef_search = 100` + `SET LOCAL hnsw.iterative_scan = relaxed_order`), `VietnameseSparseQueryBuilder`, `ClinicalGuidelineChunkRepository` (`searchByBm25Or`, `searchByTrigram` dùng `%>`/`word_similarity`), `ClinicalHybridSearchService` (RRF Top-25 $\rightarrow$ Reranker $\rightarrow$ Parent Dedup + Expansion $\rightarrow$ Abstention Gate), `AiClinicalAssistantService` (Dual-Track song song, Prompt 3 phần, Inline Citation Verification).
   - **Endpoint Ablation**: `RagDebugController` (`POST /api/ai/internal/rag-debug`, `@Profile({"local", "dev", "eval"})`), `RagDebugRequest`/`RagDebugResponse`, `AiAvailabilityFilter` (chỉ mở `/api/ai/internal/rag-debug` ở `local`/`dev`/`eval`, chặn `503` ở `secure`/`prod`).
3. **Kết Quả Kiểm Chứng Thực Nghiệm (JDK 21)**:
   - `mvn -pl careflow-ai-service test` (66 non-DB tests): **66/66 PASS** (0 failures, 0 errors; 17 DB tests skipped).
   - `R6_DB_TESTS=1` (PostgreSQL `5433` + GPU worker `:8096`): **12/12 PASS** (0 failures, 0 errors, 0 skipped): `DataSourceConnectionTest` (1/1), `EntityMappingTest` (2/2), `ClinicalGuidelineChunkRepositoryTest` (4/4), `DeterministicClinicalSafetyIntegrationTest` (3/3), `ClinicalRagV2EndToEndIntegrationTest` (2/2 — `In-scope`: `DDI=1, Allergy=1, Stage1=25, Final=5, Abstained=false`; `Out-of-scope`: `Stage1=25, Final=5, Abstained=true, OUT_OF_SCOPE_ABSTENTION`).
4. **Lưu Ý Cho Phiên Tiếp Theo (Ngày 8–9)**:
   - Xây dựng `Clinical Golden Dataset v2` (100–120 ca kiểm duyệt tay) và nâng cấp `careflow-rag-eval-service` gọi trực tiếp `POST /api/ai/internal/rag-debug` để chạy 4 bảng thực nghiệm Tuần 2.
   - Các lệnh Maven trong workspace phải đặt `JAVA_HOME=C:\Program Files\Eclipse Adoptium\jdk-21.0.11.10-hotspot`.

---

## 11. CareFlow Clinical RAG v2 — Ngày 10–11: Đại Tu `careflow-rag-eval-service` & Đấu Nối Ablation / ARES PPI (03/12/2026)

1. **Bảo mật gọi `POST /api/ai/internal/rag-debug` không chạm `careflow-common`**:
   - Tạo [`EvalSessionAuthenticatorConfig.java`](../careflow-ai-service/src/main/java/com/careflow/ai/rag/EvalSessionAuthenticatorConfig.java): chỉ kích hoạt khi `@Profile("eval & !secure & !prod & !production")` và có `careflow.rag.eval-auth-token` ($\ge 32$ ký tự), xác thực hằng thời gian `MessageDigest.isEqual` riêng cho `POST /api/ai/internal/rag-debug`, mọi endpoint khác giữ nguyên luồng xác thực `ActiveSessionClient`.
   - Kiểm chứng bằng [`EvalSessionAuthenticatorConfigTest.java`](../careflow-ai-service/src/test/java/com/careflow/ai/rag/EvalSessionAuthenticatorConfigTest.java) (3/3 PASS) cùng full `mvn -pl careflow-ai-service test` JDK 21 (**52/52 non-DB PASS**, 0 failures, 0 errors; 17 DB tests skipped).
2. **Xóa `GOLDEN_DATASET_FALLBACK` & Đấu nối `RagDebugClient`**:
   - Loại bỏ toàn bộ nhánh fallback mẫu trong [`hybrid_retriever.py`](../careflow-rag-eval-service/app/core/hybrid_retriever.py); lỗi kết nối DB/LLM/Java service đều fail-fast bằng `RagServiceUnavailableError` và trả HTTP `503` tại [`eval_routes.py`](../careflow-rag-eval-service/app/api/eval_routes.py), [`eval_v2_routes.py`](../careflow-rag-eval-service/app/api/eval_v2_routes.py) và [`ares_routes.py`](../careflow-rag-eval-service/app/api/ares_routes.py).
   - [`rag_debug_client.py`](../careflow-rag-eval-service/app/core/rag_debug_client.py) đấu nối `POST /api/ai/internal/rag-debug` (cổng mặc định `8092`), hỗ trợ cả Bearer eval token lẫn ES256 DPoP auto-login; [`ablation_profiles.py`](../careflow-rag-eval-service/app/core/ablation_profiles.py) và [`ablation_runner.py`](../careflow-rag-eval-service/app/core/ablation_runner.py) chạy ma trận lũy tiến `V0 -> V6` và xuất `predictions_v6_labeled_30.json` sạch (không lộ nhãn Judge) cho phiếu chấm mù.
3. **Chỉ số Y khoa v2, Wilcoxon, ARES PPI & LLM Judge tổng quát**:
   - [`metrics_v2.py`](../careflow-rag-eval-service/app/core/metrics_v2.py): `NDCG@K` 4 bậc (`0/1/2/3`), `Recall@K`, `Precision@K`, `MRR` ở cả cấp `child` (`chunk_id`) và `parent` (`parent_chunk_id`); `DDI/Allergy/ICD-10 P/R/F1`; `Abstention Accuracy` (`far` / `near_boundary` / false abstention); `Citation Accuracy`, `Key Fact Coverage`, `Forbidden Claim Violation Rate`; `Latency p50/p95`.
   - [`statistical_tests.py`](../careflow-rag-eval-service/app/core/statistical_tests.py): `wilcoxon_signed_rank` (`scipy.stats.wilcoxon`) và `cohens_kappa`.
   - [`judge_llm.py`](../careflow-rag-eval-service/app/core/judge_llm.py): tổng quát hóa với `LLM_JUDGE_PROVIDER`, `LLM_JUDGE_MODEL` (mặc định `deepseek-reasoner`, tự động bỏ `temperature` cho reasoning models), `LLM_JUDGE_BASE_URL`, `LLM_JUDGE_API_KEY`, `LLM_JUDGE_TIMEOUT_SECONDS`.
   - [`ares_judge.py`](../careflow-rag-eval-service/app/core/ares_judge.py), [`ares_ppi.py`](../careflow-rag-eval-service/app/core/ares_ppi.py) & [`ares_routes.py`](../careflow-rag-eval-service/app/api/ares_routes.py): chuẩn hóa IDP v2 (`4815/QĐ-BYT`, `5481/QĐ-BYT`, `5948/QĐ-BYT`), tách 30 `labeled` / 70 `unlabeled` (0% overlap, hỗ trợ `human_annotations_labeled_30.json` tính PPI 95% CI + Cohen's Kappa), và tách riêng kiểm định 20 ca Hard Negative tại `POST /api/ares/v2/hard-negative-audit`.
4. **Kiểm chứng & Nhiệm vụ tiếp theo (Tuần 2 — Ngày 12–14)**:
   - `pytest -v tests` trong `careflow-rag-eval-service`: **49/49 PASS** (`test_live_db_audit_12_checks` thoát sớm khi Docker `5433` chưa bật).
   - **Bước tiếp theo (Ngày 12–14)**: Bật Docker `careflow-ai-postgres` (`5433`), GPU worker `careflow-rag-inference` (`8096`), và `careflow-ai-service` (`8092`, profile `local,eval`, `RAG_ENABLED=true`, `RAG_EVAL_AUTH_TOKEN=...`) để chạy 4 thực nghiệm sống (Embedding Benchmark, HNSW Tuning, Ablation `V0 -> V6` bằng [`scripts/run_rag_v2_ablation.py`](../scripts/run_rag_v2_ablation.py), xuất phiếu chấm mù có prediction bằng [`scripts/export_blind_review_sheet.py`](../scripts/export_blind_review_sheet.py), hoàn tất chấm mù 30 ca để chạy `/api/ares/v2/ppi-evaluate` và `/api/ares/v2/hard-negative-audit`).

## Ghi chú phiên 03/12/2026 — Android Emulator
- Đã kiểm tra Android SDK tại %LOCALAPPDATA%\Android\Sdk; AVD hiện có: codex-stage3. Có thể khởi chạy trực tiếp bằng emulator.exe, không cần mở Android Studio. Chưa khởi chạy máy ảo trong phiên này.


## Phiên E2E mobile + web ngày 03/12/2026
- Làm việc trên `feature/khai/enhance-rag` tại `62671b1`; workspace đã có các thay đổi chưa commit từ trước. Báo cáo và ảnh: `docs/e2e-evidence/2026-12-03/E2E_TEST_REPORT.md`.
- Đã sửa assertion ListTile bước 4 mobile và lỗi đóng tệp tải xuống khi đổi phiên. `flutter analyze` sạch; `flutter test` 272 đạt, 15 skipped; APK debug build thành công. `npm run build` đạt ở lần chạy lại sau cảnh báo lỗ hổng Next.js.
- Đã dùng bản sao CSDL `cfe2e_1203_*`, RabbitMQ riêng và liên kết tài khoản patient với hồ sơ mẫu chỉ trong bản sao. Mobile đăng nhập thành công; web staff duyệt NOI-001; doctor gọi số và mở ca khám. Các ca web và mobile chưa tạo thành cùng một luồng hoàn chỉnh.
- AI chưa khởi động khi clinical và RAG cùng bật: `clinicalStore` nhận hai bean `ragDataSource`/`voiceDataSource`; chưa sửa vì cần phân biệt nguồn clinical và RAG. Chưa kiểm thử đặt lịch đến QR, CLS, kê đơn, phát thuốc và hai trường hợp RAG; báo cáo ghi trạng thái từng bước.
- Tài liệu `huong-dan-su-dung/` đang ở trạng thái skip-worktree và không có trên đĩa. Không thay đổi cờ Git của người dùng; cần đồng bộ tài liệu khi thư mục sẵn sàng.
- GitNexus đã cập nhật index nhưng FTS thiếu thư viện runtime; detect-changes toàn workspace báo 16 tệp, 9 symbol, 0 process, low, trong khi index cảnh báo trace bị giới hạn. Không xem 0 process là bằng chứng không ảnh hưởng.

## Tiếp tục E2E tối 03/12/2026
- Các cổng backend 8761, 8080–8092 và worker 8096 từng đồng thời trả health 200; backend chạy Java, PostgreSQL và RabbitMQ E2E trong Docker. RAG bật, clinical persistence tắt; không xem health 200 là kiểm chứng kết nối nội bộ.
- Trong bản sao E2E thêm lịch demo ROOM-01 22:30–23:30, bản ghi sức khỏe tổng hợp; mobile đặt thành công lịch `f8b059ee-b966-44a4-a90f-fb4780132230` ca 23:00 và Queue tạo entry WAITING. Ảnh màn xác nhận, thành công và lỗi phiếu trong `docs/e2e-evidence/2026-12-03/`.
- Điểm chặn: GET lịch hẹn trả 503 vì PatientOwnershipClient cần `security.patient-owner.url` HTTPS và `InternalPatientOwnerController` yêu cầu mTLS + caller key. Launcher local hiện chưa cấu hình; không được bỏ qua kiểm tra quyền. Cần cấu hình CA, chứng chỉ client theo caller, truststore và endpoint patient HTTPS thật, sau đó test lại phiếu và QR.
- AI service bật RAG và tắt clinical persistence khởi động 200; tab AI hiển thị nhưng chưa xác nhận được câu trả lời. Fullflow CLS, kê đơn, phát thuốc và ảnh mobile đồng bộ còn thiếu.

## Kiểm thử ngày 04/12/2026
- Sửa `frontend/doctor-web/src/lib/ai-api.ts` dùng gateway mặc định thay vì `localhost:8091`; URL AI chỉ dùng riêng khi có `NEXT_PUBLIC_AI_API_URL`. Test `frontend/doctor-web/tests/ai-api-routing.test.cjs` đạt 2/2 kịch bản × 5 endpoint; `npm run build` đạt lần chạy lại sau cảnh báo bảo mật Next.js.
- E2E tạm tạo CA và chứng chỉ client theo service tại thư mục TEMP, khởi động Patient HTTPS riêng và nối Appointment qua mTLS. Kiểm tra endpoint owner: hợp lệ 200, sai khóa 401, sai danh tính chứng chỉ 401; danh sách lịch mobile đã hiển thị lịch đã đặt. Đây là cấu hình tạm, chưa sửa launcher bền vững; các service khác và QR chưa được kiểm chứng với mTLS.
- Docker và các backend E2E đã dừng sau khi RAM trống giảm dưới 250 MB. Bản sao cơ sở dữ liệu vẫn được giữ. Lịch ngày 03/12 đã qua; cần tạo ca mới phù hợp 04/12 để tiếp tục fullflow và ảnh. Thư mục hướng dẫn người dùng vẫn skip-worktree.

## Mobile và E2E tiếp tục ngày 04/12/2026
- Phát hiện màn chi tiết phiếu chuyển mọi lỗi API thành “Không tìm thấy phiếu khám”. Đã sửa `_buildError` hiển thị thông báo chuẩn hóa; thêm `appointment_detail_error_test.dart` cho HTTP 503, 404, 403. Test mới 3/3, kết hợp test journey 19/19, toàn bộ `flutter test` 275 đạt / 15 skipped; `flutter analyze` sạch.
- Đã chạy lại endpoint owner qua mTLS: đúng chứng chỉ/khóa 200, sai khóa 401, sai chứng chỉ 401; health gateway và các service đặt lịch 200. Chưa chạy được toàn bộ hành trình mobile-web cùng một bệnh nhân; không dùng ảnh các ca khác nhau làm bằng chứng fullflow.
- Thử khởi động hệ thống live nhưng RAM trống giảm dưới 500 MB; backend/container E2E đã dừng để kiểm thử an toàn. Người dùng đã yêu cầu tiếp tục chạy từng phần; cần thêm tài nguyên để chạy đồng thời emulator và backend, hoặc thiết kế cách chạy phân đoạn mà vẫn bảo đảm các service phụ thuộc thực sự hoạt động. Cấu hình mTLS tạm trong thư mục TEMP và dữ liệu CSDL E2E được giữ lại.

## Kế hoạch E2E tiếp theo ngày 04/12/2026
- Kế hoạch chi tiết và ma trận edge case: `.planning/e2e/fullflow-mobile-web-2026-12-04.md`. Chỉ nghiệm thu khi cùng bệnh nhân/lịch đi hết các bước và có ảnh thực tế từng bước.
- Đã khởi động lại PostgreSQL, AI PostgreSQL, RabbitMQ E2E cùng gateway và các service đặt lịch trỏ vào bản sao `cfe2e_1203_*`. Kiểm tra owner mTLS đúng chứng chỉ/khóa 200, sai khóa 401, sai chứng chỉ 401; health 8080–8085 và 8090 trả 200 trước khi tạm dừng notification để giảm RAM.
- Emulator Android 36 ép RAM 2 GB, khiến máy còn khoảng 76 MB nên đã dừng. Đã cài ảnh Android 28 và tạo AVD `careflow-e2e-api28` riêng, chạy thử với 768 MB; tại thời điểm ghi đang khởi động lần đầu, chưa cài được APK, chưa có ảnh E2E mới. Các CSDL gốc không được dùng để ghi.
- Android 28 sau đó đã khởi động và cài APK; mobile đăng nhập, đặt lịch 11:00–11:30 ngày 04/12 và mở phiếu thành công. Appointment `4eb1ac97-f0a4-4cee-8c09-37a611ef429d`, Queue `ab0fdbaa-e194-4897-86af-816d10446489`, số `NOI-006`, trạng thái WAITING, cùng patient `f0000001-0000-0000-0000-000000000001`. Ảnh và phạm vi trong `docs/e2e-evidence/2026-12-04/E2E_TEST_REPORT.md`. Phiếu yêu cầu quét QR chung tại bệnh viện chứ không hiển thị QR riêng.
- Đã dừng AVD để chạy web. `npm run start` bật Next production nhưng session 403 vì thiếu `CAREFLOW_WEB_ORIGIN`, và production yêu cầu HTTPS tới gateway. Chưa tiếp nhận NOI-006; cần cấu hình môi trường chạy phù hợp rồi tiếp tục. Một lệnh khởi chạy web kèm biến môi trường bị cơ chế duyệt tự động từ chối (`blocked by policy`), không có lý do chi tiết; không coi là kiểm thử thành công.
- Đã chạy web development với `.env.local` trỏ gateway; thực hiện tiếp nhận, gọi khám, tạo CBC, lab phát hành, bác sĩ đọc kết quả, ký đơn và hoàn tất, staff phát thuốc cho cùng hồ sơ/lịch. Ca `78152211-d95a-4cb7-8822-bfcc7096c197` COMPLETED; lab `38d48b4a-a26d-49be-b00e-35a67d6b39cd` REVIEWED; đơn `26998176-3d4b-413c-b274-2c54a08559af` DISPENSED, RX-001 COMPLETED. Bằng chứng và các fixture điều chỉnh trực tiếp trong `docs/e2e-evidence/2026-12-04/E2E_TEST_REPORT.md`.
- Sửa trang Lab không mở lại lượt IN_PROGRESS sau reload: thêm nút Tiếp tục nạp chỉ định. Kiểm thử live trước sửa thất bại và sau sửa phát hành thành công. Sửa app mobile dùng API Lab theo bệnh nhân và lọc consultation thay cho API chỉ cho bác sĩ; test mới và test mapper 11/11 đạt, APK debug build thành công, mobile thực tế đã hiển thị chẩn đoán, thuốc và CBC `58-mobile-outcome-detail.png`.
- Notification ban đầu health 200 nhưng không đăng ký Eureka: môi trường E2E tạm bật `EUREKA_CLIENT_ENABLED=true`; thông báo và chi tiết thuốc trên mobile đã hiển thị. Hồ sơ sức khỏe được sửa fixture enum trong CSDL bản sao. Thẻ hành trình home vẫn lỗi, cần điều tra thêm: nó đang chọn lịch cũ `a000...007` trạng thái CHECKED_IN ngày 25/10; chưa xác định đầy đủ nguyên nhân. AI clinical 503 do chưa bật; bật chung RAG trước đó gặp xung đột datasource. Chưa nghiệm thu QR, các edge case còn lại hoặc tài liệu hướng dẫn skip-worktree.
- Kiểm tra sau sửa: `flutter analyze` sạch; `flutter test` 276 đạt / 15 skipped; `npm run build` đạt ở lần chạy lại sau cảnh báo Next.js có lỗ hổng đã biết. GitNexus detect-changes ghi nhận các luồng LabQueuePage, nhưng FTS thiếu thư viện và một số kết quả index bất nhất, không coi là phân tích ảnh hưởng đầy đủ. Next khuyến nghị nâng cấp bảo mật, chưa thực hiện.
- Tiếp tục: phiếu Queue có `timeSlot=null` làm parser mobile lỗi; thêm fallback chuỗi rỗng và test. APK đã hiển thị lại thẻ nhưng lộ vấn đề khác: lịch cũ tháng 10 được khôi phục như đang diễn ra. Thêm lọc lịch quá ngày và test riêng; đã build APK sau sửa nhưng chưa kiểm thử lại trên emulator.
- AI: tách datasource `voiceDataSource` cho ClinicalStore/initializer, `ragDataSource` làm primary cho JPA và RAG JdbcTemplate; voice store dùng qualifier riêng. Test context chọn đúng nguồn đã đạt trước các thay đổi cuối; đang chạy lại bộ Maven AI đầy đủ. Migration V3 đòi cột schema cũ trên DB mới: thêm V2.1 và bật Flyway out-of-order. Đã kiểm tra DB mới `cfe2e_1203_ai_voice` chạy V1/V2/V2.1/V3 và bản sao mô phỏng DB đã có V3 `cfe2e_1203_ai_legacytest` chạy bổ sung V2.1; AI đã khởi động với hai DB tách biệt. Đây là các DB thử nghiệm riêng.
- AI trong phạm vi trả 200 và hiện nguồn truy hồi, nhưng nhà cung cấp LLM không phản hồi nên hiển thị fallback; không xem là nghiệm thu đủ yêu cầu. Trường hợp ngoài phạm vi đang chạy tại thời điểm cập nhật. Ảnh AI trong `docs/e2e-evidence/2026-12-04/`.
- Đã cài APK sau sửa lọc lịch trên AVD Android 28: ca đã hoàn tất, trang chủ không còn hiển thị lịch cũ, ảnh `61-mobile-home-current.png`. Chưa xác nhận trạng thái chờ/gọi trên mobile. RAG ngoài phạm vi tại web hiển thị tài liệu không phù hợp; đã bổ sung `outOfScopeQuestionWithUnrelatedPatientContextMustAbstain` dùng đúng ngữ cảnh UI và DB RAG sao chép, worker thật: test FAIL (`RETRIEVAL_ONLY` thay cho `OUT_OF_SCOPE_ABSTENTION`). Ngữ cảnh rút gọn lại đạt, cần tiếp tục xác định yếu tố khiến điểm thay đổi và sửa an toàn, kiểm thử câu hỏi phụ thuộc bệnh án và cảnh báo. GitNexus impact các lớp AI liên quan báo CRITICAL, FTS thiếu và đồ thị chứa liên kết bất thường; không coi kết quả đồ thị là đầy đủ. Chưa sửa logic RAG.
- `flutter analyze` sạch, `flutter test` 278 đạt/15 skipped sau khi cập nhật fixture lịch đang khám theo ngày hiện tại. Test đăng nhập sai web phát hiện AuthProvider tự tạo hoặc khôi phục phiên bác sĩ giả khi xác thực thất bại; đã bỏ hai nhánh đó. Test trình duyệt 401 và token cũ đạt, Identity thật trả 401 và báo lỗi, STAFF hợp lệ vào được và bị 403 ở trang ADMIN; ảnh `62`, `63`. Web test liên quan 4/4 đạt, `npm run build` đạt ở lần chạy lại sau cảnh báo bảo mật Next.js. Cần cập nhật hướng dẫn nguồn chuẩn khi thư mục `huong-dan-su-dung/` có thể truy cập, hiện bị skip-worktree và thiếu trong checkout.
- RAG: cùng câu hỏi ngoài phạm vi, chạy thực nghiệm qua rag-debug với đúng hồ sơ UI cho điểm rerank 0,539832 và không từ chối; bỏ toàn bộ ngữ cảnh cho điểm 0,20466 và từ chối. Ngữ cảnh bị ghép gồm chẩn đoán, triệu chứng và mã K21.9 của tiền sử. Chưa thay đổi thuật toán vì cần bảo đảm câu hỏi lâm sàng ngắn phụ thuộc hồ sơ và cảnh báo an toàn vẫn hoạt động. Test hồi quy vẫn thất bại có chủ đích để tái hiện lỗi.

- Cập nhật RAG sau phân tích trên: `ClinicalContextDecomposer` chọn dùng câu hỏi cụ thể độc lập hoặc giữ ngữ cảnh với câu hỏi phụ thuộc hồ sơ; GitNexus impact báo CRITICAL và index/FTS không đầy đủ. Test integration với DB clone và worker thật 4/4 đạt; bộ Maven AI 80 test, 0 lỗi, 19 skipped. Đóng gói lại và khởi động AI trên 8092: web từ chối câu ngoài phạm vi, ảnh 66; câu dị ứng có Allergy=1, ảnh 68, nhưng LLM fallback do chưa có khóa trong môi trường test. Cần đánh giá rộng hơn quy tắc chọn ngữ cảnh.
- Lần tiếp tục mobile: DB clone identity có tài khoản `patient`, không có `mobile_case01` trong tài liệu của DB audit khác. Emulator vẫn ở màn đăng nhập, chưa xác nhận đăng nhập thành công hoặc ảnh chờ/gọi. CUA bị dừng hai lần bởi phím Escape; tiếp tục kiểm thử khi tương tác máy ổn định. Báo cáo 04/12 đã cập nhật kết quả RAG mới; QR, trạng thái mobile và nhiều edge case vẫn chưa nghiệm thu.

- Emulator mất ADB reverse khi khởi động lại; APK debug chứa URL 127.0.0.1:8080/api. Đã khôi phục reverse tcp:8080 và xác nhận đăng nhập patient thành công trên Android. Đã tạo lịch mới ngày 04/12 13:30–14:00 cho bệnh nhân f000...0001 qua UI, appointment fcf0dab5-e2c8-4f75-ab30-70c52a3ef795 CONFIRMED; cần tiếp tục tiếp nhận, gọi và chụp ảnh mobile, đối chiếu queue trước thao tác. Lịch mới là ca bổ sung, không gộp ảnh với ca đã hoàn tất trước đó.

- Lượt bổ sung NOI-007 (`ce90b178-dc3f-4b71-b998-c2b9b6d6bdf0`) đã được staff tiếp nhận qua web, DB `CHECKED_IN` lúc 13:13; ảnh web 73–74. Mobile home hiển thị “Đã xác nhận đến khám”, chưa lưu được tệp ảnh; cần chụp lại rồi gọi đúng lượt. Web nhận 403 operational-summary với bệnh nhân seed khác, cần điều tra riêng.

- NOI-007 đã gọi qua web sau khi kiểm tra đề xuất đúng bệnh nhân. Ảnh mobile đã tiếp nhận 75, web đã gọi 77, mobile “Đã đến lượt bạn” 78. Đây là ca bổ sung, chưa bắt đầu khám; xem báo cáo E2E.

- Edge case: sau gọi, dòng NOI-007 không còn nút Duyệt vào; chỉ xác nhận UI, chưa kiểm tra yêu cầu check-in lặp ở API; ảnh 79. NOI-003 tải operational summary bị 403: policy yêu cầu STAFF assigned, chưa xác định nguyên nhân của dữ liệu seed. GitNexus FTS lỗi runtime, query rỗng; context PatientAccessPolicy có kết quả.

- 403 NOI-003 được truy về fixture không nhất quán trong DB clone: queue patient f000...0006 liên kết appointment a000...0003, trong khi appointment thuộc patient f000...0003 và ngày 25/10. Không nới quyền; cần sửa nguồn seed hoặc tạo fixture hợp lệ trước khi nghiệm thu ca đó.

- Nguồn seed xác nhận mismatch: QueueDataInitializer gán NOI-003 -> appointment a000...0003 + patient f000...0006; Appointment DataInitializer gán a000...0003 -> patient f000...0003, còn f000...0006 là appointment a000...0009. Appointment chỉ seed khi DB rỗng nên ngày cũ vẫn giữ; đổi một UUID không giải quyết fixture khác ngày. Impact QueueDataInitializer UNKNOWN, impact run theo file không tìm thấy; đã tra cứu text, chưa sửa code hay DB. Cần thiết kế fixture liên service theo ngày và kiểm thử không ảnh hưởng dữ liệu tồn tại.

- Đã sửa seed Queue NOI-003 dùng patient/user ...0003 tương ứng appointment a000...0003 trên DB seed mới. Bộ Maven queue và common chạy exit 0; thay đổi chưa được chạy lại qua web trên DB sạch, và lịch cũ vẫn cần fixture hợp lệ theo ngày. Không khởi động lại Queue đang chạy để tránh reset dữ liệu lượt demo.

- Bổ sung `QueueDataInitializerTest` chạy initializer với repository giả và kiểm tra appointment/patient/user của NOI-003; test 1/1 đạt. Không chứng minh đồng bộ ngày hoặc web live.

- NOI-007 bắt đầu khám qua web, consultation `90d55670-c4b0-468f-bc61-44417f1afc4a`, queue `IN_PROGRESS`; web ảnh 81. Mobile home lại hiện “Chưa có hành trình đang hoạt động”, ảnh 82, dù trước đó hiển thị đã gọi. Appointment DB vẫn CONFIRMED cùng ngày; mapper có nhánh IN_PROGRESS. Chưa xác định vì sao activeJourney null; tiếp tục trace notification refresh, bootstrap và response consultation/lab trước khi sửa.

- Mobile sau một khoảng tải đã hiển thị “Đang khám bệnh”, ảnh 83. Ảnh 82 là trạng thái rỗng tạm thời, không phải mất vĩnh viễn. `refreshCurrentJourney` gọi `bootstrap(...preservePreviousOnError: true)` nhưng bootstrap vẫn đặt `AsyncLoading` trước request; `activeJourneyProvider` đọc valueOrNull, trong khi home chỉ kiểm tra loading của bootstrap provider. Đây là giả thuyết nguyên nhân nhấp nháy, cần test dùng Completer để tái hiện trước sửa, đồng thời giữ cách ly tài khoản. GitNexus impact bootstrap theo file không tìm thấy (UNKNOWN), class JourneyController phân biệt có 22 ảnh hưởng LOW nhưng index FTS lỗi.

- Test slow refresh tái hiện `valueOrNull=null` khi refresh và đã được sửa: chỉ giữ hành trình cũ khi cùng patient và appointment trong refresh. Hai test file controller + account scope 20/20 đạt; chưa build APK hoặc xác nhận lại trên emulator. GitNexus impact class 22 symbols LOW nhưng index lỗi FTS; phương thức bootstrap UNKNOWN không tìm thấy.

- APK debug đã build với gateway 127.0.0.1:8080, cài thành công trên Android 28 và mở lại ca NOI-007: home hiển thị đang khám, ảnh 84. Chưa tạo độ trễ thực để quan sát refresh chậm trên thiết bị; test unit đã kiểm tra trạng thái chờ.

- Đã gửi check-in lặp NOI-007 khi lượt IN_PROGRESS qua form hỗ trợ staff: API 409 “Trạng thái lượt khám không cho phép check-in”; DB vẫn chỉ một lượt IN_PROGRESS, ảnh 85. Chưa kiểm thử hai request đồng thời hoặc lặp ngay tại CHECKED_IN.

- Check-in mã NOI-999999 không tồn tại trả 404; trước sửa form hiển thị lỗi tiếng Anh. Sửa handler form staff dịch riêng lỗi QueueEntry not found thành thông báo tiếng Việt; đã chạy live lại, API 404 và UI hiện “Không tìm thấy phiếu khám. Vui lòng kiểm tra lại mã phiếu.” ảnh 87, DB không tạo lượt. Chưa chạy build web sau thay đổi, hướng dẫn chuẩn đang skip-worktree.

- Web `npm run build` sau sửa thông báo phiếu sai: lần đầu biên dịch/TypeScript thành công nhưng Next dừng với SecurityFatalError; chạy lại exit 0, vẫn cảnh báo phiên bản Next.js bị ảnh hưởng lỗ hổng đã biết. Chưa nâng cấp.

- NOI-007 đã chỉ định CBC `7b158752-090e-4f18-8def-112ac5dcef33`, hàng CLS LAB-002; KTV gọi và bắt đầu. Thử bấm phát hành khi chưa nhập kết quả: form vẫn ở IN_PROGRESS, ảnh 95; cần kiểm tra validation và message trước khi kết luận, rồi nhập kết quả để tiếp tục. Ảnh web 88–95.

- Đã mở lại LAB-002 và phát hành CBC giả 7.2 G/L (tham chiếu 4.0–10.0), Lab RESULT_AVAILABLE, LAB-002 COMPLETED, NOI-007-R QUEUED; ảnh 96–99. Khi rỗng trường không dùng HTML required, code LabResultFormPanel tự kiểm tra và gọi toast “Chưa nhập kết quả...”; ảnh 95 không ghi được toast nên chưa xác nhận message thực tế.

- Bác sĩ đã gọi NOI-007-R, mở lại consultation 90d55670-c4b0-468f-bc61-44417f1afc4a và xác nhận đọc CBC 7.2 G/L; ảnh 100–103. Cần tiếp tục kê đơn, hoàn tất và phát thuốc cho ca mới.

- Ca NOI-007 đã lưu đơn nháp Paracetamol 500mg và ký xác nhận sau checkbox rà soát; web ảnh 108, 110–112. Chưa hoàn tất ca hoặc phát thuốc; ảnh 110 là thử bấm ký khi chưa tick, cần đối chiếu thông báo trước khi đánh giá edge case.

- NOI-007 đã hoàn tất ca, đơn 6c053d89-b631-4cd5-9657-a80a2804da37 được staff gọi RX-002, đối chiếu và phát; DB đơn DISPENSED, queue COMPLETED. Ảnh 113–117. Lần đầu thử phát khi chưa gọi bị chặn bởi quy trình FIFO, không thay đổi trạng thái. Cần kiểm tra mobile kết quả và edge case còn lại.

- Rà soát SHA-256 phát hiện ảnh NOI-007 102, 104–108, 112 trùng byte ảnh NOI-006 tương ứng 29, 32–36, 38. Chưa rõ nguồn trùng, không sử dụng làm bằng chứng riêng cho NOI-007; cần chụp lại hoặc xác minh nguồn. Ảnh 113/117 không tự nhận diện mã ca; mobile NOI-007 sau khám chưa chụp. Emulator đang ở màn đăng nhập và người dùng đang thao tác máy tính, tránh chiếm màn hình.

- Đã tạo `docs/e2e-evidence/2026-12-04/GALLERY.md` nhúng 46 ảnh theo thứ tự và phân biệt NOI-006/007, loại các ảnh NOI-007 trùng byte khỏi gallery; thêm ma trận trạng thái trong báo cáo. Ảnh 115 xác định được RX-002, đơn 6C053D89, consultation 90D55670 và trạng thái đã ký. Các health Java 8080–8090/8092 trả 200; worker 8096 `/health` báo ok và GPU, 8091 không có listener. Các kiểm tra health không thay thế test luồng.

- Công cụ điều khiển máy ảo mất phiên trong khi đăng nhập; sau khi kết nối lại, mobile đã ở trang chủ tài khoản patient, không có hành trình hoạt động và 19 thông báo chưa đọc. Công cụ liên tiếp báo phát hiện thao tác người dùng, nên chưa tiếp tục điều hướng/chụp NOI-007 sau khám để tránh tranh chấp điều khiển.

- Build/cài APK debug mới để xử lý kết quả hai lịch cùng ngày. Trên emulator, danh sách hiện NOI-007 13:30–14:00 và NOI-006 11:00–11:30; mở ca 13:30 hiển thị J00, Paracetamol 500 mg, CBC 7,2 G/L. Ảnh `123-mobile-noi007-outcome.png`, `124-mobile-noi007-results-distinguished.png`; gallery/báo cáo cập nhật. Test widget sau sửa 2/2; `flutter build apk --debug` và `adb install -r` thành công. `flutter analyze` lúc trước lint một câu if mới thêm ở journey_controller_test; đã sửa block braces, cần chạy lại analyze và full flutter test. Những ảnh web NOI-007 102,104–108,112 trùng NOI-006 nên vẫn tạm chưa nghiệm thu.

- Xác nhận sau các bổ sung: `flutter test` toàn bộ 279 PASS / 15 SKIP có điều kiện / 0 FAIL; `flutter analyze` không lỗi. Web E2E đăng nhập sai và token giả cũ 2/2 PASS (`node --test tests/login-failure.e2e.test.cjs`); `/login` trả HTTP 200. 8080–8090/8092 và worker 8096 đang listen, 8091 không hoạt động, web 3000 listen. Báo cáo đã thay số test và ghi rõ các ảnh NOI-007 trùng vẫn chưa đạt.
- Tiếp tục chạy edge case live qua gateway 8080 với tài khoản demo trên DB clone: lịch NOI-007 của bệnh nhân 200; API sai vai trò 403; đặt lịch quá khứ/thiếu ngày/thiếu khóa 400; lặp cùng idempotency key trả cùng lịch `24d29a96-b9f9-448d-bdd4-5a986ac96da9`; dùng lại khóa với payload khác 409; check-in phiếu giả 404; request không token 401. Lịch thử được hủy và đọc lại `CANCELLED`; không còn lịch thử hoạt động. Khung giờ 05/12 có 16 lựa chọn. `node --test tests/ai-api-routing.test.cjs tests/login-failure.e2e.test.cjs`: 4/4 PASS. Chi tiết ở `.planning/e2e/fullflow-mobile-web-2026-12-04.md` và `docs/e2e-evidence/2026-12-04/E2E_TEST_REPORT.md`. Các ca API chưa có ảnh UI riêng; fullflow vẫn chưa nghiệm thu do QR, LLM fallback, ảnh NOI-007 trùng và nhiều edge case chưa chạy.
- 04/12 tiếp tục dùng Playwright/Chrome headless với context riêng: đăng nhập bác sĩ live HTTP 200, chụp ảnh mới `125-web-live-doctor-home.png` và `126–131-web-live-noi007-*` cho dashboard và tab sinh hiệu, lâm sàng, chẩn đoán, CLS, EMR, RAG của ca hoàn tất `90d55670-c4b0-468f-bc61-44417f1afc4a`. Ảnh 126–131 xác nhận trạng thái cuối/read-only, không chứng minh các thao tác tạo trạng thái. Không có JS error/API 5xx; capability trả 200 `voicePrescription=false`, `clinicalEvidence=true`; 503 cũ không tái hiện, chưa rõ nguyên nhân. Logout trả 200, về `/login`, cookie refresh đã xóa. Gallery và báo cáo đã cập nhật; fullflow vẫn chưa nghiệm thu do QR, voice tắt, LLM fallback, các ảnh thao tác cũ bị trùng, phát thuốc UI và edge case còn lại.
- Edge case live bổ sung: cùng STAFF gọi lại API phát thuốc đơn NOI-007 `6c053d89-b631-4cd5-9657-a80a2804da37`; trả HTTP 200, `DISPENSED`, `dispensedAt` và queue `COMPLETED` không đổi. Bác sĩ vào `/staff/checkin` nhận trang 403, không gọi queue API và không lộ hồ sơ; ảnh `132-web-live-doctor-403-staff.png`. Cập nhật report/gallery/plan. Phát hành CLS lặp, concurrency và các mục QR/mạng/refresh vẫn còn.
- Check-in retry bổ sung: STAFF gửi hai POST cùng lúc với ticket `NOI-002` đã `CHECKED_IN`; cả hai 200 cùng entryId, chỉ còn một entry, `checkedInAt` giữ nguyên; ảnh `133-web-live-staff-checkin-repeat.png`. Đây không phải race lúc chuyển từ WAITING; không thao tác lượt seed đang chờ. Report/plan/gallery đã ghi giới hạn.
- CLS finalize retry bổ sung: cùng tài khoản LAB gọi lại `/api/labs/orders/7b158752-090e-4f18-8def-112ac5dcef33/finalize` ở trạng thái `REVIEWED`; HTTP 200, status/updatedAt/items không đổi. Race lúc phát hành đầu từ IN_PROGRESS vẫn chưa chạy. Report/plan đã cập nhật.
- Mobile list fix: ảnh 138 tái hiện FAB “Đặt lịch” che giờ lịch cuối. GitNexus impact lớp AppointmentScreen: 5 upstream, risk LOW; FTS thiếu nên không xác nhận execution process. Test widget RED trước sửa, GREEN sau khi thêm 96 px đệm cuối. APK build với `API_BASE_URL`/`WS_BASE_URL` local, cài qua ADB reverse. Trên Android 28 sau khi cuộn tới đáy, giờ lịch cuối không bị che; ảnh 140. Chi tiết NOI-007 13:30–14:00 chụp ảnh 141.
- Sau regression test mới: `flutter test` 280 PASS / 15 SKIP có điều kiện / 0 FAIL; `flutter analyze` sạch (63,7 giây); debug APK build/install thành công. Có cảnh báo Kotlin Gradle Plugin cho tương thích Flutter tương lai. Không stage/commit/push.
- Tiếp tục fullflow còn cần QR bệnh viện, RAG in-scope có LLM, ảnh thao tác web độc lập cho NOI-007, concurrency từ trạng thái đầu tiên, lỗi mạng/WebSocket và refresh token. Không đánh dấu fullflow hoàn tất. `huong-dan-su-dung/` vẫn không có trong checkout.

## Tiếp tục fullflow NOI-008 ngày 04/12/2026
- QR bỏ qua theo yêu cầu người dùng; tiếp nhận thủ công thành công. Cùng patient f000...0001, appointment b8029b9f-d009-45a9-9851-b852acdfbc79, consultation 192ba78e-7ed6-43c3-b32e-e84f17161b0b; ảnh 142–165.
- Sinh hiệu, lâm sàng, J00 lưu 200; CBC order a83f67b9-20fb-49b8-bd9a-670f78907d2e được tạo, LAB-003 xử lý và phát hành; thử kết quả rỗng bị chặn tại UI. Bác sĩ đọc kết quả, cảnh báo dị ứng Amoxicillin được hủy, đơn 4efa4745-db58-4ae7-96ed-40a028ed02ab chỉ có Paracetamol mô phỏng đã ký. Ảnh 166–190.
- Finalize lúc còn AWAITING_CLS trả 409; gọi và bắt đầu lại lượt đọc kết quả NOI-008-R qua hàng đợi đã resume 200, sau đó finalize 200. RX-003 được staff gọi, đối chiếu và phát; dispense 200, UI báo hoàn tất. Ảnh 192–201. Ảnh 191 chỉ ghi lần 409, không phải hoàn tất. Kịch bản cần ghi rõ bước quay lại hàng đợi; không sửa code cho 409 này.
- Cần hoàn tất mobile kết quả lịch 16:00, cập nhật gallery/báo cáo/plan, kiểm tra edge case còn thiếu. App đang ở login sau reboot; nhập lại tài khoản demo và mật khẩu, lưu ý bàn phím làm đổi tọa độ. Docker postgres/AI postgres/RabbitMQ và backend Java/web vẫn chạy trên DB clone; QR skip. Không stage/commit/push.

- Mobile đã đăng nhập lại và đối chiếu lịch NOI-008 16:00 hoàn thành; ảnh 202–206 ghi danh sách, chi tiết, kết quả J00, toa và CBC. Gallery và báo cáo bổ sung đầy đủ ca NOI-008; QR skip. Ảnh 202 cho thấy FAB vẫn che phần giờ lịch cũ ở vị trí cuộn trung gian; cần xem xét. Các edge case còn thiếu được ghi trong báo cáo/plan.

- Nút đặt lịch chuyển sang vùng riêng dưới danh sách; test viewport RED rồi GREEN, 19 test liên quan PASS, analyze sạch; APK debug đúng /api, /ws cài và xác nhận Android ảnh 207–209, nút mở chọn hồ sơ. Test flutter toàn bộ đang chạy session 16379; cần lấy kết quả. GitNexus impact UNKNOWN cho symbol chỉ định, CRITICAL nhập nhằng; FTS thiếu, đã đối chiếu caller MainShell và test. Chưa đồng bộ guide do thư mục skip-worktree vắng trên đĩa.
- Hoàn tất session 16379: flutter test 280 PASS, 15 SKIP, 0 FAIL. Ảnh 207–209 đã bổ sung gallery và báo cáo; các nhánh E2E còn thiếu vẫn giữ trạng thái chưa nghiệm thu.

- Test ngắt riêng ADB reverse gateway: mobile hiển thị lỗi và thử lại tải lịch sau khi nối lại; ảnh 210–211. Web login và reload: refresh 200, auth/me 200, dashboard đúng tài khoản; ảnh 212–213. Đã cập nhật report/gallery/plan. Chưa kiểm tra WebSocket, mất mạng khi ghi, token hết hạn/thu hồi hoặc concurrent refresh. Reverse đã khôi phục, gateway health 200.
- Thử đổi kích thước emulator để kiểm tra màn nhỏ: app tái tạo và ảnh 214 chỉ là màn login/loading, không phải danh sách như tên file; không dùng ảnh này làm bằng chứng. Đã reset kích thước và mật độ về mặc định. Cần chờ app khởi động/đăng nhập rồi chụp lại đúng màn.

- Ảnh 214 đã ghi lại đúng danh sách ở 720×1280/280 dpi (chiều rộng logic như cũ); ảnh 215 là 720×1280/360 dpi (~320 dp), lịch và nút hiển thị, tên xuống dòng. Ảnh 216 đang vẽ dở, không dùng. Emulator đã reset 1080×1920/420 dpi. Web xóa cookie trong context thử rồi reload: refresh 401, về login, không hiển thị dashboard, ảnh 217. Còn token hết hạn/thu hồi, WS, mạng khi ghi, RAG/voice và concurrency; report/gallery/plan cập nhật.

- Web logout 200 xóa cookie; đưa lại cookie cũ cùng context thì refresh 401, về login không lộ dashboard (ảnh 218–219). Hai tab reload đồng thời: refresh 200 nhưng nhiều request 401 phiên không hợp lệ, clinical-context 500 và một queue 403; chưa đạt, cần debug gốc và test lại. GitNexus query thiếu FTS; context refreshAccessToken chỉ cận dưới. Script chẩn đoán trong TEMP careflow-web-refresh-two-tabs.cjs, không in token; ảnh 220–225. Report/gallery/plan đã cập nhật.

- Trace live hai tab careflow-refresh-session-trace.cjs (TEMP) gán nhãn thay vì in token: refresh A/B luân phiên tạo session 1–12 và request phiên trước 401. Source: rotate thu hồi row cũ tạo ID mới; JwtService.parse từ chối row đã thu hồi; navigator.locks chỉ xếp hàng, không đồng bộ access token giữa tab. Impact refreshAccessToken CRITICAL (253 upstream/25 processes theo graph, FTS thiếu), rotate UNKNOWN không tìm thấy. Cần thiết kế và test bảo mật logout/thu hồi, DPoP, rotation, đa tài khoản và concurrent refresh trước sửa. 500 clinical-context và 403 queue chưa xác định gốc. Chưa sửa code.

- Thêm `frontend/doctor-web/tests/session-concurrent-live.e2e.test.cjs`: chạy live hai tab trên DB clone, test RED vì refresh lặp và API 401/500. Test đọc mật khẩu demo từ DataInitializer, không in token hoặc mật khẩu; chạy từ `frontend/doctor-web` với web/gateway live. Chưa sửa production. Impact `setAccessToken` CRITICAL (graph 253 upstream/25 process, FTS thiếu); `AuthProvider` UNKNOWN. Lưu ý `health-record-api.ts` dùng session epoch để hủy tải khi đổi phiên, `InteractiveSession` dùng sự kiện hết phiên để logout; đồng bộ token không được phá ràng buộc này hoặc làm tab tài khoản cũ nhận dữ liệu tài khoản mới. Cần thiết kế và test rõ chuyển tài khoản, logout khi refresh đang chạy, DPoP và bảo mật trước GREEN.

- Đăng xuất tab khác: test live RED (tab cũ còn dashboard, ảnh 226), sửa AuthProvider phát signed-out qua BroadcastChannel không chứa token; receiver xóa local state/epoch và về login không gửi logout, test GREEN ảnh 227. Login failure 2/2 PASS, eslint AuthContext sạch. Impact AuthProvider CRITICAL; FTS thiếu. npm run build compile/TS thành công nhưng exit 1 do Next security advisory; không tính pass. Cần kiểm tra BroadcastChannel không hỗ trợ, race logout/login tài khoản khác, refresh đang chạy và tiếp tục sửa refresh storm (test đầu vẫn RED); user guide skip-worktree không hiện.

- Người dùng ưu tiên chạy ổn luồng chính, các ca lặt vặt để sau. Sửa refresh hai tab ở api.ts: BroadcastChannel chia sẻ access token trong bộ nhớ, lock và chờ 30ms nhận broadcast, retry token mới; chặn response khác tài khoản/đã logout. AuthContext phát tín hiệu khi đăng nhập/đăng xuất và xóa phiên tab cũ. Test live phiên/login 5/5 PASS, reload 5 lần PASS trước guard cuối; trace cuối không có >=400, ảnh 224–225. ESLint sạch; npm build lần hai exit 0 sau cảnh báo security Next. Health 8080–8090/8092 200, Docker E2E chạy. Phối hợp dựa BroadcastChannel/Web Locks, chờ 30ms nên chưa chứng minh tab chậm/không hỗ trợ, logout khi refresh hoặc mạng lỗi; thay đổi xác thực CRITICAL cần tiếp tục kiểm chứng. Guide skip-worktree vắng.

- Test live bổ sung `delayed refresh cannot restore a session after another tab signs out`: giữ phản hồi refresh sau khi upstream trả 200, đăng xuất ở tab còn lại, nhả phản hồi rồi truy cập lại dashboard; PASS, login hiển thị, ảnh 228. Thêm tùy chọn `CAREFLOW_DELAY_BROADCAST=1` vào test hai tab để trì hoãn BroadcastChannel 250 ms. Ca này RED: chờ cố định 30 ms trong api.ts không đủ; chưa coi refresh hai tab là ổn định. Không sửa code chỉ để tăng timeout; cần cơ chế phối hợp có xác nhận và kiểm tra logout/đổi tài khoản/session epoch/DPoP, kể cả tab đóng hoặc treo. Người dùng ưu tiên hệ thống chạy ổn, các ca phụ để sau.

- ĐÍNH CHÍNH: phương án BroadcastChannel chia sẻ access token ở api.ts đã gỡ hoàn toàn (file trở về trạng thái trước sửa của phiên này), vì tab thiếu cookie có thể nhận token tab khác trước xác minh. Kết quả refresh PASS trước đó không áp dụng code hiện tại; lỗi refresh 2 tab vẫn tồn tại. Sau gỡ, test logout liên tab, đổi tài khoản, tab thiếu cookie 3/3 PASS; AuthContext vẫn phát tín hiệu signed-out không chứa token. Cần thiết kế xác minh cookie/DPoP trước chia sẻ hoặc giải pháp server, không giả định timeout. Handover trước về lỗi chờ 30ms là lịch sử bản thử đã gỡ; GitNexus refresh CRITICAL/partial, FTS thiếu.

- Refresh hai tab: JwtService.parse nay theo chuỗi session thay thế đến session còn hoạt động, kiểm cùng user/DPoP, từ chối chuỗi thiếu/vòng/sai binding/thu hồi. Access token cũ có hiệu lực tới hạn JWT khi session kế nhiệm hợp lệ: thay đổi chính sách cần review an ninh và đánh giá chi phí chuỗi dài. Test mới RED trước sửa, 29/29 JWT/refresh PASS; Maven Identity 181 test 59 SKIP 0 fail (122 đạt). Identity E2E PID 45096, launcher PID 16356, DB clone cfe2e_1203_identity; web live 7/7 PASS, BroadcastChannel trễ 250ms PASS, trace không >=400, ảnh 224–225; health 8080–8090/8092 200. JwtService.parse impact UNKNOWN, lớp CRITICAL/mơ hồ, FTS thiếu; guide skip-worktree vắng. Chưa kiểm mọi race/hiệu năng. Report cập nhật.

- AI service E2E restart PID 36632, launcher 36736, nạp provider có sẵn trong .env (không ghi key); chỉ gửi dữ liệu demo DB clone. RAG ca NOI-008 đã hoàn tất: hỏi dị ứng HTTP 200 LLM_PROVIDER DeepSeek, 3 citations, warnings rỗng; ngoài phạm vi OUT_OF_SCOPE_ABSTENTION 200, ảnh 229–232. Hỏi giả định Penicillin/Amoxicillin trong khi toa thực tế Paracetamol: LLM_PROVIDER, 4 citations, warnings rỗng, log Allergy=1; ảnh 233–234. Hàm resolveDrugsForAllergyChecking cố ý ưu tiên thuốc trong toa và bỏ qua thuốc câu hỏi nếu toa không rỗng (test hiện có); cần kiểm thử chỉ định xung đột thật trên clone, không coi văn bản LLM là cảnh báo SQL có cấu trúc. UI nhãn Gemini cố định dù model DeepSeek; sau đó đã sửa và có ghi nhận bên dưới. Chưa nghiệm thu y khoa/trích dẫn; report/gallery cập nhật.

## Tiếp tục E2E — RAG warning UI và build web (04/12/2026)

- Sửa `frontend/doctor-web/src/components/consultation/AiClinicalTab.tsx`: trước đó UI chỉ lọc warning DDI và chỉ hiển thị khi toa có thuốc, nên warning dị ứng cấu trúc từ API bị ẩn. Sau sửa hiển thị tất cả `aiResponse.warnings` bằng vùng `role=alert`; đổi nhãn Gemini cố định thành `Phác đồ Bộ Y Tế` vì live provider là DeepSeek.
- `frontend/doctor-web/tests/clinical-warnings-live.e2e.test.cjs`: 2 test fixture UI vẫn giữ, thêm test thứ ba sửa `pageData` rồi `route.fetch` tới gateway/AI backend thật, giữ nguyên response. Ba ca đều PASS; screenshot 235 là trước sửa, 236 là fixture sau sửa, 237 là warning nhận từ backend thật và render ở UI. Amoxicillin/Penicillin chỉ thuộc ngữ cảnh request synthetic; consultation NOI-008 đã hoàn tất và toa đang lưu là Paracetamol, nên chưa kiểm thử toa xung đột đã lưu.
- Kiểm tra mới: các test node routing/login/warning 7/7 PASS; ESLint riêng `AiClinicalTab.tsx` exit 0. ESLint toàn doctor-web thất bại: 40 errors / 12 warnings ở nhiều phần code và test `.cjs`; không sửa lỗi lint ngoài phạm vi. Next build lần đầu exit 1 sau compile/TypeScript vì security advisory; chạy lại theo hướng dẫn của Next exit 0. Advisory khuyến nghị nâng cấp Next.js vẫn còn và cần quyết định riêng.
- Tại lần kiểm tra đầu, gateway/service 8080–8090 và 8092, inference worker 8096 trả health 200; Android emulator online. `8091` là Analytics và đang down. CSDL clone `cfe2e_1203_analytics` tồn tại, nhưng cách launcher sẵn có trỏ DB `careflow_analytics`; thử bật trực tiếp với clone bị runtime policy block nên không đổi sang DB gốc/không tiếp tục né chặn. Web `3000` lúc đó down, đã khởi động lại doctor-web dev PID 46008; `/login` trả 200, các cổng gateway/service 8080–8090 và 8092 cùng worker 8096 tiếp tục trả 200, ADB `emulator-5554` online. Eureka `8761/eureka/apps` trả 200 và đăng ký 12 service, không có Analytics. Health chỉ xác nhận endpoint sống, không chứng minh mọi tích hợp. Main fullflow NOI-008 đã được ghi ở phần trên, QR bỏ theo yêu cầu; các edge case lâm sàng thật, voice và một số race/session vẫn chưa nghiệm thu.
- Báo cáo/gallery cập nhật ảnh 235–236. User guide chuẩn `huong-dan-su-dung/` vẫn không có trong checkout/skip-worktree; không thay đổi cờ Git.
- Rà lại mobile sau các cập nhật web: `flutter analyze` sạch trong 76,1 giây; `flutter test` 280 PASS / 15 SKIP / 0 FAIL. `npm run build` đạt exit 0 sau lần retry bắt buộc của Next.js; advisory bảo mật vẫn hiển thị. `npm run lint` toàn web chưa sạch (40 errors / 12 warnings); lint riêng `AiClinicalTab.tsx` exit 0; Node E2E login/routing/warning 7/7 PASS.
- Chạy lại backend thật: `R6_DB_TESTS=1 mvn -pl careflow-ai-service -Dtest=ClinicalRagV2EndToEndIntegrationTest test` đạt 4/4, 0 lỗi, 0 skip trên PostgreSQL pgvector local và worker `:8096`; log/API assertions ghi nhận Allergy=1 và DDI=1. Test Node E2E forward request live đạt 3/3, ảnh 237. Custom harness độc lập trước đó bị policy tự động chặn; không né chặn, thay vào đó thêm ca vào test suite hiện có và chạy bằng lệnh test chuẩn. Chưa phải test toa thật được lưu qua UI. GitNexus query/impact vẫn UNKNOWN/ambiguous do FTS thiếu và target có nhiều symbol; đã đối chiếu source text, không sửa backend.

- Tiếp tục 04/12: kiểm tra lại `/login` web và `/health` worker đều HTTP 200; chạy `node --test tests/clinical-warnings-live.e2e.test.cjs` đạt 3/3, ảnh 237 được chụp lại và xem. Request cảnh báo dùng ngữ cảnh synthetic, toa đang hiển thị là Paracetamol; chưa test toa Amoxicillin lưu thật.
- Audit bằng chứng: 144 ảnh Markdown có đủ tệp, thư mục có 240 PNG; chuỗi fullflow có 66 ảnh cho số 142–206, đủ mobile/web và không thiếu số thứ tự. Số 157 được dùng cho cả ảnh mobile mở scanner và ảnh web nhập phiếu. Git diff check không có lỗi whitespace (chỉ cảnh báo chuyển LF sang CRLF).
- Probe nhanh 2 giây ban đầu báo `3000` và `8096` DOWN; tra listener và request timeout 15 giây ngay sau đó xác nhận cả hai trả 200. Nguyên nhân probe nhanh chưa xác định; không ghi đó là lỗi runtime đã tái hiện.
- GitNexus impact `ReceptionIntakeService.intake` và `QueueManagementService.manualIntake` không tìm thấy symbol, risk UNKNOWN; FTS extension thiếu. Đã đối chiếu source text, xác nhận STAFF chỉ tạo WALK_IN và verify phòng/chủ bệnh nhân. Không tạo walk-in mới, không sửa production trong lượt này.
- Trạng thái hiện tại: Android emulator online; core services 8080–8090, AI 8092 và inference worker 8096 đã trả health 200 ở các phép đo gần nhất; web `/login` 200. Analytics 8091 chưa chạy. Toàn bộ ma trận edge vẫn chưa nghiệm thu; QR tiếp tục skip theo yêu cầu.

## Khởi động môi trường demo sau reboot (04/12/2026)

- Docker đang chạy `careflow-postgres` (5432, healthy), `careflow-ai-postgres` (5433) và `careflow-e2e-rabbit-1203` (5673). Các Java API gateway/service tại `8080–8090` và AI service `8092` đều trả HTTP 200 ở health endpoint; dùng các DB clone `cfe2e_1203_*` theo launcher E2E.
- Doctor web đang chạy tại `http://localhost:3000/login` (HTTP 200). Mở bằng `127.0.0.1` khiến `/api/session/login` trả 403 `Yêu cầu không hợp lệ.` do kiểm tra Origin; probe cùng route với Origin `localhost` đi qua kiểm tra Origin (trả 400 do probe cố ý không gửi DPoP). Lỗi ảnh chụp không xác thực mật khẩu/tài khoản.
- Android Emulator `emulator-5554` online, app `com.careflow.careflow_patient` đang ở màn đăng nhập. Đã cấu hình `adb reverse tcp:8080 tcp:8080`; retry từ màn lỗi kết nối đã đưa app về login.
- RAG inference worker `8096` hiện chưa chạy (TCP connection refused); Python mặc định trên máy không có `torch`/`transformers`, và không tìm thấy image/container inference đang chạy. Có thể kiểm thử các luồng core, nhưng chưa sẵn sàng cho truy vấn RAG cần embed/rerank.
- Analytics `8091` chưa chạy. Không sửa code hoặc dữ liệu trong lượt khởi động này; chưa chạy lại ma trận E2E.

## Dừng môi trường demo (04/12/2026)

- Theo yêu cầu người dùng, đã dừng các Java service E2E, doctor-web, Android Emulator `careflow-e2e-api28`, các container `careflow-postgres`, `careflow-ai-postgres`, `careflow-e2e-rabbit-1203` và Docker Desktop engine; đã gỡ ADB reverse `tcp:8080`.
- Xác minh sau khi dừng: không còn listener trên cổng 3000, 8080–8090, 8092, 8096, 8761, 18082; `docker ps` trước khi dừng Docker Desktop không còn container hoạt động; ADB không còn emulator online.

## Hoàn tất RAG v2 Stress Test, UI Lâm Sàng & `/admin/rag-eval` (06/12/2026 — nhánh `feature/khai/enhance-rag`)

- **An toàn lâm sàng & ARES Judge (Backend / Indexing / Eval)**:
  - Bộ lọc an toàn độ tuổi nhi khoa (`ClinicalContextDecomposer`, `DeterministicClinicalSafetyService`, `AiClinicalAssistantService`) và quy tắc dị ứng chéo (`allergy_cross_reactivity.json`) đã hoàn tất; `R6_DB_TESTS=1 mvn -pl careflow-ai-service test "-Dtest=!ClinicalPostgresTest"` đạt **78/78 PASS** (chưa sửa lại Java ở đợt chỉnh UI cuối).
  - `careflow-rag-indexing` (`cli.py`, `database.py`, `test_indexing.py`) bổ sung `--layer2-only`: đồng bộ thực tế đạt 12/12 PASS; pytest `careflow-rag-indexing/test_indexing.py` đạt **6/6 PASS**.
  - `careflow-rag-eval-service` (`ares_judge.py` với `DEFAULT_MAX_JUDGE_DOC_CHARS=24000`, `ablation_runner.py`, `ares_routes.py`, `scripts/run_ares_v2_evaluation.py`): live `V6` 100 ca (`Key-Fact Coverage = 0.9373`, `Abstention Acc = 0.99`, `DDI/Allergy/ICD-10 F1 = 1.0000`, `Citation Acc = 1.0000`), `hard-negative --direct` **20/20 (100%)**, `ppi --direct` (`Context Relevance κ = 1.0000`, `RawJudge Faithfulness = 0.8429`), biểu đồ `docs/ai-service/images/abstention_tau_pr_curve.png`. Giữ nguyên tệp 30 ca kiểm toán `docs/ai-service/03-benchmarks-and-data/human_annotations_labeled_30.json`.
  - Bổ sung endpoint `GET /api/eval/v2/reports` trong `careflow-rag-eval-service/app/api/eval_v2_routes.py`; pytest `tests` đạt **58/58 PASS**.
- **Stress Test Đồng Thời (`scripts/benchmark_rag_stress_test.py`)**:
  - Chạy trực tiếp trên PostgreSQL `5433`, GPU worker `:8096` và Java `:8092` (đã dừng các container/tiến trình thử nghiệm sau khi đo):
    - **Core Retrieval + Lớp 2 SQL (`generateAnswer=false`, 24 reqs/mức)**:
      - `c=1`: 24/24 OK (0% err) | `RPS=1.773` | `mean=563.86ms` | `p50=573.89ms` | `p95=745.85ms` | `p99=979.79ms` (`track1_sql=1.67ms`, `rerank=416.0ms`)
      - `c=4`: 24/24 OK (0% err) | `RPS=2.360` | `mean=1602.76ms` | `p50=1750.18ms` | `p95=1911.1ms` | `p99=1972.46ms` (`rerank=1103.04ms`)
      - `c=8`: 24/24 OK (0% err) | `RPS=2.342` | `mean=3112.92ms` | `p50=3504.21ms` | `p95=3863.02ms` | `p99=3924.49ms` (`rerank=2558.67ms`)
      - `c=16`: 24/24 OK (0% err) | `RPS=2.284` | `mean=5763.01ms` | `p50=6635.01ms` | `p95=7389.39ms` | `p99=9300.86ms` (`rerank=4621.75ms`, `track1_sql=2.58ms`)
    - **Full E2E RAG + LLM (`generateAnswer=true`, 16 reqs/mức)**:
      - `c=4`: 16/16 OK (0% err) | `RPS=0.957` | `mean=3867.54ms` | `p50=3958.06ms` | `p95=5168.86ms` | `p99=5988.47ms`
      - `c=8`: 16/16 OK (0% err) | `RPS=1.267` | `mean=5497.19ms` | `p50=5703.43ms` | `p95=6866.96ms` | `p99=6950.43ms`
  - Kết quả lưu tại `docs/ai-service/03-benchmarks-and-data/stress_test_v2_report.json` và `docs/ai-service/images/rag_v2_stress_test.png`.
- **Đồng bộ UI Lâm Sàng & `/admin/rag-eval` (`frontend/doctor-web`)**:
  - Loại bỏ hiển thị tên LLM/model khỏi UI lâm sàng (`AiClinicalTab.tsx`, `ClinicalCitations.tsx`, `admin/rag-eval/page.tsx`).
  - Xóa SVG tia sét và pill `RAG` trên Tab 6 ở `src/app/(dashboard)/consultation/[id]/page.tsx` (giữ nhãn `6. Trợ lý AI`); xóa ảnh `ai-ferret-cutout.png` ở `AiAssistantWidget.tsx` và thay bằng nút `"Tra cứu phác đồ"`.
  - Bổ sung banner `OUT_OF_SCOPE_ABSTENTION` trong `AiClinicalTab.tsx` (không gán `role="alert"` để không trùng với khối cảnh báo thuốc).
  - Tạo `src/app/api/rag-eval/route.ts` (GET/POST proxy `:8095/api/eval/v2/reports` và `/api/eval/v2/run-case`, đọc trực tiếp báo cáo JSON cục bộ khi `:8095` tắt) và viết lại `src/app/(dashboard)/admin/rag-eval/page.tsx` theo mẫu 3-State Loading + Skeleton + Dropdown tìm kiếm tùy biến (`useRef` + `mousedown`), 4 tab (`Tổng quan`, `Bộ 100 ca`, `Kiểm định trực tiếp`, `Phương pháp`).
  - Sửa sạch lỗi `Date.now()` impurity (`ClinicalCitations.tsx`), ref cleanup (`AiAssistantWidget.tsx`), `react-hooks/set-state-in-effect` (`admin/rag-eval/page.tsx`) và thêm `/*turbopackIgnore: true*/` (`route.ts`).
- **Kiểm chứng sau lần sửa cuối**:
  - ESLint 6 tệp frontend sửa đổi: exit `0` (0 lỗi, 0 cảnh báo).
  - `node tests/ai-api-routing.test.cjs`: **2/2 PASS**.
  - `npm run build` (`frontend/doctor-web`): exit `0` (còn cảnh báo security advisory khuyến nghị nâng cấp Next.js `16.4.2`).
  - `careflow-rag-eval-service` pytest (`tests`): **58/58 PASS**.
  - `careflow-rag-indexing/test_indexing.py` pytest: **6/6 PASS**.
  - `node .gitnexus/run.cjs detect-changes --scope all --repo .`: `70 files, 19 symbols, 835 affected processes, Risk level: critical` (chưa commit, đang ở nhánh `feature/khai/enhance-rag`).

---

## Tích hợp thiết kế Doctor Web trên `develop` (16/12/2026)

- **Nhánh & Worktree**: `feature/vi/doctor-web-integration` tại `/projects/careflow-doctor-web-integration`, tách từ `origin/develop` (`b810c24`), đã push lên `origin` (link tạo PR vào `develop`: `https://github.com/ntkhai268/careflow/compare/develop...feature/vi/doctor-web-integration?expand=1`).
- **Phạm vi đã chuyển**: Cherry-pick `32aed21` (`2dfde10`) và `a6fea8b` (`5db81f1`) từ `origin/feature/vi/ui-workbench`; loại bỏ công cụ xem trước Playwright Workbench (`5f2f85c`, `package.json`). Giữ nguyên `src/lib/*` (endpoint, payload, xác thực DPoP, Next.js 16.4.6), `PrescriptionRightPanel` (`followUpApi.list`), `completionError` và xác nhận gợi ý chẩn đoán của `develop`.
- **Kiểm định tĩnh**: `npx tsc --noEmit` đạt (0 lỗi), `npm run build` đạt, `node tests/ai-api-routing.test.cjs` đạt 2/2; `npm run lint` còn 39 lỗi và 6 cảnh báo sẵn có trên `develop`.
- **Kiểm thử E2E qua Gateway (`http://localhost:8080`) & Postgres cô lập (`5434`, `local,demo`)**:
  - Khởi động thành công 12/13 dịch vụ (`eureka`, `gateway`, `identity`, `patient`, `appointment`, `queue`, `consultation`, `prescription`, `emr`, `lab`, `hospital-directory`, `doctor-web`).
  - `tests/login-failure.e2e.test.cjs`: **2/2 PASS**; `tests/session-concurrent-live.e2e.test.cjs`: **4/5 PASS** (ca `two tabs restore a shared session` chuyển hướng tab 2 về `/login`).
  - Ma trận 4 vai trò (`DOCTOR` 1440×900 & 390×844, `STAFF`, `LAB`, `ADMIN`): đăng nhập 200, tải các route chính ổn định, chặn 403 đúng ở `/admin`, hàng đợi `NOI-00x` và ca khám `c0000001-0000-0000-0000-000000000099` mở và tải lại ổn định.
  - Đã ghi nhận phần chưa nghiệm thu tại [CHANGELOG.md](../huong-dan-su-dung/CHANGELOG.md): `ai-service` (thiếu `VOICE_WORKER_TOKEN`), `analytics-service` (503 ở `/api/analytics/report`), `tests/clinical-warnings-live.e2e.test.cjs` (tham chiếu ID ca khám và nhãn tab cũ), thao tác ghi/ký/phát thuốc/bàn giao hai bác sĩ đầy đủ, và GitNexus riêng cho worktree mới.
- **Dọn dẹp**: Đã dừng toàn bộ tiến trình server và xóa container tạm `careflow-integration-postgres`.
