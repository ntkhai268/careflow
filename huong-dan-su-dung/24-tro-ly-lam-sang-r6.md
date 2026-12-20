[Quay về mục lục](README.md)

# R6 — trợ lý có nguồn và toa giọng nói local

Mốc21/10/2026, nguồn R6 được mang sang `feature/dangkhoii/release-r7`, nền907cba2 kèm thay đổi chưa commit/push. Runtime hiện tại và cách bàn giao xem [trang25](25-nghiem-thu-va-ban-giao-r7.md). AI chạy thử với dữ liệu tổng hợp; chuyên môn/giọng bác sĩ vẫn chưa nghiệm thu. Hospital Web: http://localhost:5173/login. Tài khoản thử chỉ xem tại [trang01](01-tai-khoan-va-du-lieu.md).

## Tra cứu hướng dẫn theo ca khám

1. ADMIN mở **Nguồn hướng dẫn AI** trong menu quản trị (`/admin/ai-sources`). Nhập tên, phiên bản, URL HTTPS kiểm chứng được và đoạn tài liệu có quyền sử dụng. Chọn khoa từ Directory thật. Nguồn giả chỉ dùng thử phải đánh dấu **Nguồn tổng hợp kiểm thử**.
2. Lưu tạo nguồn **DRAFT**. Nguồn này chưa được trợ lý sử dụng. Nội dung một phiên bản bất biến; sửa nội dung bằng cách nhập phiên bản mới.
3. Một DOCTOR khác người nhập mở **Rà soát nguồn AI** (`/dashboard/ai-sources`), đối chiếu nội dung và URL, xác nhận checkbox rồi bấm **Xác nhận đã rà soát chuyên môn**. Chỉ thao tác sau khi đã rà soát thực tế. Bấm nút trên tài liệu tổng hợp chỉ kiểm tra phần mềm, không phải nghiệm thu chuyên môn.
4. Bác sĩ mở ca đang phụ trách rồi mở biểu tượng trợ lý ở góc phải. Hỏi nội dung thuộc khoa có nguồn được duyệt. Server lấy ngữ cảnh từ Consultation/Patient, kiểm tra phân công; không lấy hồ sơ từ màn hình hay patientId do người hỏi tự gửi.
5. Kết quả hiển thị trích đoạn, phiên bản, hash, thời điểm rà soát, link nguồn, thông tin thiếu và nhãn tổng hợp nếu có. Bác sĩ chủ động đối chiếu và quyết định. Lịch sử chỉ thuộc bác sĩ/ca đó và còn trong thời hạn lưu.
6. ADMIN bấm **Ngừng dùng nguồn** để thu hồi. Hỏi lại không được dùng nguồn đã thu hồi. Lịch sử cũ vẫn giữ bản trích dẫn đến hết retention, không biến thành hướng dẫn hiện hành.

Không có nguồn đã duyệt: báo chưa sẵn sàng. Có nguồn nhưng không phù hợp: báo chưa đủ căn cứ. Sai quyền/bàn giao/mất phiên/nguồn lỗi: báo lỗi; không trả phác đồ mẫu. Có thể tiếp tục khám và nhập toa thủ công.

Đây là bộ tra cứu trích đoạn local có lọc ngữ cảnh, không phải mô hình tự suy luận/chẩn đoán. Hiện chưa có bộ tài liệu bệnh viện và bộ ca được chuyên gia duyệt để nghiệm thu chất lượng lâm sàng.

## Toa giọng nói

Xem [trang23](23-nhap-toa-giong-noi-ai.md) cho cấu hình và cách lặp lại. Luồng: bật ghi âm → **LƯU TOA NHÁP** tự dừng mic và xử lý local → sửa trên cùng toa → lưu cập nhật → ký bằng thao tác riêng. Không có màn duyệt AI bắt buộc trước khi lưu nháp.

