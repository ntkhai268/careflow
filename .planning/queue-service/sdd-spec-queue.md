# Spec-Driven Development (SDD): Queue Service (`careflow-queue-service`)

> **Bounded Context**: Hàng đợi khám lâm sàng theo phòng (`CONSULTATION`: `INITIAL` & `RESULT_REVIEW`), Tiếp nhận & Check-in (QR + Haversine Geofence / Staff QR / Ticket Code / Manual Walk-in), và Hàng đợi FIFO tại điểm phục vụ Cận lâm sàng (`LAB_EXECUTION`) & Quầy phát thuốc (`PHARMACY_DISPENSING`).
> **Schema Ownership**: `queue` (`queue_configs`, `queue_entries`, `queue_number_sequences`, `service_point_sequences`, `idempotency_records`, `hospital_check_in_configs`, `room_policy_audit`, `outbox_events`, `processed_events`)
> **Port**: `8084`

---

## 1. Bounded Context & Data Ownership

### 1.1. Bảng CSDL thuộc quyền sở hữu (`queue` schema)
| Bảng | Vai trò | Ghi chú |
|---|---|---|
| `queue.queue_configs` | Cấu hình hàng đợi theo phòng (`room_code`) và khoa (`department_id`): `queue_prefix`, thời lượng khám ban đầu/đọc kết quả, `near_turn_threshold`, `missed_policy`, cờ `dynamic_weights_enabled`, ngưỡng P/N/R, snapshot chu kỳ, `last_served_lane`, `policy_version`, `is_active` | Khóa Pessimistic (`FOR UPDATE`) khi cấp số / gọi số tiếp theo; V15 mặc định động tắt và 1:1:1, V18 tách thời lượng đọc kết quả |
| `queue.queue_entries` | Bản ghi lượt hàng đợi (`CONSULTATION`, `LAB_EXECUTION`, `PHARMACY_DISPENSING`) | Snapshot tên bệnh nhân, phòng, trạng thái, thông tin check-in (`late_check_in`); `no_show_at` ghi nhận chốt vắng cuối ngày; lượt trực tiếp lưu `capacity_reservation_id`; lời mời sớm lưu trạng thái, thời điểm gửi/hết hạn/phản hồi và actor |
| `queue.queue_number_sequences` | Bộ đếm số thứ tự theo `(queue_config_id, queue_date)` | Sinh mã `queue_prefix + "-" + %03d` |
| `queue.service_point_sequences` | Bộ đếm số thứ tự theo `(service_point_id, queue_date)` | Sinh mã `LAB-%03d` hoặc `RX-%03d` |
| `queue.idempotency_records` | Lưu trữ Idempotency-Key + SHA-256 request fingerprint cho các lệnh ghi (`MANUAL_INTAKE`, `CALL_NEXT`, `CALL_ENTRY`, `CALL_NEXT_SERVICE_POINT`) | Hỗ trợ cả replay kết quả rỗng (`empty_result = true`) khi hàng đợi trống |
| `queue.hospital_check_in_configs` | Cấu hình tọa độ tâm Geofence bệnh viện (`latitude`, `longitude`, `radius_meters`, `max_accuracy_meters`) | Phục vụ kiểm tra khoảng cách Haversine khi bệnh nhân tự quét QR |
| `queue.room_policy_audit` | Nhật ký thay đổi chính sách hàng đợi phòng khám (`policy_version`, `actor_id`, `settings` JSONB) | Ghi nhận mỗi lần Admin cập nhật cấu hình phòng |
| `queue.outbox_events` / `processed_events` | Transactional Outbox & Consumer Idempotency | Đảm bảo gửi/nhận sự kiện RabbitMQ an toàn |

