# Đặt lịch, check-in và hàng đợi

**Phạm vi kiểm thử cập nhật ngày 17/12/2026** trên nhánh `feature/khai/followup-journey`. Queue 123/123, Common 53/53, Appointment 99/99, Consultation 116/116, Lab 82/82 và Notification 41/41 đều đạt trên PostgreSQL 16 cô lập. Doctor Web production build đạt; Flutter đạt 285 test, 15 bài được đánh dấu bỏ qua, `flutter analyze` sạch. Docker E2E kiểm tra hai vòng CLS, tranh chấp hai bác sĩ gọi cùng phiếu, cấu hình điều phối và chốt `NO_SHOW`. Đã sửa lỗi sự kiện kết quả CLS khiến Consultation kẹt `AWAITING_CLS`. DB demo không bị thay đổi. Chưa xác nhận trực quan cảnh báo ETA trên Motorola; quét QR bằng camera được để kiểm tra sau và ETA chưa hiệu chỉnh bằng dữ liệu bệnh viện. AI service không chạy trong cụm thử. Xem mục “Phạm vi chưa nghiệm thu”.

## Kịch bản E2E thủ công

Kịch bản này chạy một lượt hẹn từ mobile tới web bác sĩ. Sau khi đạt, có thể chạy riêng nhánh check-in trễ và tiếp nhận không hẹn. Thao tác ghi dữ liệu vào bản sao DB demo; không dùng dữ liệu hoặc tài khoản production, không reset DB và không chạy `docker compose down -v`.

### Chuẩn bị

1. Bật Docker Desktop. Chạy `docker ps` trước. Nếu `cfui-netns` đang chạy và chiếm cổng 3000/8080, tiếp tục dùng stack đó, không mở thêm compose demo. Chỉ khi stack chưa chạy mới dùng `pwsh -NoProfile -File scripts/start-demo-docker.ps1 -CoreOnly` để mở luồng chính không cần RAG. Nếu source vừa đổi và cần build image theo source, chỉ dùng `-Build` khi đã xác nhận không có stack khác chiếm cổng.
2. Chờ các dịch vụ khởi động. Kiểm tra `http://127.0.0.1:8080/actuator/health` trả `UP` và mở `http://localhost:3000/login`. Nếu Docker chưa sẵn sàng, dừng ở đây, không tạo lịch trước khi gateway báo khỏe. Không chạy hai stack cùng dùng cổng 3000/8080.
3. Cắm và mở khóa Motorola, chấp nhận USB debugging. Chạy `adb devices -l`, rồi `adb reverse tcp:8080 tcp:8080`. Mở ứng dụng và đăng nhập PATIENT. Dùng `patient`, `staff` và `an@careflow.vn` theo [trang tài khoản](01-tai-khoan-va-du-lieu.md); STAFF và bác sĩ phải ở hai hồ sơ trình duyệt riêng.
4. Trên mobile và web, kiểm tra bệnh nhân, khoa Nội tổng quát, ROOM-01 và ngày đang chọn. Đọc trạng thái lịch/hàng đợi trước khi làm. Không dùng lượt đã check-in, đã gọi hoặc đã hoàn tất làm lượt thử mới. Không xóa hay sửa trực tiếp dữ liệu DB.

### Ca 1 · Đặt lịch và check-in QR

1. Trên mobile, đặt một lịch mới cho hồ sơ demo của tài khoản PATIENT. Chọn dịch vụ và khung giờ còn chỗ trong ngày đang mở nhận. Ghi mã lịch, ngày và khung giờ vào biên bản. Nếu không có khung còn chỗ, dừng và báo bước này, không thử đặt liên tục.
2. Mở trang tiếp nhận ở `localhost:3000`. Chọn ROOM-01, tìm đúng bệnh nhân và đợi danh sách tự cập nhật. Trạng thái phải là **Đang chờ** và chưa có thời gian tiếp nhận.
3. Tại mobile, mở lịch vừa tạo. Ở quầy, mở QR check-in của bệnh viện. Trong cửa sổ check-in, quét QR bằng Motorola và xác nhận vị trí nếu ứng dụng yêu cầu. Nếu chưa tới giờ mở check-in, chưa có mặt tại bệnh viện hoặc geofence không hợp lệ, ghi nhận điều kiện và dừng, không chuyển sang duyệt tay để coi QR là đạt.
4. Tải lại danh sách tiếp nhận một lần. Cùng lịch phải chuyển sang **Đã check-in** với một phiếu và một thời điểm tiếp nhận. Mobile phải hiện số thứ tự, phòng và trạng thái hàng đợi. Không được sinh phiếu thứ hai khi quét/làm mới lại.

