# Rà soát UX bàn giao

Ngày 21/12/2026, nhánh `vi/fix/admin`, nền `f6b5501`. Mục tiêu là tìm điểm bất tiện trong thao tác cơ bản; chưa sửa giao diện hoặc logic nghiệp vụ trong lượt này.

## Phạm vi

Kiểm tra trực tiếp UI Next.js 16.4.6 bằng Chrome, với API fixture có kiểm soát: bác sĩ giao/nhận, hai ca khác bệnh nhân, yêu cầu chờ, lịch sử và phản hồi lỗi 409. Desktop 1440×900; mobile giả lập 390×844. Không gọi API hoặc ghi DB thật. Kết quả tích hợp thật ngày 20/12 vẫn nằm ở [biên bản riêng](../identity-service/admin-handover-local-verification-2026-12-20.md).

Hai kích thước màn hình đều tái hiện yêu cầu chờ nằm dưới form tạo mới. Các tương tác còn lại được chạy trên desktop. Harness chạy lại hoàn chỉnh, không có lỗi JavaScript chưa bắt trong các kịch bản đã thử. Các số đo và payload được lưu ở [results.json](evidence/handover-ux-20261221/results.json).

## Phát hiện

| Mã | Ưu tiên | Quan sát thực tế | Cải tiến nhỏ đề xuất |
|---|---|---|---|
| UX02 | 1 | Nhập đủ SBAR cho Alpha, chọn ca Beta, chọn lại người nhận rồi gửi. Payload UI mang `consultationId` của Beta nhưng lý do và bốn phần SBAR vẫn của Alpha; không có xác nhận đổi ca. | Khi đổi ca có nội dung chưa gửi, hỏi xác nhận. Nếu đổi, xóa nội dung của ca trước hoặc khôi phục đúng nháp riêng của ca mới. Luôn hiện tên bệnh nhân cạnh form. |
| UX04 | 1 | Tiếp nhận trả 409. Hộp xác nhận vẫn mở, không có thông báo lỗi bên trong; lỗi chung ở tọa độ Y=-629, ngoài vùng nhìn. Người dùng thấy nút xác nhận nhưng không thấy nguyên nhân thất bại. Hộp cũng không nhắc lại tên bệnh nhân. | Hiện lỗi ngay trong hộp xác nhận; giữ ghi nhận đã nhập. Thêm tên bệnh nhân và bác sĩ giao/nhận để đối chiếu. |
| UX01 | 1 | Người nhận không có ca để giao vẫn thấy toàn bộ form tạo yêu cầu trước. Nút tiếp nhận ở Y=1434 trên màn cao 900, và Y=1566 trên màn cao 844. | Đưa nhóm **Cần xử lý** và số lượng lên đầu. Form gửi mở qua **Gửi bàn giao**, hoặc nằm sau yêu cầu đến; khi không có ca để giao thì hiện trạng thái rỗng gọn. |
| UX03 | 2 | Nút Tải lại của trang giữ nội dung đang nhập; tải lại trình duyệt làm lý do trở về rỗng, không cảnh báo. | Cảnh báo rời trang khi còn thay đổi chưa gửi. Chỉ bổ sung lưu nháp riêng theo ca nếu được chọn; không mặc định lưu SBAR vào localStorage. |
| UX06 | 2 | Với 12 yêu cầu đã hủy mới hơn và một yêu cầu chờ cũ, UI mở toàn bộ SBAR của cả 13 thẻ. Nút nhận nằm ở Y=6882, không có tab trạng thái hoặc ô lọc lịch sử. | Tách **Cần xử lý** khỏi **Lịch sử**; thu gọn thẻ đã xử lý, mở chi tiết khi cần. Không giấu yêu cầu chờ giữa lịch sử. |
| UX05 | 3 | Tìm từ không khớp cho 0 lựa chọn nhưng danh sách hoàn toàn trống, không có lời giải thích. Escape không đóng menu. Các nhãn ca còn hiện `IN_PROGRESS` / `AWAITING_CLS`. | Hiện **Không có kết quả**, cho Escape đóng menu và trả focus về bộ chọn; dùng nhãn trạng thái tiếng Việt đã có. |