### 1.2. Liên kết ngoại vi (Cross-Service References)
- `DirectoryClient` / `ReceptionRoomClient` (`careflow-hospital-directory-service`): Kiểm tra phòng hoạt động (`roomType = CONSULTATION`), khoa hoạt động, phân công bác sĩ (`getDoctorByUserId`), và quyền truy cập phòng/service point của nhân viên (`hasStaffRoomAccess`).
- `PatientIntakeClient` / `PatientOwnershipClient` (`careflow-patient-service`): Xác minh chủ sở hữu hồ sơ bệnh nhân (`owner`) và lấy thông tin tối thiểu của bệnh nhân khi tiếp nhận tại phòng (`minimum`).
- `AppointmentCapacityClient` (`careflow-appointment-service`): Giữ/xác nhận/giải phóng suất trực tiếp bằng idempotency. Appointment là nguồn thẩm quyền sức chứa; Queue chỉ phát phiếu sau khi giữ suất thành công. `capacity_reservation_id` là mã tham chiếu liên dịch vụ, không có FK liên database.
- `AppointmentReceptionScheduleClient` (`careflow-appointment-service`): Đọc giờ kết thúc tiếp nhận của phòng theo lịch hiệu lực trong ngày; khi dịch vụ không sẵn sàng, Queue bỏ qua lượt quét để thử lại ở chu kỳ kế tiếp.

---

## 2. State Machine & Invariants

### 2.1. Vòng đời `QueueStatus` (`QueueEntry`)
```
[AppointmentConfirmed] → [WAITING] → [CHECKED_IN] → [CALLED] → [IN_PROGRESS] → [COMPLETED]
                              ├── AppointmentCancelled → [CANCELLED]
                              └── Room reception closes without check-in → [NO_SHOW]

[CALLED] → [MISSED] → [CHECKED_IN or QUEUED] (requeue theo chính sách phòng)
```
- Với các lượt `RESULT_REVIEW`, `LAB_EXECUTION`, và `PHARMACY_DISPENSING`:
  - Trạng thái khởi tạo chờ gọi là `QUEUED` (thay vì `CHECKED_IN`).
  - Lượt `PHARMACY_DISPENSING` chỉ chuyển sang `COMPLETED` khi nhận sự kiện `PrescriptionDispensed` hoặc xác nhận phát thuốc (`completePharmacyEntry`), và chuyển sang `CANCELLED` khi nhận `PrescriptionCancelled`.

### 2.2. Bộ lập lịch 3 làn khám lâm sàng (`ConsultationQueueScheduler`)
- Áp dụng cho `queueType == CONSULTATION` đang chờ gọi (`isWaitingForCall()`):
  1. `PRIORITY` (`consultationPhase == INITIAL && queueClass == PRIORITY`)
  2. `NORMAL` (`consultationPhase == INITIAL && queueClass == NORMAL`)
  3. `RESULT_REVIEW` (`consultationPhase == RESULT_REVIEW`)
