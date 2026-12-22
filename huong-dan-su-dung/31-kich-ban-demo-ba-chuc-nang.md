# Kịch bản demo CareFlow: ba chức năng chính

Thời lượng gợi ý: 15 phút. Toàn bộ thông tin bệnh nhân và nội dung lâm sàng bên dưới là dữ liệu mô phỏng, phục vụ trình bày hệ thống.

## Chuẩn bị trước khi demo

- Kiểm tra Docker, web bác sĩ, web tiếp nhận, điện thoại và kết nối tới hệ thống. Nếu dùng USB, kiểm tra ADB reverse theo [hướng dẫn Docker và Motorola](27-docker-demo-windows-android.md).
- Đăng nhập tài khoản bệnh nhân trên mobile; mở tài khoản nhân viên và bác sĩ ở hai phiên trình duyệt riêng. Xem [danh sách tài khoản demo](01-tai-khoan-va-du-lieu.md).
- Chuẩn bị hồ sơ Nguyễn Thị Mai có ghi nhận dị ứng penicillin. Xem trước phòng, lịch còn hợp lệ và dữ liệu trong hàng đợi để tránh nhầm lượt.
- Nếu demo QR, kiểm tra camera, mạng, định vị và vị trí so với khu vực bệnh viện cấu hình. Chuẩn bị phương án nhân viên duyệt tiếp nhận nếu không thể quét.
- Chạy thử câu hỏi AI ở chức năng 3 trước buổi demo. Nếu định trình bày toa trên mobile, chuẩn bị riêng một ca mô phỏng có toa hợp lệ đã ký và kiểm tra luồng này trước.

## Mở đầu

> “CareFlow mô phỏng quy trình khám ngoại trú, từ đặt lịch trên ứng dụng bệnh nhân đến tiếp nhận, điều phối hàng đợi và khám bệnh trên web. Em sẽ trình bày ba chức năng chính.”

## 1. Bệnh nhân đặt lịch khám

### Nói trước khi thao tác

> “Đầu tiên, em sẽ demo đặt lịch khám trên ứng dụng bệnh nhân. Em kỳ vọng bệnh nhân chọn được hồ sơ, chuyên khoa, dịch vụ và khung giờ còn hợp lệ; sau khi xác nhận, hệ thống tạo phiếu khám có phòng và số thứ tự.”

### Thao tác

1. Trên mobile, chọn **Đặt lịch khám**.
2. Chọn hồ sơ **Nguyễn Thị Mai** và chuyên khoa **Nội tổng quát**; chọn dịch vụ theo danh sách đang hiển thị.
3. Chọn ngày và khung giờ tương lai còn cho phép đặt. Kiểm tra thông tin và xác nhận một lần.
4. Mở **Xem phiếu khám**, chỉ ra ngày, khung giờ, tên phòng, mã phòng và số thứ tự thực tế.

**Kết quả mong đợi:** có phiếu khám của lượt vừa đặt. Ghi lại số thứ tự và phòng để đối chiếu ở các bước sau; số thứ tự là số lượt, không phải mã phòng.

> “Bệnh nhân đã có phiếu khám và biết phòng cần đến. Số thứ tự được sử dụng để theo dõi lượt trong những bước tiếp theo.”

## 2. Tiếp nhận và điều phối hàng đợi

### Nói trước khi thao tác

> “Tiếp theo, em sẽ demo xác nhận bệnh nhân đã đến và chuyển lượt vào hàng đợi. Em kỳ vọng lượt vừa đặt xuất hiện ở đúng phòng, sau khi tiếp nhận thì bác sĩ nhìn thấy và có thể gọi lượt.”

### Thao tác

1. Trên web nhân viên, mở **QR Check-in bệnh viện**, chọn phòng ghi trên phiếu. Đối chiếu tên, giờ hẹn và số thứ tự của bệnh nhân.
2. **Nếu đủ điều kiện QR:** tạo mã QR mới, dùng mobile mở phiếu và quét mã. Chờ màn hình xác nhận check-in.
3. **Nếu không thể demo QR:** dùng **Duyệt vào** cho đúng lượt trên web nhân viên, nếu thao tác đang khả dụng. Nói rõ đây là tiếp nhận do nhân viên thực hiện.
4. Mở **Hàng đợi khám** trên web bác sĩ; đối chiếu đúng phòng, tên bệnh nhân và số thứ tự. Chờ cập nhật hoặc tải lại nếu cần.
5. Chọn **Gọi lượt tiếp theo** khi lượt đó là lượt được đề xuất; chờ trạng thái cập nhật rồi chọn **Bắt đầu khám**.