### Ca 1 · Gọi và hoàn tất

5. Mở hàng đợi ROOM-01 bằng `an@careflow.vn`. Lịch thường thuộc làn N; lịch chưa tới `scheduledStartAt` không được gọi, trừ khi bệnh nhân đã nhận lời mời sớm còn hiệu lực. Mặc định scheduler là P:N:R = 1:1:1. Ghi lại lượt hệ thống đề xuất trước khi gọi.
6. Khi phiếu đủ điều kiện, bác sĩ gọi lượt đó. Chờ tối đa 30 giây và kiểm tra trạng thái **Đã gọi** trên web, thông báo/hộp thư trên mobile và liên kết mở đúng màn hàng đợi, đúng số và phòng. Nếu có người khác đứng trước theo chính sách, không gọi đích danh để ép kết quả; ghi lại đề xuất hiện tại.
7. Bác sĩ bắt đầu phiên khám. Queue phải chuyển sang **Đang khám**; mobile mở được hành trình cùng lượt. Chỉ dùng dữ liệu ghi rõ là thử nghiệm. Không nhập thông tin người thật, không tạo chỉ định thuốc thật và không xác nhận cảnh báo dị ứng chỉ để đi tiếp.
8. Hoàn tất phiên một lần theo luồng ứng dụng. Queue phải chuyển sang **Hoàn tất** và biến mất khỏi hàng đợi đang xử lý. Mobile tải lại phải hiển thị trạng thái/kết quả mới nhất, không giữ màn “đang chờ quyết toán” nếu phiên đã kết luận.

### Ca 2 · Check-in trễ

Chỉ chạy bằng một lịch thử mới có giờ kết thúc đã qua, trong khi phòng vẫn mở tiếp nhận và còn sức chứa. Quét QR như Ca 1. Kỳ vọng mobile báo đến trễ; mã lịch/phiếu và phòng được giữ, không tạo lượt thứ hai. Lượt mất thứ tự của khung hẹn và xếp theo thời điểm check-in như lượt trực tiếp; quyền P đã xác minh vẫn giữ nguyên. Nếu phòng đã đóng hoặc hết suất, hệ thống phải từ chối cấp phiếu mới. Không đổi giờ máy hoặc sửa DB để tạo điều kiện thử.

### Ca 3 · Tiếp nhận không hẹn

1. STAFF chọn khoa Nội tổng quát và dịch vụ Khám thường, tìm một hồ sơ thử chưa có lượt hoạt động trong ngày.
2. Chọn **Cấp số khám không hẹn**. Máy chủ tự chọn phòng/khung còn sức chứa có thời điểm bắt đầu dự kiến sớm nhất. Ghi phòng, khung giờ và mã phiếu trả về. Tải lại danh sách, phiếu vẫn cùng phòng và cùng reservation.
3. Bác sĩ chỉ gọi khi lượt đã đủ điều kiện. Nếu hết sức chứa, phòng đóng hoặc không có dịch vụ phù hợp, hệ thống phải báo lỗi và không sinh phiếu.

### Báo kết quả

Gửi một lỗi mỗi lần theo mẫu `Mã bước | giờ | vai trò | mã phiếu thử | mong đợi | thực tế | tải lại có đổi không`. Có thể đính kèm ảnh đã che tên, ngày sinh, thông tin y tế và mã QR. Không gửi mật khẩu, cookie, access token, mã QR hoặc mã liên kết. Nếu phát hiện trùng phiếu, sai người/phòng hoặc trạng thái đã lưu không rõ, dừng thao tác và báo ngay, không bấm lặp.

## Luồng bệnh nhân có lịch

