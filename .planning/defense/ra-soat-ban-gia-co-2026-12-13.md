# Rà soát bảo vệ — bản gia cố

**Mốc đánh giá:** working tree `feature/khai/defense-hardening`, HEAD `c87f25f` cộng các thay đổi chưa commit và các file chưa được Git theo dõi. Nhánh này và `develop` có cùng HEAD; sự khác biệt hiện nằm trong working tree. Không được coi các thay đổi đó là đã có trong commit hay đã triển khai. Báo cáo dựa trên đối chiếu mã, migration và tài liệu kiểm thử; không phải kiểm toán toàn diện.

## Trạng thái các điểm đã sửa

| Hạng mục | Những gì đã có trong working tree | Giới hạn còn lại |
|---|---|---|
| Sự kiện hoàn tất khám | Appointment bind cùng hằng số exchange/routing key với consultation; consumer phân biệt một số lỗi có/không retry; có unit test. | Chưa chạy lại luồng RabbitMQ liên dịch vụ trong phiên này. Lỗi 404/4xx được acknowledge, cần có đối soát nếu trạng thái không đồng bộ. |
| Quyền AI | `AiClinicalController.ask` gọi `access.context` ngay cả khi client truyền `pageData`; dữ liệu interaction mới gắn actor; test dùng hai bác sĩ có kiểm tra 403. | Context lỗi 5xx vẫn cho phép tiếp tục dùng `pageData`, khi đó quyền theo ca chưa được xác minh; test hiện có mô phỏng 403, không chứng minh nhánh lỗi hạ tầng an toàn. Lịch sử interaction của actor null cũng cần rà soát đường tạo. |
| Dữ liệu gửi LLM | Frontend loại tên, prompt bỏ consultation ID, thêm `PhiScrubber` cho nhiều trường. | Bộ lọc dùng regex/danh sách khóa, không chứng minh loại hết thông tin trong văn bản tự do hoặc JSON lồng nhau. Chỉ dùng dữ liệu giả. |
| Mã hồ sơ EMR | Migration V2 tạo sequence và đồng bộ giá trị ban đầu; service ưu tiên `nextval`; unit test xác minh đường thành công. | Vẫn fallback `count()+1` nếu sequence trả null/không dương; unit test mock không kiểm tra đồng thời nhiều instance. Có unique ràng buộc ở entity; schema runtime cần kiểm tra. |
| Migration | EMR, identity, consultation, prescription đã chuyển `ddl-auto: validate`; đã thêm migration, index và CHECK. | Cấu hình mặc định directory thực tế vẫn là `update`, dù handover trước ghi đã validate. `NOT VALID` không kiểm tra dữ liệu cũ cho tới khi validate constraint. |

Nguồn: `careflow-appointment-service/src/main/java/com/careflow/appointment/config/RabbitMQConfig.java`, `.../listener/ConsultationCompletedConsumer.java`, `careflow-ai-service/src/main/java/com/careflow/ai/controller/AiClinicalController.java`, `.../rag/PhiScrubber.java`, `careflow-emr-service/src/main/java/com/careflow/emr/service/MedicalRecordService.java`, `careflow-emr-service/src/main/resources/db/migration/V2__record_number_sequence.sql`.

## Ưu tiên kiểm tra trước bảo vệ

