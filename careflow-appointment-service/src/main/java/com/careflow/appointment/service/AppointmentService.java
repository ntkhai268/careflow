package com.careflow.appointment.service;

import com.careflow.appointment.client.AppointmentConsultationClient;
import com.careflow.appointment.client.DirectoryClient;
import com.careflow.appointment.client.PatientClient;
import com.careflow.appointment.client.dto.DoctorProfileResponse;
import com.careflow.appointment.client.dto.RoomResponse;
import com.careflow.appointment.client.dto.ServicePriceResponse;
import com.careflow.appointment.dto.request.CreateAppointmentRequest;
import com.careflow.appointment.dto.request.CreateFollowUpRequest;
import com.careflow.appointment.dto.request.UpdateAppointmentStatusRequest;
import com.careflow.appointment.dto.request.WalkInReservationRequest;
import com.careflow.appointment.dto.request.WalkInSlotPreference;
import com.careflow.appointment.dto.response.AppointmentResponse;
import com.careflow.appointment.dto.response.AssignmentAccessResponse;
import com.careflow.appointment.dto.response.ClinicalContextResponse;
import com.careflow.appointment.dto.response.RoomAssignmentResponse;
import com.careflow.appointment.dto.response.TimeSlotAvailabilityResponse;
import com.careflow.appointment.dto.response.WalkInReservationResponse;
import com.careflow.appointment.dto.response.WalkInCapacityOptionResponse;
import com.careflow.appointment.mapper.AppointmentMapper;
import com.careflow.appointment.model.Appointment;
import com.careflow.appointment.model.AppointmentStatus;
import com.careflow.appointment.model.Department;
import com.careflow.appointment.repository.AppointmentRepository;
import com.careflow.appointment.repository.AppointmentSlotLockRepository;
import com.careflow.appointment.repository.WalkInReservationRepository;
import com.careflow.common.constants.AppConstants;
import com.careflow.common.dto.ApiResponse;
import com.careflow.common.exception.BusinessException;
import com.careflow.common.exception.ResourceNotFoundException;
import com.careflow.common.security.PatientOwnershipClient;
import feign.FeignException;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronization;
import org.springframework.transaction.support.TransactionSynchronizationManager;

import java.time.Clock;
import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalTime;
import java.time.ZoneId;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.HexFormat;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;

@Service
@Slf4j
public class AppointmentService {

    private static final ZoneId HOSPITAL_ZONE = ZoneId.of("Asia/Ho_Chi_Minh");
    private static final Pattern TIME_SLOT_PATTERN = Pattern.compile(
            "^\\s*(\\d{1,2}):(\\d{2})\\s*-\\s*(\\d{1,2}):(\\d{2})\\s*$");
    private static final Set<String> VALID_CONSULTATION_STATUSES = Set.of(
            "IN_PROGRESS", "AWAITING_CLS", "AWAITING_REVIEW", "READY_TO_COMPLETE",
            "COMPLETED", "CANCELLED", "TRANSFERRED");
    private static final Set<String> CLOSED_FOR_FOLLOW_UP_STATUSES = Set.of(
            "CANCELLED", "TRANSFERRED");
    private static final Set<String> ACTIVE_HANDOVER_CONSULTATION_STATUSES = Set.of(
            "IN_PROGRESS", "READY_TO_COMPLETE", "COMPLETED");

    public static final List<String> DEFAULT_TIME_SLOTS = List.of(
            "07:30-08:00", "08:00-08:30", "08:30-09:00", "09:00-09:30",
            "09:30-10:00", "10:00-10:30", "10:30-11:00", "11:00-11:30",
            "13:30-14:00", "14:00-14:30", "14:30-15:00", "15:00-15:30",
            "15:30-16:00", "16:00-16:30");

    @Autowired(required = false)
    private PatientOwnershipClient currentOwners;

    private final AppointmentRepository appointmentRepository;
    private final AppointmentEventService appointmentEvents;
    private final DirectoryClient directoryClient;
    private final PatientClient patientClient;
    private final AppointmentSlotLockRepository appointmentSlotLockRepository;
    private final WalkInReservationRepository walkInReservationRepository;
    private final AppointmentConsultationClient consultations;
    private final RoomScheduleService schedules;
    private final AppointmentCommandStore commands;
    private final RoomSlotAllocationPolicy allocationPolicy;

    @org.springframework.beans.factory.annotation.Autowired
    private ReservationReconciliation reconciliation;

    @Value("${appointment.max-appointments-per-slot:5}")
    private int maxAppointmentsPerSlot = 5;

    @Value("${appointment.early-check-in-minutes:30}")
    private int earlyCheckInMinutes = 30;

    private final Map<String, AppointmentResponse> idempotencyStore = new ConcurrentHashMap<>();

    private record ValidatedWalkInRequest(Department department,
                                          ServicePriceResponse service,
                                          List<String> roomIds) {
    }

    public AppointmentService(AppointmentRepository appointmentRepository,
                              AppointmentEventService appointmentEvents,
                              DirectoryClient directoryClient,
                              PatientClient patientClient,
                              AppointmentSlotLockRepository appointmentSlotLockRepository,
                              AppointmentConsultationClient consultations) {
        this(appointmentRepository, appointmentEvents, directoryClient, patientClient,
                appointmentSlotLockRepository, consultations, null, null);
    }

    public AppointmentService(AppointmentRepository appointmentRepository,
                              AppointmentEventService appointmentEvents,
                              DirectoryClient directoryClient,
                              PatientClient patientClient,
                              AppointmentSlotLockRepository appointmentSlotLockRepository,
                              AppointmentConsultationClient consultations,
                              RoomScheduleService schedules,
                              AppointmentCommandStore commands) {
        this(appointmentRepository, appointmentEvents, directoryClient, patientClient,
                appointmentSlotLockRepository, consultations, schedules, commands, null);
    }

    @Autowired
    public AppointmentService(AppointmentRepository appointmentRepository,
                              AppointmentEventService appointmentEvents,
                              DirectoryClient directoryClient,
                              PatientClient patientClient,
                              AppointmentSlotLockRepository appointmentSlotLockRepository,
                              AppointmentConsultationClient consultations,
                              RoomScheduleService schedules,
                              AppointmentCommandStore commands,
                              WalkInReservationRepository walkInReservationRepository) {
        this.appointmentRepository = appointmentRepository;
        this.appointmentEvents = appointmentEvents;
        this.directoryClient = directoryClient;
        this.patientClient = patientClient;
        this.appointmentSlotLockRepository = appointmentSlotLockRepository;
        this.walkInReservationRepository = walkInReservationRepository;
        this.consultations = Objects.requireNonNull(consultations);
        this.schedules = schedules;
        this.commands = commands;
        this.allocationPolicy = new RoomSlotAllocationPolicy(
                appointmentRepository,
                appointmentSlotLockRepository,
                directoryClient,
                schedules,
                () -> maxAppointmentsPerSlot,
                walkInReservationRepository);
    }

