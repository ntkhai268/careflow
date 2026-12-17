# So sánh chính sách hàng đợi

Ngày 16/12/2026 · [Dữ liệu 162 dòng](queue-simulation.csv) · [Mã mô phỏng](../../careflow-queue-service/src/test/java/com/careflow/queue/service/QueueSimulationTest.java)

## Phương pháp

- Mỗi phòng có 1 bác sĩ và 50 lượt trong 480 phút, tương ứng 2, 10 và 20 phòng. Ba lần thử với hạt giống 17, 42 và 91. Từng cặp chính sách dùng cùng thời điểm đến, thời lượng, nhóm, ưu tiên và khả năng lỡ lượt.
- Khoảng 50% có lịch, 30% trực tiếp, 20% đọc kết quả. Với khám ban đầu, xác suất ưu tiên là 1/8. Thời lượng khám 6–15 phút, đọc kết quả 3–7 phút. Khoảng 1/30 số lượt vắng khi gọi lần đầu, tiêu tốn 1 phút và quay lại sau 10 phút. Không mô phỏng thời gian di chuyển, mời sớm hay bước giữ suất lúc đăng ký.
- FIFO chọn lượt đủ điều kiện đã chờ lâu nhất. Hai chế độ còn lại dùng trực tiếp ConsultationQueueScheduler. Cố định 1:1:1. Chế độ động sử dụng ngưỡng P/N/R mặc định 15/45/20 phút. Kịch bản can thiệp giả định cứ lần thứ 5 bác sĩ chọn người mới nhất trong nhóm đủ điều kiện.
- Thời gian chờ tính từ khi đến đến khi bắt đầu phục vụ, kể cả đến sớm hoặc lỡ lượt. Mỗi ô là trung bình cộng của ba thống kê theo từng lần chạy, ngoại trừ cột tối đa lấy giá trị lớn nhất. Trung vị và P95 dùng thứ hạng làm tròn lên. Chưa phục vụ là số lượt chưa bắt đầu trước khi hết 480 phút. Đúng khung tính trên toàn bộ lượt hẹn, kể cả chưa được phục vụ.
- Sai số ETA là trung bình sai số tuyệt đối giữa dự báo đầu tiên tại một lần ra quyết định và giờ thực tế bắt đầu. Dự báo chỉ biết những người hiện diện, giả định 10 phút khám và 5 phút đọc kết quả. Chỉ số chờ và ETA chỉ tính trên các lượt được phục vụ. Đơn vị thời gian là phút.
- Đây là dữ liệu giả lập để so sánh quy tắc chọn lượt. Số phòng tăng cùng số lượt nên kết quả không đo tải hạ tầng hoặc năng lực bệnh viện. Chưa có số đo thực tế để hiệu chỉnh dự báo.

## Gọi tự động

| Lượt | Chính sách | Nhóm | Trung vị | P95 | Tối đa | Chưa phục vụ | Đúng khung (%) | Sai số ETA |
|---:|---|---|---:|---:|---:|---:|---:|---:|
| 100 | FIFO | Có hẹn | 38.3 | 95.7 | 130.0 | 4.3 | 38.6 | 5.0 |
| 100 | Cố định | Có hẹn | 42.7 | 105.3 | 201.0 | 4.7 | 33.4 | 10.1 |
| 100 | Động | Có hẹn | 43.3 | 105.3 | 196.0 | 4.7 | 33.4 | 9.8 |
| 100 | FIFO | Trực tiếp | 29.0 | 95.0 | 105.0 | 1.3 | – | 4.7 |
| 100 | Cố định | Trực tiếp | 29.7 | 107.3 | 128.0 | 1.3 | – | 9.6 |
| 100 | Động | Trực tiếp | 29.3 | 101.7 | 128.0 | 1.3 | – | 8.9 |
| 100 | FIFO | Đọc kết quả | 34.3 | 87.3 | 105.0 | 2.0 | – | 4.5 |
| 100 | Cố định | Đọc kết quả | 8.3 | 29.7 | 43.0 | 0.0 | – | 1.0 |
| 100 | Động | Đọc kết quả | 9.3 | 44.3 | 67.0 | 0.0 | – | 1.9 |
| 500 | FIFO | Có hẹn | 33.0 | 90.3 | 168.0 | 10.7 | 48.6 | 4.9 |
| 500 | Cố định | Có hẹn | 35.7 | 104.3 | 201.0 | 12.7 | 45.9 | 9.0 |
| 500 | Động | Có hẹn | 36.0 | 100.7 | 196.0 | 12.3 | 45.6 | 8.5 |
| 500 | FIFO | Trực tiếp | 33.7 | 93.3 | 157.0 | 8.7 | – | 5.0 |
| 500 | Cố định | Trực tiếp | 31.7 | 104.3 | 203.0 | 10.7 | – | 9.2 |
| 500 | Động | Trực tiếp | 32.0 | 101.0 | 193.0 | 10.3 | – | 8.5 |
| 500 | FIFO | Đọc kết quả | 35.3 | 93.0 | 197.0 | 9.0 | – | 6.3 |
| 500 | Cố định | Đọc kết quả | 9.0 | 36.7 | 75.0 | 0.3 | – | 1.9 |
| 500 | Động | Đọc kết quả | 10.0 | 44.0 | 124.0 | 1.0 | – | 2.5 |
| 1000 | FIFO | Có hẹn | 34.0 | 85.3 | 168.0 | 17.0 | 48.7 | 4.9 |
| 1000 | Cố định | Có hẹn | 36.7 | 102.0 | 203.0 | 19.3 | 45.1 | 8.9 |
| 1000 | Động | Có hẹn | 36.3 | 99.0 | 203.0 | 19.0 | 45.3 | 8.4 |
| 1000 | FIFO | Trực tiếp | 35.3 | 95.0 | 157.0 | 18.0 | – | 5.3 |
| 1000 | Cố định | Trực tiếp | 33.3 | 106.3 | 203.0 | 20.3 | – | 9.2 |
| 1000 | Động | Trực tiếp | 32.7 | 105.0 | 193.0 | 20.3 | – | 8.5 |
| 1000 | FIFO | Đọc kết quả | 36.3 | 94.0 | 197.0 | 12.7 | – | 6.1 |
| 1000 | Cố định | Đọc kết quả | 8.0 | 35.0 | 75.0 | 0.3 | – | 1.9 |
| 1000 | Động | Đọc kết quả | 10.3 | 45.0 | 124.0 | 1.3 | – | 2.6 |

