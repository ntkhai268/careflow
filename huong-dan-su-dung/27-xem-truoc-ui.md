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

Trên màn rộng, dùng **Thu gọn thanh bên** ở đầu sidebar. Bấm logo hoặc vùng trống của thanh đã thu gọn để mở lại. Icon của bốn vai trò vẫn dẫn tới từng trang. Mục **Thống kê lượt khám** của Quản trị tạm hiển thị `BC`. Để tắt hiệu ứng thanh bên và hộp thoại, vào **Cài đặt**, bật **Giảm chuyển động** và chọn **Lưu thay đổi**.

Để xem giao diện **Nguồn hướng dẫn AI** hoặc **Đánh giá RAG Lâm Sàng**, chọn vai trò **Quản trị**. Trạng thái **Dữ liệu mẫu** của trang đánh giá RAG hiển thị báo cáo chưa có ca kiểm thử.

## Phạm vi

Fixture ưu tiên dữ liệu khi mở trang và kết quả AI Voice mô phỏng. Một số thao tác ghi và API chưa có fixture sẽ hiện thông báo. Độ chính xác nhận dạng và các luồng nghiệp vụ đầu cuối được kiểm tra với môi trường tích hợp riêng.

Chạy `npm run dev:ui -- --check` để kiểm tra mở các trang bằng Chrome ở chế độ headless.

## Kiểm tra màn khám

Chọn **Bác sĩ** và mở `/consultation/preview-consultation`. Cuộn vùng nội dung để xem đến **Lịch hẹn tái khám**. Các nút **Lưu toa nháp** và **Hoàn tất phiên khám** nằm ở thanh phía dưới. Ở màn hẹp, cuộn ngang dải tab để xem các mục còn lại. **Ghi nội dung khám** và **Tra cứu phác đồ** nằm ở thanh Hồ sơ khám. **Ghi âm toa**, **Tải tệp âm thanh** và **Nhập lời đọc** thuộc khu vực toa. Có thể dùng Tab rồi Enter để mở hộp chọn tệp âm thanh. Khi nhập lời đọc, nút **Tạo toa nháp** sẽ khả dụng.

## Kiểm tra nhập thuốc

Trong màn khám mẫu, chọn **Thêm thuốc** và chọn thuốc từ danh sách. Liều dùng nhập bằng số, đơn vị **viên/lần** hiển thị cố định. Tần suất chọn/nhập số lần mỗi ngày, đơn vị **lần/ngày** được hiển thị cố định. Chọn Thời điểm trong combobox: **Trước ăn**, **Sau ăn** hoặc **Khi cần**. Với Trước ăn/Sau ăn, nhập khoảng cách vào ô **Thời gian** theo giờ bên cạnh. **Số ngày** và **Số lượng** nằm ở hàng dưới. Mở **Chi tiết thuốc** nếu cần xem hoặc nhập các thông tin đã xác nhận. Chọn **Thêm ghi chú/lưu ý dùng thuốc này** để nhập nhiều dòng. Sửa liều, tần suất, thời điểm, thời gian, số ngày hoặc số lượng rồi đối chiếu **Xem trước câu dặn** ngay trong drawer. Chọn **Xác nhận thêm** để đưa thuốc vào toa đang soạn. Khi mở lại dòng thuốc bằng **Chọn lại từ danh mục**, mở **Chi tiết thuốc** để xem giá trị đã nhập.

## Kiểm tra Tổng quan

Chọn **Bác sĩ**, **Dữ liệu mẫu** và mở `/dashboard/general`. Bốn ô chỉ số lần lượt hiển thị 13 bệnh nhân, 8 lượt đang chờ gọi, 1 ca đang khám và 2 ca đã hoàn tất. Chỉ số bệnh nhân đếm mỗi người một lần từ hàng đợi phòng đang theo dõi và danh sách ca trong ngày của bác sĩ. Biểu đồ bên dưới phân bố 8 lượt chờ theo ba làn. Thẻ **Thông tin bác sĩ** hiển thị tên, khoa và phòng đang theo dõi.

Chọn **Mở hàng đợi** để sang trang xử lý lượt khám. Ở Hàng đợi khám với dữ liệu mẫu, chọn **Gọi lượt tiếp theo**. Hộp thoại thông báo ca khám chưa hoàn tất mở ra. Chọn **Tiếp tục khám** để mở ca mẫu đang khám.

## Kiểm tra hàng đợi khám

Chọn **Bác sĩ**, **Dữ liệu mẫu** và mở `/dashboard/queue`. Bảng bên trái có 2 lượt ưu tiên, 4 lượt thông thường và 2 lượt đọc kết quả CLS. Chọn làn hoặc nhập tên, số lượt để lọc. Cột **Thao tác** hiển thị nút cho từng lượt. Ở chân bảng, **Tiếp theo** hiển thị Nguyễn Minh An (`NOI-001`) cạnh nút **Gọi lượt tiếp theo**. Khung **Vừa hoàn tất** hiển thị 2 ca mẫu, nằm bên phải trên màn rộng và bên dưới trên màn hẹp.

