# Kế hoạch triển khai Queue theo CareFlow-Queue 1.2

**Mục tiêu**: Điều chỉnh các luồng queue hiện có để hành vi backend, web, mobile và tài liệu khớp với [CareFlow-Queue.html](CareFlow-Queue.html), lấy P:N:R 1:1:1 làm mặc định.

**Phạm vi hiện tại**: Nhánh `feature/khai/followup-journey` tại `f1271af`, nền `origin/develop` (`8275719`). Thực hiện trực tiếp trên checkout hiện tại, không tạo worktree. Working tree có thay đổi và tệp chưa theo dõi từ trước; giữ nguyên phần ngoài Queue và hướng dẫn liên quan.

## Xác minh 16–17/12/2026

- Ma trận Maven kết thúc lúc 23:56 ngày 16/12, dùng JDK 21 trên PostgreSQL 16 cô lập cho Common, Appointment, Queue, Notification, Consultation và Lab đạt **513/513**, không lỗi hoặc bỏ qua. Queue schema V21, Appointment V9, Notification V6, Consultation V7, Lab V3 được Flyway xác nhận.
- `RoomSchedulingPostgresTest` đạt 12/12. Hai fixture tranh chấp sức chứa được cố định ở 09:00 và khung 10:00 trong ngày hiện tại để không phụ thuộc thời điểm chạy qua nửa đêm. Chỉ sửa test fixture, không đổi logic sản phẩm.
- Doctor Web `npm run build` đạt. Patient Mobile `flutter analyze` không có issue; `flutter test` đạt 285, bỏ qua 15 test có điều kiện hoặc fixture API riêng. Trong lần kiểm tra mới nhất, Queue đạt 123/123, Common 53/53, Appointment 99/99, Consultation 116/116, Lab 82/82 và Notification 41/41 trên PostgreSQL 16 cô lập, không lỗi hoặc bỏ qua.
- UI STAFF đã xác nhận cấu hình hai phòng có thể tự chọn `ROOM-TST`: lượt `TST-002` được tạo và hiện trong danh sách tại phòng thử, trong khi ROOM-01 có hàng chờ. Đây là E2E ngày 16/12 trên stack cô lập.
- Lần UI lặp ngày 17/12 tạo được hồ sơ nhưng không cấp lượt vì cấu hình hai phòng chỉ mở 20:30–22:30 giờ Việt Nam và thời điểm thử đã qua giờ đóng. Thông báo hết suất phù hợp với lịch, không phải bằng chứng lỗi phân phòng.
- Playwright trên stack cô lập đã kiểm tra hai đợt CLS trong cùng phiên và hai trình duyệt bác sĩ gọi cùng phiếu; lần gọi đầu trả 200, lần sau trả 409, chỉ tăng một lần gọi. Còn kiểm chứng trực quan cảnh báo ETA trên Motorola và quét QR camera trễ theo phần người dùng để dành thử. ETA chưa hiệu chỉnh bằng số liệu khám thật.

## Xác minh lại 16/12/2026

- Đọc lại đặc tả `CareFlow-Queue.html` phiên bản 1.2 và đối chiếu 10 tiêu chí Q01–Q10.
- Chạy `mvn -pl careflow-queue-service -am test` bằng JDK 21 với PostgreSQL 16 thử riêng, bật `R2_DB_TESTS=1`: Common + Queue đạt 121/121, 0 lỗi, 0 bỏ qua. Trong đó 24 kiểm thử vốn bị skip khi thiếu cờ môi trường đã chạy; Flyway áp dụng đủ 21 migration Queue và kiểm tra schema thành công. Container DB thử tự xóa sau khi chạy; không tác động DB demo.
- Chạy `QueueManagementServiceTest`: 33/33. Flutter `real_queue_refresh_test.dart` và `queue_test.dart`: 5/5. Các test xác nhận API gắn cờ trễ và app không diễn giải ETA 0 thành “đã đến lượt”.
- Container demo `cfui-queue` vẫn `UP`. Chưa làm kiểm thử camera QR trên Motorola (người dùng để sau), CLS đợt hai qua UI web, hai phiên bác sĩ thao tác qua UI, hay hiệu chỉnh ETA bằng số đo bệnh viện. Phần đồng thời và CLS nhiều đợt đã có kiểm thử PostgreSQL/backend, nhưng không thay thế nghiệm thu UI.
- Lần chạy không bật `R2_DB_TESTS` bị 24 test PostgreSQL skip; không dùng lần chạy đó làm bằng chứng hoàn tất. Không có thay đổi source code trong lượt xác minh này; không stage/commit.

## Kết quả mới nhất

### 17/12/2026 · CLS lặp lại và kiểm thử theo đặc tả

- Consultation từng kẹt `AWAITING_CLS` do consumer RabbitMQ gọi Lab bằng Feign mà không có ngữ cảnh xác thực, nhận 401. Sửa consumer xác thực envelope, nguồn phát, mã phiếu và mã lô trước khi chuyển sang `AWAITING_REVIEW`; bỏ lời gọi Feign không có người dùng.
- Playwright trên stack Docker cô lập hoàn tất CLS hai đợt trong cùng phiên, tạo lượt đọc `NOI-001-R2` và tiếp tục phiên sau khi bác sĩ gọi. Kết quả xét nghiệm là dữ liệu tổng hợp.
- Hai trình duyệt bác sĩ gọi đồng thời cùng `NOI-003`; Queue trả một 200 và một 409, phiếu chỉ ghi một lần gọi. `QueueManagementServiceTest` xác nhận `estimateDelayed` khi ca đang khám vượt thời lượng; Flutter widget test xác nhận mobile hiển thị cảnh báo. Chưa quan sát được màn hình Motorola qua CUA.
- JDK 21/PostgreSQL 16 cô lập đạt Queue 123/123, Common 53/53, Appointment 99/99, Consultation 116/116, Lab 82/82 và Notification 41/41, không bỏ qua. Doctor Web build đạt; Flutter 285 đạt, 15 bỏ qua; `flutter analyze` sạch.
- DB demo không bị thay đổi. Môi trường Docker E2E đã dừng và giữ lại dữ liệu thử. Còn mở cảnh báo ETA trên thiết bị thật, QR camera trễ theo đề nghị của người dùng, và hiệu chỉnh ETA bằng số đo bệnh viện.