1. Đăng nhập bằng tài khoản PATIENT, chọn hồ sơ, khoa, dịch vụ và khung giờ còn chỗ để đặt lịch.
2. Mở phiếu của lịch trong ngày tại bệnh viện. Quét QR check-in và xác nhận vị trí theo cấu hình geofence, hoặc nhờ nhân viên quét QR/nhập mã phiếu.
3. Mặc định mở check-in trước giờ hẹn 30 phút. Ví dụ hẹn 07:00–07:30, lúc 06:29 hệ thống báo có thể quét từ 06:30. Từ 06:30 đến trước 07:30, check-in thành công giữ quyền theo lịch. Trước 07:00, bác sĩ chỉ gọi được nếu bệnh nhân đã nhận lời mời sớm.
4. Từ thời điểm kết thúc khung trở đi, QR/quầy vẫn nhận check-in nếu lịch còn hiệu lực, phòng còn mở và còn suất trong ngày. Nếu đã đóng hoặc hết suất, không tạo phiếu khác. Khi hệ thống chưa xác minh được sức chứa, thử lại bằng phiếu cũ. Phiếu và phòng được giữ; mobile hiển thị “đã đến trễ”, lượt không còn thứ tự của khung hẹn và được xếp theo thời điểm check-in như lượt trực tiếp. Quyền ưu tiên P đã xác minh không bị mất.
5. Bác sĩ mở Hàng đợi khám. Hệ thống đề xuất P → N → R theo chu kỳ mặc định 1:1:1; lượt tương lai không đủ điều kiện để gọi. Bác sĩ chỉ gọi được lượt đủ điều kiện.
6. Nếu bác sĩ chọn gọi lượt khác đề xuất, chọn lý do điều phối. Nhật ký lưu lượt được chọn, lượt hệ thống đề xuất và phiên bản chính sách; lý do không tự cấp quyền ưu tiên.
7. Làn ưu tiên chỉ do nhân viên/Admin xác minh tại quầy. Payload từ tài khoản bệnh nhân không thể tự chuyển lượt sang P.

### Lời mời khám sớm

1. Khi phòng trống và không còn lượt đến hạn trong P, N, R, màn bác sĩ có thể đề xuất một người đã check-in ở làn N: người đến trực tiếp chờ ít nhất 45 phút trước, tiếp theo là lịch hẹn trong 10 phút tới, rồi người đến trực tiếp theo giờ đến.
2. Bác sĩ gửi lời mời tùy chọn. Bệnh nhân nhận thông báo và có 2 phút để chấp nhận hoặc từ chối tại màn hàng đợi trên mobile.
3. Chấp nhận chỉ cho phép lượt đủ điều kiện trước giờ hẹn; bác sĩ vẫn phải bấm gọi chính thức. Từ chối hoặc hết hạn giữ nguyên phiếu, phòng, vị trí và số lần gọi; phiếu đó không được mời sớm lần nữa. Nếu bác sĩ gọi chính thức hoặc lịch bị hủy trước khi phản hồi, lời mời chờ bị đóng.

## Luồng tiếp nhận trực tiếp

1. Nhân viên chọn chuyên khoa và dịch vụ, tìm hồ sơ bệnh nhân (hoặc tạo hồ sơ tiếp nhận mới).
2. Chọn **Cấp số khám không hẹn**. Máy chủ lọc các phòng khám đang hoạt động, có cấu hình Queue và thuộc khoa; với STAFF, chỉ xét phòng được phân công.
   - Trong lúc phòng được tải lần đầu, nội dung đang nhập vẫn được giữ. Khi nhân viên chủ động đổi phòng, hồ sơ đang tìm/chọn được xóa để tránh cấp nhầm.
3. Queue Service mô phỏng thời gian bắt đầu ở mỗi phòng/khung còn chỗ bằng hàng đợi đang chờ, lượt đang phục vụ và scheduler hiện hành. Appointment Service chọn thời gian dự kiến sớm nhất; nếu bằng nhau, chọn khung sớm hơn rồi mã phòng.
4. Appointment Service khóa phòng/ngày/khung và kiểm tra lại sức chứa trước khi giữ chỗ. Đặt lịch hẹn và lượt trực tiếp cùng khóa slot/counter nên hai thao tác cạnh tranh cùng một hạn mức.
5. ADMIN cấu hình tổng sức chứa và giới hạn đặt online cho từng khoảng lịch. Phần còn lại là dự phòng quầy. Ví dụ tổng 3 suất, tối đa 2 suất đặt online và 1 suất quầy. Trước khi khung bắt đầu, lượt trực tiếp chỉ dùng suất quầy; lúc khung bắt đầu, suất online chưa dùng được mở cho quầy. Các lịch cũ chưa có giới hạn online giữ nguyên toàn bộ sức chứa cho đặt online cho đến khi ADMIN chỉnh cấu hình.
6. Sau khi giữ suất thành công, Queue tạo một phiếu `WALK_IN` với phòng và khung đã phân. Không tạo bản ghi lịch hẹn giả. Màn quầy hiện mã phiếu, phòng và khung giờ.
7. Nếu hết suất trong các phòng được phép hoặc dịch vụ/khoa/phòng không hợp lệ, hệ thống trả lỗi và không phát phiếu. Khi Queue từ chối trước khi ghi phiếu, suất được giải phóng; nếu lỗi xảy ra sau khi Queue có thể đã ghi phiếu, suất được giữ tới hết ngày để tránh cấp vượt sức chứa. Gửi lại cùng `Idempotency-Key` sẽ lấy lại reservation đã giữ và phiếu Queue cũ rồi thử xác nhận lại, kể cả khi danh sách sức chứa hiện tại không còn slot trống.
8. Lượt được gọi khi tới `scheduledStartAt`. Nếu được phân vào khung sau, phiếu vẫn có thể xem nhưng chưa đủ điều kiện để bác sĩ gọi.

