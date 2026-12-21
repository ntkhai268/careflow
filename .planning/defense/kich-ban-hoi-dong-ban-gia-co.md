# Kịch bản và phản biện — bản gia cố

**Cơ sở:** `feature/khai/defense-hardening` tại HEAD `c87f25f` cộng thay đổi chưa commit. Điều chỉnh theo đúng bản thực sự dùng demo. Không nói patch đã merge vào `develop` khi chưa thực hiện.

## Trình bày 15 phút

| Thời gian | Nội dung |
|---|---|
| 0:00–1:00 | Bài toán kết nối các bước khám ngoại trú và các vai trò. |
| 1:00–2:00 | Phạm vi hệ thống, ranh giới nguyên mẫu và dữ liệu giả. |
| 2:00–3:30 | Kiến trúc service, gateway, PostgreSQL và RabbitMQ; đánh đổi so với modular monolith. |
| 3:30–5:00 | Dữ liệu: FK nội bộ, ID liên service, snapshot, outbox và nhất quán cuối. |
| 5:00–6:00 | Hàng đợi, trạng thái và các ràng buộc chống trùng đã triển khai. |
| 6:00–8:00 | RAG: truy xuất, xếp hạng, nguồn và cảnh báo; bác sĩ kiểm tra và quyết định. |
| 8:00–11:30 | Demo một ca giả: đặt lịch, tiếp nhận, khám, xét nghiệm, kê đơn, phát thuốc, bệnh nhân xem kết quả. Có thể bắt đầu từ ca chuẩn bị trước và nói rõ. |
| 11:30–13:00 | Kiểm thử: nêu phiên bản, môi trường, ca đã chạy, test skip/fail và phạm vi E2E. |
| 13:00–14:15 | Hạn chế: an toàn dữ liệu, đối soát sự kiện, kiểm chứng schema và đánh giá AI. |
| 14:15–15:00 | Tổng kết và các việc cần hoàn thiện trước khi sử dụng thực tế. |

## Hội đồng giả lập

1. **Tại sao chọn microservices?** Vì đề tài nghiên cứu phân chia miền, giao tiếp và dữ liệu phân tán. Đánh đổi là nhiều tiến trình, chi phí vận hành, khó quan sát và nhất quán hơn; với hệ thống nhỏ modular monolith có thể phù hợp. Không khẳng định microservices nhanh hơn nếu chưa đo.
2. **Vì sao đơn thuốc không có FK sang ca khám?** Ca và đơn ở các DB khác dịch vụ. ID liên miền được kiểm tra qua hợp đồng API và/hoặc sự kiện, không có FK xuyên DB; cần đối soát, xử lý lỗi và phòng bản ghi mồ côi. UUID không bảo đảm bản ghi đích tồn tại.
3. **Lưu trùng tên bệnh nhân hay tên thuốc có sai chuẩn hóa?** Có thể là snapshot phục vụ lịch sử hoặc giảm đọc chéo. Cần quy định nguồn gốc, thời điểm chụp và chính sách cập nhật. Không khẳng định tất cả snapshot hiện tại đã được xác minh.
4. **Đã chống trùng mã hồ sơ chưa?** Bản gia cố dùng sequence PostgreSQL, migration khởi tạo từ dữ liệu hiện có và có unit test. Vẫn có fallback `count()+1` trong trường hợp bất thường; cần kiểm tra concurrency trên DB thật. Không mô tả unit test mock như thử nghiệm nhiều instance.
5. **Flyway thành công có nghĩa mọi dữ liệu hợp lệ không?** Không. `CHECK NOT VALID` áp dụng cho ghi mới nhưng chưa chứng minh dữ liệu cũ; unique index lịch hẹn có thể bị bỏ qua nếu dữ liệu đã trùng. Cần kiểm tra catalog PostgreSQL và dữ liệu sau migration.
6. **Sự kiện RabbitMQ có exactly-once không?** Không mặc định. Outbox giúp ghi dữ liệu và sự kiện trong transaction cục bộ; retry có thể tạo phát lặp, consumer cần idempotency/dedup và đối soát. Exchange completion đã được sửa ở working tree, cần chạy lại xuyên service.
7. **Nếu tra cứu quyền ca AI gặp 503?** Bản hiện tại cho tiếp tục dùng `pageData` do client gửi, nghĩa là chưa xác minh quyền theo ca trong nhánh lỗi đó. Test hai bác sĩ hiện mô phỏng 403. Cần kiểm tra fail-closed hoặc thiết kế quyền trong sự cố trước vận hành thật.
8. **Dữ liệu bệnh nhân có ra ngoài không?** Có cấu hình dùng LLM bên ngoài. Nhóm đã loại tên ở frontend, che một số định danh trong prompt; phương pháp dựa quy tắc không bảo đảm loại hết thông tin. Chỉ dùng dữ liệu giả; cần chính sách dữ liệu và xác thực trước vận hành.
9. **AI có bảo đảm chẩn đoán đúng không?** Không. Truy xuất, xếp hạng và trích dẫn hỗ trợ tra cứu, vẫn có thể truy xuất thiếu hoặc sinh sai. Bác sĩ kiểm tra nguồn gốc và chịu trách nhiệm. Kết quả benchmark chỉ có giá trị trong corpus và bộ kiểm thử đã mô tả.
10. **DB đạt 3NF và đầy đủ constraint chưa?** Chưa có cơ sở để khẳng định toàn bộ; có PK/FK/unique/CHECK/index và snapshot theo nghiệp vụ. Cần rà soát phụ thuộc hàm, migration và schema runtime. Một số constraint `NOT VALID` và index điều kiện cần xác minh riêng.
11. **Vì sao có test lab thất bại?** Báo cáo PostgreSQL cũ có 1 failure và 1 error. Cấu hình test tạo publisher không có outbox nhưng lại kiểm tra outbox và rollback, nên harness chưa khớp; cần sửa và chạy lại. Không tuyên bố lab outbox đã được kiểm chứng bởi test đó.
12. **Khởi động lại có mất dữ liệu không?** Phụ thuộc cấu hình và volume. Riêng queue initializer profile demo/test có nhánh xóa tất cả queue và idempotency; sử dụng DB clone. Chưa khẳng định đã diễn tập backup/restore.
13. **Đã nghiệm thu E2E những gì?** Tài liệu ngày 04/12 mô tả một luồng chính trên DB clone với check-in thủ công; QR skip. Chưa được chạy lại trên working tree gia cố trong phiên rà soát này; một số race, voice, mạng khi ghi và đánh giá lâm sàng còn thiếu.
14. **Bảo vệ dữ liệu phân quyền đủ chưa?** Đã có role guard và một số kiểm tra quyền theo tài nguyên, kèm unit test; còn phải kiểm tra các đường fail-open và kiểm thử hệ thống qua gateway. Không nói 100% an toàn.
15. **Có sẵn sàng dùng tại bệnh viện?** Chưa. Cần kiểm định nghiệp vụ/y khoa, quyền truy cập, dữ liệu, khôi phục sự cố, bảo mật, vận hành, tải và rà soát pháp lý theo bối cảnh triển khai.

Chi tiết bằng chứng và các việc ưu tiên: `ra-soat-ban-gia-co-2026-12-13.md`.