Bản sửa24/10 cho lưu DRAFT theo tên dù chưa có mã danh mục và sửa trực tiếp từng ô. Không tự lấy thuốc gần âm đầu tiên hoặc thêm danh mục. Giao diện chỉ có một Đơn thuốc và một xác nhận toàn đơn cuối danh sách. Có thể ghi thêm nhiều lần vào cùng DRAFT, giữ chỉnh sửa cũ; lưu và kiểm tra lại toàn đơn trước khi ký. Server vẫn kiểm xác nhận thuốc kê bằng tên; xem luồng hiện tại ở trang23. Trường chưa nghe được để trống; toa nguồn AI chưa đủ liều/tần suất/thời điểm/số ngày/số lượng bị chặn ký. Lưu lại cùng job/revision trả đúng toa đã có và không ghi đè chỉnh sửa về sau.

## Điều kiện kỹ thuật và phạm vi nghiệm thu

AI ở HTTPS nội bộ8092 (stack Mac18093), worker có mTLS và token riêng. Bật riêng `CLINICAL_AI_ENABLED`/`VOICE_PRESCRIPTION_ENABLED`; mặc định tắt. Secure runtime cần `AI_CONTENT_KEY` riêng (base64 của32byte), caller credentials, truststore/keystore và DB riêng. Production DB cần `sslmode=verify-full`; không bật nguồn tổng hợp ở production. Không đưa khóa vào frontend/Git.

Nội dung tương tác được mã hóa, mặc định7ngày (cấu hình1–30); nội dung voice900giây. TTL ngăn đọc ngay khi hết hạn, job cleanup xóa nội dung sau đó. Mất key không thể đọc lại; sao lưu key an toàn cùng kế hoạch khôi phục DB. DB voice cũ có plaintext cần chuyển đổi có kiểm soát trước khi bật mã hóa; không tự nâng cấp rồi coi là đã mã hóa dữ liệu lịch sử.

Bộ thử trình duyệt dùng MediaStream tổng hợp qua MediaRecorder và ASR local; ca thử cần sửa transcript. Micro vật lý/giọng bác sĩ chưa nghiệm thu. Đã kiểm tra kỹ thuật trên dữ liệu tổng hợp; kết quả và giới hạn nằm trong [biên bản R6](../.planning/ai-service/r6-acceptance-2026-10-21.md). Chưa nghiệm thu giọng bác sĩ độc lập, chất lượng phác đồ chuyên môn, tải production hoặc reboot/restore toàn stack. Không dùng kết quả thử làm quyết định điều trị thật.


## Đánh giá Faithfulness