## Chia hạn mức khung giờ

Trong **Lịch phòng và hàng đợi**, ADMIN đặt **Tổng sức chứa**, **Giới hạn đặt online** và xem phần **Dự phòng quầy** được tính bằng hiệu hai giá trị. Hạn mức được kiểm tra lại dưới cùng khóa PostgreSQL trước khi cấp lịch hoặc phiếu trực tiếp. Giảm giới hạn online xuống dưới số lịch đã đặt bị từ chối. Không cần migration DB vì cấu hình lịch được lưu trong JSONB; lịch cũ giữ nguyên toàn bộ sức chứa cho đặt online đến khi ADMIN cập nhật.

## Cấu hình trọng số

Tài khoản ADMIN mở **Lịch phòng và hàng đợi**, chọn khoa/phòng, rồi mở **Hàng đợi phòng**. Có thể cấu hình thời lượng khám ban đầu và đọc kết quả riêng. Giá trị đọc kết quả khởi tạo 5 phút theo ví dụ HTML, có thể chỉnh theo phòng và chưa phải số đo. Mặc định điều chỉnh trọng số động tắt và lịch chạy P:N:R = 1:1:1. Khi bật, đầu chu kỳ kế tiếp làn có tỷ lệ thời gian chờ/ngưỡng cao nhất (P 15 phút, N 45 phút, R 20 phút theo mặc định) có thể nhận một lượt bổ sung. Lượt bổ sung không tích lũy qua chu kỳ. Ngưỡng cùng lúc nhận diện lượt chờ lâu trong từng làn; lượt đã vượt ngưỡng được xét trước các lượt chưa vượt, sau đó mới áp dụng thứ tự khung giờ.

## Dữ liệu demo Queue

- Bản seed mới trên các DB demo sạch bắt đầu với `NOI-001` đang khám và `NOI-002` chờ check-in. Hai lượt là lịch hẹn thường, không có lý do ưu tiên đã xác minh, nên `priorityLevel=APPOINTMENT` và `queueClass=NORMAL`. Trên DB `cfui` đã dùng thử ngày 16/12/2026, Appointment/Consultation giữ trạng thái runtime; sau một lần reset Queue riêng, `NOI-001` được đồng bộ về `COMPLETED`, `NOI-002` về `CHECKED_IN` và `late_check_in=true`. Đây là trạng thái đã đối soát của DB demo hiện tại, không phải trạng thái seed ban đầu.
- Profile `demo` giữ lượt Queue trong ngày nếu đã có dữ liệu. Không reset riêng DB Queue để làm sạch hàng đợi khi Appointment/Consultation vẫn giữ dữ liệu runtime; phải dùng một bộ DB demo đồng bộ hoặc đối soát trạng thái trước khi test lại.
- Ở DB demo sạch, `NOI-001` được seed là ca `IN_PROGRESS`: Queue, Appointment và Consultation cùng trạng thái; Queue seed thời điểm `startedAt`. Kết thúc phiên chuyển lượt sang `COMPLETED` và bỏ khỏi danh sách đang xử lý. Trên DB `cfui` hiện tại, `NOI-001` đã `COMPLETED`. Lượt cũ thiếu `startedAt` vẫn có thể hoàn tất; khi thiếu thời lượng thực tế, hệ thống không đưa số ước lượng đó vào thống kê.
- Nếu ca đã khóa nhưng phiếu còn đang khám, mở lại phiên và chọn **Đối soát hoàn tất**. Về **Hàng đợi khám**, chọn **Gọi lượt tiếp theo**. Với dữ liệu thử sau khi NOI-002 vắng, NOI-003 hiện **Đã gọi số (1/3)** và đề xuất chuyển sang NOI-004.
- Ở DB demo sạch, `NOI-002` là lịch `CONFIRMED` chưa check-in, Queue ở `WAITING`; dùng phiếu này để thử QR/quầy. Nếu không check-in trước giờ đóng tiếp nhận, scheduler chốt `NO_SHOW`, cập nhật Appointment và gửi thông báo. Trên DB `cfui` hiện tại, phiếu đã `CHECKED_IN` trễ; không dùng phiếu này để thử lại check-in hoặc `NO_SHOW`.
- `NOI-003` đến `NOI-005` đã check-in. Lịch sử khám demo tách khỏi lịch hôm nay, không dùng chung `appointmentId`.

