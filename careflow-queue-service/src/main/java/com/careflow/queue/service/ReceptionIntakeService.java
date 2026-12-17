package com.careflow.queue.service;

import com.careflow.common.dto.ApiResponse;
import com.careflow.common.exception.BusinessException;
import com.careflow.queue.client.DirectoryClient;
import com.careflow.queue.client.AppointmentCapacityClient;
import com.careflow.queue.client.PatientIntakeClient;
import com.careflow.queue.client.ReceptionRoomClient;
import com.careflow.queue.domain.PriorityLevel;
import com.careflow.queue.domain.QueueConfig;
import com.careflow.queue.dto.ManualIntakeRequest;
import com.careflow.queue.dto.QueueEntryResponse;
import feign.FeignException;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.Set;
import java.util.UUID;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;

@Service
public class ReceptionIntakeService {
    private static final Set<String> INTAKE_ROLES = Set.of("STAFF", "ADMIN");

    private final QueueManagementService queues;
    private final DirectoryClient directory;
    private final PatientIntakeClient patients;
    private final ReceptionRoomClient rooms;
    private final AppointmentCapacityClient appointmentCapacity;

    @Autowired
    public ReceptionIntakeService(QueueManagementService queues,
                                  DirectoryClient directory,
                                  PatientIntakeClient patients,
                                  ReceptionRoomClient rooms,
                                  AppointmentCapacityClient appointmentCapacity) {
        this.queues = queues;
        this.directory = directory;
        this.patients = patients;
        this.rooms = rooms;
        this.appointmentCapacity = appointmentCapacity;
    }

    public ReceptionIntakeService(QueueManagementService queues,
                                  DirectoryClient directory,
                                  PatientIntakeClient patients,
                                  ReceptionRoomClient rooms) {
        this(queues, directory, patients, rooms, null);
    }

    public QueueEntryResponse intake(ManualIntakeRequest request,
                                     UUID actor,
                                     String role,
                                     String key,
                                     String correlationId) {
        validateIntakeActorRole(actor, role, request.priorityLevel());
        UUID owner = resolveVerifiedPatientOwner(request.patientId(), request.userId());
        if (request.priorityLevel() != PriorityLevel.WALK_IN) {
            throw new BusinessException(403, "Tiếp nhận trực tiếp không được tự cấp ưu tiên hoặc cấp cứu.");
        }

        ReceptionRoomClient.Department department = resolveDepartment(request.departmentId());
        String serviceCode = request.serviceCode() == null ? "GENERAL_CONSULTATION" : request.serviceCode();
        verifyServiceActive(serviceCode);
        Set<String> configuredRooms = Set.copyOf(queues.activeRoomCodes(request.departmentId()));
        List<String> eligibleRooms = resolveEligibleRooms(department.code(), configuredRooms, request.roomId(), actor, role);
        if (eligibleRooms.isEmpty()) {
            throw new BusinessException(409, "Khoa chưa có phòng khám đang hoạt động và được phép tiếp nhận.");
        }

        AppointmentCapacityClient.ReservationRequest intakeRequest = new AppointmentCapacityClient.ReservationRequest(
                request.patientId(), department.code(), serviceCode,
                LocalDate.now(ZoneId.of("Asia/Ho_Chi_Minh")), eligibleRooms);
        List<AppointmentCapacityClient.CapacityOption> capacityOptions = loadCapacityOptions(intakeRequest);
        List<QueueManagementService.WalkInEstimateRequest> estimateRequests = capacityOptions.stream()
                .map(option -> new QueueManagementService.WalkInEstimateRequest(
                        option.roomId(), option.timeSlot(), option.scheduledStartAt()))
                .toList();
        Map<String, Instant> estimateByRoomAndSlot = queues.estimateWalkInStartTimes(estimateRequests).stream()
                .collect(java.util.stream.Collectors.toMap(
                        estimate -> estimate.roomId() + "|" + estimate.timeSlot(),
                        QueueManagementService.WalkInStartEstimate::estimatedStartAt));
        List<AppointmentCapacityClient.Preference> preferences = capacityOptions.stream()
                .map(option -> new AppointmentCapacityClient.Preference(
                        option.roomId(), option.timeSlot(),
                        estimateByRoomAndSlot.get(option.roomId() + "|" + option.timeSlot())))
                .toList();
        AppointmentCapacityClient.Reservation reservation = reserveCapacity(
                new AppointmentCapacityClient.ReservationRequest(
                        intakeRequest.patientId(), intakeRequest.departmentCode(), intakeRequest.serviceCode(),
                        intakeRequest.serviceDate(), intakeRequest.allowedRoomIds(), preferences),
                key);
        QueueEntryResponse entry;
        try {
            QueueConfig config = queues.requireLockedRoomConfig(reservation.roomId(), request.departmentId());
            String patientName = resolveVerifiedPatientName(request.patientId(), owner, config.getRoomCode());
            ManualIntakeRequest assigned = new ManualIntakeRequest(
                    request.patientId(), owner, request.departmentId(), PriorityLevel.WALK_IN,
                    reservation.roomId(), serviceCode);
            entry = queues.manualIntake(assigned, actor, key, correlationId, patientName,
                    reservation.timeSlot(), reservation.scheduledStartAt(), reservation.reservationId());
        } catch (BusinessException safeQueueRejection) {
            releaseCapacity(reservation.reservationId());
            throw safeQueueRejection;
        }

        try {
            ApiResponse<AppointmentCapacityClient.Reservation> committed = appointmentCapacity.commit(
                    reservation.reservationId(), new AppointmentCapacityClient.CommitRequest(entry.entryId()));
            if (committed == null || committed.getData() == null
                    || !"COMMITTED".equals(committed.getData().status())) {
                throw new BusinessException(503, "Lượt đã được cấp nhưng chưa xác nhận được suất; hãy tải lại trước khi thao tác lại.");
            }
        } catch (BusinessException error) {
            throw error;
        } catch (RuntimeException unavailable) {
            // Giữ suất HELD tới hết ngày; retry cùng khóa sẽ trả lại đúng phiếu và thử commit lại.
            throw new BusinessException(503, "Lượt đã được cấp nhưng chưa xác nhận được suất; hãy thử lại cùng yêu cầu.");
        }
        return entry;
    }