Phần này ghi lại lần đối chiếu prompt trước khi đổi phương pháp. Luồng hiện tại xem [RAGAS chính thức](#ragas-chính-thức); các hàm heuristic cũ không còn dùng để tạo điểm trong endpoint eval.

Bản sửa ngày 20/12/2026 trên `feature/vi/ai-service` bổ sung yêu cầu tách mệnh đề cho LLM judge trong eval service. Prompt yêu cầu chỉ lấy thông tin từ câu trả lời, mỗi mệnh đề một ý; giữ nguyên phủ định, điều kiện, mức độ chắc chắn, tên thuốc, số liệu, liều lượng, đơn vị, đường dùng, tần suất và thời gian. Câu hỏi chỉ làm rõ ngữ cảnh, không dùng để tạo thêm khẳng định. Có ví dụ minh họa tách ý nhưng giữ điều kiện chung.

Khi đánh giá lại, dùng cùng bộ Q/A/context, mô hình và cấu hình judge; kiểm tra từng mệnh đề có bị thêm ý, mất phủ định hoặc mất điều kiện/liều hay không. Chỉ so sánh điểm khi đã ghi nhận phiên bản prompt. Đã chấm lại 5 câu trả lời lưu sẵn bằng Gemini ngày 20/12/2026; đây không phải tái lập bộ pilot tháng 11 hoặc nghiệm thu runtime. Kết quả và giới hạn xem [báo cáo kiểm tra](../docs/ai-service/04-reports-and-pdfs/ragas-claim-prompt-recheck-2026-12-20.md). Nhánh dự phòng cắt câu theo dấu câu và bước kiểm chứng căn cứ giữ nguyên.


### Chạy đối chiếu

Dùng môi trường Python của eval service có các gói trong requirements.txt. Từ gốc repo, chạy lệnh dưới đây với đường dẫn kết quả mới chưa tồn tại; script không ghi đè báo cáo cũ:

```bash
python scripts/rerun_ragas_claim_prompt.py --provider gemini --model gemini-2.5-flash --gemini-diagnostic --workers 1 --output /tmp/ragas-recheck-new.json
```

Điều kiện: có khóa Gemini còn hạn mức trong `.env`, và HEAD vẫn chứa prompt tách mệnh đề cũ còn working tree chứa prompt mới. Script kiểm tra hai nguồn prompt khác nhau. Tùy chọn `--resume-from` chỉ thử lại phần thiếu; mọi điểm đã chấm được giữ nguyên, không chọn lại điểm cao. Lần chạy có phát sinh sử dụng API. Kết quả mong đợi: cả 5 ca có đủ điểm, Answer Relevance ghi `embedding_cosine`, mỗi nhánh có `fully_evaluated_cases = 5`. Nếu API lỗi, chỉ báo kết quả một phần; không coi các ca thiếu điểm là 0 hoặc báo đã đạt cả bộ. Đây là phép chấm Q/A/context lưu sẵn, không chạy luồng khám hay truy xuất DB.

### Khóa dự phòng

Eval service đọc `DEEPSEEK_API_KEY_FALLBACK` từ `.env` riêng tư. Khi gọi DeepSeek chính thất bại, dịch vụ thử khóa dự phòng khác khóa chính với cùng mô hình tại endpoint DeepSeek mặc định; nguồn chấm được ghi `DEEPSEEK_FALLBACK`. Không dùng khóa dự phòng cho endpoint tùy chỉnh hoặc khi caller cung cấp khóa riêng qua constructor. Phải khởi động lại eval service để nạp cấu hình mới. Khóa thêm ngày 20/12 ban đầu trả 402 do thiếu số dư. Sau khi người dùng nạp tiền, khóa này được chuyển thành DEEPSEEK_API_KEY ưu tiên; khóa chính cũ chuyển thành dự phòng. Kiểm tra yêu cầu nhỏ trả HTTP 200. Judge được cấu hình DeepSeek, model deepseek-reasoner; không đổi số liệu Gemini đã lưu thành số liệu DeepSeek. Không đưa giá trị khóa vào hướng dẫn, log hoặc Git.


## RAGAS chính thức

Bản ngày 20/12/2026 dùng RAGAS 0.3.9 cho Faithfulness, LLMContextPrecisionWithReference, LLMContextRecall và ResponseRelevancy. Statement generator của Faithfulness giữ các ràng buộc phủ định/điều kiện/liều/đơn vị đã bổ sung. Nguồn đưa vào judge giữ dạng `[section] content`; không tự thêm Q thành bằng chứng NLI. Reference được dùng cho Precision/Recall, không dùng câu trả lời đang chấm để thay reference.

Từ gốc repo, dùng môi trường Python riêng có các gói trong requirements.txt, chạy với đường dẫn mới chưa tồn tại:

```bash
python -m pip install -r careflow-rag-eval-service/requirements.txt
python scripts/run_official_ragas.py --output /tmp/ragas-official-new.json
```

Điều kiện: khóa Gemini trong `.env` còn hạn mức. Script cố định judge `gemini-2.5-flash`, embedding `gemini-embedding-001` và dùng 5 Q/A/context/reference trong JSON lịch sử; không sinh đáp án mới hoặc truy xuất DB. Có sử dụng API. Không ghi đè báo cáo cũ.

Nếu có lỗi, dùng đường dẫn đầu ra mới và `--resume-from /tmp/ragas-official-new.json`; script xác nhận cùng SHA input và cấu hình, giữ nguyên các metric đã thành công kể cả điểm thấp, chỉ chạy phần còn thiếu. Kết quả mong đợi: `status = COMPLETE`; cả 4 chỉ số có `completed = 5`, `total = 5`; nhãn và lý do nằm ở `cases[].details`, prompt/response ở `judge_calls`, vector ở `embedding_calls`. Nếu chưa đủ thì báo thiếu, không thay bằng 0 hoặc điểm khớp từ. Không tự thay reference sau khi xem điểm.

Lần đã hoàn tất có F=0,7000; Precision=0,8000; Recall=0,5333; Relevance=0,8794. Ngưỡng hiện tại F≥0,95, P≥0,80, R≥0,90, A≥0,85; không ca nào vượt đủ cả bốn. Đây là ngưỡng nội bộ, không phải chứng nhận lâm sàng. Điểm và nhãn đã được phát lại từ dữ liệu lưu để kiểm chứng. Xem [báo cáo](../docs/ai-service/04-reports-and-pdfs/ragas-official-2026-12-20.md) và [HTML trình bày](../docs/presentation/CareFlow-danh-gia-RAG.html#ragas).

Trong [bảng cải thiện RAGAS](../docs/presentation/CareFlow-danh-gia-RAG.html#ragas-actions), cột “Ý nghĩa và hành động cụ thể” giải thích từng chỉ số trước khi nêu cách cải thiện. Precision xét thứ hạng đoạn hữu ích; Relevance là điểm tương đồng, không phải tỷ lệ câu trả lời đúng. Faithfulness và Recall là trung bình tỷ lệ theo từng ca, cần đọc cùng nhãn và nguồn.

Để dùng phương pháp mới ở API, cài requirements vào môi trường server, chọn judge khả dụng qua `LLM_JUDGE_PROVIDER`/`LLM_JUDGE_MODEL` rồi restart eval service. Sau khi nạp tiền, DeepSeek đã được đặt ưu tiên và kiểm tra HTTP 200; lần chấm trong bảng trên vẫn dùng Gemini, chưa chạy lại bằng DeepSeek. Chưa restart/deploy runtime. `POST /api/eval/run` trả thêm `metric_details` để biết biến thể, nhãn và ngưỡng; `PASS` yêu cầu đủ bốn ngưỡng, thiếu reference không có Recall nên không đạt đủ bốn. Tóm tắt mới lưu riêng tại `clinical_ragas_official_benchmark_results.json`, không ghi đè JSON lịch sử. Lỗi judge/embedding trả 503; không trả điểm heuristic thay thế.


## ARES sau sửa

Bản ngày 20/12/2026 sửa đọc verdict, snapshot bằng chứng và CI phụ. Có thể dùng nhãn AI khi chưa có chuyên gia, nhưng kết quả phải ghi **PPI theo tham chiếu AI, chưa xác nhận chuyên gia**. AI tạo dữ liệu huấn luyện theo ARES không tự trở thành người chấm chuyên gia của PPI.

Từ gốc repo, trong môi trường Python riêng đã cài requirements.txt, chạy:

```bash
python scripts/recheck_ares_integrity.py --output-dir /tmp/ares-recheck-new
```

Điều kiện: khóa DeepSeek ưu tiên còn số dư và Gemini còn hạn mức trong `.env`. Script tạo 30 tham chiếu AI chấm mù bằng Gemini 2.5 Flash; DeepSeek Reasoner chấm 100 đầu ra V6 lưu sẵn và 20 hard-negative riêng. Không sinh câu trả lời mới hoặc gọi retrieval live. Có sử dụng API.

Nếu lỗi tạm thời, chạy lại cùng thư mục để chỉ thử lại lượt chưa hoàn tất; script giữ mọi kết quả thành công dù thấp. Nếu source code hoặc input đã đổi, phải dùng thư mục mới; không ép dùng lại cache. Kết quả mong đợi: state có đủ 150 lượt COMPLETE, không có tài liệu bị cắt, 30 hash nhãn/snapshot khớp; xuất ai_reference_30.json, ppi_report.json, hard_negative_report.json. Trước khi dùng điểm, đọc reference_label_source, independent_expert_labels_verified và trạng thái từng lượt.

Nhãn mới có label_source=ai, model, raw prompt/response và snapshot_sha256. Gemini không thấy nhãn cũ, verdict DeepSeek, expected labels hay few-shot của judge. Cả hai AI có thể cùng sai. Các tên human_* / gold_doctor_mean được giữ vì tương thích schema, không có nghĩa bác sĩ đã chấm.

Ở API V2, đủ ba chiều label Yes/No hợp lệ, confidence hữu hạn [0,1] và reasoning mới được nhận. JSON sai thử lại rồi 503; không mặc định Yes. Evidence quá dài trả lỗi, không âm thầm cắt. Nhãn có hash khác đầu vào bị từ chối. Reference/đầu ra không cùng phiên bản phải gán nhãn lại, không chỉ ghép theo case_id.

Lần đã hoàn tất: PPI Context Relevance 0,8429, Faithfulness 0,8238, Relevance 0,9333 theo nhãn AI. Bộ hard-negative bắt Faithfulness 20/20 nhưng đúng cả ba chiều 5/20; riêng Relevance chỉ 5/20, vẫn cần rà rubric/nhãn trên bộ phát triển khác. Không công bố judge đã tốt toàn diện hoặc kết quả lâm sàng được cải thiện.

[Báo cáo phương pháp/kết quả](../docs/ai-service/04-reports-and-pdfs/ares-integrity-2026-12-20.md) · [HTML](../docs/presentation/CareFlow-danh-gia-RAG.html#ares). Chưa restart/deploy service; cần triển khai cùng code và cấu hình trước khi nghiệm thu runtime.

### Đọc kết quả ARES

Trong [bảng diễn giải ARES](../docs/presentation/CareFlow-danh-gia-RAG.html#ares-actions), đối chiếu từng điểm với CI, phân bố nhãn và kết quả kiểm định judge. PPI là ước lượng tỷ lệ đạt tiêu chí nhị phân theo tham chiếu AI; không phải phần trăm mệnh đề đúng và không dùng ngưỡng RAGAS để kết luận đạt. Relevance PPI 0,9333 phải đọc cùng mức khớp 5/20 ca bẫy; cần thống nhất rubric/nhãn trên bộ phát triển riêng trước khi dùng điểm để định hướng sửa nội dung.

Bảng nêu hành động và cách kiểm tra cho ba chỉ số, accuracy/Kappa và CI. Các hành động là đề xuất, chưa triển khai. Muốn kiểm chứng cải thiện retrieval hoặc câu trả lời phải chạy pipeline để lấy đầu ra mới, lưu hash và gán nhãn theo snapshot mới; chấm lại đầu ra cũ chỉ kiểm cách đánh giá.

### Slide phụ lục

Bản [PowerPoint bảo vệ](../docs/presentation/DATN_C06-bao-ve-14-slide.pptx) bổ sung bốn trang theo kết quả 20/12/2026: **58** kết quả RAGAS, **59** ý nghĩa/hướng tiếp theo RAGAS, **60** kết quả ARES/PPI, **61** ý nghĩa/hướng tiếp theo ARES. Bảng kết quả là ảnh lấy từ bảng HTML hiện tại; bảng diễn giải rút gọn để trình chiếu theo cột Chỉ số hiện tại / Ý nghĩa / Hướng tiếp theo / Kiểm tra lại. Ảnh và bản xem trước nằm trong [thư mục phụ lục](../docs/presentation/phu-luc-rag-2026-12-20/). Các trang cũ giữ nguyên; dùng ngày và phạm vi trên trang mới để phân biệt với pilot trước. Chưa kiểm tra mở trực tiếp bằng Microsoft PowerPoint/Canva.

### Hiểu phép tính PPI

Đọc [PPI từng bước](../docs/presentation/CareFlow-danh-gia-RAG.html#ares-ppi): ví dụ giả định 5 ca ghép cặp để tính độ lệch, 10 ca khác để tính tỷ lệ đạt thô rồi hiệu chỉnh. Đối chiếu tiếp với số thật Faithfulness: judge 28/30 so với tham chiếu AI 30/30; nhóm còn lại judge 53/70; PPI = 53/70 − (−2/30) = 0,8238. Ví dụ nhỏ không phải dữ liệu thực nghiệm. CI giải thích bằng điểm trung tâm và biên sai số; công thức kỹ thuật nằm trong phần mở rộng. Không cần chạy API để đọc ví dụ.