- Cơ sở là `PRIORITY → NORMAL → RESULT_REVIEW` theo chu kỳ `1:1:1`. Làn rỗng bị bỏ qua, không tích lũy lượt.
- Admin có thể bật điều chỉnh động theo từng phòng. Đầu chu kỳ, tính thời gian chờ lâu nhất trong mỗi làn chia ngưỡng P/N/R (mặc định 15/45/20 phút). Làn cao nhất từ 1 trở lên được thêm một lượt, tạo `2:1:1`, `1:2:1` hoặc `1:1:2`. Tỷ lệ, lý do và policy version được lưu vào `queue_configs` để tiếp tục đúng khi restart hoặc có nhiều instance.
- Tắt động hoặc chưa làn nào chạm ngưỡng thì chu kỳ là `1:1:1`. Cấu hình thay đổi trong lúc chu kỳ chạy chỉ áp dụng chu kỳ tiếp theo. Gọi đích danh trừ một vị trí của làn thực gọi nếu chu kỳ còn quota.
- ETA dùng cấu hình phút khám ban đầu cho P/N và `avg_result_review_minutes` cho R. Mặc định 5 phút theo ví dụ HTML; Admin có thể hiệu chỉnh theo phòng, chưa phải thống kê thực tế.
- Chỉ gọi lượt đã check-in/đủ điều kiện và đã tới `scheduledStartAt`; dashboard/ETA dùng cùng scheduler. Lượt tương lai vẫn hiện trong danh sách nhưng không thể gọi.
- Trong từng làn, lượt đã vượt aging threshold được xét trước lượt chưa vượt; nếu cùng vượt thì thời gian chờ dài hơn đứng trước. Với N chưa vượt ngưỡng, xếp theo khung được phân từ sớm tới muộn; cùng khung thì lịch hẹn check-in đúng hạn đứng trước lượt trực tiếp/hẹn trễ. Phá hòa cuối bằng `eligibleSinceAt`, số thứ tự nội bộ và ID phiếu.
- Check-in từ thời điểm kết thúc khung hẹn trở đi vẫn thành công, giữ phiếu và phân loại ưu tiên đã xác minh; Queue lưu `late_check_in = true` và xếp lượt như người đến trực tiếp theo thời điểm check-in. Mobile hiện nhãn đến trễ cùng khung cũ.
- Khi giờ tiếp nhận cuối ngày của phòng đã qua, `QueueNoShowScheduler` khóa lượt, chỉ chuyển lịch có phiếu `WAITING` chưa check-in sang `NO_SHOW`; `CHECKED_IN`, `CALLED`, `IN_PROGRESS`, `MISSED` và `CANCELLED` không bị chốt vắng. Queue lưu `no_show_at` và phát outbox `QueueEntryNoShow`; Appointment đổi sang `NO_SHOW` nếu lịch vẫn `CONFIRMED`, sau đó phát `AppointmentNoShow` để Notification gửi tin mở đúng phiếu. Queue outbox tự thử gửi lại; sự kiện lặp không đổi kết quả.
- Mời sớm chỉ tạo đề xuất ở làn N khi phòng trống, không còn lượt đến hạn ở P/N/R và không có lời mời đang chờ. Thứ tự: lượt trực tiếp chờ ≥45 phút, lịch hẹn trong 10 phút tới, rồi trực tiếp theo giờ đến. Mỗi phòng chỉ có một lời mời `PENDING`, hết hạn sau 2 phút; mỗi phiếu chỉ được mời một lần.
- `GET /api/queues/rooms/{roomId}/early-invitation-candidate` cho DOCTOR/ADMIN trả tối đa một đề xuất và lý do; `POST /api/queues/rooms/{roomId}/entries/{entryId}/early-invitation` gửi lời mời và phát outbox `QueueEarlyInvitationOffered`; `POST /api/queues/entries/{entryId}/early-invitation/response` cho PATIENT nhận `{accepted: boolean}` và chỉ cho chủ phiếu phản hồi.
- Chấp nhận lưu `ACCEPTED` và làm lượt đủ điều kiện trước `scheduledStartAt`; không tự phát `PatientCalled`, bác sĩ vẫn phải gọi chính thức. Từ chối/hết hạn không đổi phiếu, phòng, vị trí hoặc `call_attempts`; phiếu không được mời lại. Queue quét lời mời hết hạn mỗi 30 giây; response API cũng tính trạng thái hiệu lực để app không giữ nút phản hồi quá hạn.
- Nếu bác sĩ gọi chính thức hoặc lịch bị hủy trước khi bệnh nhân phản hồi, lời mời `PENDING` được đóng thành `EXPIRED`; không thể chấp nhận một lời mời đã cũ.
- Notification ánh xạ `QueueEarlyInvitationOffered` thành `QUEUE_EARLY_INVITATION` với action `OPEN_QUEUE`, không đưa dữ liệu bệnh án vào push.
- Gọi đích danh khác kết quả `previewNext` phải có `overrideReasonCode` hợp lệ (`CLINICAL_URGENCY`, `PATIENT_REQUEST`, `OPERATIONAL`). Sự kiện gọi ghi `recommendedEntryId`, lý do override và snapshot cycle/policy; lý do điều phối không thay đổi lane hoặc quyền ưu tiên của phiếu. Request lặp dùng fingerprint bao gồm reason.
- `EarlyInvitationService` tạo candidate, gửi thông báo, xác minh chủ phiếu khi nhận phản hồi và chốt hết hạn. Phản hồi idempotent cùng lựa chọn; kết quả trái lựa chọn đã ghi trả `409`.
- Khi gọi bệnh nhân (`callNext` hoặc `call`), hệ thống tính toán danh sách chờ dự kiến và phát sự kiện `QueueNearTurn` cho tối đa `nearTurnThreshold` bệnh nhân đầu hàng chưa được thông báo (`nearTurnNotifiedAt == null`).