### 16/12/2026 · Điều chỉnh ETA của phiếu bệnh nhân

- `QueueManagementService.response()` dùng cùng `roomAvailableAt()` với dashboard và thông báo gần lượt. ETA tính phần thời gian còn lại của lượt `IN_PROGRESS`, cộng thời lượng cấu hình của các lượt `CALLED`, rồi mô phỏng lịch chờ.
- Test hồi quy trước sửa tái hiện sai lệch: kỳ vọng 17 phút (2 phút còn lại + 10 + 5), API trả 10 phút. Sau sửa, test đạt.
- Khi ca `IN_PROGRESS` vượt thời lượng cấu hình, response thêm `estimateDelayed`; mobile báo phòng khám chậm và thời gian chờ có thể thay đổi, không hiện “0 phút” như thể đã đến lượt.
- JDK 21 `mvn -pl careflow-queue-service -am test` trên PostgreSQL tạm biệt lập: 121/121 test đạt, 0 lỗi, không skip. Hai nhóm test đồng thời chạy thật; Flyway xác nhận 21 migration Queue. Ba Flutter test file hàng đợi/phiếu đạt 8/8; `flutter analyze` không có lỗi.
- ETA vẫn là dự kiến theo cấu hình, chưa hiệu chỉnh bằng thời lượng đo tại bệnh viện. `cfui-queue` đã được build và thay image theo yêu cầu. Profile `demo` giữ dữ liệu Queue có sẵn; người dùng cho phép reset Queue riêng, nên Queue được seed lại 9 lượt trong khi Appointment/Consultation vẫn giữ runtime. Sai lệch NOI-001/NOI-002 sau đó được đối soát chỉ trong Queue; không sửa lịch sử Appointment/Consultation.
- Rà seed phát hiện `NOI-001/NOI-002` là lịch hẹn thường nhưng `priorityLevel=PRIORITY`, trong khi `queueClass=NORMAL` và không có lý do ưu tiên đã xác minh. Đã sửa seed sang `APPOINTMENT`; test kiểm tra loại lượt, lane và lý do. Hai bản ghi Queue demo hiện tại cũng được cập nhật metadata, không đổi trạng thái ca.
- Image Queue đã build lại và chỉ container `cfui-queue` được tạo lại. Startup log xác nhận giữ nguyên 9 lượt; `/actuator/health` trả `UP`. Motorola vẫn hiển thị NOI-004 còn 2 người, ETA khoảng 30 phút.
- Sau đối soát, Motorola `ZY22JRZ9GT` ở hành trình NOI-004 hiển thị còn 2 người phía trước, ETA khoảng 30 phút, không báo chậm. Cảnh báo chậm ở lần thử trước dùng trạng thái fixture không đồng bộ, nên không tính là E2E hợp lệ. Chưa chạy lại kịch bản IN_PROGRESS quá thời lượng với trạng thái liên service đồng bộ; cũng chưa kiểm tra camera QR trễ hoặc hiệu chỉnh ETA bằng số liệu bệnh viện.
- Không bật reset tự động cho profile `demo`: khởi động lại riêng Queue trong khi Appointment/Consultation giữ runtime có thể làm lệch trạng thái. Cần dùng DB demo đồng bộ hoặc đối soát rõ trạng thái trước khi test lại.
- Container `careflow-queue-audit-20261216` đã dừng và tự xóa; không dùng DB hay container demo.
- Không tạo worktree, không stage/commit/push; giữ nguyên các thay đổi đã có trong working tree.

### 16/12/2026 · Hạn mức đặt trước và quầy

- Mỗi cửa sổ lịch lưu tổng sức chứa và `onlineCapacity`. Quầy chỉ dùng phần dự phòng trước giờ khung; phần online chưa sử dụng được mở tại giờ bắt đầu. Đặt lịch và lượt trực tiếp tiếp tục dùng khóa cùng phòng/ngày/khung. Cấu hình cũ không có thuộc tính online giữ nguyên toàn bộ sức chứa cho đặt online.
- Admin schedule cho phép chỉnh tổng/online và xem dự phòng tính được. Mobile đọc `onlineRemaining`. DBML mô tả JSONB mới; không có thay đổi cột hay migration SQL.
- PostgreSQL tạm: Common 53/53, Appointment 99/99 và Queue 119/119, tổng 271, không lỗi hoặc skip. Appointment có 12 test PostgreSQL, gồm tranh chấp hai đặt online và hai yêu cầu quầy trên ba suất. Doctor Web build đạt; Flutter analyze không lỗi và hai test parsing online quota đạt.
- Chưa rebuild hoặc thay container demo. Chưa chạy camera QR trễ hay điều chỉnh ETA từ số liệu bệnh viện. Không stage/commit/push.

16/12/2026 · Đối soát và nhiều đợt CLS