## Kết quả mong đợi

- ETA trên phiếu bệnh nhân là thời gian dự kiến theo hàng đợi có thể gọi: trừ phần thời lượng ước tính còn lại của ca đang khám, cộng các phiếu đã được gọi nhưng chưa bắt đầu, rồi tính lịch chờ và điều kiện giờ hẹn. Nếu ca hiện tại vượt thời lượng cấu hình, app báo phòng khám đang chậm và thời gian chờ có thể thay đổi; app không coi mốc 0 phút là lời gọi. Đây là ước lượng theo cấu hình, không phải cam kết giờ khám; cần hiệu chỉnh khi có dữ liệu vận hành thực tế.

- Với dữ liệu mẫu mới, mở **Hành trình đang diễn ra** của Mai rồi **Theo dõi hàng đợi**. Khi web đề xuất NOI-004 sau NOI-003, bác sĩ chọn **Gọi lượt tiếp theo** một lần. Giữ màn hình mở khoảng 20 giây. App tự hiện **Đã đến lượt bạn**, NOI-004, ROOM-01. Dùng phiếu chưa gọi để thử lại.

- Một lịch chỉ có một phiếu Queue; check-in lặp lại không sinh phiếu mới.
- Sau giờ kết thúc tiếp nhận của phòng, chỉ phiếu lịch hẹn còn `WAITING` mới chuyển thành `NO_SHOW`; lịch đã check-in, đang chờ bác sĩ, đã lỡ lượt hoặc đã hủy không bị chốt vắng. Lịch Appointment được cập nhật sau khi nhận sự kiện Queue.
- Gọi trước giờ hẹn bị máy chủ từ chối nếu chưa có lời mời sớm được bệnh nhân chấp nhận; lời mời không tự gọi bệnh nhân.
- Trong cùng làn, lượt đã vượt ngưỡng chờ P/N/R được xét trước; giữa các lượt đã vượt ngưỡng, chờ lâu hơn đứng trước. Với các lượt N chưa vượt ngưỡng: khung giờ sớm hơn đứng trước; trong cùng khung, hẹn đúng hạn đứng trước lượt trực tiếp/hẹn trễ. Phá hòa cuối bằng thời điểm đủ điều kiện, số nội bộ và ID.
- Nếu bác sĩ gọi khác đề xuất, giao diện yêu cầu lý do và API ghi dấu audit cùng snapshot chu kỳ. Gọi trước `scheduledStartAt` bị từ chối, trừ khi bệnh nhân đã chấp nhận lời mời sớm còn hiệu lực.
- Lời mời sớm không phải lệnh gọi. Chỉ bệnh nhân sở hữu phiếu mới phản hồi; chấp nhận mở điều kiện gọi sớm, còn từ chối/hết hạn không đổi vị trí hay số lần gọi.
- Tắt trọng số động luôn dùng 1:1:1. Bật/tắt khi chu kỳ đang chạy chỉ có hiệu lực từ chu kỳ tiếp theo.

## Kiểm tra đồng thời

- Dùng phiếu mới ở trạng thái chờ tiếp nhận. Bệnh nhân xác nhận QR cùng lúc với nhân viên duyệt vào. Tải lại, kiểm tra chỉ có một phiếu và một giờ tiếp nhận.
- Dùng hai tài khoản bác sĩ có phân công cùng phòng, gọi đích danh cùng một phiếu đang đủ điều kiện. Một lần gọi thành công, bên còn lại nhận xung đột. Tải lại để xem trạng thái mới. Dùng phiếu mới cho lần thử sau.
- Tạo hai chỉ định trong một phiên. Hoàn tất chỉ định thứ nhất, xác nhận chưa có lượt đọc kết quả. Hoàn tất chỉ định thứ hai rồi đồng bộ lại. Kiểm tra chỉ có một lượt đọc cùng phiên, đúng bệnh nhân và phòng. Lặp lại với phiên mới. Để thử đợt tiếp theo, bắt đầu đọc kết quả, tạo chỉ định bổ sung trong cùng phiên rồi chuyển chờ CLS. Sau khi đủ kết quả, kiểm tra lượt đọc thứ hai có đuôi -R2. Đồng bộ lại đợt cũ không sinh lượt mới. Đã chạy hai đợt qua web trên stack cô lập, gồm hoàn tất CLS, chuyển phiên về chờ đọc kết quả và tiếp tục khám sau khi bác sĩ gọi lượt đọc.

