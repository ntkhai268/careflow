# Quy chuẩn hàng đợi

Các màn hàng đợi tác nghiệp trên CareFlow Web dùng chung [QueueList](../../frontend/doctor-web/src/components/queue/QueueList.tsx), [QueueBadges](../../frontend/doctor-web/src/components/queue/QueueBadges.tsx) và [quy chuẩn nút bấm](BUTTONS.md). Phạm vi gồm Hàng đợi khám, Quầy tiếp nhận, Phát thuốc, Cận lâm sàng và bảng tóm tắt trên Tổng quan.

- Khung danh sách có tiêu đề, số lượt khi có dữ liệu và bộ lọc hoặc hành động liên quan. Bảng bắt đầu bằng **Số thứ tự**, giữ **Trạng thái** và đặt **Thao tác** cuối hàng. Cột ở giữa phục vụ công việc của vai trò, ví dụ giờ vào phòng hoặc thông tin toa.
- Số thứ tự dùng cùng kiểu trên mọi bảng. Trạng thái luôn có nhãn và chỉ báo màu. Giữ cùng màu cho cùng trạng thái, đồng thời dùng nhãn phù hợp với vai trò khi công việc khác nhau, ví dụ **Đang khám** và **Đang thực hiện**.
- **Gọi lượt tiếp theo** dùng chung nhãn, kiểu nút chính và phản hồi **Đang gọi…**. Hành động rủi ro như đánh dấu vắng mặt dùng biến thể rủi ro. Dữ liệu cần để xác minh và thao tác theo vai trò nằm trong khung chi tiết của vai trò đó.
- Trạng thái tải, danh sách rỗng và lỗi nằm ngay trong bảng. Trình đọc màn hình nhận thông báo tải hoặc lỗi. Khi màn hình hẹp, bảng cuộn ngang trong khung và phần chi tiết chuyển xuống dưới.

Patient Mobile hiển thị lượt và trạng thái theo hành trình của bệnh nhân. Dùng cùng ý nghĩa của số thứ tự và trạng thái trong [quy chuẩn Mobile](MASTER.md), với bố cục phù hợp màn hình điện thoại.