- Queue V21 bổ sung away_since và requeued_at. Chờ ưu tiên của hẹn đúng hạn bắt đầu từ mốc muộn hơn giữa giờ đến và giờ hẹn. Tách giờ xếp lại khỏi vị trí đầu làn. Tạm vắng trước khung giờ loại người vắng khỏi đề xuất mời sớm và trừ thời gian vắng. Đến giờ đã phân thì trở lại quy tắc gọi thông thường.
- Appointment giữ suất trễ ở HELD. Sau một phút, tác vụ định kỳ 30 giây hỏi Queue qua RabbitMQ. Queue dùng cùng khóa giao dịch với cấp phiếu, ghi dấu vào processed_events trước khi trả UNUSED. Thiếu phản hồi thì tiếp tục giữ suất. Docker cfui xác nhận tự khôi phục liên kết NOI-006 thành COMMITTED và trả suất không có phiếu về RELEASED. Giữ dữ liệu thử để đối chiếu.
- Lab gửi mã đợt ổn định từ phiên và tập chỉ định đã phát hành. Queue xử lý lặp theo mã đợt, bảo toàn lịch sử -R, -R2. Web tra đúng lượt IN_PROGRESS khi chuyển chờ CLS. Đã thử hai đợt và phát lặp ở PostgreSQL, chưa chạy hai đợt xuyên giao diện.
- Kiểm thử riêng biệt đạt Common 53, Appointment 95, Queue 119, Lab 82, tổng 349 test JDK 21, không bỏ qua. Web build đạt. Flutter analyze sạch, 5 test mobile đạt. APK debug dùng gateway qua ADB reverse 8080 đã cài thành công. Flutter cảnh báo một số plugin còn dùng Kotlin Gradle Plugin. Đã cập nhật số liệu mô phỏng sau chỉnh cách tính thời gian chờ. Người dùng tự thử camera sau.
- Giới hạn còn lại cần kiểm tra gồm chuyển phòng sau khi cấp số, tách hạn mức đặt trước và dự phòng quầy, hiệu chỉnh ETA thực địa và kiểm thử nhiều phòng trên web. Không dùng kết quả mô phỏng để khẳng định năng suất thực tế.

### Vòng trước

16/12/2026 · Bổ sung kiểm thử Q01–Q10. JDK 21 với PostgreSQL tạm đạt Common 53, Appointment 95, Queue 115, Lab 82, tổng 345 test riêng biệt, không bỏ qua. Hai lỗi khóa lạc hậu đã được tái hiện trước khi sửa. Queue khóa phòng trước khi đọc phiếu để kiểm tra phân công và xử lý phản hồi mời. Lab khóa các chỉ định cùng phiên theo thứ tự ID trước khi kiểm tra đủ kết quả. Đã tạo báo cáo mô phỏng 162 dòng trong .planning/queue-service/queue-simulation.md và CSV.

- Q01 và Q09 dùng hai luồng PostgreSQL. QR và quầy nhận cùng thời điểm đến, một sự kiện. Hai bác sĩ được phân công nhận 200/409, một lần gọi và một sự kiện. Đã kiểm tra cả nhận/từ chối lời mời khi gọi đích danh hoặc tự động.
- Q02–Q03 dùng đồng hồ cố định tại Appointment. Hẹn 07:00–07:30, 06:29 báo giờ mở 06:30, 06:30 và 07:25 đúng hạn, 07:30 giữ suất trễ, 22:09 từ chối. Q04 dùng kiểm thử sức chứa PostgreSQL và quầy Docker. Chưa chạy web với hai phòng tương đương.
- Q05 đổi đề xuất khi chờ từ 39 lên 45 phút. Q06 tắt/bật/tắt cho PNR, PNRR, PNR. Q07 giữ số khi gọi lại và xếp lại. Q08 hai chỉ định cùng phiên, chỉ phát sự kiện khi đã đủ và bỏ qua lặp. Chưa tách mã đợt xét nghiệm thứ hai trong cùng phiên.
- Q10 thử ngắt riêng kết nối RabbitMQ của cfui-queue. TST-991 chuyển NO_SHOW, outbox FAILED, sau khi khôi phục cổng 5672 chuyển PUBLISHED sau ba lần lỗi và Appointment ghi NO_SHOW. NOI-002 vẫn CHECKED_IN, TST-992 vẫn CANCELLED. Giữ hai bản ghi tổng hợp trong DB thử để đối chiếu.
- Chưa thử camera QR trễ, chưa hiệu chỉnh ETA bằng số đo bệnh viện. File hướng dẫn 03 có cờ skip-worktree từ trước, cần chú ý khi chuẩn bị commit.

[Báo cáo mô phỏng](queue-simulation.md) · [CSV](queue-simulation.csv)

### Các bước trước

16/12/2026 · Queue 1.2 trên feature/khai/followup-journey. JDK 21 và PostgreSQL tạm đạt Common 53/53, Appointment 95/95, Queue 108/108. Hai image Queue và Appointment đã build và khởi động lại trong cfui-queue-e2e. Các DB cfui_20261216_* có dữ liệu thử đã thay đổi, giờ đóng ROOM-01 đã trả về 16:30. Không dùng cfdemo_1213_*.

