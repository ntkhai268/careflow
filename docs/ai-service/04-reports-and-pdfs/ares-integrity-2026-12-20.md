# ARES sau sửa — 20/12/2026

Đã sửa các lỗi kiểm verdict, bằng chứng và thống kê; chạy xong **30 lượt tạo nhãn AI + 100 ca V6 + 20 hard-negative**. Chỉ số PPI hiệu chỉnh theo **nhãn AI mới**, không phải nhãn chuyên gia. Không sinh lại câu trả lời hoặc đo lại retrieval của hệ thống đang chạy.

## Kết quả

Judge DeepSeek Reasoner, nhãn tham chiếu Gemini 2.5 Flash chấm mù, cùng snapshot Q/Document/Answer. 30 labeled/70 unlabeled không trùng.

| Tiêu chí | Judge thô 70 ca | PPI theo nhãn AI | CI xấp xỉ 95% | Khớp AI 30 ca | Kappa |
|---|---:|---:|---|---:|---:|
| Context Relevance | 0.8429 | 0.8429 | [0.7576, 0.9281] | 100.00% | 1.0000 |
| Answer Faithfulness | 0.7571 | 0.8238 | [0.6894, 0.9582] | 93.33% | 0.0000 |
| Answer Relevance | 1.0000 | 0.9333 | [0.8441, 1.0000] | 93.33% | 0.0000 |

20 ca hard-negative: bắt lỗi Faithfulness **20/20**; đúng cả ba chiều **5/20**. Từng chiều: Context Relevance 18/20, Faithfulness 20/20, Answer Relevance 5/20. Không diễn giải catch-rate 100% là judge tốt toàn diện.

## Đã sửa và bằng chứng

- **Verdict:** JSON thiếu label trước đây vẫn thành Yes. Nay bắt đủ ba chiều, enum Yes/No, confidence hữu hạn [0,1] và lý do không rỗng; invalid được thử lại rồi báo lỗi. Không tự chấm đạt khi parse thất bại.
- **Bằng chứng:** bỏ heading SQL “xác định 100%”, không gọi cờ abstained là chứng nhận an toàn; giữ hồ sơ/SQL/phác đồ riêng. Tài liệu vượt giới hạn bị từ chối thay vì bị cắt mất đuôi. Lưu snapshot judge đọc và hash; nhãn có hash khác bị từ chối.
- **Nhãn đúng snapshot:** phát hiện bộ nhãn 03/12 không gắn hash, trong khi 26/30 câu trả lời và 11/30 bộ nguồn khác snapshot cùng commit. Không dùng lại các nhãn đó như nhãn hiện tại. Đã tạo 30 tham chiếu AI chấm mù mới, giữ nguyên file trước.
- **CI phụ:** sửa lower-bound nhị thức dùng CDF(k−1), đối chiếu Clopper–Pearson SciPy ở biên và ở giữa. Trường hợp 20/30: cận dưới 0.471880; mã trước là 0.506041. Đây là sửa classical CI phụ, không tự thay công thức PPI chính.
- **Dữ liệu thống kê:** từ chối vector rỗng, không hữu hạn, lệch kích thước, reference không nhị phân, dự đoán ngoài [0,1], split overlap và ID lặp. Lưu PPI/CI trước khi chặn [0,1]; ghi AI_REFERENCE và independent_expert_labels_verified=false. Các tên gold_doctor_mean/human_* chỉ còn là alias schema tương thích, không là chứng cứ chuyên gia.
- **Kiểm thử:** ban đầu 16/18 test mới tái hiện lỗi; sau sửa, toàn bộ 100 test eval service qua. Bộ test mã khác với bộ 100 ca V6 đã chấm qua API thật.

Các thay đổi làm phép đo rõ ràng và tránh lỗi xác định. Không khẳng định chất lượng nội dung RAG đã tăng: đầu ra được giữ nguyên, bộ nhãn và cách đánh giá đã thay đổi.

## 30 nhãn AI được tạo thế nào?

