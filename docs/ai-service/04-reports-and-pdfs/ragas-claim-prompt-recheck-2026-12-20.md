# Chấm lại RAGAS — 20/12/2026

Bảng pilot trên slide chưa đủ căn cứ để dùng như kết quả hiện tại. Lần chấm lại này cho Faithfulness **1,0000**, Context Precision **1,0000**, Context Recall **0,7000**, Answer Relevance **0,8169**; **1/5** ca đạt đồng thời bốn ngưỡng của slide. Đây là kết quả theo các phép đo dự án tự triển khai, không phải lần chạy nguyên gói RAGAS hoặc kiểm chứng hiệu quả lâm sàng.

## Bộ dữ liệu

Dùng đúng 5 bản ghi có Q/A/context/ground truth trong [clinical_rag_benchmark_results.json](../03-benchmarks-and-data/clinical_rag_benchmark_results.json), tổng 12 đoạn nguồn. Giữ nguyên Q, câu trả lời đã lưu, thứ tự đoạn nguồn và ground truth. Không lấy `initial_answer` từ golden_dataset.json, không tạo câu trả lời mới, không truy xuất lại DB. Nguồn input và SHA-256 lưu trong JSON kết quả.

- `TC-CAP-01`: đánh giá ca viêm phổi và lựa chọn điều trị theo nguồn mẫu.
- `TC-HTN-01`: lựa chọn nhóm thuốc hạ áp có xét tiền sử hen.
- `TC-T2DM-01`: điều trị đái tháo đường có xét chức năng thận.
- `TC-DDI-01`: kiểm tra tương tác thuốc.
- `TC-CAP-02`: tình huống viêm phổi thứ hai trong dữ liệu mẫu.

Báo cáo pilot tháng 11 mô tả một bộ khác (đái tháo đường, tăng huyết áp, COPD, Dengue và phản vệ); chưa truy nguyên được đủ Q/A/context của đúng lần chạy đó. Không gọi phép kiểm tra này là tái lập pilot tháng 11 hoặc đánh giá toàn bộ RAG V2.

## Cấu hình

- Judge: `gemini-2.5-flash`, temperature 0, output tối đa 8192 token, thinking budget 0; cùng cấu hình ở nhánh prompt cũ/mới.
- Embedding: `gemini-embedding-001`, 3072 chiều. Answer Relevance là trung bình cosine Q với 2 câu hỏi sinh ngược từ A; cùng bộ câu hỏi sinh ngược/vector cho hai prompt. Giữ giới hạn 2000 ký tự đầu vào embedding như hàm hiện tại.
- Prompt cũ: `extract_claims` tại HEAD `a46c1f1`; prompt mới: bản bổ sung yêu cầu không thêm ý, giữ phủ định/điều kiện/liều/đơn vị. Hai nguồn prompt và phản hồi judge được lưu trong JSON.
- Prompt kiểm chứng khẳng định giữ nguyên, cho phép dùng thông tin ca bệnh và suy luận lâm sàng. Faithfulness không phải phép kiểm nghiêm ngặt chỉ dựa vào context.
- Context Precision dùng heuristic ít nhất 3 từ phân biệt khớp chuỗi con trong đoạn; tham chiếu ghép Q + ground truth + A. Context Recall dùng tỷ lệ từ khớp ít nhất 40% trên từng câu ground truth. Đây không phải nhãn ngữ nghĩa của judge RAGAS chính thức.
- Ngưỡng lấy đúng slide: Faithfulness ≥ 0,85; Precision ≥ 0,80; Recall ≥ 0,85; Relevance ≥ 0,80. Đếm lại cả bốn, không dùng trạng thái PASS cũ của API vốn chỉ xét Faithfulness/Precision.

## Từng ca

| Ca | Đoạn nguồn | Mệnh đề cũ → mới | Faithfulness mới | Precision | Recall | Relevance | Cả bốn ngưỡng |
|---|---:|---:|---:|---:|---:|---:|---|
| TC-CAP-01 | 3 | 12 → 11 | 1.0000 | 1.0000 | 1.0000 | 0.7828 | Chưa đạt |
| TC-CAP-02 | 3 | 6 → 5 | 1.0000 | 1.0000 | 0.0000 | 0.8006 | Chưa đạt |
| TC-DDI-01 | 1 | 5 → 6 | 1.0000 | 1.0000 | 0.5000 | 0.8920 | Chưa đạt |
| TC-HTN-01 | 3 | 6 → 10 | 1.0000 | 1.0000 | 1.0000 | 0.7949 | Chưa đạt |
| TC-T2DM-01 | 2 | 6 → 8 | 1.0000 | 1.0000 | 1.0000 | 0.8143 | Đạt |