- Quầy hết giờ không cấp phiếu. Khi tạm mở thêm giờ, quầy chọn khoa/dịch vụ nhận NOI-006, ROOM-01, 19:00–19:30. Queue CHECKED_IN và Appointment COMMITTED cùng mã giữ suất. Chỉ có một phòng phù hợp trong lần thử.
- Mô phỏng giờ hẹn bằng dữ liệu thử. Motorola từ chối rồi nhận lời mời trên hai lượt thử NOI-004, giữ số và chưa tính lần gọi. Bác sĩ gọi sau khi chấp nhận, ghi nhận CALLED/1. NOI-006 hết hạn sau 120 giây, giữ CHECKED_IN/0. Quầy duyệt trễ NOI-004/005. App hiện giờ hẹn cũ và lý do xếp lại. Push nền QUEUE_CALLED đã hiện trên máy, sau đăng nhập lại mở đúng NOI-004 tại ROOM-01.
- Sau bổ sung kiểm tra sức chứa, quầy duyệt trễ NOI-002 đã gắn một suất COMMITTED tại phòng cũ. Phát lại hai lần sự kiện PatientCheckedIn từ outbox vào hàng đợi riêng của Appointment, lịch chuyển CHECKED_IN, hàng đợi lỗi trống. Chưa thử ngắt broker, camera QR trễ, hai bác sĩ bấm đồng thời trên web hoặc tranh chấp mời và gọi. ETA chưa hiệu chỉnh thực địa.
- Giới hạn phân tán còn lại là nếu Appointment đã ghi suất trễ nhưng Queue rollback, retry cùng phiếu dùng lại suất. Nếu không retry, suất có thể bị giữ đến cuối ngày. Cần đối soát khi triển khai thật.

## Các vòng trước

**Trạng thái 16/12/2026**: Queue 1.2 đã có trong source. Fixture demo được đồng bộ: `NOI-001`/Appointment/Consultation cùng `IN_PROGRESS`; `NOI-002`/Appointment cùng `WAITING`/`CONFIRMED`; hồ sơ khám lịch sử không trỏ nhầm lịch hôm nay. Trên DB Queue/Appointment/Consultation vừa tạo sạch, scheduler đã chuyển `NOI-002` sang `NO_SHOW`, outbox `PUBLISHED`, Appointment thành `NO_SHOW`, Notification `QUEUE_NO_SHOW` được `DELIVERED`. UI Doctor tải được hàng đợi và đề xuất `NOI-003`. Nút gọi tiếp còn bị guard chặn khi bác sĩ đang có phiên `NOI-001` mở; hành vi này đúng, nhưng chưa xác nhận gọi thành công sau khi hoàn tất phiên hiện tại.

**Kiểm tra bổ sung 16/12/2026**: Reactor Queue/Appointment/Consultation đạt lần lượt 104/0 lỗi/16 skip, 93/0 lỗi/7 skip, 115/0 lỗi/7 skip; seed tests mới đều pass. Scheduler 7/7 và Queue security config 5/5. Kiểm thử PostgreSQL biệt lập trước đó đạt Queue 94/94, Appointment 92/92, Notification 41/41. Doctor Web `npm run build`, Patient Mobile `flutter analyze` và build Docker các service đã đạt ở các vòng trước; ba image Appointment/Queue/Consultation được rebuild sau chỉnh seed. `git diff --check` đạt, có cảnh báo đổi dòng CRLF trên hai file mobile có sửa từ trước.

**Docker E2E từng phần 16/12/2026**: Dùng DB `cfui_20261216_*`, không đụng `cfdemo_1213_*`. Đăng nhập Doctor/Admin, xem đề xuất Queue, bật/tắt trọng số động qua UI, chạy scheduler/outbox/consumer NO_SHOW và xác nhận notification. Lab/Prescription cần được thêm vào cụm cô lập để mở trang phiên khám; các container gốc trỏ DB demo được giữ dừng. Trang phiên khám hoạt động, nhưng `/api/ai/capabilities` trả 503 vì AI service không nằm trong cụm test. Cụm test hiện vẫn chạy và DB Queue/Appointment/Consultation đã có NO_SHOW; không phải baseline sạch. Chưa nghiệm thu nút gọi sau khi đóng phiên `NOI-001`, Motorola, lời mời sớm, tiếp nhận trực tiếp qua UI.

**Tác động trước sửa**: GitNexus index ở commit `f1271af`; FTS không tải được trên Windows. `QueueManagementService` là CRITICAL: 33 symbol, 124 luồng, 18 module, 11 caller trực tiếp. `ConsultationQueueScheduler` trả UNKNOWN, nhưng tìm kiếm mã xác nhận được sử dụng trong dashboard, gọi tiếp, gọi đích danh và dự báo queue. `QueueController` cũng trả UNKNOWN ở mức file; route đã xác nhận bằng mã nguồn. Các thay đổi phải giữ tương thích API, gọi tiếp, check-in, dashboard, queue mobile và điểm phục vụ.

## Đối chiếu đặc tả và mã hiện tại