### 2.3. Quy tắc cấp số trực tiếp
- `POST /api/queues/entries` không nhận quyền ưu tiên từ STAFF; lượt này phải là `WALK_IN`.
- Queue xác minh hồ sơ, khoa, dịch vụ và danh sách phòng có cấu hình; Appointment lọc phòng theo Directory assignment, khóa slot bằng `appointment_slot_locks`, rồi đếm lịch chưa hủy cộng reservation `HELD` còn hạn/`COMMITTED`.
- Queue lấy các phương án phòng/khung còn sức chứa từ Appointment. Với mỗi phòng, mô phỏng lượt trực tiếp mới trên hàng chờ và lượt đang phục vụ bằng `ConsultationQueueScheduler`; gửi thời điểm dự kiến về Appointment. Appointment xếp theo thời điểm dự kiến, khung, mã phòng, sau đó khóa và kiểm tra lại sức chứa.
- Appointment tạo `appointment_walk_in_reservations` với trạng thái `HELD`, khoa, bệnh nhân, dịch vụ, phòng, ngày, khung và khóa idempotency. Nếu không còn sức chứa trả `409`.
- Queue phát phiếu `CHECKED_IN`, lưu slot, `scheduledStartAt` và ID reservation. Sau khi Queue lưu thành công, Queue gọi `commit`; retry cùng khóa trả lại phiếu và thử commit lại. Lỗi nghiệp vụ Queue giải phóng suất; lỗi không xác định sau ghi giữ suất tới hết ngày để tránh overbooking.
- Lịch đặt trước và lượt trực tiếp cùng cạnh tranh trên cùng lock/counter. Thay đổi lịch phòng không được hạ sức chứa dưới lịch và reservation còn hiệu lực.
- Mỗi slot có `capacity` tổng và `onlineCapacity` dành cho đặt lịch online, với `0 <= onlineCapacity <= capacity`. Lịch cũ chưa có `onlineCapacity` được hiểu là bằng `capacity`.
- Trước giờ bắt đầu slot, lượt trực tiếp chỉ dùng phần quầy `capacity - onlineCapacity`; khi slot bắt đầu, hạn mức online chưa dùng được mở cho lượt trực tiếp. Kiểm tra online và walk-in dùng cùng khóa sức chứa để tránh overbooking.

### 2.4. Quy tắc Check-in (QR & Geofence Haversine)
- **Bệnh nhân tự check-in (`PATIENT_QR_GEOFENCE`)**:
  - Quét mã QR bệnh viện (`checkInQrToken`) hợp lệ trong ngày (`sessionDate == businessDate`) và đúng `siteId`.
  - Kiểm tra quyền sở hữu `patientId` của lịch hẹn (`appointmentId`).
  - Kiểm tra tọa độ GPS hợp lệ (`latitude ∈ [-90, 90]`, `longitude ∈ [-180, 180]`, `0 < accuracyMeters <= maxAccuracyMeters`).
  - Tính khoảng cách Haversine từ vị trí thiết bị đến tâm bệnh viện; từ chối với HTTP `422` nếu `distanceMeters > radiusMeters`.