    @Transactional
    public Admission admit(UUID appointmentId, UUID patientId, UUID entryId, String roomId,
                           UUID actor, String role) {
        return admitAt(appointmentId, patientId, entryId, roomId, actor, role, Clock.system(HOSPITAL_ZONE));
    }

    @Transactional
    Admission admitAt(UUID appointmentId, UUID patientId, UUID entryId, String roomId,
                      UUID actor, String role, Clock clock) {
        var booking = appointmentRepository.findByIdForUpdate(appointmentId)
                .orElseThrow(() -> new BusinessException(409, "Không tìm thấy lịch tiếp nhận."));
        UUID owner = booking.getOwnerUserId();
        if (!(AppConstants.ROLE_STAFF.equals(role) || AppConstants.ROLE_ADMIN.equals(role)
                || (AppConstants.ROLE_PATIENT.equals(role) && actor.equals(owner)))) {
            throw new BusinessException(403, "Không có quyền tiếp nhận lịch này.");
        }
        Instant now = clock.instant();
        var local = now.atZone(HOSPITAL_ZONE);
        LocalDate date = local.toLocalDate();
        if (!date.equals(booking.getAppointmentDate()) || !roomId.equals(booking.getRoomId())
                || !patientId.equals(booking.getPatientId()) || booking.getStatus() != AppointmentStatus.CONFIRMED) {
            throw new BusinessException(409, "Lịch không còn phù hợp để tiếp nhận.");
        }
        LocalTime closes = schedules.closingTime(roomId, date);
        if (closes == null || !local.toLocalTime().isBefore(closes)) {
            throw new BusinessException(409, "Phòng đã đóng tiếp nhận.");
        }
        String window = normalizeTimeSlot(booking.getTimeSlot());
        var opens = date.atTime(LocalTime.parse(window.substring(0, 5)))
                .minusMinutes(Math.max(0, earlyCheckInMinutes));
        if (local.toLocalDateTime().isBefore(opens)) {
            return new Admission(null, null, null, opens.toLocalTime().toString());
        }
        LocalTime end = LocalTime.parse(window.substring(6));
        if (local.toLocalTime().isBefore(end)) return new Admission(now, null, null);

        // Serialize retries by appointment, even when the QR and desk actors differ.
        String key = "late:" + appointmentId;
        var previous = walkInReservationRepository.findByRequestKeyForUpdate(owner, key);
        if (previous.isPresent()) {
            var held = previous.get();
            if (!entryId.equals(walkInReservationRepository.queueEntryId(held.reservationId()))
                    || !Set.of("HELD", "COMMITTED").contains(held.status())) {
                throw new BusinessException(409, "Suất đã gắn với phiếu khác.");
            }
            return new Admission(now, held.reservationId(), held.scheduledStartAt());
        }
        var department = booking.getDepartment();
        var slot = allocationPolicy.resolveWalkInAssignment(department, date, Set.of(roomId), List.of(), now);
        UUID id = UUID.randomUUID();
        String service = booking.getServiceCode() == null ? "GENERAL_CONSULTATION" : booking.getServiceCode();
        walkInReservationRepository.insert(id, owner, key, walkInFingerprint(patientId, department, service, date),
                slot.assignment().departmentId(), department.name(), patientId, service, roomId,
                slot.assignment().roomDisplayName(), date, slot.timeSlot(), slot.scheduledStartAt(),
                date.plusDays(1).atStartOfDay(HOSPITAL_ZONE).toInstant());
        walkInReservationRepository.linkPending(id, entryId);
        return new Admission(now, id, slot.scheduledStartAt());
    }

    public record Admission(Instant checkedInAt, UUID reservationId, Instant scheduledStartAt, String opensAt) {
        Admission(Instant checkedInAt, UUID reservationId, Instant scheduledStartAt) {
            this(checkedInAt, reservationId, scheduledStartAt, null);
        }
    }

    @Transactional
    public WalkInReservationResponse reserveWalkIn(WalkInReservationRequest request,
                                                   UUID actorUserId,
                                                   String role,
                                                   String idempotencyKey) {
        if (walkInReservationRepository == null || appointmentSlotLockRepository == null) {
            throw new BusinessException(503, "Chức năng giữ suất tiếp nhận chưa sẵn sàng.");
        }
        if (idempotencyKey == null || idempotencyKey.isBlank() || idempotencyKey.length() > 128) {
            throw new BusinessException(400, "Idempotency-Key không hợp lệ.");
        }
        ValidatedWalkInRequest validated = validateWalkInRequest(request, actorUserId, role);
        LocalDate serviceDate = request.serviceDate();
        Department department = validated.department();
        ServicePriceResponse service = validated.service();
        List<String> roomIds = validated.roomIds();

        String fingerprint = walkInFingerprint(request.patientId(), department, service.code(), serviceDate);
        walkInReservationRepository.lockRequest(actorUserId, idempotencyKey);
        var previous = walkInReservationRepository.findByRequestKeyForUpdate(actorUserId, idempotencyKey);
        if (previous.isPresent()) {
            WalkInReservationResponse reservation = previous.get();
            if (!reservation.patientId().equals(request.patientId())
                    || !reservation.departmentCode().equals(department.name())
                    || !reservation.serviceCode().equals(service.code())
                    || !reservation.serviceDate().equals(serviceDate)
                    || reservation.status().equals("RELEASED")) {
                throw new BusinessException(409, "Khóa yêu cầu đã được dùng cho một yêu cầu tiếp nhận khác.");
            }
            if (reservation.status().equals("HELD") && !reservation.expiresAt().isAfter(Instant.now())) {
                throw new BusinessException(409, "Giữ chỗ tiếp nhận đã hết hạn. Hãy tạo yêu cầu mới.");
            }
            if (!roomIds.contains(reservation.roomId())) {
                throw new BusinessException(403, "Không còn quyền tiếp nhận tại phòng đã được giữ.");
            }
            if (!walkInReservationRepository.matchesFingerprint(actorUserId, idempotencyKey, fingerprint)) {
                throw new BusinessException(409, "Khóa yêu cầu đã được dùng với thông tin phân bổ khác.");
            }
            return reservation;
        }

        RoomSlotAllocationPolicy.WalkInAssignment selection = allocationPolicy.resolveWalkInAssignment(
                department, serviceDate, Set.copyOf(roomIds), request.preferences(), Instant.now());
        RoomSlotAllocationPolicy.DirectoryAssignment assignment = selection.assignment();
        Instant expiresAt = serviceDate.plusDays(1).atStartOfDay(HOSPITAL_ZONE).toInstant();
        UUID reservationId = UUID.randomUUID();
        walkInReservationRepository.insert(
                reservationId, actorUserId, idempotencyKey, fingerprint,
                assignment.departmentId(), department.name(), request.patientId(), service.code(),
                assignment.roomId(), assignment.roomDisplayName(), serviceDate, selection.timeSlot(),
                selection.scheduledStartAt(), expiresAt);
        return walkInReservationRepository.findByIdForUpdate(reservationId)
                .orElseThrow(() -> new BusinessException(500, "Không lưu được suất tiếp nhận."));
    }

