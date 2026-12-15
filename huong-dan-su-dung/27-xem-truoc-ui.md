# Xem trước UI

Chế độ UI Workbench mở web bác sĩ trong một cửa sổ Chrome riêng. Dữ liệu và vai trò trong cửa sổ đó được mô phỏng bằng Playwright. Có thể tắt Docker, cơ sở dữ liệu và các microservice khi xem trước.

## Khởi chạy

Cài dependencies của web bác sĩ và dùng máy có Google Chrome. Chạy từ thư mục gốc dự án.

```bash
cd frontend/doctor-web
npm run dev:ui
```

Lệnh dùng Next.js tại `http://127.0.0.1:3000` hoặc tự khởi chạy Next.js khi cần. Mở các trang từ cửa sổ Chrome do lệnh tạo.

## Đổi trang

1. Mở **UI Workbench · dữ liệu mẫu** ở góc dưới bên phải.
2. Chọn **Vai trò**, **Trang** và **Trạng thái**.
3. Chọn **Mở trang**. Đổi trạng thái rồi mở lại cùng trang để lặp lại.

**Trang công khai** dùng để xem giao diện đăng nhập, khôi phục mật khẩu và đăng ký thiết bị. Các vai trò nghiệp vụ mở trực tiếp trang tương ứng bằng phiên mô phỏng.

Để xem giao diện **Nguồn hướng dẫn AI** hoặc **Đánh giá RAG Lâm Sàng**, chọn vai trò **Quản trị**. Trạng thái **Dữ liệu mẫu** của trang đánh giá RAG hiển thị báo cáo chưa có ca kiểm thử.

## Phạm vi

Fixture ưu tiên dữ liệu khi mở trang và kết quả AI Voice mô phỏng. Một số thao tác ghi và API chưa có fixture sẽ hiện thông báo. Độ chính xác nhận dạng và các luồng nghiệp vụ đầu cuối được kiểm tra với môi trường tích hợp riêng.

Chạy `npm run dev:ui -- --check` để kiểm tra mở các trang bằng Chrome ở chế độ headless.

## Kiểm tra màn khám

Chọn **Bác sĩ** và mở `/consultation/preview-consultation`. Cuộn vùng nội dung để xem đến **Lịch hẹn tái khám**. Các nút **Lưu toa nháp** và **Hoàn tất phiên khám** nằm ở thanh phía dưới. Ở màn hẹp, cuộn ngang dải tab để xem các mục còn lại. **Ghi nội dung khám** và **Tra cứu phác đồ** nằm ở thanh Hồ sơ khám. **Ghi âm toa**, **Tải tệp âm thanh** và **Nhập lời đọc** thuộc khu vực toa. Có thể dùng Tab rồi Enter để mở hộp chọn tệp âm thanh. Khi nhập lời đọc, nút **Tạo toa nháp** sẽ khả dụng.


## Kiểm tra Tổng quan

Chọn **Bác sĩ**, **Dữ liệu mẫu** và mở `/dashboard/general`. Bốn ô chỉ số lần lượt hiển thị 13 bệnh nhân, 8 lượt đang chờ gọi, 1 ca đang khám và 2 ca đã hoàn tất. Chỉ số bệnh nhân đếm mỗi người một lần từ hàng đợi phòng đang theo dõi và danh sách ca trong ngày của bác sĩ. Biểu đồ bên dưới phân bố 8 lượt chờ theo ba làn. Thẻ **Thông tin bác sĩ** hiển thị tên, khoa và phòng đang theo dõi.

Chọn **Mở hàng đợi** để sang trang xử lý lượt khám. Ở Hàng đợi khám với dữ liệu mẫu, chọn **Gọi bệnh nhân tiếp theo**. Thông báo ca khám chưa hoàn tất hiện trong khu vực hàng đợi. Chọn **Tiếp tục khám** để mở ca mẫu đang khám.

## Kiểm tra hàng đợi khám

Chọn **Bác sĩ**, **Dữ liệu mẫu** và mở `/dashboard/queue`. Bảng bên trái có 2 lượt ưu tiên, 4 lượt thông thường và 2 lượt đọc kết quả CLS. Chọn làn hoặc nhập tên, số lượt để lọc. Cột **Thao tác** hiển thị nút cho từng lượt. Ở chân bảng, **Tiếp theo** hiển thị Nguyễn Minh An (`NOI-001`) cạnh nút **Gọi bệnh nhân tiếp theo**. Khung **Vừa hoàn tất** hiển thị 2 ca mẫu, nằm bên phải trên màn rộng và bên dưới trên màn hẹp.

Trong bảng, lượt **NOI-009 · Dương Quang Huy** hiển thị **Đã gọi 1/3 lần** và có nút **Gọi lại** cạnh **Bắt đầu khám**. Trong luồng thật, khi đủ 3 lần gọi, **Gọi lại** được thay bằng **Đánh dấu lỡ lượt**. Mở **Lỡ lượt (1)** bên dưới để xem thao tác xếp lại. **Tra cứu phác đồ** nằm ở góc dưới bên phải. Các nút thay đổi hàng đợi có thể hiển thị thông báo khi chưa có phản hồi mô phỏng cho thao tác đó.

## Kiểm tra bàn giao

Chọn **Bác sĩ**, **Dữ liệu mẫu** và mở `/dashboard/handovers`. Chọn ca khám và bác sĩ nhận, để trống **Lý do bàn giao** hoặc một mục SBAR rồi chọn **Gửi yêu cầu bàn giao**. Lỗi màu đỏ hiển thị dưới từng ô thiếu và con trỏ chuyển đến ô đầu tiên cần sửa. Nhập nội dung để xóa lỗi tại ô đó. Hộp xác nhận bàn giao cũng hiển thị lỗi tại ô **Ghi nhận quyết định** khi để trống. Bộ dữ liệu Workbench mặc định chưa có yêu cầu chờ xử lý để mở hộp xác nhận.

## Kiểm tra đơn thuốc

Ở trang **Đơn thuốc** có dữ liệu, dùng Tab đến dòng bệnh nhân rồi nhấn Enter hoặc Space để mở danh sách. Dùng Tab đến đơn cần xem, nhấn Enter hoặc Space và kiểm tra mục **Chi tiết đơn thuốc**. Dòng đang mở chi tiết hiển thị **Đang chọn**. Dữ liệu Workbench mặc định của trang này hiện trống.