- **Nhân viên tiếp nhận check-in (`STAFF_QR` / `STAFF_MANUAL`)**:
  - Bắt buộc truyền `roomId` và có quyền truy cập phòng (`requireRoomAccess`).
  - Hỗ trợ quét QR trên phiếu hẹn của bệnh nhân (`qrToken`) hoặc nhập mã phiếu (`ticketCode`).
  - Khóa `pg_advisory_xact_lock` theo `(patientId, departmentId, businessDate)` để chống tạo 2 lượt khám hoạt động cùng khoa trong ngày.

### 2.5. Lời mời khám sớm
- `early_invitation_status`: `NOT_OFFERED → PENDING → ACCEPTED | DECLINED | EXPIRED`; mặc định `NOT_OFFERED`.
- `early_invitation_sent_at`, `early_invitation_by_user_id`, `early_invitation_expires_at`, `early_invitation_responded_at` phục vụ điều phối và audit. Không đặt FK liên service cho user ID.
- Chỉ một lời mời đang hiệu lực trên một phòng. API bác sĩ khóa `QueueConfig` trước khi tính lại candidate và gửi; candidate đã thay đổi trả `409` để bác sĩ tải lại. Patient response khóa đúng `QueueEntry`, kiểm tra `user_id` rồi chuyển trạng thái.
- Lời mời hết hạn sau 2 phút. Scheduler đánh dấu expired mỗi 30 giây; phản hồi đến trễ trả trạng thái `EXPIRED`. Lời mời không sửa `scheduled_start_at`, lane hoặc sequence.

---

## 3. Kiến trúc Module sau Refactor (`careflow-queue-service`)

| Lớp / Thành phần | Trách nhiệm |
|---|---|
| `QueueManagementService` | Facade điều phối giao dịch hàng đợi khám lâm sàng (`manualIntake`, `dashboard`, `callNext`, `call`, `recall`, `miss`, `requeue`, `start`, `complete`, `createAppointmentEntry`, `createResultReviewEntry`) |
| `QueueCheckInSupport` | Tách biệt toàn bộ nghiệp vụ phát hành QR bệnh viện, kiểm tra tọa độ Haversine Geofence, check-in bệnh nhân/nhân viên và kích hoạt lượt `WAITING → CHECKED_IN` |
| `QueueNoShowScheduler` / `QueueNoShowService` | Quét giờ đóng theo lịch từng phòng, khóa phiếu `WAITING` chưa check-in và chốt `NO_SHOW` cuối ngày qua outbox |
| `ServicePointQueueSupport` | Tách biệt toàn bộ nghiệp vụ hàng đợi FIFO tại điểm phục vụ CLS (`LAB_EXECUTION`) và Nhà thuốc (`PHARMACY_DISPENSING`) |
| `QueueAccessValidator` | Tách biệt kiểm tra phân quyền & phân công phòng khám (`requireRoomAccess`), điểm phục vụ (`requireServicePointAccess`), và bác sĩ lâm sàng (`requireClinicalOperator`, `requireEntryAssignmentAccess`) |
| `ConsultationQueueScheduler` | Chu kỳ P:N:R `1:1:1`, lựa chọn thêm lượt động theo ngưỡng, giữ snapshot chu kỳ, dự báo thứ tự và thời gian chờ |
| `QueueRoomConfigurationService` | Quản lý cấu hình hàng đợi theo phòng (`ensure`, `get`, `save`), cấu hình động/ngưỡng, khóa advisory lock bệnh nhân và ghi audit log |
| `ReceptionIntakeService` | Xác minh khoa/phòng được phân công, chủ sở hữu hồ sơ và dịch vụ; yêu cầu Appointment giữ suất rồi mới tạo phiếu `WALK_IN` gắn slot/phòng đã phân |

---

## 4. Error Matrix