    @Transactional(readOnly = true)
    public List<WalkInCapacityOptionResponse> walkInCapacityOptions(WalkInReservationRequest request,
                                                                    UUID actorUserId,
                                                                    String role) {
        ValidatedWalkInRequest validated = validateWalkInRequest(request, actorUserId, role);
        return allocationPolicy.walkInCapacityOptions(
                        validated.department(), request.serviceDate(), Set.copyOf(validated.roomIds()), Instant.now())
                .stream()
                .map(option -> new WalkInCapacityOptionResponse(
                        option.assignment().roomId(), option.assignment().roomDisplayName(), option.timeSlot(),
                        option.scheduledStartAt(), option.slotEndAt(), option.remaining(), option.capacity()))
                .toList();
    }

    private ValidatedWalkInRequest validateWalkInRequest(WalkInReservationRequest request,
                                                         UUID actorUserId,
                                                         String role) {
        if (actorUserId == null || role == null) {
            throw new BusinessException(401, "Thiếu phiên đăng nhập tiếp nhận.");
        }
        if (!AppConstants.ROLE_STAFF.equals(role) && !AppConstants.ROLE_ADMIN.equals(role)) {
            throw new BusinessException(403, "Không có quyền giữ suất tiếp nhận.");
        }
        LocalDate serviceDate = LocalDate.now(HOSPITAL_ZONE);
        if (request == null || !serviceDate.equals(request.serviceDate())) {
            throw new BusinessException(409, "Chỉ cấp lượt trực tiếp cho ngày tiếp nhận hiện tại.");
        }
        Department department = parseDepartment(request.departmentCode());
        if (directoryClient == null) {
            throw new BusinessException(503, "Không thể xác minh khoa tiếp nhận.");
        }
        ServicePriceResponse service = requireActiveService(request.serviceCode());
        List<String> roomIds = request.allowedRoomIds().stream()
                .filter(Objects::nonNull)
                .map(String::trim)
                .filter(id -> !id.isBlank())
                .distinct()
                .sorted()
                .toList();
        if (roomIds.isEmpty() || roomIds.size() > 40) {
            throw new BusinessException(400, "Danh sách phòng tiếp nhận không hợp lệ.");
        }
        verifyDepartmentActive(department);
        if (AppConstants.ROLE_STAFF.equals(role)) {
            for (String roomId : roomIds) {
                if (!allocationPolicy.hasStaffRoomAccess(actorUserId, roomId)) {
                    throw new BusinessException(403, "Không được phân công một trong các phòng tiếp nhận đã chọn.");
                }
            }
        }
        verifyReceptionPatient(request.patientId(), roomIds.getFirst());
        return new ValidatedWalkInRequest(department, service, roomIds);
    }

    @Transactional
    public WalkInReservationResponse commitWalkInReservation(UUID reservationId,
                                                             UUID actorUserId,
                                                             String role,
                                                             UUID queueEntryId) {
        requireWalkInReservationActor(actorUserId, role);
        if (queueEntryId == null) {
            throw new BusinessException(400, "Thiếu mã lượt hàng đợi.");
        }
        WalkInReservationResponse reservation = walkInReservationRepository.findByIdForUpdate(reservationId)
                .orElseThrow(() -> new ResourceNotFoundException("WalkInReservation", "id", reservationId));
        if (!actorUserId.equals(walkInReservationRepository.createdBy(reservationId))) {
            throw new BusinessException(403, "Không được cập nhật suất tiếp nhận này.");
        }
        if ("COMMITTED".equals(reservation.status())) {
            if (!queueEntryId.equals(walkInReservationRepository.queueEntryId(reservationId))) {
                throw new BusinessException(409, "Suất tiếp nhận đã gắn với lượt khác.");
            }
            return reservation;
        }
        if (!"HELD".equals(reservation.status()) || !reservation.expiresAt().isAfter(Instant.now())) {
            throw new BusinessException(409, "Suất tiếp nhận không còn hiệu lực.");
        }
        walkInReservationRepository.commit(reservationId, actorUserId, queueEntryId);
        return walkInReservationRepository.findByIdForUpdate(reservationId)
                .orElseThrow(() -> new ResourceNotFoundException("WalkInReservation", "id", reservationId));
    }

    private ServicePriceResponse requireActiveService(String serviceCode) {
        try {
            var response = directoryClient.getServicePrice(serviceCode);
            ServicePriceResponse service = response == null || response.getStatus() != 200
                    ? null : response.getData();
            if (service == null || !serviceCode.equals(service.code()) || !service.active()) {
                throw new BusinessException(409, "Dịch vụ tiếp nhận không hoạt động.");
            }
            return service;
        } catch (FeignException error) {
            throw new BusinessException(error.status() == 404 ? 409 : 503,
                    "Không thể xác minh dịch vụ tiếp nhận.");
        }
    }

    private void verifyReceptionPatient(UUID patientId, String roomId) {
        try {
            var response = patientClient.getReceptionMinimum(patientId, roomId);
            var patient = response == null || response.getStatus() != 200 ? null : response.getData();
            if (patient == null || !patientId.equals(patient.id())
                    || patient.fullName() == null || patient.fullName().isBlank()) {
                throw new BusinessException(404, "Hồ sơ bệnh nhân không tồn tại hoặc không thể tiếp nhận.");
            }
        } catch (FeignException error) {
            int status = error.status() == 404 ? 404 : error.status() == 403 ? 403 : 503;
            throw new BusinessException(status, "Không thể xác minh hồ sơ bệnh nhân tiếp nhận.");
        }
    }

