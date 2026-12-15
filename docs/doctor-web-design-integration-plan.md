# Tích hợp thiết kế Doctor Web trên develop

Trạng thái dự kiến. Thiết kế hiện được xem trước trên `feature/vi/ui-workbench`. Đợt tiếp theo chuyển các thay đổi giao diện sang một nhánh từ `origin/develop` mới nhất và nghiệm thu với Gateway, backend và dữ liệu thử thật.

## Nhánh và nguồn

1. Chạy `git fetch origin`, ghi SHA của `origin/develop` và `origin/feature/vi/ui-workbench`. Tạo worktree riêng để giữ nguyên các thay đổi đang làm:
   ```bash
   git fetch origin
   git worktree add -b feature/vi/doctor-web-integration ../careflow-doctor-web-integration origin/develop
   ```
2. Dùng `git log --left-right --oneline origin/develop...origin/feature/vi/ui-workbench` và `git diff origin/develop...origin/feature/vi/ui-workbench -- frontend/doctor-web` để lập danh sách thay đổi. Dùng commit nền UI `32aed21` và commit chuẩn hóa hàng đợi, lịch và sidebar `a6fea8b` làm nguồn. Mốc `5f2f85c` là commit công cụ xem trước. Mở diff từng tệp và chuyển từng nhóm giao diện lên mã `develop`. Giữ các cập nhật phụ thuộc, bảo mật, proxy, xác thực, handler và API client hiện hành của nhánh đích. Mốc tham chiếu khi lập kế hoạch là `b810c24`, đã có Next.js 16.4.6 và các bản sửa Queue, Prescription, Identity.
3. Chuyển CSS, layout, sidebar và WebP, component ngày, nút, hàng đợi và các màn đã duyệt. Đối chiếu [Nút bấm](../design-system/careflow/BUTTONS.md), [Hàng đợi](../design-system/careflow/QUEUES.md) và [Sidebar](../design-system/careflow/SIDEBAR.md). Tách commit giao diện dùng chung khỏi commit các màn, rồi tách mọi sửa tích hợp có bằng chứng thành commit riêng. Công cụ Playwright Workbench, toolbar, fixture và dữ liệu mẫu của nhánh nguồn chỉ dùng để so giao diện. Kiểm tra từng phần thay đổi trước khi đưa vào nhánh tích hợp.

## Điểm tích hợp cần đối chiếu

| Khu vực | Việc cần kiểm trên develop | Điều kiện sửa |
|---|---|---|
| Tổng quan, Hàng đợi khám | Kiểm mapping trạng thái, làn, số lần gọi, mốc ngày, lượt hoàn tất và tiếp tục đúng ca. Tính số bệnh nhân duy nhất từ dữ liệu hiện có. Dùng phiên và điểm phục vụ thật. Xác nhận gọi số khác bắt đầu khám, gọi lại/lỡ lượt/xếp lại theo trạng thái hợp lệ. | Sửa adapter hoặc điều kiện hiển thị nếu dữ liệu mới khác fixture. Giữ quy tắc gọi và xếp hàng của Queue. |
| Quầy tiếp nhận, Phát thuốc, Cận lâm sàng | Hiển thị tên phòng, gửi ID hiện hữu. Kiểm tra tải lại, khóa thao tác đang xử lý, lỗi/retry, QR hợp lệ, tìm/tạo hồ sơ và liên kết sau đối chiếu. Kiểm từng luồng gọi, bắt đầu và hoàn tất theo quyền. | Sửa mapping phòng, trạng thái hoặc lỗi tại Web nếu cần. Kiểm tra thao tác lặp trong hai tab ở backend trước khi đề xuất đổi idempotency. |
| Bàn giao và ca khám | Hai bác sĩ thử yêu cầu đi/đến, nhận, từ chối, hủy, nhiều yêu cầu từ các ca khác nhau và xung đột khi bác sĩ nhận đang khám. Sau nhận, kiểm lại cùng mã ca, quyền ghi, tác giả và khả năng đọc kết quả CLS. | Nếu có sai khác, kiểm tra trạng thái/API trên develop trước. Giữ các guard hiện hành và hiển thị lỗi xung đột từ API. |
| Đơn thuốc và AI Voice | Kiểm danh mục thật, đơn nháp và đã ký, lưu–tải lại đơn cũ, thuốc dạng viên/khác viên, liều thập phân, thời điểm cũ và khi cần, chữ ký và phát thuốc. Kiểm transcript/đơn nháp qua dịch vụ Voice được cấu hình. | Ưu tiên chép bố cục, phần chi tiết và xem trước câu dặn. Chỉ mang bộ chuyển đổi liều/tần suất nếu round-trip dữ liệu cũ và quy tắc Prescription trên develop đều đạt. Các đề xuất đổi mô hình liều, lịch dùng hoặc cảnh báo cần quyết định trong phạm vi Prescription riêng. |
| Ngày, biểu mẫu, Cài đặt, phân quyền | Kiểm giữ nguyên ngày sinh, lịch khung giờ, giá có giờ hiệu lực và mốc theo múi giờ. Dùng lỗi tiếng Việt tại trường, kiểm giá trị nhập và lỗi Gateway. Kiểm đăng nhập, MFA, phiên hết hạn, truy cập sai vai trò, cài đặt và giảm chuyển động. | Sửa serialize/validate hoặc mapping lỗi phía Web khi có hồi quy. Bảo toàn hợp đồng API và guard xác thực trên develop. |