Trong bảng, lượt **NOI-009 · Dương Quang Huy** hiển thị **Đã gọi số (1/3)** và có nút **Gọi lại** ngay dưới **Bắt đầu khám**. Trong luồng thật, khi đủ 3 lần gọi, **Gọi lại** được thay bằng **Đánh dấu lỡ lượt**. Mở **Lỡ lượt (1)** bên dưới để xem thao tác xếp lại. **Tra cứu phác đồ** nằm ở góc dưới bên phải. Các nút thay đổi hàng đợi có thể hiển thị thông báo khi chưa có phản hồi mô phỏng cho thao tác đó.

## Kiểm tra bàn giao

Chọn **Bác sĩ**, **Dữ liệu mẫu** và mở `/dashboard/handovers`. Trong **Yêu cầu và lịch sử của bạn**, mở yêu cầu đến từ **BS. Nguyễn Thu Hà** cho ca **Lê Minh Châu** đang chờ kết quả CLS. Chọn **Tiếp nhận bàn giao**, nhập **Ghi nhận quyết định** rồi chọn **Xác nhận**. Yêu cầu chuyển sang **Đã tiếp nhận** và liên kết **Tiếp tục ca đã nhận** mở cùng mã ca. Để thử từ chối, mở lại trang bằng **Mở trang** trong Workbench để đặt lại yêu cầu, sau đó chọn **Từ chối** và nhập lý do. Các quyết định chỉ có hiệu lực trong phiên mô phỏng.

Để kiểm tra thông báo lỗi, xác nhận bàn giao khi **Ghi nhận quyết định** còn trống. Trong biểu mẫu gửi bàn giao, chọn ca và bác sĩ nhận, để trống **Lý do bàn giao** hoặc một mục SBAR rồi chọn **Gửi yêu cầu bàn giao**. Lỗi hiển thị dưới ô thiếu và con trỏ chuyển đến ô đầu tiên cần sửa.

## Kiểm tra đơn thuốc

Chọn **Bác sĩ**, **Dữ liệu mẫu** và mở `/dashboard/prescriptions`. **Mai Gia Hân** có một đơn nháp và một đơn đã ký. **Lâm Đức Minh** có một đơn đã ký. Dùng Tab đến dòng bệnh nhân rồi nhấn Enter hoặc Space để mở danh sách. Chọn từng đơn để đối chiếu mã, trạng thái và danh sách thuốc trong **Chi tiết đơn thuốc**. Dòng đang mở hiển thị **Đang chọn**. Chọn **Danh sách rỗng** trong Workbench để kiểm tra màn hình khi chưa có đơn.

## Nhân viên và xét nghiệm

- **Nhân viên → QR Check-in bệnh viện**. Chọn phòng tiếp nhận ở đầu trang. Trong **Mã QR tiếp nhận**, mã và thời hạn hiển thị ngay. Mở **Nội dung mã** để xem phiên, đọc chuỗi QR và dùng **Sao chép mã**. Trong **Tiếp nhận không hẹn**, mở **Yêu cầu liên kết tại phòng** để đọc điều kiện liên kết và xem danh sách yêu cầu.
- **Kiểm tra lỗi Quầy tiếp nhận**. Chọn **Tìm hồ sơ** khi ô tìm kiếm rỗng hoặc có dưới 3 ký tự. Mở **Tạo hồ sơ** và thử gửi khi thiếu họ tên hoặc số căn cước nhập sai định dạng. Lỗi tiếng Việt hiện dưới ô cần sửa và con trỏ chuyển tới ô lỗi đầu tiên. Biểu mẫu liên kết hiển thị lỗi tương tự khi thiếu mã, thông tin đối chiếu hoặc xác nhận. **Từ chối yêu cầu** và **Thu hồi liên kết** mở hộp xác nhận trong trang.
- **Nhân viên → Đối chiếu danh tính**. Dùng **Tải lại** để cập nhật danh sách. Chỉ xác nhận khi người bệnh có mặt và xuất trình giấy tờ gốc.
- **Nhân viên → Hàng đợi phát thuốc** hoặc **Kỹ thuật viên → Hàng đợi cận lâm sàng**. Màn hình hiển thị danh sách chờ và nút **Gọi lượt tiếp theo**. Các thao tác ghi có thể báo thiếu fixture trong phiên mô phỏng.
- **Tổng quan** của hai vai trò hiển thị hàng đợi tương ứng và liên kết mở màn tác nghiệp.
- Kiểm tra các hàng đợi theo vai trò ở màn rộng và màn hẹp. Mỗi bảng dùng cùng cách hiển thị **Số thứ tự**, **Trạng thái** và **Thao tác**. Trên màn hẹp, cuộn ngang bên trong bảng nếu cần. Khi lệnh gọi đang xử lý, nút **Gọi lượt tiếp theo** chuyển sang **Đang gọi…** và tạm khóa.

## Chọn ngày trên Web

Mở trường ngày, dùng mũi tên để đổi tháng hoặc nhập `dd/mm/yyyy` rồi chọn **Áp dụng**. Có thể chọn ngày trực tiếp trên lịch. Với **Hiệu lực từ** trong Bảng giá, chọn thêm giờ theo định dạng 24 giờ trước khi áp dụng. Cho trường tùy chọn, dùng **Xóa ngày** để bỏ ngày đã chọn. Trường Ngày tái khám chặn ngày trước hôm nay theo giờ Việt Nam. Bộ chọn **Phòng tiếp nhận** hiển thị tên phòng, ví dụ **Phòng khám 01**.