- Đã có: ba làn P/N/R, luân phiên cơ bản, cấu hình phòng và nhật ký chỉnh cấu hình, gọi tự động/đích danh, gọi lại và đánh dấu lỡ lượt, QR check-in, lịch/sức chứa cho đặt hẹn, điểm CLS/nhà thuốc, outbox và liên kết phiên khám.
- Đã thêm trong working tree: chế độ động mặc định tắt và bật/tắt theo phòng; snapshot chu kỳ P/N/R; chặn gọi trước giờ hẹn; aging trong làn; ghi nhận check-in trễ qua QR/quầy; yêu cầu lý do và audit khi bác sĩ gọi khác đề xuất; ETA trừ thời gian còn lại ước tính của ca đang khám. Tiếp nhận trực tiếp đã có reservation nguyên tử ở Appointment DB dùng chung slot lock/counter, phiếu Queue lưu ID reservation; quầy chọn khoa/dịch vụ và backend chọn phòng/khung còn sức chứa.
- Đã xác nhận Docker E2E: khi bác sĩ hoàn tất phiên `NOI-001`, Queue chuyển sang `COMPLETED` và bỏ khỏi danh sách đang xử lý. Sửa NPE do lượt `IN_PROGRESS` thiếu `startedAt`; seed có mốc bắt đầu, bản ghi cũ thiếu mốc vẫn hoàn tất nhưng không gửi thời lượng thiếu căn cứ vào event.
- Docker thử nghiệm đã gọi NOI-003 sau khi đối soát NOI-001. RabbitMQ nhận hai bản sao AppointmentNoShow không tăng DLQ. Chưa thử ngắt broker.
- Hạn mức đặt online/quầy đã được bổ sung trong Appointment và Admin. Còn kiểm tra camera QR trễ. ETA cần hiệu chỉnh sau khi có số đo hoạt động thực tế.
- Reservation HELD sau khi Queue có thể đã ghi phiếu nhưng chưa xác nhận được ở Appointment giữ sức chứa tới hết ngày để tránh overbooking; retry cùng khóa lấy lại reservation/phiếu rồi thử xác nhận lại. Đã bổ sung đối soát RabbitMQ ở vòng sau.
- PostgreSQL cô lập đã kiểm tra luân phiên/check-in, chốt vắng cạnh tranh với check-in/hủy, retry và sức chứa chung giữa reservation trực tiếp/đặt lịch. Docker E2E đã xác nhận outbox chốt vắng cập nhật Queue → Appointment → Notification và đối soát hoàn tất cập nhật Consultation → Queue/Appointment. Đã thử gián đoạn kết nối trong vòng sau.

## Quy tắc nghiệp vụ đích

1. P:N:R mặc định `1:1:1`. Admin bật hoặc tắt điều chỉnh động theo từng phòng. Trạng thái mặc định tắt. Thay đổi có hiệu lực ở đầu chu kỳ sau.
2. Khi bật, đầu mỗi chu kỳ lấy thời gian chờ lâu nhất của người đủ điều kiện trong từng làn chia ngưỡng P/N/R (mặc định thử nghiệm 15/45/20 phút). Làn có tỷ số cao nhất từ 1 trở lên nhận thêm một lượt. Hòa xử lý theo thời điểm lane được gọi gần nhất, sau đó P, N, R. Tính lại từ cơ sở mỗi chu kỳ, bỏ qua làn rỗng, không tích lũy lượt.
3. Ưu tiên P chỉ từ lý do đã xác minh. N chứa cả lịch đúng hạn và lượt trực tiếp. R chỉ mở khi các kết quả cần thiết đã sẵn sàng. Lịch chưa check-in không được gọi.
4. Trong cùng làn, lượt vượt ngưỡng aging được xét trước; giữa các lượt đã vượt, chờ lâu hơn đứng trước. Với N chưa vượt ngưỡng, xét khung đã phân từ cũ tới mới; trong cùng khung, hẹn đúng hạn trước trực tiếp hoặc hẹn trễ. Phá hòa cuối bằng thời điểm đủ điều kiện, số nội bộ, mã phiếu.
5. Hẹn đến từ cuối khung trở đi vẫn check-in bằng QR/quầy trên phiếu cũ, giữ phòng, mất thứ tự của khung hẹn và được xét theo thời điểm check-in như lượt trực tiếp. Quyền P độc lập vẫn giữ. Lịch chưa check-in chỉ thành NO_SHOW sau khi phòng đóng tiếp nhận trong ngày.
6. Tiếp nhận trực tiếp chọn khoa/dịch vụ; Queue mô phỏng thời gian bắt đầu ở từng phòng/khung theo hàng đợi và lượt đang phục vụ, rồi Appointment chọn phương án sớm nhất và giữ chỗ nguyên tử. Mỗi khung có tổng sức chứa và giới hạn đặt online; phần chênh là dự phòng quầy. Trước giờ khung, quầy chỉ dùng dự phòng. Khi khung bắt đầu, sức chứa online còn trống được mở cho quầy. Giảm giới hạn online dưới số lịch đã đặt bị từ chối. Lịch JSONB cũ thiếu trường này tiếp tục dùng toàn bộ sức chứa cho online đến khi Admin chỉnh. Hòa thì ưu tiên khung sớm, sau đó mã phòng. Sau khi cấp phiếu không tự đổi phòng. Nếu không còn suất, thông báo rõ và không tạo phiếu.
7. Bác sĩ có thể gọi lượt đủ điều kiện khác với đề xuất. Lưu người thao tác, đề xuất, lượt gọi, mã lý do, phiên bản chính sách và quyết định trọng số. Gọi lại cùng khóa không tiêu hao chu kỳ hai lần.
8. ETA dùng thứ tự thực tế có thể gọi, phần thời lượng còn lại của ca đang phục vụ, khung giờ đủ điều kiện, lịch chu kỳ và thời lượng theo dữ liệu phòng. Không hiển thị cam kết khi thiếu dữ liệu.

## Các mốc triển khai

### Mốc A — Scheduler và cấu hình Admin

- Sửa `QueueConfig`, `ConsultationQueueScheduler`, `QueueManagementService`, `QueueRoomConfigurationService`, `QueueConfigResponse`, `RoomQueuePolicyController` và migration mới.
- Lưu cờ động, ngưỡng P/N/R, chu kỳ hiện tại và kế hoạch chu kỳ để các instance không tính hai quyết định khác nhau. Ghi lý do/tỷ số và policy version cùng sự kiện gọi.
- Sửa `frontend/doctor-web/src/lib/schedule-api.ts` và `frontend/doctor-web/src/app/(dashboard)/admin/schedule/page.tsx` để Admin xem và điều chỉnh đúng cấu hình theo phòng.
- Đồng bộ `.planning/queue-service/queue-db.dbml`, SDD và hướng dẫn.