**Kết quả mong đợi:** lượt đã tiếp nhận xuất hiện trong hàng đợi tương ứng; bác sĩ gọi lượt và mở được phiên khám. Nếu chọn tiếp nhận không hẹn tại quầy, đó là một lượt riêng, cần ghi lại số thứ tự mới.

> “Nhân viên xác nhận bệnh nhân đã đến; bác sĩ theo dõi hàng đợi và gọi lượt. Thao tác tại quầy là phương án khác với bệnh nhân tự quét QR.”

## 3. Khám bệnh, tra cứu AI và cảnh báo dị ứng

### Nói trước khi thao tác

> “Cuối cùng, em sẽ demo chức năng khám bệnh và kê toa trên giao diện bác sĩ. Em kỳ vọng hệ thống hiển thị cảnh báo dị ứng trong hồ sơ, hỗ trợ bác sĩ tra cứu tài liệu có dẫn nguồn, cảnh báo khi chọn thuốc liên quan đến dị ứng và lưu kết quả khám để bệnh nhân xem trên ứng dụng.”

### Thao tác

1. Mở đúng phiên khám Nguyễn Thị Mai. Chỉ vào cảnh báo **dị ứng penicillin** đã có trong hồ sơ.
2. Ở tab **Lâm sàng**, nhập:
   - **Triệu chứng:** `Ca mô phỏng. Bệnh nhân đến khám, hiện chưa ghi nhận khó thở hoặc dấu hiệu phản vệ.`
   - **Nhận định:** `Bệnh nhân tỉnh, giao tiếp được. Hồ sơ ghi nhận tiền sử dị ứng penicillin, từng nổi mề đay toàn thân.`
3. Mở tab **Trợ lý AI**, nhập và tra cứu:

   > Theo Thông tư 51/2017/TT-BYT, Phụ lục I, những dấu hiệu nào gợi ý nghi ngờ phản vệ? Hãy trích dẫn nguồn.

4. Khi có kết quả, chỉ vào câu trả lời và tài liệu được dẫn nguồn. Giải thích:

   > “Đây là câu hỏi tra cứu tài liệu để minh họa trợ lý, không phải kết luận rằng bệnh nhân đang bị phản vệ.”

5. Mở **Thêm thuốc**, tìm **Amoxicillin 500mg**. Khi cảnh báo liên quan dị ứng xuất hiện, chỉ cho hội đồng xem và chọn **Hủy bỏ**.
6. Nếu đã chuẩn bị và kiểm thử sẵn một đơn mô phỏng riêng, thực hiện các bước lưu, kiểm tra và ký theo giao diện; hoàn tất phiên khám, rồi mở đúng lượt trong **Kết quả khám và toa thuốc** trên mobile.

**Kết quả mong đợi:** hồ sơ hiển thị dị ứng; AI trả lời hoặc báo lý do không thể trả lời, có nguồn khi hệ thống cung cấp; thao tác chọn thuốc liên quan dị ứng hiển thị cảnh báo. Chỉ khẳng định đã phát hành toa và bệnh nhân xem được toa sau khi thực sự thao tác thành công.

> “Trợ lý AI hỗ trợ tra cứu có nguồn, còn hệ thống cảnh báo dựa trên thông tin dị ứng trong hồ sơ. Bác sĩ kiểm tra lại và chịu trách nhiệm về quyết định chuyên môn.”

### Phương án dự phòng

- **AI chậm hoặc không có kết quả:** nói rõ giới hạn, không tự khẳng định hệ thống đã tra cứu thành công; tiếp tục phần cảnh báo dị ứng.
- **Chưa có đơn mô phỏng đã kiểm thử:** dừng ở cảnh báo và chọn Hủy bỏ. Không tự ứng biến thuốc hoặc liều để hoàn tất kịch bản.
- **Mobile chưa hiển thị kết quả:** kiểm tra đúng lượt và trạng thái phiên khám; nếu vẫn lỗi, ghi nhận đây là phần chưa demo thành công.

## Kết thúc

> “Ba chức năng vừa trình bày bao gồm đặt lịch, tiếp nhận và điều phối lượt khám, cùng quy trình bác sĩ ghi nhận thông tin và nhận hỗ trợ tra cứu. Các nội dung lâm sàng trong phần trình bày là dữ liệu mô phỏng.”