1. **Bảo toàn phiên bản và dữ liệu demo.** Nhiều file sửa và migration mới chưa được Git theo dõi; bản build từ HEAD hoặc `develop` sẽ thiếu chúng. Ghi rõ commit + working tree và không xóa, stash, commit hay sao chép tùy tiện. Queue initializer chỉ ở profile `demo | test`, nhưng có nhánh `deleteAll()` mọi queue và idempotency records, không giới hạn ngày; chỉ dùng DB clone. Nguồn: `careflow-queue-service/src/main/java/com/careflow/queue/config/QueueDataInitializer.java`.
2. **Kiểm tra lại đường AI khi hạ tầng lỗi.** Nếu `access.context` trả lỗi >=500, controller vẫn xử lý request với dữ liệu client; đây là quyết định fail-open theo mã, khác với trường hợp 403 đã có test. Đánh giá tác động trên dữ liệu giả và xem có nên fail-closed trước vận hành. Không khẳng định đã khai thác thành công.
3. **Xác thực ràng buộc DB thật.** Migration prescription V5 thêm CHECK `NOT VALID`; dữ liệu cũ có thể chưa được kiểm tra. Migration appointment V8 bỏ qua tạo unique index khi đã có lịch trùng, chỉ phát NOTICE. Sau migration phải truy vấn `pg_constraint.convalidated`, `pg_indexes` và số bản ghi trùng trên **bản clone**, không suy ra có constraint chỉ vì Flyway thành công. Các file: `careflow-prescription-service/src/main/resources/db/migration/V5__prescription_indexes_and_constraints.sql` và `careflow-appointment-service/src/main/resources/db/migration/V8__appointment_indexes_and_name_widths.sql`.
4. **Test lab đang lỗi cần phân loại đúng.** Báo cáo test lưu trong `careflow-lab-service/target/surefire-reports/com.careflow.lab.service.LabCreationPostgresTest.txt` ghi 1 failure và 1 error trong 3 test. Trong cấu hình test, publisher được dựng bằng `new RabbitLabEventPublisher(rabbit)` nên `outbox=null`, nhưng assertion lại kỳ vọng bảng outbox và rollback khi outbox lỗi. Điều này giải thích sự không nhất quán của harness; chưa chứng minh transaction/outbox production đạt. Cần sửa harness ở nhánh phù hợp, chạy lại PostgreSQL test và kiểm tra cơ chế tiêm dependency thật trước khi tuyên bố đạt.
5. **Chạy lại fullflow với đúng bản gia cố.** Tài liệu ngày 04/12 ghi NOI-008 hoàn thành luồng chính với check-in thủ công; QR bị bỏ qua. Chưa lấy báo cáo cũ làm bằng chứng cho working tree hiện tại. Kiểm tra tối thiểu appointment sau hoàn tất, quyền AI theo ca, đơn có đầy đủ hướng dẫn, kết quả CLS, và mobile sau phát thuốc; chuẩn bị ảnh/video dự phòng.
6. **Quyết định phạm vi công bố AI.** Có truy xuất và cảnh báo, nhưng chưa có cơ sở khẳng định không ảo giác, mọi tương tác thuốc đều được phát hiện hoặc dùng được như quyết định y khoa. Công bố phạm vi bộ dữ liệu, cách đo, chuyên gia gán nhãn và giới hạn khi trích dẫn số liệu.

## Góc nhìn thiết kế dữ liệu

- Có ranh giới theo dịch vụ, PK, FK nội bộ, unique, index, một số CHECK, outbox và dedup. Ví dụ queue có FK nội bộ và unique/partial index; prescription item có FK sang prescription. Không phải mọi cột ID đều là FK vì các ID liên miền thuộc DB khác nhau.
- Đánh đổi của database-per-service là không có ACID hay FK xuyên các DB. Outbox, retry, dedup và đối soát hỗ trợ nhất quán cuối; phải kiểm chứng từng đường producer/consumer và không nói “exactly once”.
- Tên, giá thuốc và thông tin hiển thị có thể là snapshot để giữ ngữ cảnh lịch sử, nhưng cần nêu nguồn chân lý, thời điểm chụp và quy tắc cập nhật. Snapshot lặp không tự chứng minh thiết kế sai chuẩn hóa.
- Không thể khẳng định toàn bộ DB đạt 3NF, mọi constraint đang tồn tại và dữ liệu cũ hợp lệ chỉ từ DBML hoặc boot thành công. Cần so migration, entity, schema thật và dữ liệu mẫu. Đặc biệt kiểm tra `NOT VALID` và index bị bỏ qua có điều kiện.

## Bằng chứng hiện có và giới hạn

Handover ngày 10/12 ghi 786 non-DB test pass, 147 test PostgreSQL có điều kiện bị skip trong lượt ban đầu; sau đó ghi chạy lại nhiều test với PostgreSQL clone và boot 9 service trên DB clone. Báo cáo cũng ghi `LabCreationPostgresTest` 1 failure + 1 error. Đây là thông tin lịch sử, không phải test chạy mới trong phiên này.

Ngày 13/12 đã chạy lại Maven với JDK 21 trên chính working tree này: `AiControllerSecurityTest` 3/3, `PhiScrubberTest` 3/3, `ConsultationCompletedConsumerTest` 3/3, `MedicalRecordServiceTest` 1/1; tổng **10 pass, 0 fail, 0 skip**, Maven exit 0. Các test dùng mock/standalone nên không chứng minh hành vi PostgreSQL, RabbitMQ hoặc gateway thật. Lệnh: `mvn -q -pl careflow-ai-service,careflow-appointment-service,careflow-emr-service -am -Dtest=AiControllerSecurityTest,PhiScrubberTest,ConsultationCompletedConsumerTest,MedicalRecordServiceTest -Dsurefire.failIfNoSpecifiedTests=false test`.

Docker daemon hiện không sẵn sàng; các cổng local PostgreSQL/RabbitMQ/gateway đã kiểm tra không lắng nghe. Vì vậy chưa xác nhận được DB hiện tại, index/constraint thực tế hoặc E2E trên bản gia cố trong phiên này. GitNexus của worktree gốc index ngày 10/12 và đã báo stale vì handover thay đổi; có cảnh báo FTS và truncation theo bàn giao. Các đường đi đã được đối chiếu thêm với mã; không dùng graph rỗng làm kết luận an toàn.