**UX02 là lỗi luồng nhập liệu đáng sửa trước:** đây là payload thật do frontend tạo trong thử nghiệm, nhưng phản hồi API được giả lập. Không suy diễn rằng đã có nội dung sai được lưu vào DB thật hoặc ảnh hưởng bệnh nhân thực.

## Bằng chứng

- [Người nhận trên desktop](evidence/handover-ux-20261221/incoming-1440.png) và [mobile giả lập](evidence/handover-ux-20261221/incoming-390.png): form tạo yêu cầu chiếm màn đầu, chưa thấy việc cần nhận.
- [Đã đổi ca nhưng còn SBAR cũ](evidence/handover-ux-20261221/switched-case-before-submit.png); payload và ID đối chiếu trong JSON.
- [Hộp xác nhận sau lỗi 409](evidence/handover-ux-20261221/decision-error-hidden.png): lỗi không hiển thị trong hộp.
- [Tìm không có kết quả](evidence/handover-ux-20261221/picker-no-matches.png).
- [Harness chụp hành vi](evidence/handover-ux-20261221/audit.mjs) và manifest SHA-256 cùng thư mục. Đây là công cụ audit tại mốc source này, không phải suite regression yêu cầu duy trì các bất tiện.

## Đối chiếu source

- [HandoversPage](<../../frontend/doctor-web/src/app/(dashboard)/dashboard/handovers/page.tsx>): đổi ca chỉ đặt `caseId` và xóa người nhận, không quản lý lại `form`; lỗi quyết định dùng state lỗi chung ngoài dialog. Form tạo mới luôn đứng trước danh sách và mọi thẻ lịch sử đều mở chi tiết. SBAR chỉ tồn tại trong state của trang.
- [HandoverPicker](../../frontend/doctor-web/src/components/ui/HandoverPicker.tsx): render bộ lựa chọn đã lọc nhưng thông báo rỗng chỉ xét số lựa chọn ban đầu; không xử lý Escape.
- GitNexus context đã bind repository `careflow` tại `/projects/careflow`, index `f6b5501`. MCP lỗi storage version 42/40, CLI 1.6.12 trả đúng HandoversPage và các lời gọi `load`/`useAuth`. Đây là audit, không thực hiện chỉnh sửa symbol runtime.

## Điểm giữ lại

Sáu kiểm tra hành vi hiện có đạt trong harness:

- Gửi thành công tạo một request, xóa SBAR đã gửi và giải thích trách nhiệm chưa chuyển cho tới khi người nhận xác nhận.
- Tải lại bằng nút trong trang giữ nội dung đang nhập.
- Thiếu ghi nhận quyết định được báo ngay trong hộp xác nhận.
- Click ngoài đóng bộ chọn.
- Tiếp nhận thành công đóng hộp và cung cấp liên kết tiếp tục đúng ca được nhận.
- Không có lỗi JavaScript chưa bắt trong các tương tác đã kiểm tra.

## Thứ tự đề xuất

Lượt sửa nhỏ đầu tiên: chống giữ nhầm SBAR khi đổi ca, đưa lỗi vào dialog, đưa yêu cầu cần xử lý lên đầu. Các thay đổi này chủ yếu thuộc trang bàn giao, không cần đổi policy nhận ca hoặc schema. Lịch sử thu gọn, cảnh báo rời trang và bộ chọn là lượt tiếp theo. Nếu sửa HandoverPicker cần impact riêng vì đây là component dùng chung.

Đây là đề xuất sau audit, chưa phải thiết kế được duyệt hoặc tính năng đã triển khai. Chưa kiểm thử phần cứng, trình đọc màn hình, độ ổn định phiên thật hoặc lỗi 401 đã ghi nhận ngày 20/12.
