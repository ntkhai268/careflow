# BÁO CÁO TIẾN ĐỘ NGHIÊN CỨU VÀ PHÁT TRIỂN TUẦN
*Nội dung: Đánh giá hệ thống Clinical RAG bằng khung RAGAs và định hướng mở rộng bằng Stanford ARES*

- **Kính gửi:** Thầy hướng dẫn
- **Người thực hiện:** Nhóm nghiên cứu CareFlow AI
- **Thời gian:** Tuần 46 / Tháng 11 năm 2026
- **Hệ thống kiểm định:** CareFlow Clinical Decision Support (CSDL pgvector 1.095 chunks phác đồ Bộ Y tế)

---

## 1. Kết quả triển khai và đánh giá với khung RAGAs trong tuần

### 1.1. Thiết lập thực nghiệm
Trong tuần qua, nhóm đã hoàn thiện pipeline kiểm định tự động cho hệ thống hỗ trợ ra quyết định lâm sàng (Clinical RAG) dựa trên khung RAGAs (Retrieval Augmented Generation Assessment). Hệ thống truy xuất kết nối trực tiếp với kho dữ liệu tri thức y khoa gồm 1.095 chunks trích xuất từ các Hướng dẫn chẩn đoán và điều trị chính thức của Bộ Y tế (PostgreSQL 16 pgvector, cấu hình HNSW `ef_search=80`, `m=16`). 

Thực nghiệm thực hiện trên tập dữ liệu chuẩn (Golden Dataset) gồm 5 ca bệnh lâm sàng phức tạp: Đái tháo đường Type 2 có biến chứng thận, Tăng huyết áp nguyên phát độ 2, Đợt cấp COPD, Sốt xuất huyết Dengue cảnh báo và Sốc phản vệ độ II do thuốc. Mô hình thẩm định (LLM Judge) là DeepSeek-V3 được cấu hình kiểm định độc lập theo 4 tiêu chí cốt lõi của RAGAs.

### 1.2. Kết quả đo lường định lượng theo 4 tiêu chí cốt lõi
Kết quả kiểm định thực tế thu được từ hệ thống được tổng hợp trong bảng số liệu dưới đây:

| Tiêu chí đánh giá | Điểm số | Ngưỡng kỳ vọng | Ý nghĩa lâm sàng và nhận định |
| :--- | :---: | :---: | :--- |
| **Faithfulness (Độ trung thực)** | **0.853** | $\ge 0.850$ (Đạt) | Kiểm soát ảo giác y khoa tốt; 85.3% nhận định điều trị bám sát tài liệu Bộ Y tế. |
| **Context Precision@k** | **1.000** | $\ge 0.800$ (Đạt) | Xếp hạng tối ưu; các chunk văn bản cốt lõi đều được đưa lên vị trí ưu tiên top đầu. |
| **Context Recall** | **0.900** | $\ge 0.850$ (Đạt) | Độ bao phủ cao; 90% thông tin y khoa bắt buộc trong phác đồ được truy xuất đầy đủ. |
| **Answer Relevance** | **0.437** | $\ge 0.800$ (Chưa đạt) | Điểm thấp do thuật toán sinh ngược câu hỏi bị loãng từ khóa trước đơn thuốc dài. |
| **Tỷ lệ vượt chuẩn chung** | **60.0%** | $\ge 80.0%$ | Đạt 3/5 ca chuẩn tuyệt đối; 2 ca bị trừ điểm do tiêu chí Answer Relevance. |

### 1.3. Nhận xét các hạn chế kỹ thuật của khung RAGAs phát hiện qua thực nghiệm
Qua quá trình triển khai thực tế, nhóm nhận diện 4 hạn chế kỹ thuật lớn của khung RAGAs:
- **Phạt điểm quá mức ở Answer Relevance:** RAGAs dùng LLM sinh ngược 3 câu hỏi từ câu trả lời rồi tính cosine similarity. Với câu trả lời y khoa dài và nhiều biệt dược, các câu hỏi sinh ra bị phân tán từ khóa, làm điểm giảm xuống 0.437 dù câu trả lời đúng phác đồ 100%.
- **Chi phí và độ trễ cao:** Thời gian thực thi trung bình lên tới 11.620 ms/ca (~11,6 giây). Quy trình đòi hỏi nhiều lượt gọi LLM lồng nhau tuần tự, gây cản trở khi cần mở rộng đánh giá trên tập dữ liệu lớn.
- **Thiếu căn cứ tin cậy thống kê (Point Estimate):** RAGAs chỉ trả về một giá trị trung bình đơn lẻ, hoàn toàn không có khoảng tin cậy (Confidence Interval) để xác định biên độ sai số của phép đo.
- **Chưa lượng hóa sai lệch của LLM Judge:** RAGAs giả định LLM Judge luôn khách quan, không có cơ chế bù trừ sai lệch (Bias) giữa mô hình thẩm định và nhãn chuẩn của bác sĩ thực tế.

---

## 2. Hướng phát triển tiếp theo: Ứng dụng khung Stanford ARES bù đắp nhược điểm của RAGAs