### Mốc B — Quyền ưu tiên, aging và điều phối bác sĩ

- Rà `QueueEntry`, `QueueManagementService`, DTO và màn hình `dashboard/queue` để thể hiện lý do đề xuất, thứ tự trong N, aging, gọi đích danh và giải thích khi gọi khác.
- [x] Mời sớm tùy chọn khi phòng rảnh và ba làn không còn lượt đến hạn; trong N xét trực tiếp chờ 45 phút, hẹn trong 10 phút, rồi trực tiếp theo giờ đến. Lời mời hết hạn sau 2 phút; chỉ một lời mời đang chờ mỗi phòng. Chấp nhận mở điều kiện gọi sớm nhưng bác sĩ vẫn gọi chính thức; từ chối/hết hạn giữ phiếu và vị trí, không tăng số lần gọi và không mời lại phiếu đó. Gọi chính thức hoặc hủy lịch đóng lời mời chưa phản hồi.
- Gọi thủ công cập nhật đúng chu kỳ theo làn thực gọi. Khi gọi khác đề xuất, phải chọn lý do và Queue audit. Không được phép gọi phiếu vắng, chưa check-in, sai phòng hoặc chưa đủ điều kiện.

### Mốc C — Hẹn trễ và NO_SHOW

- [x] Cùng mốc hết khung cho QR bệnh nhân, QR nhân viên và nhập mã phiếu; giữ phiếu/phòng, xếp người trễ theo giờ check-in như trực tiếp, giữ quyền P đã xác minh. Không thêm luồng đăng ký trực tiếp trên mobile.
- [x] Chốt `NO_SHOW` cuối giờ tiếp nhận từ trạng thái Queue `WAITING`; hàng đã check-in, đã gọi, đang khám, lỡ lượt hoặc hủy không bị đánh dấu vắng.
- [x] Queue phát outbox idempotent sang Appointment và Notification; Appointment đổi từ `CONFIRMED` sang `NO_SHOW`, Notification mở đúng phiếu Queue.
- [x] Kiểm tra migration và tranh chấp check-in/hủy với chốt vắng bằng PostgreSQL cô lập; event NO_SHOW được ghi vào outbox đúng một lần.
- [x] Docker E2E tách biệt xác nhận trạng thái `NO_SHOW` qua Queue → Appointment → Notification.
- [x] Thử gián đoạn broker, retry outbox và phát lặp sự kiện.

### Mốc D — Suất tiếp nhận trực tiếp

- Appointment là nguồn thẩm quyền sức chứa, bao gồm suất đã đặt và suất quầy.
- [x] Thêm reservation idempotent, khóa cạnh tranh cùng đặt lịch, đếm HELD/COMMITTED và hết hạn giữ ở cuối ngày; Queue lưu ID, retry cùng khóa trả lại phiếu cũ.
- [x] UI nhận khoa/dịch vụ và hiện phòng/khung máy chủ phân; hết suất không phát phiếu. STAFF chỉ gửi các phòng có cấu hình và assignment phù hợp.
- [x] Lấy danh sách phương án còn sức chứa; Queue mô phỏng thời điểm bắt đầu theo scheduler và hàng đợi từng phòng; Appointment xếp theo giờ dự kiến rồi khóa và kiểm tra lại sức chứa trước khi giữ suất.
- [x] Hành vi retry an toàn: khi chưa rõ kết quả, HELD tiếp tục chiếm suất; cùng `Idempotency-Key` lấy reservation cũ và thử commit lại, kể cả khi options rỗng. Không tự nhả suất có thể đã gắn với phiếu Queue.
- [x] Đã kiểm tra Appointment V9 và Queue V17 trên PostgreSQL cô lập; test đồng thời xác nhận đặt lịch và lượt trực tiếp không cùng chiếm suất cuối.
- [x] Phân tách tổng sức chứa và giới hạn đặt online; quầy dùng suất dự phòng trước giờ khung và nhận suất online dư khi khung bắt đầu. Kiểm thử PostgreSQL xác nhận giới hạn online, chuyển suất theo giờ, hạ hạn mức không ảnh hưởng lịch đã đặt và giữ tương thích JSON lịch cũ.
- [x] Admin cấu hình tổng sức chứa/giới hạn online theo khung; mobile hiển thị số suất đặt online còn lại.
- [x] Build image Appointment/Queue và nghiệm thu giao tiếp thật trong stack thử tách biệt. Xác nhận hạn mức quầy, hai lượt online, từ chối lượt thứ ba và chuyển suất dư khi bắt đầu khung. Web STAFF đã cấp `TST-002` vào ROOM-TST khi phòng này có thời điểm dự kiến sớm hơn ROOM-01; lựa chọn cũng được kiểm tra qua API. Dữ liệu phòng, lịch và trạng thái chờ được chuẩn bị trực tiếp trong DB thử.

### Mốc E — ETA, thông báo và tài liệu