    private ReceptionRoomClient.Department resolveDepartment(UUID departmentId) {
        try {
            ApiResponse<List<ReceptionRoomClient.Department>> response = rooms.departments();
            return response == null || response.getData() == null ? null : response.getData().stream()
                    .filter(item -> departmentId.equals(item.id()) && Boolean.TRUE.equals(item.isActive()))
                    .findFirst()
                    .orElseThrow(() -> new BusinessException(409, "Chuyên khoa không hoạt động."));
        } catch (RuntimeException unavailable) {
            if (unavailable instanceof BusinessException business) throw business;
            throw new BusinessException(503, "Không thể xác minh chuyên khoa tiếp nhận.");
        }
    }

    private List<String> resolveEligibleRooms(String departmentCode,
                                              Set<String> configuredRooms,
                                              String requestedRoom,
                                              UUID actor,
                                              String role) {
        ApiResponse<List<ReceptionRoomClient.ReceptionRoom>> catalog;
        try {
            catalog = rooms.rooms();
        } catch (RuntimeException unavailable) {
            throw new BusinessException(503, "Không thể xác minh phòng tiếp nhận.");
        }
        if (catalog == null || catalog.getData() == null) {
            throw new BusinessException(503, "Danh mục phòng tiếp nhận chưa sẵn sàng.");
        }
        return catalog.getData().stream()
                .filter(room -> Boolean.TRUE.equals(room.isActive())
                        && "CONSULTATION".equals(room.roomType())
                        && departmentCode.equals(room.departmentCode())
                        && configuredRooms.contains(room.id())
                        && (requestedRoom == null || requestedRoom.equals(room.id())))
                .filter(room -> !"STAFF".equals(role) || hasStaffRoomAssignment(actor, room.id()))
                .map(ReceptionRoomClient.ReceptionRoom::id)
                .distinct()
                .sorted()
                .toList();
    }

    private boolean hasStaffRoomAssignment(UUID actor, String roomId) {
        try {
            ApiResponse<Boolean> response = directory.hasStaffRoomAccess(actor, roomId);
            return response != null && Boolean.TRUE.equals(response.getData());
        } catch (RuntimeException unavailable) {
            throw new BusinessException(503, "Không thể xác minh phân công phòng tiếp nhận.");
        }
    }

    private AppointmentCapacityClient.Reservation reserveCapacity(
            AppointmentCapacityClient.ReservationRequest request, String key) {
        try {
            ApiResponse<AppointmentCapacityClient.Reservation> response = appointmentCapacity.reserve(request, key);
            if (response == null || response.getData() == null
                    || response.getData().reservationId() == null
                    || !"HELD".equals(response.getData().status()) && !"COMMITTED".equals(response.getData().status())) {
                throw new BusinessException(503, "Appointment Service không giữ được suất tiếp nhận hợp lệ.");
            }
            return response.getData();
        } catch (FeignException error) {
            int status = error.status() == 409 ? 409 : (error.status() == 403 ? 403 : 503);
            throw new BusinessException(status, status == 409
                    ? "Không còn suất phù hợp trong các phòng/khung còn mở."
                    : "Không thể giữ suất tiếp nhận trong Appointment Service.");
        }
    }