    private void verifyDepartmentActive(Department department) {
        try {
            var response = directoryClient.getDepartmentByCode(department.name());
            var item = response == null || response.getStatus() != 200 ? null : response.getData();
            if (item == null || item.getId() == null || !Boolean.TRUE.equals(item.getIsActive())) {
                throw new BusinessException(409, "Chuyên khoa tiếp nhận không hoạt động.");
            }
        } catch (FeignException error) {
            throw new BusinessException(error.status() == 404 ? 409 : 503,
                    "Không thể xác minh chuyên khoa tiếp nhận.");
        }
    }

    private String walkInFingerprint(UUID patientId,
                                     Department department,
                                     String serviceCode,
                                     LocalDate date) {
        String value = patientId + "|" + department.name() + "|" + serviceCode + "|" + date;
        try {
            return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256")
                    .digest(value.getBytes(StandardCharsets.UTF_8)));
        } catch (NoSuchAlgorithmException impossible) {
            throw new IllegalStateException("SHA-256 is required", impossible);
        }
    }

    private void requireWalkInReservationActor(UUID actorUserId, String role) {
        if (actorUserId == null || role == null) {
            throw new BusinessException(401, "Thiếu phiên đăng nhập tiếp nhận.");
        }
        if (!AppConstants.ROLE_STAFF.equals(role) && !AppConstants.ROLE_ADMIN.equals(role)) {
            throw new BusinessException(403, "Không có quyền cập nhật suất tiếp nhận.");
        }
    }

    @Transactional
    public void releaseWalkInReservation(UUID reservationId, UUID actorUserId, String role) {
        requireWalkInReservationActor(actorUserId, role);
        WalkInReservationResponse reservation = walkInReservationRepository.findByIdForUpdate(reservationId)
                .orElseThrow(() -> new ResourceNotFoundException("WalkInReservation", "id", reservationId));
        if (!actorUserId.equals(walkInReservationRepository.createdBy(reservationId))) {
            throw new BusinessException(403, "Không được cập nhật suất tiếp nhận này.");
        }
        if ("COMMITTED".equals(reservation.status())) {
            throw new BusinessException(409, "Suất đã gắn với phiếu hàng đợi và không thể giải phóng.");
        }
        if ("HELD".equals(reservation.status())) {
            if (!reconciliation.reconcile(reservationId)) {
                throw new BusinessException(503, "Chưa đối soát được phiếu. Suất vẫn được giữ.");
            }
            if (walkInReservationRepository.queueEntryId(reservationId) != null) {
                throw new BusinessException(409, "Suất đã gắn với phiếu hàng đợi.");
            }
        }
    }

    /**
     * Đặt lịch khám mới (hỗ trợ Idempotency-Key).
     */
    @Transactional
    public AppointmentResponse bookAppointment(CreateAppointmentRequest request,
                                               UUID actorUserId,
                                               String role,
                                               String correlationId,
                                               String idempotencyKey) {
        if (actorUserId == null) {
            throw new BusinessException(401, "Authenticated user is required");
        }
        if (!AppConstants.ROLE_PATIENT.equals(role) && !AppConstants.ROLE_ADMIN.equals(role)) {
            throw new BusinessException(403, "Không có quyền đặt lịch khám");
        }

        ApiResponse<PatientClient.BookingContext> response;
        try {
            response = patientClient.getBookingContext(request.getPatientId());
        } catch (FeignException exception) {
            int status = exception.status();
            throw new BusinessException(
                    status == 401 || status == 403 || status == 404 ? status : 503,
                    "Không thể xác minh hồ sơ đặt lịch");
        }

        var patient = response == null || response.getStatus() != 200 ? null : response.getData();
        if (patient == null
                || !request.getPatientId().equals(patient.id())
                || patient.userId() == null
                || patient.fullName() == null
                || patient.fullName().isBlank()) {
            throw new BusinessException(503, "Patient Service không trả về hồ sơ đặt lịch hợp lệ");
        }
        if (AppConstants.ROLE_PATIENT.equals(role) && !actorUserId.equals(patient.userId())) {
            throw new BusinessException(403, "Không có quyền đặt lịch cho hồ sơ này");
        }

        request.setPatientName(patient.fullName());
        String scopedKey = (idempotencyKey == null || idempotencyKey.isBlank())
                ? null
                : actorUserId + ":" + idempotencyKey;
        return createAppointment(request, patient.userId(), correlationId, scopedKey);
    }

    @Transactional
    public AppointmentResponse createAppointment(CreateAppointmentRequest request,
                                                 UUID ownerUserId,
                                                 String correlationId,
                                                 String idempotencyKey) {
        return createAppointment(request, ownerUserId, correlationId, idempotencyKey, null);
    }

    @Transactional
    public AppointmentResponse createAppointment(CreateAppointmentRequest request,
                                                 UUID ownerUserId,
                                                 String correlationId,
                                                 String idempotencyKey,
                                                 UUID assignedDoctorId) {
        AppointmentCommandStore.Command command = commands == null
                ? null
                : commands.begin(ownerUserId, idempotencyKey, request, assignedDoctorId);
        if (command != null && command.result() != null) {
            return AppointmentMapper.toResponse(findAppointmentOrThrow(command.result()));
        }

        String cacheKey = ownerUserId + ":" + idempotencyKey;
        if (commands == null && idempotencyKey != null && !idempotencyKey.isBlank()) {
            AppointmentResponse cached = getVerifiedCachedResponse(cacheKey, request, assignedDoctorId);
            if (cached != null) {
                return cached;
            }
        }

        validateAppointmentTime(request, Clock.system(HOSPITAL_ZONE));
        request.setTimeSlot(normalizeTimeSlot(request.getTimeSlot()));
        Department department = parseDepartment(request.getDepartment());

        if (appointmentRepository.existsByPatientIdAndAppointmentDateAndTimeSlotAndStatusNot(
                request.getPatientId(),
                request.getAppointmentDate(),
                request.getTimeSlot(),
                AppointmentStatus.CANCELLED)) {
            throw new BusinessException(409, "Bệnh nhân đã có lịch khám vào ca này");
        }

        RoomSlotAllocationPolicy.DirectoryAssignment assignment = allocationPolicy.resolveBookingAssignment(
                department, request.getAppointmentDate(), request.getTimeSlot(), assignedDoctorId);
        ServicePriceResponse price = requireServicePrice(request);
        allocationPolicy.enforceSlotCapacity(
                assignment.roomId(), request.getAppointmentDate(), request.getTimeSlot());

        Appointment appointment = Appointment.builder()
                .serviceCode(price.code())
                .serviceName(price.name())
                .priceVersion(price.version())
                .quotedAmount(price.amount())
                .quotedCurrency(price.currency())
                .priceEffectiveAt(price.effectiveAt())
                .patientId(request.getPatientId())
                .ownerUserId(ownerUserId)
                .patientName(request.getPatientName())
                .department(department)
                .departmentId(assignment.departmentId())
                .roomId(assignment.roomId())
                .roomDisplayName(assignment.roomDisplayName())
                .doctorId(assignment.doctorUserId())
                .doctorName(assignment.doctorName())
                .appointmentDate(request.getAppointmentDate())
                .timeSlot(request.getTimeSlot())
                .reason(request.getReason())
                .status(AppointmentStatus.CONFIRMED)
                .build();

        Appointment saved = appointmentRepository.saveAndFlush(appointment);
        log.info("Created appointment {} for patient {} at {} {}",
                saved.getId(), saved.getPatientId(),
                saved.getAppointmentDate(), saved.getTimeSlot());

        appointmentEvents.confirmed(saved, correlationId);
        AppointmentResponse response = AppointmentMapper.toResponse(saved);

        if (commands != null) {
            commands.complete(command, saved.getId());
        }
        if (commands == null && idempotencyKey != null && !idempotencyKey.isBlank()) {
            cacheAfterCommit(cacheKey, response);
        }

        return response;
    }

    @Transactional
    public AppointmentResponse createFollowUpAppointment(CreateFollowUpRequest request,
                                                         UUID doctorUserId,
                                                         String correlationId) {
        if (request.getConsultationId() == null
                || request.getPatientId() == null
                || request.getRecommendedDate() == null) {
            throw new BusinessException(400, "Follow-up requires consultation, patient and date");
        }
        PatientClient.ClinicalProfile patient = requireFollowUpPatient(request, doctorUserId);
        String departmentCode = (request.getDepartment() == null || request.getDepartment().isBlank())
                ? getClinicalContext(doctorUserId, AppConstants.ROLE_DOCTOR).getDepartment()
                : request.getDepartment();
        if (request.getTimeSlot() == null || request.getTimeSlot().isBlank()) {
            throw new BusinessException(422, "Chọn ca tái khám còn chỗ trước khi tạo lịch.");
        }

        CreateAppointmentRequest create = CreateAppointmentRequest.builder()
                .patientId(request.getPatientId())
                .patientName(patient.fullName())
                .department(departmentCode)
                .appointmentDate(request.getRecommendedDate())
                .timeSlot(request.getTimeSlot())
                .reason(request.getNote())
                .build();

        String followUpIdempotencyKey = "follow-up-" + request.getConsultationId() + "-" + request.getRecommendedDate();
        AppointmentResponse response = createAppointment(
                create, patient.userId(), correlationId, followUpIdempotencyKey, doctorUserId);
        Appointment appointment = findAppointmentOrThrow(response.getId());

        if (appointment.getSourceConsultationId() != null) {
            if (!request.getConsultationId().equals(appointment.getSourceConsultationId())) {
                throw new BusinessException(409, "Appointment is linked to a different consultation");
            }
            return AppointmentMapper.toResponse(appointment);
        }

        appointment.setSourceConsultationId(request.getConsultationId());
        appointmentRepository.saveAndFlush(appointment);
        appointmentEvents.followUpScheduled(appointment, request.getConsultationId(), correlationId);
        return AppointmentMapper.toResponse(appointment);
    }

    /**
     * Xem chi tiết lịch khám.
     */
    @Transactional(readOnly = true)
    public AppointmentResponse getAppointmentById(UUID id, UUID requesterUserId, String role) {
        Appointment appointment = findAppointmentOrThrow(id);
        requireOwnerOrClinical(appointment, requesterUserId, role);
        return AppointmentMapper.toResponse(appointment);
    }

    /**
     * Resolve the doctor's trusted clinical assignment for Doctor Web/Queue.
     * The room is sourced from Hospital Directory rather than from client input.
     */
    @Transactional(readOnly = true)
    public ClinicalContextResponse getClinicalContext(UUID userId, String role) {
        if (!AppConstants.ROLE_DOCTOR.equals(role)) {
            throw new BusinessException(403, "Chỉ bác sĩ mới có quyền xem clinical context");
        }

        ApiResponse<DoctorProfileResponse> doctorApiResponse = directoryClient.getDoctorByUserId(userId);
        DoctorProfileResponse doctor = doctorApiResponse == null ? null : doctorApiResponse.getData();
        if (doctor == null) {
            throw new ResourceNotFoundException("DoctorProfile", "userId", userId);
        }
        if (Boolean.FALSE.equals(doctor.getIsActive())) {
            throw new BusinessException(403, "Bác sĩ không còn hoạt động");
        }
        if (doctor.getDepartmentCode() == null || doctor.getDepartmentCode().isBlank()
                || doctor.getAssignedRoomId() == null || doctor.getAssignedRoomId().isBlank()) {
            throw new BusinessException(409, "ROOM_CONFIGURATION_INVALID: Bác sĩ chưa được phân công phòng khám");
        }

        ApiResponse<List<RoomResponse>> roomsApiResponse = directoryClient.getAllRooms();
        List<RoomResponse> assignedRooms = roomsApiResponse == null || roomsApiResponse.getData() == null
                ? List.of()
                : roomsApiResponse.getData().stream()
                .filter(room -> Boolean.TRUE.equals(room.getIsActive()))
                .filter(room -> doctor.getAssignedRoomId().equals(room.getId()))
                .filter(room -> doctor.getDepartmentCode().equals(room.getDepartmentCode()))
                .toList();
        if (assignedRooms.size() != 1) {
            throw new BusinessException(409,
                    "ROOM_CONFIGURATION_INVALID: Không xác định được đúng một phòng khám đang hoạt động");
        }

        RoomResponse room = assignedRooms.getFirst();
        return ClinicalContextResponse.builder()
                .userId(doctor.getUserId())
                .doctorId(doctor.getUserId())
                .doctorName(doctor.getFullName())
                .department(doctor.getDepartmentCode())
                .departmentDisplayName(doctor.getDepartmentName())
                .rooms(List.of(RoomAssignmentResponse.builder()
                        .roomId(room.getId())
                        .roomDisplayName(room.getDisplayName())
                        .build()))
                .build();
    }

    /**
     * Danh sách lịch khám của bệnh nhân.
     */
    @Transactional(readOnly = true)
    public List<AppointmentResponse> getAppointmentsByPatientId(UUID patientId,
                                                                UUID requesterUserId,
                                                                String role) {
        List<Appointment> appointments;
        if (AppConstants.ROLE_PATIENT.equalsIgnoreCase(role)) {
            if (currentOwners != null) {
                currentOwners.require(patientId, requesterUserId);
                appointments = appointmentRepository.findByPatientIdOrderByAppointmentDateDesc(patientId);
            } else {
                appointments = appointmentRepository.findByPatientIdAndOwnerUserIdOrderByAppointmentDateDesc(
                        patientId, requesterUserId);
            }
        } else if (AppConstants.ROLE_ADMIN.equalsIgnoreCase(role)) {
            appointments = appointmentRepository.findByPatientIdOrderByAppointmentDateDesc(patientId);
        } else if (AppConstants.ROLE_DOCTOR.equalsIgnoreCase(role)) {
            appointments = appointmentRepository.findByPatientIdOrderByAppointmentDateDesc(patientId)
                    .stream()
                    .filter(appointment -> requesterUserId.equals(allocationPolicy.getEffectiveDoctorUserId(appointment)))
                    .toList();
        } else {
            throw new BusinessException(403, "Chỉ bệnh nhân, bác sĩ được phân công hoặc ADMIN mới được xem lịch này");
        }
        return appointments.stream()
                .map(AppointmentMapper::toResponse)
                .toList();
    }

    @Transactional(readOnly = true)
    public AssignmentAccessResponse getAssignmentAccess(UUID patientId,
                                                        UUID appointmentId,
                                                        String roomId,
                                                        UUID requesterUserId,
                                                        String role) {
        if (requesterUserId == null || role == null || role.isBlank()) {
            throw new BusinessException(401, "Thiếu thông tin định danh người gọi");
        }
        if (AppConstants.ROLE_ADMIN.equalsIgnoreCase(role)) {
            return AssignmentAccessResponse.allowed();
        }

        List<UUID> superseded = List.of();
        if (AppConstants.ROLE_DOCTOR.equalsIgnoreCase(role)) {
            try {
                var response = consultations.patientAccess(patientId);
                if (response == null
                        || response.getData() == null
                        || response.getData().supersededAppointmentIds() == null) {
                    throw new BusinessException(503, "Không thể xác minh trách nhiệm chăm sóc hiện tại");
                }
                if (response.getData().allowed()) {
                    return AssignmentAccessResponse.allowed();
                }
                superseded = response.getData().supersededAppointmentIds();
            } catch (FeignException exception) {
                throw new BusinessException(503, "Không thể xác minh trách nhiệm chăm sóc hiện tại");
            }
        }
        final List<UUID> handedOver = superseded;

        List<Appointment> candidates;
        if (appointmentId != null) {
            Appointment appointment = appointmentRepository.findById(appointmentId).orElse(null);
            candidates = appointment == null ? List.of() : List.of(appointment);
        } else {
            candidates = appointmentRepository.findByPatientIdOrderByAppointmentDateDesc(patientId);
        }

        boolean allowed = candidates.stream()
                .filter(appointment -> patientId.equals(appointment.getPatientId()))
                .filter(appointment -> appointment.getStatus() != AppointmentStatus.CANCELLED)
                .anyMatch(appointment -> {
                    if (AppConstants.ROLE_DOCTOR.equalsIgnoreCase(role)) {
                        return !handedOver.contains(appointment.getId())
                                && requesterUserId.equals(allocationPolicy.getEffectiveDoctorUserId(appointment));
                    }
                    if (AppConstants.ROLE_STAFF.equalsIgnoreCase(role)) {
                        return appointmentId != null
                                && roomId != null
                                && roomId.equals(appointment.getRoomId())
                                && allocationPolicy.hasStaffRoomAccess(requesterUserId, roomId);
                    }
                    return false;
                });
        return allowed
                ? AssignmentAccessResponse.allowed()
                : AssignmentAccessResponse.denied();
    }

    /**
     * Lịch khám theo chuyên khoa + ngày (cho bác sỹ/admin).
     */
    @Transactional(readOnly = true)
    public List<AppointmentResponse> getAppointmentsByDepartmentAndDate(String departmentStr,
                                                                        LocalDate date,
                                                                        UUID requesterUserId,
                                                                        String role) {
        if (!AppConstants.ROLE_ADMIN.equalsIgnoreCase(role)
                && !AppConstants.ROLE_DOCTOR.equalsIgnoreCase(role)) {
            throw new BusinessException(403, "Chỉ ADMIN hoặc bác sĩ được phân công mới được xem lịch theo khoa");
        }
        Department department = parseDepartment(departmentStr);

        return appointmentRepository
                .findByDepartmentAndAppointmentDateOrderByTimeSlot(department, date)
                .stream()
                .filter(appointment -> AppConstants.ROLE_ADMIN.equalsIgnoreCase(role)
                        || requesterUserId.equals(allocationPolicy.getEffectiveDoctorUserId(appointment)))
                .map(AppointmentMapper::toResponse)
                .toList();
    }

    /**
     * Returns every standard slot with its current capacity state. Past slots
     * stay in the response so the patient can see why a slot cannot be chosen.
     */
    @Transactional(readOnly = true)
    public List<TimeSlotAvailabilityResponse> getTimeSlotAvailability(String departmentStr, LocalDate date) {
        return getTimeSlotAvailability(departmentStr, date, null);
    }

    @Transactional(readOnly = true)
    public List<TimeSlotAvailabilityResponse> getTimeSlotAvailability(String departmentStr,
                                                                      LocalDate date,
                                                                      UUID doctorId) {
        if (date == null) {
            throw new BusinessException(400, "Ngày khám không được để trống");
        }
        Department department = parseDepartment(departmentStr);
        return allocationPolicy.getTimeSlotAvailability(
                department, date, doctorId, Clock.system(HOSPITAL_ZONE));
    }

    /**
     * Cập nhật trạng thái lịch khám.
     */
    @Transactional
    public AppointmentResponse updateAppointmentStatus(UUID id,
                                                       UpdateAppointmentStatusRequest request) {
        Appointment appointment = findAppointmentOrThrow(id);

        AppointmentStatus newStatus;
        try {
            newStatus = AppointmentStatus.valueOf(request.getStatus());
        } catch (IllegalArgumentException e) {
            throw new BusinessException(400, "Trạng thái không hợp lệ: " + request.getStatus());
        }

        AppointmentStatus oldStatus = appointment.getStatus();
        if (oldStatus == AppointmentStatus.COMPLETED && newStatus == AppointmentStatus.COMPLETED) {
            return AppointmentMapper.toResponse(appointment);
        }
        if ((oldStatus == AppointmentStatus.CONFIRMED || oldStatus == AppointmentStatus.CHECKED_IN)
                && newStatus == AppointmentStatus.COMPLETED) {
            requireCompletedConsultation(appointment);
        } else if (!oldStatus.canTransitionTo(newStatus)) {
            throw new BusinessException(400,
                    String.format("Không thể chuyển trạng thái từ %s sang %s",
                            oldStatus.getDisplayName(), newStatus.getDisplayName()));
        }

        appointment.applyStatusUpdate(newStatus, request.getNotes());
        Appointment updated = appointmentRepository.save(appointment);
        log.info("Updated appointment {} status: {} → {}", id, oldStatus, newStatus);

        return AppointmentMapper.toResponse(updated);
    }

    @Transactional
    public AppointmentResponse updateAppointmentStatus(UUID id,
                                                       UpdateAppointmentStatusRequest request,
                                                       UUID requesterUserId,
                                                       String role) {
        Appointment appointment = findAppointmentOrThrow(id);
        boolean isAdmin = AppConstants.ROLE_ADMIN.equalsIgnoreCase(role);
        boolean isAuthorizedDoctor = AppConstants.ROLE_DOCTOR.equalsIgnoreCase(role)
                && requesterUserId != null
                && (requesterUserId.equals(allocationPolicy.getEffectiveDoctorUserId(appointment))
                    || isResponsibleHandoverDoctor(appointment, request, requesterUserId));

        if (!isAdmin && !isAuthorizedDoctor) {
            throw new BusinessException(403, "Chỉ bác sĩ được phân công hoặc ADMIN mới được cập nhật trạng thái lịch");
        }
        return updateAppointmentStatus(id, request);
    }

    /**
     * Hủy lịch khám.
     */
    @Transactional
    public AppointmentResponse cancelAppointment(UUID id,
                                                 UUID requesterUserId,
                                                 String role,
                                                 String correlationId) {
        Appointment appointment = findAppointmentOrThrow(id);
        requireOwnerOrClinical(appointment, requesterUserId, role);

        if (appointment.getStatus().isActiveOrCompleted()) {
            throw new BusinessException(409, "Không thể hủy lịch đang khám hoặc đã hoàn thành.");
        }
        if (appointment.getStatus() == AppointmentStatus.CANCELLED) {
            throw new BusinessException(400, "Lịch khám đã được hủy trước đó");
        }

        appointment.setStatus(AppointmentStatus.CANCELLED);
        Appointment updated = appointmentRepository.save(appointment);
        log.info("Cancelled appointment {}", id);

        appointmentEvents.cancelled(updated, correlationId);
        return AppointmentMapper.toResponse(updated);
    }

    // ==================== Private helpers ====================

    private AppointmentResponse getVerifiedCachedResponse(String cacheKey,
                                                          CreateAppointmentRequest request,
                                                          UUID assignedDoctorId) {
        AppointmentResponse cached = idempotencyStore.get(cacheKey);
        if (cached == null) {
            return null;
        }
        String effectiveServiceCode = request.getServiceCode() == null
                ? "GENERAL_CONSULTATION"
                : request.getServiceCode();
        boolean matches = Objects.equals(cached.getPatientId(), request.getPatientId())
                && Objects.equals(cached.getAppointmentDate(), request.getAppointmentDate())
                && Objects.equals(cached.getTimeSlot(), normalizeTimeSlot(request.getTimeSlot()))
                && Objects.equals(cached.getDepartment(), parseDepartment(request.getDepartment()).name())
                && Objects.equals(cached.getServiceCode(), effectiveServiceCode)
                && (request.getPriceVersion() == null || Objects.equals(cached.getPriceVersion(), request.getPriceVersion()))
                && (assignedDoctorId == null || Objects.equals(cached.getDoctorId(), assignedDoctorId))
                && Objects.equals(cached.getReason(), request.getReason());
        if (!matches) {
            throw new BusinessException(409, "Idempotency-Key đã được dùng cho yêu cầu khác");
        }
        return cached;
    }

    private void cacheAfterCommit(String cacheKey, AppointmentResponse response) {
        if (TransactionSynchronizationManager.isSynchronizationActive()) {
            TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
                @Override
                public void afterCommit() {
                    idempotencyStore.put(cacheKey, response);
                }
            });
        } else {
            idempotencyStore.put(cacheKey, response);
        }
    }

    private ServicePriceResponse requireServicePrice(CreateAppointmentRequest request) {
        String code = request.getServiceCode() == null ? "GENERAL_CONSULTATION" : request.getServiceCode();
        ServicePriceResponse price;
        try {
            var response = directoryClient == null ? null : directoryClient.getServicePrice(code);
            price = response == null || response.getStatus() != 200 ? null : response.getData();
        } catch (FeignException failure) {
            int httpStatus = failure.status() == 404 || failure.status() == 409 ? 409 : 503;
            throw new BusinessException(httpStatus, "Không thể xác nhận bảng giá dịch vụ. Vui lòng tải lại.");
        }
        if (price == null
                || !code.equals(price.code())
                || !price.active()
                || price.name() == null
                || price.name().isBlank()
                || price.amount() < 0
                || price.amount() > 1_000_000_000_000L
                || !"VND".equals(price.currency())
                || price.version() < 1
                || price.effectiveAt() == null
                || price.effectiveAt().isAfter(Instant.now())) {
            throw new BusinessException(503, "Bảng giá dịch vụ chưa sẵn sàng.");
        }
        if (request.getPriceVersion() != null && request.getPriceVersion() != price.version()) {
            throw new BusinessException(409, "Bảng giá đã thay đổi. Vui lòng tải lại và xác nhận giá mới.");
        }
        return price;
    }

    private PatientClient.ClinicalProfile requireFollowUpPatient(CreateFollowUpRequest request, UUID doctor) {
        if (doctor == null) {
            throw new BusinessException(401, "Authenticated doctor is required");
        }
        try {
            var response = consultations.getById(request.getConsultationId());
            var context = response == null || response.getStatus() != 200 ? null : response.getData();
            if (context == null
                    || !request.getConsultationId().equals(context.id())
                    || context.patientId() == null
                    || context.doctorId() == null
                    || context.status() == null
                    || !VALID_CONSULTATION_STATUSES.contains(context.status())) {
                throw new BusinessException(503, "Consultation context is incomplete");
            }
            if (!request.getPatientId().equals(context.patientId()) || !doctor.equals(context.doctorId())) {
                throw new BusinessException(403, "Follow-up must match the assigned consultation and patient");
            }
            if (CLOSED_FOR_FOLLOW_UP_STATUSES.contains(context.status())) {
                throw new BusinessException(409, "Cannot schedule follow-up from this consultation state");
            }

            var profileResponse = patientClient.getClinicalProfile(request.getPatientId());
            var patient = profileResponse == null || profileResponse.getStatus() != 200
                    ? null
                    : profileResponse.getData();
            if (patient == null
                    || !request.getPatientId().equals(patient.id())
                    || patient.fullName() == null
                    || patient.fullName().isBlank()) {
                throw new BusinessException(503, "Patient context is incomplete");
            }
            if (patient.userId() == null) {
                throw new BusinessException(422, "Patient profile has no owner user");
            }
            return patient;
        } catch (FeignException exception) {
            int status = exception.status();
            throw new BusinessException(
                    status == 401 || status == 403 || status == 404 ? status : 503,
                    "Cannot verify follow-up clinical access");
        }
    }

    private void requireCompletedConsultation(Appointment appointment) {
        try {
            var response = consultations.getByAppointment(appointment.getId());
            if (response == null || response.getData() == null) {
                throw new BusinessException(503, "Không thể xác minh ca khám đã hoàn tất");
            }
            boolean hasCompletedConsultation = response.getData().stream()
                    .anyMatch(c -> appointment.getPatientId().equals(c.patientId())
                            && "COMPLETED".equals(c.status()));
            if (!hasCompletedConsultation) {
                throw new BusinessException(409, "Chỉ hoàn thành lịch khi ca khám liên quan đã hoàn tất");
            }
        } catch (FeignException error) {
            throw new BusinessException(
                    error.status() == 403 || error.status() == 404 ? 403 : 503,
                    "Không thể xác minh ca khám đã hoàn tất");
        }
    }

    private boolean isResponsibleHandoverDoctor(Appointment appointment,
                                                UpdateAppointmentStatusRequest request,
                                                UUID actor) {
        if (!"COMPLETED".equals(request.getStatus())) {
            return false;
        }
        try {
            var response = consultations.getByAppointment(appointment.getId());
            if (response == null || response.getData() == null) {
                throw new BusinessException(503, "Không thể xác minh bàn giao ca khám");
            }
            return response.getData().stream()
                    .anyMatch(c -> actor.equals(c.doctorId())
                            && appointment.getPatientId().equals(c.patientId())
                            && ACTIVE_HANDOVER_CONSULTATION_STATUSES.contains(c.status()));
        } catch (FeignException error) {
            if (error.status() == 403 || error.status() == 404) {
                return false;
            }
            throw new BusinessException(503, "Không thể xác minh bàn giao ca khám");
        }
    }

    private Appointment findAppointmentOrThrow(UUID id) {
        return appointmentRepository.findById(id)
                .orElseThrow(() -> new ResourceNotFoundException("Appointment", "id", id));
    }

    private Department parseDepartment(String departmentStr) {
        try {
            return Department.fromCode(departmentStr);
        } catch (IllegalArgumentException e) {
            throw new BusinessException(400, "Chuyên khoa không hợp lệ: " + departmentStr);
        }
    }

    private void requireOwnerOrClinical(Appointment appointment, UUID requesterUserId, String role) {
        if (AppConstants.ROLE_ADMIN.equalsIgnoreCase(role)) {
            return;
        }
        if (AppConstants.ROLE_DOCTOR.equalsIgnoreCase(role)) {
            if (requesterUserId != null
                    && requesterUserId.equals(allocationPolicy.getEffectiveDoctorUserId(appointment))) {
                return;
            }
            throw new BusinessException(403, "Bác sĩ chưa được phân công cho lịch khám này");
        }
        if (AppConstants.ROLE_STAFF.equalsIgnoreCase(role)) {
            throw new BusinessException(403, "Staff phải truy cập lịch qua phạm vi phòng được phân công");
        }
        if (AppConstants.ROLE_PATIENT.equalsIgnoreCase(role) && currentOwners != null) {
            currentOwners.require(appointment.getPatientId(), requesterUserId);
            return;
        }
        if (!AppConstants.ROLE_PATIENT.equalsIgnoreCase(role)
                || !appointment.getOwnerUserId().equals(requesterUserId)) {
            throw new BusinessException(403, "Không có quyền truy cập lịch khám này");
        }
    }

    static void validateAppointmentTime(CreateAppointmentRequest request, Clock clock) {
        LocalDate today = LocalDate.now(clock);
        if (request.getAppointmentDate().isBefore(today)) {
            throw new BusinessException(400, "Ngày khám đã qua");
        }
        if (!request.getAppointmentDate().isEqual(today)) {
            return;
        }

        try {
            String startValue = request.getTimeSlot().split("-", 2)[0].trim();
            LocalTime slotStart = parseClockValue(startValue);
            if (!LocalTime.now(clock).isBefore(slotStart)) {
                throw new BusinessException(400, "Ca khám đã qua. Vui lòng chọn ca khác");
            }
        } catch (IllegalArgumentException e) {
            throw new BusinessException(400, "Định dạng ca khám không hợp lệ");
        }
    }

    static String normalizeTimeSlot(String value) {
        if (value == null) {
            throw new BusinessException(400, "Định dạng ca khám không hợp lệ");
        }
        Matcher matcher = TIME_SLOT_PATTERN.matcher(value);
        if (!matcher.matches()) {
            throw new BusinessException(400, "Định dạng ca khám không hợp lệ");
        }
        LocalTime start = parseClockValue(matcher.group(1) + ":" + matcher.group(2));
        LocalTime end = parseClockValue(matcher.group(3) + ":" + matcher.group(4));
        if (!end.isAfter(start)) {
            throw new BusinessException(400, "Giờ kết thúc ca khám phải sau giờ bắt đầu");
        }
        return String.format(Locale.ROOT, "%02d:%02d-%02d:%02d",
                start.getHour(), start.getMinute(), end.getHour(), end.getMinute());
    }

    static boolean isSlotStartInPast(LocalDate date, String slot, Clock clock) {
        LocalDate today = LocalDate.now(clock);
        if (date.isBefore(today)) {
            return true;
        }
        if (date.isAfter(today)) {
            return false;
        }
        LocalTime start = parseClockValue(normalizeTimeSlot(slot).substring(0, 5));
        return !LocalTime.now(clock).isBefore(start);
    }

    private static LocalTime parseClockValue(String value) {
        try {
            String[] parts = value.trim().split(":", -1);
            if (parts.length != 2) {
                throw new IllegalArgumentException("Invalid time");
            }
            return LocalTime.of(Integer.parseInt(parts[0]), Integer.parseInt(parts[1]));
        } catch (RuntimeException e) {
            if (e instanceof IllegalArgumentException illegalArgument) {
                throw illegalArgument;
            }
            throw new IllegalArgumentException("Invalid time", e);
        }
    }
}