| HTTP Status | Tình huống | Thông điệp chuẩn |
|---|---|---|
| `400 Bad Request` | Thiếu `Idempotency-Key`, thiếu thông tin QR/mã phiếu, thiếu `roomId` khi staff check-in, thiếu `position` khi `REQUIRE_MANUAL` | Thông điệp chi tiết theo trường |
| `401 Unauthorized` | Thiếu người thực hiện hoặc QR phiếu hẹn không khớp ticket/user | `"Thiếu người tiếp nhận đã xác thực"` / `"QR không khớp phiếu khám"` |
| `403 Forbidden` | Sai vai trò, chưa được phân công vào phòng/service point, hoặc không phải chủ hồ sơ bệnh nhân | `"Actor chưa được phân công vào phòng này"` / `"Chỉ bác sĩ phụ trách..."` |
| `404 Not Found` | Không tìm thấy `QueueEntry`, `QueueConfig`, `VisitTicket` | `ResourceNotFoundException` |
| `409 Conflict` | Chuyển trạng thái không hợp lệ, chưa gọi đủ 3 lần đã đánh dấu `MISSED`, trùng lượt khám hoạt động trong khoa, hoặc xung đột `Idempotency-Key` | `"Không thể chuyển QueueEntry từ ... sang ..."` |
| `409 Conflict` | Candidate mời sớm đã đổi hoặc phản hồi trái với lựa chọn đã ghi | Tải lại hàng đợi hoặc mở thông báo mới nhất; lời mời quá hạn trả trạng thái `EXPIRED` |
| `422 Unprocessable Entity` | QR khác ngày hiện tại, tọa độ GPS thiếu/sai, độ chính xác GPS vượt ngưỡng, hoặc ngoài bán kính Geofence | `"Bạn đang ở ngoài khu vực bệnh viện, chưa thể check-in"` |
| `503 Service Unavailable` | Không kết nối được Directory Service hoặc Patient Service | `"Không thể xác minh assignment của actor với phòng"` |

---

## 5. Sequence Diagrams (Eraser.io DSL)

```eraser
title Luồng Check-in Bệnh nhân (QR + Geofence) & Gọi số Khám Lâm Sàng 3 Làn

actor Patient
actor Doctor
participant "QueueController" as QC
participant "QueueManagementService" as QMS
participant "QueueCheckInSupport" as QCS
participant "ConsultationQueueScheduler" as CQS
participant "QueueEventService" as QES
database "PostgreSQL (queue)" as DB

Patient -> QC: POST /api/queues/check-in (appointmentId, checkInQrToken, lat, lon, accuracy)
QC -> QMS: checkIn(request, userId, "PATIENT", correlationId)
QMS -> QCS: checkInAsPatient(request, userId, correlationId)
QCS -> DB: Verify Hospital QR + Load QueueEntry & QueueConfig
QCS -> QCS: Validate GPS accuracy & Haversine distance <= radiusMeters
QCS -> DB: Update QueueEntry (WAITING -> CHECKED_IN, eligibleSinceAt = now)
QCS -> QES: append("PatientCheckedIn", queue.checked_in)
QCS --> QC: QueueEntryResponse (position, estimatedWaitMinutes)

Doctor -> QC: POST /api/queues/rooms/{roomId}/call-next (Idempotency-Key)
QC -> QMS: callNextInRoom(roomId, doctorId, "DOCTOR", idempotencyKey, correlationId)
QMS -> DB: Lock QueueConfig FOR UPDATE & check IdempotencyRecord
QMS -> CQS: next(waitingEntries, roomPolicy, currentCycle)
CQS --> QMS: Selection(entry, PNR plan, reason, policyVersion, wait ratios)
QMS -> DB: Update QueueEntry and persistent cycle cursor / consumed slots / last-served timestamps
QMS -> QES: append("PatientCalled", queue.called)
QMS -> QES: append("QueueNearTurn", queue.near_turn) [top N waiting]
QMS --> QC: 200 OK (QueueEntryResponse)
```