    private List<AppointmentCapacityClient.CapacityOption> loadCapacityOptions(
            AppointmentCapacityClient.ReservationRequest request) {
        try {
            ApiResponse<List<AppointmentCapacityClient.CapacityOption>> response = appointmentCapacity.options(request);
            if (response == null || response.getData() == null) {
                throw new BusinessException(503, "Không thể tải sức chứa tiếp nhận từ Appointment Service.");
            }
            return response.getData();
        } catch (FeignException error) {
            int status = error.status() == 409 ? 409 : (error.status() == 403 ? 403 : 503);
            throw new BusinessException(status, status == 409
                    ? "Không còn khung giờ phù hợp trong các phòng được phép tiếp nhận."
                    : "Không thể tải sức chứa tiếp nhận từ Appointment Service.");
        }
    }

    private void releaseCapacity(UUID reservationId) {
        try {
            appointmentCapacity.release(reservationId);
        } catch (RuntimeException ignored) {
            // Reservation hết hạn cuối ngày; không cấp thêm phiếu khi chưa xác nhận được giải phóng.
        }
    }

    private void validateIntakeActorRole(UUID actor, String role, PriorityLevel priorityLevel) {
        if (actor == null || role == null) {
            throw new BusinessException(401, "Thiếu phiên đăng nhập");
        }
        if (!INTAKE_ROLES.contains(role)) {
            throw new BusinessException(403, "Không có quyền tiếp nhận");
        }
        if ("STAFF".equals(role) && priorityLevel != PriorityLevel.WALK_IN) {
            throw new BusinessException(
                    403,
                    "Tiếp nhận STAFF chỉ tạo lượt WALK_IN; không tự cấp quyền phân loại ưu tiên hoặc cấp cứu");
        }
    }

    private UUID resolveVerifiedPatientOwner(UUID patientId, UUID requestedUserId) {
        ApiResponse<UUID> patient;
        try {
            patient = patients.owner(patientId);
        } catch (FeignException missingOrDenied) {
            if (missingOrDenied.status() == 404) {
                throw new BusinessException(404, "Hồ sơ bệnh nhân không tồn tại");
            }
            if (missingOrDenied.status() == 403 || missingOrDenied.status() == 401) {
                throw new BusinessException(403, "Không có quyền tra cứu hồ sơ tiếp nhận");
            }
            throw new BusinessException(503, "Không thể xác minh hồ sơ tiếp nhận");
        }
        if (patient == null || patient.getStatus() != 200) {
            throw new BusinessException(503, "Không thể xác minh hồ sơ tiếp nhận");
        }
        UUID owner = patient.getData();
        if (requestedUserId != null && !requestedUserId.equals(owner)) {
            throw new BusinessException(403, "userId không khớp chủ hồ sơ bệnh nhân");
        }
        return owner;
    }

    private void verifyServiceActive(String serviceCode) {
        try {
            ApiResponse<ReceptionRoomClient.Service> service = rooms.service(serviceCode);
            if (service == null
                    || service.getData() == null
                    || !service.getData().active()
                    || !serviceCode.equals(service.getData().code())) {
                throw new BusinessException(409, "Dịch vụ không hoạt động.");
            }
        } catch (FeignException ex) {
            throw new BusinessException(ex.status() == 404 ? 409 : 503, "Không thể xác minh dịch vụ khám.");
        }
    }

    private String resolveVerifiedPatientName(UUID patientId, UUID owner, String roomCode) {
        ApiResponse<PatientIntakeClient.ReceptionPatient> profile;
        try {
            profile = patients.minimum(patientId, roomCode);
        } catch (FeignException ex) {
            throw new BusinessException(
                    ex.status() == 403 ? 403 : 503,
                    "Không thể xác minh hồ sơ trong phòng tiếp nhận.");
        }
        if (profile == null
                || profile.getData() == null
                || !patientId.equals(profile.getData().id())
                || !Objects.equals(owner, profile.getData().userId())
                || profile.getData().fullName() == null) {
            throw new BusinessException(503, "Không thể xác minh tên hồ sơ tiếp nhận.");
        }
        return profile.getData().fullName();
    }
}