- Dùng scheduler chung cho gọi tiếp theo, dashboard và ETA để không lệch thứ tự giữa API và giao diện.
- [x] Tách thời lượng cấu hình khám ban đầu và đọc kết quả; dự báo gồm phần còn lại của ca hiện tại và thời điểm đủ điều kiện. Mặc định đọc kết quả 5 phút theo ví dụ HTML, chưa phải số đo thực tế.
- [x] Lời mời được phát qua Queue outbox tới Notification; app mở hàng đợi để chấp nhận/từ chối. Web bác sĩ có nút gửi lời mời; payload thông báo chỉ mang mã phiếu/phòng.
- [x] Cập nhật `huong-dan-su-dung/03-dat-lich-check-in.md` và `CHANGELOG.md`; ghi rõ E2E runtime và hiệu chỉnh ETA còn mở.
- [x] Sửa sai lệch ETA ở `QueueManagementService.response()`: mobile, dashboard, walk-in estimate và near-turn dùng chung mốc `roomAvailableAt()`.
- [x] Dự báo phiếu `CALLED` chưa bắt đầu sau ca `IN_PROGRESS`; tính phần còn lại của ca đang khám bằng `startedAt` và thời lượng pha, rồi cộng các lượt đã gọi.
- [x] Test hồi quy qua `patientCurrent()` xác nhận ca đang khám 8/10 phút, một ca `CALLED` khám ban đầu và một ca `CALLED` đọc kết quả trả 17 phút.
- [x] Khi ca đang khám vượt thời lượng cấu hình, bổ sung `estimateDelayed` để app báo chậm và không hiển thị ETA 0 như lời gọi chính thức.
- [x] Seed lịch hẹn thường không mang nhãn `PRIORITY` nếu không có lý do đã xác minh; NOI-001/NOI-002 hiện ở lane `NORMAL`.
- [x] Build image Queue lại sau sửa seed mà không reset dữ liệu DB demo; kiểm tra lại trên Motorola.
- [x] Chạy Queue/Common tests trên PostgreSQL tạm biệt lập (Queue 123/123, Common 53/53), Flutter test hàng đợi và toàn bộ Flutter, `flutter analyze`, rồi cập nhật hướng dẫn/changelog. ETA chưa hiệu chỉnh bằng dữ liệu bệnh viện thật.

## Điều kiện kết thúc

- Cấu hình mới mặc định tắt và DB nâng cấp được từ schema đang có.
- Thứ tự PNR, các biến thể `2:1:1` / `1:2:1` / `1:1:2`, làn rỗng, hòa tỷ số, thay đổi giữa chu kỳ và gọi đích danh đều theo đúng quy tắc.
- Lời mời sớm chỉ xuất hiện khi phòng rảnh và không còn lượt đến hạn; bệnh nhân chỉ phản hồi lời mời của phiếu thuộc tài khoản mình.
- Check-in sớm/đúng hạn/trễ qua cả QR và quầy cho một phiếu duy nhất; NO_SHOW chỉ sau đóng tiếp nhận; đặt online và quầy tuân thủ tổng sức chứa cùng hạn mức được cấu hình.
- Queue dashboard và ETA đưa cùng một thứ tự; hướng dẫn thao tác khớp với API/UI.
- Không gộp hay xóa các thay đổi có sẵn ngoài phạm vi. Không commit hoặc push khi chưa được yêu cầu.

## Tiến độ

- [x] Đọc đặc tả HTML 1.2, bàn giao phiên và trạng thái branch/working tree.
- [x] Thực hiện GitNexus query/impact; xác nhận giới hạn FTS và các rủi ro CRITICAL.
- [x] Mốc A — scheduler P:N:R và Admin: cấu hình động theo phòng, mặc định tắt, lưu snapshot chu kỳ.
- [x] Mốc B — backend/UI đã nối thứ tự, aging, gọi có audit và mời sớm; Docker E2E xác nhận hoàn tất phiên cập nhật Queue, đã thử nhận/từ chối/hết hạn, đã thử cạnh tranh giữa phản hồi và gọi chính thức trên PostgreSQL.
- [x] Mốc C — migration và race check-in/hủy/no-show đã kiểm thử trên PostgreSQL tạm; Docker E2E xác nhận Queue → Appointment → Notification; đã thử kết nối broker gián đoạn và gửi lại.
- [x] Mốc D — migration, retry và tranh chấp sức chứa giữa đặt lịch/lượt trực tiếp đã kiểm thử PostgreSQL; đã kiểm tra liên kết mã giữ suất qua quầy và hai DB Docker. Hạn mức đặt online/quầy, chuyển suất online dư lúc bắt đầu, cập nhật Admin và availability mobile đã được kiểm thử.
- [x] Mốc E — thông báo/deep link, quota và tiếp nhận qua web đã E2E; ETA phiếu bệnh nhân dùng chung dự báo phòng rảnh, cảnh báo phòng chậm và có test hồi quy. Queue 123/123, Common 53/53 trên PostgreSQL. Motorola trước đó đọc lại NOI-004 và hiển thị 2 người phía trước, khoảng 30 phút; đó là trạng thái bình thường, không phải kiểm chứng cảnh báo trễ.

## Kiểm chứng còn thiếu sau E2E 17/12/2026

### 16/12/2026 · Đóng lời mời sớm khi gọi lượt khác

- Khi gọi một lượt tư vấn, khóa các lời mời sớm `PENDING` thuộc cùng cấu hình phòng/ngày và chuyển sang `EXPIRED` trước khi ghi nhận `CALLED`. Dùng cho cả gọi tự động và gọi đích danh; hủy lịch vẫn dùng luồng sự kiện hiện có.
- `RoomQueuePostgresTest` 19/19 trên PostgreSQL 16 cô lập, gồm hai ca gọi bệnh nhân B khi bệnh nhân A còn lời mời pending; `QueueManagementServiceTest` 33/33. Container thử đã dừng/xóa; DB demo không bị thay đổi. Không đổi schema.

