# Đối chiếu đề cương bảo vệ — bản gia cố

**Phạm vi:** `feature/khai/defense-hardening`, HEAD `c87f25f` cộng thay đổi chưa commit; rà soát tĩnh và tài liệu kiểm thử, chưa chạy E2E phiên này. GitNexus query không có kết quả do FTS không khả dụng và index cũ; kết luận dưới đây dựa vào mã/tài liệu được trích, không coi graph rỗng là không tồn tại.

## Đối chiếu các yêu cầu

| Yêu cầu | Bằng chứng | Tình trạng cần trình bày |
|---|---|---|
| Phân tích nghiệp vụ, use case, kiến trúc | `docs/academic/report.md`; nhiều service và contract tại `docs/service-contracts/`. | Có tài liệu và mã; cần đối chiếu bản báo cáo cuối với runtime và chứng cứ khảo sát thực tế, không khẳng định đã triển khai bệnh viện thật. |
| Đặt lịch, theo dõi hành trình, nhận đơn/CLS | `.planning/e2e/fullflow-mobile-web-2026-12-04.md`: luồng NOI-008 trên DB clone. | Có bằng chứng cũ cho luồng chính đến phát thuốc và mobile; phải chạy lại trên bản gia cố. Không xem một ca là nghiệm thu tất cả nhánh. |
| Upload hồ sơ, xét nghiệm | `HealthRecordController.java:46` nhận multipart files; mobile `health_record_form_screen.dart`. | Có chức năng trong mã; chưa đối chiếu E2E hiện tại từ upload đến bác sĩ đọc file. |
| Quét QR check-in | Có chức năng theo mã và tài liệu; báo cáo E2E ghi QR skip. | Có triển khai nhưng chưa xác nhận camera/luồng UI trong bằng chứng trích dẫn. Không nói QR E2E đạt. |
| Thông báo đến lượt | Có notification service, websocket/push và test; hành trình cũ có thông báo. | Chưa chứng minh mọi tình huống push nền, mạng ngắt, hoặc bản gia cố live; tùy cấu hình. |
| Bác sĩ khám, chỉ định CLS, kê toa, tái khám | Có mã/luồng khám CLS kê đơn; `.planning/e2e/fullflow-mobile-web-2026-12-04.md`. | Luồng CLS và thuốc được báo cáo có chạy; chưa xác nhận lại toàn bộ tái khám trên bản gia cố. |
| eKYC/Auth | `frontend/patient-mobile/lib/services/ekyc_service.dart`; `careflow-identity-service/.../document/RetiredEkycController.java`. | Mobile đọc giấy tờ tại thiết bị và gửi thông tin chờ đối chiếu trực tiếp; endpoint eKYC bên ngoài đã trả 410. Không nói đã nghiệm thu nhận diện khuôn mặt/liveness hoặc VNPT thật. `docs/service-contracts/02-identity-ekyc.md` có mô tả VNPT cũ, mâu thuẫn với controller hiện tại. |
| Cấp số, lỡ lượt, ước tính chờ | `QueueManagementService.java:701,810,868`, `ConsultationQueueScheduler.java`, `QueueConfig.java`. | Có trạng thái và chính sách lỡ lượt; ước lượng dựa thời gian khám trung bình cấu hình và thứ tự dự kiến, không phải dự báo y khoa hay cam kết thời gian. Cần trình diễn cả có hẹn và không hẹn nếu đề cương yêu cầu. |
| N:M động | `ConsultationQueueScheduler.java:11-15,30-42`; `QueueManagementService.java:701`; `QueueConfig.java:23-24`. | Tại đường `callNext` đọc được, scheduler xoay 3 làn priority/normal/result-review, bỏ qua làn rỗng; không nhận tham số N/M. Cấu hình N/M vẫn có nhưng chưa thấy được áp vào bộ chọn này. Không khẳng định N:M cấu hình đang điều khiển đường gọi khám; cần test thay N/M và gọi liên tiếp trước khi kết luận toàn bộ các đường. |
| Analytics | Có `careflow-analytics-service` và test. | E2E 04/12 ghi analytics chưa chạy. Chưa xem như có bằng chứng chạy full stack hoặc số liệu live. |
| Nghiên cứu/so sánh công nghệ và quy trình bệnh viện | `docs/academic/report.md`. | Cần kiểm tra nguồn khảo sát, ngày, phạm vi bệnh viện và tiêu chí so sánh Spring/Node/Go, RabbitMQ/Kafka; không nhận đã đo thực nghiệm nếu không có số liệu và phương pháp. |

## Hàng đợi: ví dụ để giải thích

Với 3 làn đều có người, thứ tự bộ scheduler hiện tại là Ưu tiên → Thường → Đọc kết quả → Ưu tiên..., mỗi làn một lượt; trong từng làn sắp theo `eligibleSinceAt`, sau đó `sequenceNumber`. Làn rỗng được bỏ qua. Đây là kiểm tra tĩnh và có unit test `ConsultationQueueSchedulerTest`, chưa thay thế test UI/runtime. Không nhầm cơ chế này với weighted N:M có cấu hình.

Ước tính là chiếu thứ tự ra thời gian với `avgConsultationMinutes`; dashboard cộng một khoảng trung bình nếu có ca đang phục vụ. Sai số có thể lớn khi thời gian ca khám khác nhau, bác sĩ ngừng, bệnh nhân lỡ lượt hoặc lịch thay đổi; chưa có bằng chứng đo MAE/P95 trên dữ liệu thật.

## Việc ưu tiên trước bảo vệ

1. Tái hiện `N=2, M=1` rồi `N=1, M=3` với ba làn có nhiều lượt trên DB clone; so chuỗi `callNext`, lưu bằng chứng. Nếu không đúng tỷ lệ, sửa cách diễn đạt tài liệu/slide và nhận thiếu sót thay vì khẳng định đã có N:M.
2. Thống nhất eKYC trong báo cáo với luồng app và endpoint thực tế; nêu OCR trên máy + đối chiếu trực tiếp, không nhận là eKYC tự động đã nghiệm thu.
3. Chạy lại ca chính trên bản gia cố và ưu tiên xác nhận QR, upload, thông báo, tái khám nếu thời gian cho phép. Ghi rõ phần nào chưa chạy.
4. Trình bày tính nhất quán DB, migration `NOT VALID`, index có điều kiện, test lab đang lỗi và AI fallback 5xx theo `ra-soat-ban-gia-co-2026-12-13.md`.
5. Chuẩn bị trả lời so sánh công nghệ bằng tiêu chí/phạm vi, nguồn và trade-off; không tạo số liệu benchmark hoặc khảo sát bệnh viện.