Mỗi sai khác cần ghi được bước tái hiện, request/response đã ẩn dữ liệu nhạy cảm và kết quả mong đợi. Nếu nhánh đích cùng lúc đổi UI và nghiệp vụ trong một tệp, dùng hành vi đã xác minh trên develop làm mốc. Ghi và kiểm thử riêng mọi yêu cầu đổi nghiệp vụ được xác nhận sau khi tái hiện.

## Chạy thật và nghiệm thu

1. Trước khi áp giao diện, chạy một lượt chuẩn trên commit develop đã chọn. Dùng môi trường tích hợp cô lập, tài khoản thử theo [hướng dẫn chính thức](../huong-dan-su-dung/01-tai-khoan-va-du-lieu.md), dữ liệu tổng hợp và DB thử riêng cho các service seeding hàng đợi. Khởi động theo [cấu hình dự án](../README.md#khởi-chạy--vận-hành) bằng hạ tầng PostgreSQL/RabbitMQ, Gateway, Identity, Directory và các service liên quan. Ở nhánh đã chuyển UI, chạy Doctor Web từ mã nhánh đó qua `npm run dev`, trỏ `CAREFLOW_GATEWAY_URL` vào Gateway của môi trường thử. Dùng phiên đăng nhập thật qua trình duyệt và xác nhận Network đi qua Gateway đến các service thực.
2. Chạy lại cùng ma trận trên nhánh tích hợp với vai trò Bác sĩ, Nhân viên, Kỹ thuật viên và Quản trị trên màn rộng và hẹp. So giao diện với Workbench. Đối chiếu kết quả đọc và ghi trên môi trường thử, gồm lưu rồi tải lại, nhấp lặp trong lúc xử lý, phiên hết hạn và quyền của vai trò sau mỗi thao tác. Thu thập SHA, phiên bản môi trường, route, vai trò, HTTP status và kết quả mong đợi/thực tế. Đánh dấu riêng ca chưa chạy hoặc bị chặn, kể cả Voice nếu chưa có dịch vụ.
3. Chạy TypeScript, lint, `npm run build`, bộ kiểm thử backend liên quan nếu có thay đổi tích hợp và GitNexus theo [kiểm định trước khi merge](DEPLOY_CHECKLIST.md). Cập nhật các bước thao tác và changelog trong [hướng dẫn sử dụng](../huong-dan-su-dung/README.md) theo kết quả đã kiểm. Chỉ đề nghị merge vào `develop` sau khi các luồng chính chạy được với Gateway thật và các hạng mục bị chặn có trạng thái rõ ràng.