## Tạm vắng

1. Mở **Hàng đợi phòng khám** trên phiếu đã check-in trước khung giờ, chưa nhận lời mời. Chọn **Báo tạm vắng**. Web bác sĩ không đề xuất mời sớm phiếu này.
2. Chọn **Đã quay lại** khi có mặt. Hệ thống xét lại điều kiện mời sớm. Thời gian vắng không cộng vào ngưỡng chờ. Khi đến khung giờ, hệ thống gọi theo quy tắc bình thường.
3. Ngắt mạng trên máy thử sau khi đã tải phiếu. Lần làm mới kế tiếp hiển thị giờ cập nhật gần nhất. Kết nối lại, kéo xuống hoặc đợi khoảng 20 giây để tải lại. Thử lại bằng phiếu mới nếu đã tới khung giờ.
4. Tại quầy, nếu chưa xác nhận được suất thì tải lại danh sách trước khi thao tác lại. Hệ thống tự đối soát các suất giữ quá một phút. Khi mất kết nối, suất được giữ cho tới khi đối soát được hoặc hết ngày.

## Thử lại trên máy

1. Dùng một phiếu mới chưa check-in trong ngày. Sau khi hết khung và trước giờ đóng phòng, chọn **Duyệt vào** tại quầy. Kiểm tra số và phòng giữ nguyên, trạng thái đã tiếp nhận, mobile báo đến trễ. Tải lại để kiểm tra không phát sinh phiếu thứ hai. Dùng một lịch khác để thử quét QR.
2. Để thử mời sớm, chuẩn bị phiếu đã check-in sắp tới giờ, phòng rảnh và không có lượt đến hạn. Thử riêng từng phiếu với ba lựa chọn nhận, từ chối hoặc đợi 2 phút. Chỉ khi nhận lời và bác sĩ gọi chính thức mới tính một lần gọi sớm.
3. Tạo lời mời sớm đang chờ cho một bệnh nhân, sau đó đưa một bệnh nhân khác tới giờ được gọi. Gọi bệnh nhân thứ hai bằng **Gọi tiếp theo**; lặp lại bằng **Gọi đích danh** ở một lượt thử riêng. Tải lại hàng đợi và xác nhận lời mời chưa phản hồi chuyển sang hết hiệu lực.
4. Bật push trên điện thoại của tài khoản nhận phiếu, đưa app về nền rồi gọi phiếu trên web. Chạm thông báo và đăng nhập lại cùng tài khoản nếu được yêu cầu. Kiểm tra đúng màn hàng đợi, số và phòng.

## Phạm vi chưa nghiệm thu

Kiểm thử PostgreSQL cô lập xác nhận đặt lịch và tiếp nhận trực tiếp dùng chung sức chứa, retry giữ suất idempotent, tranh chấp check-in/hủy với chốt `NO_SHOW`, cùng điều phối hàng đợi. Queue đạt 123/123, Common 53/53, Appointment 99/99, Consultation 116/116, Lab 82/82 và Notification 41/41, không lỗi hoặc bỏ qua. Appointment có 12 bài tích hợp lịch/sức chứa. Web E2E đã chạy hai đợt CLS trong cùng phiên và xác nhận tranh chấp hai bác sĩ gọi cùng phiếu chỉ có một lần thành công. Flutter đạt 285 test, 15 bài được đánh dấu bỏ qua; `flutter analyze` sạch. Chưa xác nhận trực quan cảnh báo ETA trên Motorola vì không có cửa sổ thiết bị trong phiên điều khiển. Quét QR bằng camera được để kiểm tra sau. AI capabilities trả 503 trong cụm thử do AI service không chạy. ETA chưa được hiệu chỉnh bằng số liệu thực tế bệnh viện. Môi trường kiểm thử đã dừng và dữ liệu thử được giữ riêng; DB demo không bị thay đổi. Đây không phải kiểm thử lâm sàng hoặc đánh giá năng suất phòng khám.