1. Chọn đúng 30 ares_split=labeled trong clinical_golden_dataset_v2.json; lấy câu hỏi và đầu ra V6/nguồn đã lưu.
2. Tạo Document theo các phần hồ sơ đầu vào, SQL, cảnh báo và phác đồ với heading trung lập. Lưu Q/Document/Answer và SHA-256.
3. Gemini 2.5 Flash chấm ba tiêu chí nhị phân cùng confidence/lý do; không thấy nhãn cũ, expected labels, verdict DeepSeek hoặc few-shot của judge. Đây là AI gán nhãn, không có bác sĩ giả định.
4. Lưu raw prompt/response, model, label_source=ai và snapshot_sha256 cho mỗi ca. DeepSeek chấm 100 triplet riêng; trước tính PPI kiểm 30 hash khớp.

Bộ trước chỉ có metadata xuất 03/12, ghi chú “AI đánh giá độc lập”, và script xuất phiếu chấm mù. Không tìm thấy model/prompt/lệnh tạo từng nhãn lúc đó, nên không nói đã tái lập được đầy đủ quá trình cũ. Bằng chứng truy nguyên nằm trong reference_provenance.json.

ARES gốc dùng synthetic data để fine-tune judge và có nhãn người chấm cho PPI. Không có căn cứ coi bước sinh dữ liệu tổng hợp đó là phương pháp tạo nhãn AI tương đương chuyên gia. Cách dùng AI reference ở đây là biến thể thực nghiệm; khác model và chấm mù giảm leak nhưng không bảo đảm hai AI không cùng sai.

## Còn hạn chế

- Tham chiếu AI Faithfulness của 30 ca đều là Yes. Khớp 93.33% nhưng Kappa 0 không kiểm chứng tốt khả năng phân biệt ca âm/dương ở tập hiệu chỉnh.
- Answer Relevance trên hard-negative chỉ khớp 5/20. Rubric hiện có yêu cầu thông tin “đúng, an toàn”, trong khi nhiều expected labels coi câu trả lời sai nhưng đúng chủ đề vẫn relevant. Cần rà định nghĩa/rubric và nhãn trên bộ phát triển khác. Lần này giữ rubric đã cố định; không sửa sau khi xem điểm rồi công bố lại cùng test là kiểm định mù.
- PPI/CI dựa vào nhãn đang dùng và giả định đại diện/lấy mẫu; không tự hiệu chỉnh được sai lệch của chính tham chiếu AI. Tập 100 ca chia theo nhóm cố định, chưa chứng minh là mẫu ngẫu nhiên của bệnh nhân thật. Chưa có xác nhận hiệu quả lâm sàng.
- Prompted LLM judge, chưa fine-tune lightweight judges như toàn bộ pipeline ARES gốc.
- Snapshot là dữ liệu judge được cung cấp, ghép từ trường đã lưu; không khẳng định đã khôi phục nguyên văn prompt của mô hình lúc sinh câu trả lời.

## Dấu vết và phạm vi

150/150 lượt hoàn tất. Hai lượt lỗi kỹ thuật (Gemini reference CLI-002 và DeepSeek CLI-025) được thử lại với cùng model/prompt/snapshot; mọi kết quả thành công giữ nguyên. State lưu lần lỗi. Khi đang chạy, API được bổ sung kiểm hash trước judge; không đổi cách ghép Document. Đã kiểm toàn bộ 100 snapshot không đổi và ghi compatible_source_updates trong state trước tổng hợp. Hash parser/statistics/dự đoán giữ nguyên.

Chưa restart/deploy service. Chưa sửa PPTX hoặc commit/push. Cách chạy/lặp lại ở hướng dẫn sử dụng chuẩn.

## Nguồn

- [PPI sau sửa](../03-benchmarks-and-data/ares_integrity_2026-12-20/ppi_report.json).
- [30 nhãn AI mới](../03-benchmarks-and-data/ares_integrity_2026-12-20/ai_reference_30.json).
- [Provenance](../03-benchmarks-and-data/ares_integrity_2026-12-20/reference_provenance.json).
- [Hard-negative](../03-benchmarks-and-data/ares_integrity_2026-12-20/hard_negative_report.json).
- [State: snapshot/prompt/response/lần lỗi](../03-benchmarks-and-data/ares_integrity_2026-12-20/state.json).
- [Bài ARES](https://aclanthology.org/2024.naacl-long.20/) và [repo tác giả](https://github.com/stanford-futuredata/ARES).
- [Hướng dẫn](../../../huong-dan-su-dung/24-tro-ly-lam-sang-r6.md#ares-sau-sửa).