- [x] Kiểm thử service xác nhận ca `IN_PROGRESS` vượt thời lượng trả `estimateDelayed=true`; Flutter widget test xác nhận app báo phòng khám đang chậm và không hiển thị “0 phút” như đã đến lượt. Chưa xác nhận phản hồi từ API runtime và cảnh báo trực quan trên Motorola.
- [ ] Quét QR bằng camera Motorola cho lịch đến trễ. Check-in trễ tại quầy và xử lý giờ hết hạn đã có bằng chứng riêng; camera vật lý đã được để lại cho người dùng thử sau.
- [x] Chạy CLS đợt thứ hai xuyên suốt giao diện web. Sau khi đủ kết quả, Queue tạo `NOI-001-R2`, bác sĩ gọi được lượt và phiên khám tiếp tục. Dữ liệu CLS là giả lập.
- [x] Chạy hai trình duyệt web bác sĩ đồng thời gọi cùng phiếu. Một yêu cầu thành công, yêu cầu còn lại nhận 409; DB xác nhận chỉ tăng một lần gọi.
- ETA theo thời lượng cấu hình đã kiểm tra; hiệu chỉnh với dữ liệu đo từ bệnh viện chỉ thực hiện khi có dữ liệu vận hành phù hợp.

### 17/12/2026 · Kiểm tra UI tiếp nhận trong stack cô lập

- Đăng nhập STAFF trong stack thử biệt lập; danh sách phòng hiển thị `Phòng 01 - Nội tổng quát` và `Phòng thử`. Tạo được hồ sơ tổng hợp `TEST QUEUE UI 20261217`, chọn Nội tổng quát / Khám thường.
- Cấp lượt trực tiếp bị từ chối với thông báo `Không còn suất phù hợp trong các phòng/khung còn mở.` Kiểm tra dữ liệu lịch trong DB thử cho thấy ROOM-01 và ROOM-TST chỉ mở 20:30–22:30 theo `Asia/Ho_Chi_Minh`, còn thời điểm thử đã qua khung. Đây là trạng thái hết khung hợp lệ. E2E UI trước đó đã cấp `TST-002` vào ROOM-TST khi phương án tại đây sớm hơn ROOM-01; lần thử sau giờ đóng không làm thay đổi kết luận đó.
- Chạy lại Maven JDK 21 cho Appointment/Queue: 56/56 PASS, 0 fail, 0 skip. Doctor Web `npm run build` exit 0. Mobile queue tests 8/8 PASS và `flutter analyze` không có issue.
- Các container `careflow-quota-check-*` đã dừng, volume thử được giữ lại. `cfui-*` và DB demo không bị thay đổi.

### 17/12/2026 · E2E web tiếp nhận đa phòng

- Trên stack Docker cô lập, đăng nhập STAFF và tìm được hồ sơ tổng hợp `TEST QUEUE UI 20261217`. Sau khi lịch thử được mở đúng trong cả `appointment_room_schedules` và `appointment_schedule_revisions`, giao diện tự cấp `TST-001` vào `ROOM-TST`, khung `00:30–01:00`; Queue `CHECKED_IN` và Appointment `COMMITTED` cùng trỏ tới một mã phiếu/giữ suất.
- Ban đầu POST trả 409 vì fixture chỉ cập nhật lịch hiện hành, còn hàm đọc slot dùng bảng revision vẫn đóng lúc 22:30. Không phải lỗi phân phòng runtime. Chỉ chỉnh lịch trong DB thử.
- Playwright kiểm tra lại race tải phòng ban đầu, truy vấn hồ sơ không mất; đổi phòng thủ công vẫn xóa lựa chọn. Doctor Web Docker build, `npx eslint src/components/WalkInReception.tsx` và E2E đạt. Bản vá UI chỉ thêm theo dõi phòng trước đó để bỏ qua lần gán phòng đầu tiên.
- Hai mục CLS vòng hai và gọi đồng thời đã được kiểm tra sau lần E2E này. Còn mở việc xác nhận cảnh báo ETA trên Motorola, camera QR trễ và hiệu chỉnh ETA bằng dữ liệu bệnh viện.

### Chốt đối chiếu acceptance Q01–Q10 · 17/12/2026

- Đã đối chiếu lại yêu cầu giờ đóng. `RoomSchedulingPostgresTest.lateAdmissionKeepsOneReservationAcrossDeskAndPatientRetries` dùng đồng hồ cố định để kiểm tra 06:29 chưa mở, 06:30 bắt đầu nhận, 07:25 đúng hạn, 07:30 chuyển sang xử lý trễ và 22:09 bị từ chối sau giờ đóng; test cũng kiểm tra retry và đối soát không tạo hai suất cho cùng phiếu. Đây là test Appointment trên PostgreSQL cô lập, nằm trong suite 99/99.
- Không phát hiện tiêu chí Q01–Q10 nào còn thiếu logic hoặc test tự động theo bằng chứng hiện có. Queue 123/123, Common 53/53, Appointment 99/99, Consultation 116/116, Lab 82/82, Notification 41/41; Flutter 285 passed, 15 skipped theo điều kiện/fixture; `flutter analyze` và Doctor Web production build đạt.
- Còn hai bước xác minh ngoài bộ test tự động. Quét QR bằng camera cần một phiếu trễ hợp lệ trên stack cô lập. Motorola hiện ở màn hình đăng nhập và stack cô lập đã dừng, nên không dùng DB demo đang chạy để tạo dữ liệu thử. Hiệu chỉnh ETA thực tế cần số đo khám từ bệnh viện. Hai việc này không phải lỗi code đã biết.
- Không có sửa source trong lượt đối chiếu này. Không stage, commit, push hoặc tạo worktree.