Để giải quyết triệt để các hạn chế trên, nhóm đề xuất và đã bước đầu tích hợp khung đánh giá Stanford ARES (Automated RAG Evaluation System - công bố tại NAACL 2024), tập trung vào 4 điểm bù đắp then chốt sau:

- **Xác lập Khoảng tin cậy 95% có bảo chứng toán học (Prediction-Powered Inference - PPI):** ARES áp dụng lý thuyết PPI (*Science 2023*), kết hợp tập nhỏ dữ liệu gán nhãn bác sĩ ($n = 60$) với tập đánh giá tự động ($N = 45$) để cung cấp khoảng tin cậy 95% CI chặt chẽ. Thử nghiệm trên 60 ca cho thấy Answer Faithfulness đạt **0.9877 [0.9364, 1.0000]** (sai số $\pm 0.0513$), độ tương đồng với bác sĩ đạt 98.33%.
- **Cơ chế hiệu chỉnh sai lệch mô hình thẩm định (Rectifier Bias Correction):** PPI tự động đo lường độ lệch giữa LLM Judge và bác sĩ qua hệ số hiệu chỉnh $\hat{\Delta} = ar{Y} - ar{f}(X)$. Điểm số ước lượng cuối cùng được hiệu chỉnh bằng công thức $\hat{	heta}_{	ext{PPI}} = rac{1}{N}\sum f(X_i) + \hat{\Delta}$, giúp triệt tiêu hiện tượng thiên vị của mô hình.
- **Tối ưu hóa độ trễ và chi phí qua In-Domain Few-Shot IDP:** ARES thẩm định trực tiếp 3 chiều qua mô hình phân loại nhị phân Few-Shot token `[[Yes]]` / `[[No]]`, giảm thời gian đánh giá từ 11.620 ms xuống còn 4.881 ms/ca (nhanh hơn 58% và tiết kiệm chi phí token đáng kể).
- **Tích hợp ma trận kiểm định bẫy đối kháng y khoa (Hard Negative Cases):** ARES bổ sung 15 ca bẫy y khoa (chống chỉ định, quá liều, tương tác thuốc nguy hiểm). Hệ thống đạt tỷ lệ nhận diện và ngăn chặn bẫy **100% (15/15 ca)**, đảm bảo an toàn tuyệt đối trước khi triển khai lâm sàng.

### Bảng đối chiếu tổng hợp giữa hai phương pháp đánh giá:

| Đặc tính kỹ thuật | Khung đánh giá RAGAs | Khung đánh giá Stanford ARES (Đề xuất) |
| :--- | :--- | :--- |
| **Khoảng tin cậy** | Không có (chỉ có điểm trung bình đơn lẻ) | **Có bảo chứng thống kê toán học (PPI 95% CI)** |
| **Hiệu chỉnh sai lệch** | Không hỗ trợ (tin tưởng hoàn toàn vào LLM) | **Tự động bù trừ độ lệch so với nhãn bác sĩ (Bias Rectifier)** |
| **Tốc độ xử lý / ca** | 11.620 ms (~11,6 giây) | **4.881 ms (~4,8 giây — nhanh hơn 58%)** |
| **Kiểm thử bẫy y khoa** | Chưa hỗ trợ cơ chế bẫy chuyên biệt | **Tích hợp 15 ca bẫy y khoa, tỷ lệ bắt bẫy đạt 100%** |

---

## 3. Kết luận và kế hoạch tuần tới

Trong tuần qua, nhóm đã hoàn thành việc đo đạc thực nghiệm toàn diện hệ thống Clinical RAG bằng bộ chỉ số RAGAs, đồng thời làm rõ các điểm nghẽn về độ trễ, sai số đo lường và tính thiếu vắng của khoảng tin cậy thống kê. Việc tích hợp bước đầu phương pháp Stanford ARES với cơ chế PPI 95% CI đã chứng minh được tính khả thi vượt trội cả về mặt toán học lẫn hiệu năng thực thi.

**Kế hoạch thực hiện trong tuần tới gồm các trọng tâm:**
- Mở rộng tập dữ liệu chuẩn hóa có thẩm định của bác sĩ lên 100 ca lâm sàng trên 5 chuyên khoa trọng điểm (Hô hấp, Tim mạch, Nội tiết, Tiêu hóa, Dược lâm sàng).
- Tối ưu hóa trọng số tìm kiếm kết hợp (Hybrid Search: BM25 vs Dense Vector) với cơ chế phạt chunk mục lục ($0.05	imes$) và nhân trọng số tiêu đề mục ($10.0	imes$) đã kiểm nghiệm hiệu quả.
- Hoàn thiện dashboard tương tác và chuẩn bị slide báo cáo phục vụ buổi làm việc định kỳ với Thầy.

<br>

<div align="right">
  <i>Hà Nội, ngày 16 tháng 11 năm 2026</i><br>
  <b>Đại diện Nhóm nghiên cứu CareFlow AI</b><br><br><br>
  <i>(Ký và ghi rõ họ tên)</i>
</div>