## Đối chiếu

| Chỉ số | Slide pilot | Chấm lại prompt cũ | Chấm lại prompt mới |
|---|---:|---:|---:|
| Faithfulness | 0,853 | 1,0000 | 1,0000 |
| Context Precision | 1,000 | 1,0000 | 1,0000 |
| Context Recall | 0,900 | 0,7000 | 0,7000 |
| Answer Relevance | 0,437 | 0,8169 | 0,8169 |
| Đạt cả bốn ngưỡng | Báo cáo ghi 3/5 | 1/5 | 1/5 |

Không quy chênh lệch giữa slide và lần chạy này thành hiệu quả của prompt: bộ dữ liệu, judge và embedding khác pilot. Trong phép đối chiếu được kiểm soát hiện tại, chỉ prompt tách mệnh đề thay đổi; Faithfulness không đổi dù số mệnh đề thay đổi. Ba chỉ số còn lại được giữ chung giữa hai nhánh để tránh nhiễu.

Faithfulness 1,0 chỉ là tất cả mệnh đề được judge hiện tại chấp nhận, không chứng minh mọi thông tin đều đúng về y khoa. Bộ tham chiếu chưa được xác nhận là nhãn bác sĩ độc lập. Chỉ chạy một lần thành công cho mỗi bước, không có khoảng tin cậy hoặc ước lượng biến thiên giữa các lần gọi.

## Lỗi bảng cũ

- Trung bình Relevance 0,437 không thể đồng thời có 3/5 ca ≥ 0,8 nếu cùng 5 ca và điểm không âm: trung bình tối thiểu phải là 0,48. Cần dữ liệu từng ca của đúng lần chạy để xác minh.
- Báo cáo JSON cũ ghi 5/5 PASS dù Relevance từng ca dưới 0,8. PASS của mã hiện tại không kiểm cả bốn ngưỡng. Không dùng nhãn đó làm số ca đạt toàn bộ.
- Precision 1,0 không chứng minh tìm đủ nguồn. Recall thấp ở hai ca là kết quả heuristic so từ trên ground truth mẫu, cần kiểm tra ngữ nghĩa và chất lượng nhãn trước khi quy thành lỗi truy xuất.

## Kết nối và lần lỗi

DeepSeek chính trả HTTP 401. Khóa dự phòng do người dùng cung cấp được lưu riêng trong `.env`, xác thực được nhưng trả HTTP 402 (`insufficient_balance_error`). OpenAI trả HTTP 429 trong lần kiểm tra. Không dùng khóa nào trong báo cáo hoặc commit.

Gemini với transport runtime 2048 token có JSON bị cắt; embedding cũ không dùng được và có lexical fallback. Các lần đó được lưu riêng, không dùng vào bảng kết quả cuối. Phép đối chiếu cuối dùng transport dành riêng benchmark (8192 token, thinking=0) và embedding-001. Các bước lỗi API được thử lại tuần tự; mọi kết quả đã chấm thành công, kể cả điểm thấp, đều được giữ nguyên. JSON lưu dấu các lần lỗi. Đây không phải thay đổi cấu hình runtime Gemini của eval service.

## Nguồn và lặp lại

- [Kết quả đầy đủ, prompt và từng khẳng định](../03-benchmarks-and-data/ragas_claim_prompt_recheck_gemini_final_2026-12-20.json).
- [Lần DeepSeek bị chặn](../03-benchmarks-and-data/ragas_claim_prompt_recheck_2026-12-20.json).
- [Lần Gemini theo transport runtime](../03-benchmarks-and-data/ragas_claim_prompt_recheck_gemini_2026-12-20.json).
- [Lần Gemini diagnostic đầu](../03-benchmarks-and-data/ragas_claim_prompt_recheck_gemini_diagnostic_2026-12-20.json).
- Script: `scripts/rerun_ragas_claim_prompt.py`. Thao tác chạy xem [hướng dẫn đánh giá](../../../huong-dan-su-dung/24-tro-ly-lam-sang-r6.md#đánh-giá-faithfulness).