## Bác sĩ can thiệp

| Lượt | Chính sách | Nhóm | Trung vị | P95 | Tối đa | Chưa phục vụ | Đúng khung (%) | Sai số ETA |
|---:|---|---|---:|---:|---:|---:|---:|---:|
| 100 | FIFO | Có hẹn | 39.7 | 112.0 | 157.0 | 4.3 | 41.8 | 17.2 |
| 100 | Cố định | Có hẹn | 41.0 | 125.7 | 157.0 | 4.7 | 39.8 | 22.1 |
| 100 | Động | Có hẹn | 41.0 | 119.3 | 155.0 | 4.7 | 37.9 | 21.0 |
| 100 | FIFO | Trực tiếp | 26.3 | 119.0 | 131.0 | 1.0 | – | 16.9 |
| 100 | Cố định | Trực tiếp | 22.3 | 111.7 | 145.0 | 1.0 | – | 21.2 |
| 100 | Động | Trực tiếp | 20.3 | 105.0 | 143.0 | 1.0 | – | 20.2 |
| 100 | FIFO | Đọc kết quả | 30.0 | 113.7 | 134.0 | 1.7 | – | 17.0 |
| 100 | Cố định | Đọc kết quả | 7.3 | 44.0 | 58.0 | 0.0 | – | 3.5 |
| 100 | Động | Đọc kết quả | 10.3 | 52.3 | 78.0 | 0.0 | – | 4.2 |
| 500 | FIFO | Có hẹn | 33.7 | 103.0 | 176.0 | 14.0 | 48.4 | 13.4 |
| 500 | Cố định | Có hẹn | 34.0 | 120.3 | 219.0 | 14.3 | 48.6 | 19.4 |
| 500 | Động | Có hẹn | 35.0 | 119.3 | 221.0 | 13.7 | 46.9 | 18.0 |
| 500 | FIFO | Trực tiếp | 25.3 | 111.3 | 167.0 | 7.7 | – | 17.3 |
| 500 | Cố định | Trực tiếp | 19.3 | 118.0 | 195.0 | 8.3 | – | 20.3 |
| 500 | Động | Trực tiếp | 19.0 | 115.3 | 174.0 | 8.3 | – | 20.2 |
| 500 | FIFO | Đọc kết quả | 28.0 | 106.3 | 197.0 | 5.3 | – | 17.9 |
| 500 | Cố định | Đọc kết quả | 7.7 | 38.3 | 90.0 | 0.0 | – | 4.8 |
| 500 | Động | Đọc kết quả | 10.3 | 55.0 | 153.0 | 0.7 | – | 6.8 |
| 1000 | FIFO | Có hẹn | 33.7 | 99.7 | 217.0 | 24.0 | 49.5 | 13.1 |
| 1000 | Cố định | Có hẹn | 34.0 | 116.7 | 219.0 | 24.3 | 47.9 | 18.5 |
| 1000 | Động | Có hẹn | 34.7 | 114.7 | 238.0 | 23.7 | 47.2 | 17.7 |
| 1000 | FIFO | Trực tiếp | 27.0 | 110.7 | 167.0 | 14.7 | – | 16.6 |
| 1000 | Cố định | Trực tiếp | 21.3 | 122.7 | 195.0 | 15.7 | – | 20.4 |
| 1000 | Động | Trực tiếp | 22.0 | 117.0 | 174.0 | 16.0 | – | 19.8 |
| 1000 | FIFO | Đọc kết quả | 27.7 | 105.7 | 197.0 | 8.3 | – | 16.8 |
| 1000 | Cố định | Đọc kết quả | 7.3 | 36.7 | 90.0 | 0.0 | – | 4.4 |
| 1000 | Động | Đọc kết quả | 9.7 | 52.0 | 153.0 | 0.7 | – | 6.4 |
