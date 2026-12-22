# Kiểm thử admin local

Ngày 20/12/2026, nhánh `vi/fix/admin`, nền `f6b5501` và các thay đổi UI chưa commit. Hướng dẫn thao tác chuẩn nằm ở [trang 17](../../huong-dan-su-dung/17-tai-khoan-va-quan-tri-r1.md) và [trang 07](../../huong-dan-su-dung/07-ban-giao-ca-kham.md).

## Môi trường

- Chrome desktop 1440×1000, Next.js 16.4.6 chạy development tại localhost:3100; gateway và chín API nghiệp vụ chạy artifact Maven từ source hiện tại.
- PostgreSQL 16 và RabbitMQ riêng: `careflow-admin-e2e-db`, `careflow-admin-e2e-mq`. DB, khóa, caller scopes và log thử ở `/tmp/careflow-admin-live`; không sử dụng DB remote hoặc ghi vào container DB CareFlow có sẵn.
- Profile demo và cơ chế loopback audit hiện có. Các caller dùng khóa riêng và scope khai báo theo endpoint. Không sửa source xác thực hoặc cấp session giả.
- ADMIN đầu tiên dùng script bootstrap hiện có. ADMIN và bác sĩ mới đăng ký/đăng nhập qua WebAuthn thật phía server, với thiết bị CTAP2 ảo của Chrome. Mã email lấy từ outbox thử bằng khóa của chính bộ thử; chưa xác nhận thư tới hộp nhận hoặc phần cứng vật lý.

## Kết quả

| Nhóm | Kết quả quan sát |
|---|---|
| Tạo bác sĩ | POST tài khoản qua UI thành công; Identity có DOCTOR ACTIVE, đúng một audit CREATED và một passkey |
| Phân công | UI lưu hồ sơ bằng Identity user ID; tải lại vẫn NOI_TONG_QUAT / ROOM-01 |
| Sửa khoa/phòng | UI đổi sang NHI / ROOM-02, xóa phòng cũ khi đổi khoa; phản hồi server và lần tải lại xác nhận dữ liệu; đã khôi phục ROOM-01 qua UI |
| Cấp khóa | ADMIN cấp grant qua UI, bác sĩ đăng ký khóa và đăng nhập bằng khóa vừa cấp |
| Chọn người nhận | Bác sĩ mới xuất hiện trong danh sách thật cùng khoa/phòng |
| Gửi | Form SBAR tạo yêu cầu PENDING, người nhận chưa được xem toàn bộ ca: 403 |
| Từ chối / hủy | Thao tác UI lưu REJECTED và CANCELLED; từ chối giữ quyền bác sĩ giao |
| Tiếp nhận | Hộp xác nhận UI lưu ACCEPTED; trách nhiệm chuyển tới bác sĩ mới, tác giả khởi tạo giữ nguyên |
| Quyền sau nhận | Người nhận GET ca 200; bác sĩ cũ GET và PUT clinical-data đều 403 |
| Màn khám | Liên kết tiếp tục mở đúng bệnh nhân, hiển thị bác sĩ phụ trách mới và bác sĩ khởi tạo; tải được hồ sơ/dị ứng sau khi đủ cấu hình caller |
| Lưu qua UI | Nhập ghi chú tại Lâm sàng, dùng LƯU TOA NHÁP: PUT ca 200; tải lại và DB đều giữ nội dung mới, không tạo thuốc/toa giả |
| Điều phối | ADMIN cấp rồi thu hồi quyền qua UI; workspace bác sĩ đổi coordinator true → false; audit DB giữ cả hai quyết định |
| Chặn vai trò | DOCTOR mở trang tài khoản thấy AccessDenied 403; GET API tài khoản cũng 403 |

Snapshot DB xác nhận cùng ca `c0000001-0000-0000-0000-000000000099`, cùng bệnh nhân và lịch gốc; phiếu `NOI-001` vẫn IN_PROGRESS. Ba yêu cầu thử có trạng thái REJECTED, CANCELLED, ACCEPTED. Không tạo ca mới để thay thế ca bàn giao, không đổi tác giả bằng SQL.

## Bằng chứng

- [Kết quả và snapshot DB](evidence/admin-handover-local-20261220/results.json).
- [Tài khoản và phân công](evidence/admin-handover-local-20261220/account-created.png).
- [Yêu cầu đã tiếp nhận](evidence/admin-handover-local-20261220/handover-accepted.png).
- [Ghi chú sau tải lại](evidence/admin-handover-local-20261220/receiver-note-saved.png).
- [Bác sĩ bị chặn admin](evidence/admin-handover-local-20261220/doctor-admin-denied.png).

## Giới hạn

- Một số lượt đầu thất bại do thiếu URL cho Feign contextId hoặc thiếu scope caller trong bộ dựng local; đã chỉnh cấu hình thử và chạy lại các thao tác. Không sửa backend nghiệp vụ để cho test qua.
- Harness ban đầu khôi phục authenticator ảo với counter cũ và chọn selector theo nhãn UI cũ. Đã sửa harness: giữ trạng thái thiết bị thử đúng với assertion đã được chấp nhận; không sửa credential/counter của server. Các timeout này không được tính là test đạt.
- Có quan sát điều hướng toàn trang nhanh dẫn tới 401 và trở lại đăng nhập. Lượt chạy chờ trang tải xong đạt; nguyên nhân phiên chưa được xác minh hoặc sửa. Chưa nghiệm thu độ ổn định phiên khi điều hướng/tải lại dồn dập.
- AI/giọng nói không chạy; endpoint capabilities trả 404, còn hiển thị ở panel. Không đánh giá AI, ghi âm, CLS, ký toa, hoàn tất ca, email ngoài hệ thống, mobile hoặc passkey vật lý trong lượt này.
- Đây là kiểm thử UI/API/DB local với dữ liệu tổng hợp; chưa triển khai hay nghiệm thu server. Không stage/commit/push phần admin trong lượt kiểm thử.
