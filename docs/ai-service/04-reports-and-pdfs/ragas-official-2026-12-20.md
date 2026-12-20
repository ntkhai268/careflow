# RAGAS 0.3.9 — 20/12/2026

Đã dùng trực tiếp bốn metric của thư viện RAGAS 0.3.9, thay cho cách gán nhãn Precision/Recall bằng từ khóa. Kết quả trên 5 Q/A/context/reference đã lưu: **Faithfulness 0,7000; Context Precision 0,8000; Context Recall 0,5333; Answer Relevance 0,8794. Không ca nào vượt đủ bốn ngưỡng nội bộ hiện tại.**

## Dữ liệu và cấu hình

- Input: 5 ca TC-CAP-01, TC-HTN-01, TC-T2DM-01, TC-DDI-01, TC-CAP-02 trong `clinical_rag_benchmark_results.json`, 12 đoạn nguồn. Giữ nguyên Q/A/reference, thứ tự và dữ liệu đoạn; nguồn được tuần tự hóa thành `[section] content` để giữ metadata trích dẫn. Không truy xuất DB hoặc sinh lại đáp án.
- Judge gemini-2.5-flash; temperature 0; output tối đa 8192 token; thinking budget 0. DeepSeek hiện không dùng được (primary 401, backup 402), OpenAI trả 429 khi kiểm tra trước đó. Không trộn judge giữa các metric.
- Embedding gemini-embedding-001, 3072 chiều, không cắt chuỗi đầu vào; mọi vector dùng cùng mô hình, lưu để phát lại. Answer Relevance sinh 3 câu hỏi (strictness=3).
- Metric chính thức: Faithfulness, LLMContextPrecisionWithReference, LLMContextRecall, ResponseRelevancy. Chỉ bổ sung ràng buộc bảo toàn phủ định/điều kiện/liều/đơn vị vào statement generator của Faithfulness; NLI, Precision, Recall, Relevance dùng prompt/công thức của thư viện.
- Ngưỡng nội bộ hiện tại theo config: F ≥ 0,95; Precision ≥ 0,80; Recall ≥ 0,90; Relevance ≥ 0,85. Khác ngưỡng pilot cũ; không phải tiêu chuẩn chứng nhận lâm sàng.
- Không thay lỗi API bằng điểm khớp từ. Chờ và retry lỗi tạm thời; khi tiếp tục chỉ chạy metric chưa hoàn tất, giữ nguyên mọi metric đã thành công, kể cả điểm thấp. Thời gian các lần chờ/retry không dùng làm kết quả chịu tải.

## Kết quả từng ca

| Ca | Faithfulness | Precision | Recall | Relevance | Đủ 4 ngưỡng |
|---|---:|---:|---:|---:|---|
| TC-CAP-01 | 0.3333 | 1.0000 | 0.5000 | 0.8747 | Chưa đạt |
| TC-HTN-01 | 0.6667 | 1.0000 | 1.0000 | 0.9029 | Chưa đạt |
| TC-T2DM-01 | 1.0000 | 1.0000 | 0.6667 | 0.8345 | Chưa đạt |
| TC-DDI-01 | 0.6667 | 1.0000 | 0.5000 | 0.9136 | Chưa đạt |
| TC-CAP-02 | 0.8333 | 0.0000 | 0.0000 | 0.8713 | Chưa đạt |

## Nhãn của judge

- TC-CAP-01: Precision [1, 0, 0]; Recall [1, 0].
- TC-HTN-01: Precision [1, 1, 0]; Recall [1, 1, 1].
- TC-T2DM-01: Precision [1, 0]; Recall [0, 1, 1].
- TC-DDI-01: Precision [1]; Recall [1, 0].
- TC-CAP-02: Precision [0, 0, 0]; Recall [0].

Precision vẫn có thể bằng 1 khi chỉ đoạn đầu hữu ích: CAP-01 có nhãn [1,0,0]. Điều đó không nói đã tìm đủ bằng chứng. CAP-02 có ba đoạn được judge đánh giá không phục vụ nội dung đáp án tham chiếu; Precision và Recall đều 0. Lý do cụ thể được giữ trong JSON và hiển thị ở HTML.

## Giới hạn

Đây là pilot 5 ca lưu sẵn, không phải đánh giá lại đường truy xuất đang chạy hoặc câu trả lời mới của hệ thống. Đáp án tham chiếu chưa được xác nhận đã có bác sĩ gán nhãn độc lập. Faithfulness chỉ kiểm nguồn đưa vào NLI; dữ kiện người bệnh chỉ có trong Q không tự trở thành bằng chứng của bước đó. Các ý về bệnh nhân hoặc suy luận từ câu hỏi có thể bị trừ điểm; không quy mọi điểm thấp thành sai lâm sàng. Cần đánh giá trên đúng toàn bộ ngữ cảnh thực tế của hệ thống và bộ tham chiếu được chuyên gia rà soát.

Không quy sự thay đổi từ lần chấm heuristic sang lần này thành thay đổi chất lượng câu trả lời: câu trả lời giữ nguyên, phương pháp đo thay đổi. Chỉ có một kết quả thành công cho mỗi metric của mỗi ca; chưa đo biến thiên giữa các lần gọi hay khoảng tin cậy. Các số liệu trước đây giữ riêng làm lịch sử.

## Kiểm chứng

Đã phát lại toàn bộ phản hồi judge và vector qua cùng thư viện RAGAS mà không gọi API, yêu cầu prompt trùng từng ký tự, điểm trùng từng chỉ số; thu đủ 12 nhãn Precision đã qua parser và các phân loại Recall. Đã xử lý trường hợp RAGAS tự sửa định dạng JSON: lưu nhãn sau parse, không bỏ mất đoạn nguồn. JSON có SHA input, nguồn code và phiên bản thư viện, prompt/response, vector, chuỗi retry và kết quả từng ca. Không chứa khóa API.

Tất cả 72 test eval service qua, gồm adapter, nhãn, thứ hạng, Recall thiếu ý, thiếu reference, lỗi embedding, bốn ngưỡng độc lập, API, retry và từ chối JSON bị cắt. Chưa restart/deploy service hoặc cập nhật PPTX.

## Nguồn

- [JSON chính thức đã hoàn tất](../03-benchmarks-and-data/ragas_official_complete_2026-12-20.json).
- [Dữ liệu lưu sẵn](../03-benchmarks-and-data/clinical_rag_benchmark_results.json).
- [Lần chấm heuristic trước đó](ragas-claim-prompt-recheck-2026-12-20.md).
- [RAGAS Context Precision](https://docs.ragas.io/en/v0.3.9/concepts/metrics/available_metrics/context_precision/).
- [RAGAS Context Recall](https://docs.ragas.io/en/v0.3.9/concepts/metrics/available_metrics/context_recall/).
- [Hướng dẫn thao tác và lặp lại](../../../huong-dan-su-dung/24-tro-ly-lam-sang-r6.md#ragas-chính-thức).
