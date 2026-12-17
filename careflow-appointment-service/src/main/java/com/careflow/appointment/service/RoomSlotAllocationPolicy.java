package com.careflow.appointment.service;

import com.careflow.appointment.client.DirectoryClient;
import com.careflow.appointment.client.dto.DoctorProfileResponse;
import com.careflow.appointment.client.dto.RoomResponse;
import com.careflow.appointment.dto.response.TimeSlotAvailabilityResponse;
import com.careflow.appointment.dto.request.WalkInSlotPreference;
import com.careflow.appointment.model.Appointment;
import com.careflow.appointment.model.AppointmentStatus;
import com.careflow.appointment.model.Department;
import com.careflow.appointment.repository.AppointmentRepository;
import com.careflow.appointment.repository.AppointmentSlotLockRepository;
import com.careflow.appointment.repository.WalkInReservationRepository;
import com.careflow.common.dto.ApiResponse;
import com.careflow.common.exception.BusinessException;
import feign.FeignException;
import lombok.extern.slf4j.Slf4j;

import java.time.Clock;
import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.LocalTime;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Set;
import java.util.TreeMap;
import java.util.UUID;
import java.util.function.IntSupplier;

/**
 * Policy chịu trách nhiệm phân bổ phòng khám đang hoạt động, kiểm tra bác sĩ phụ trách
 * từ Directory, khóa slot DB chống đặt vượt sức chứa và tổng hợp tình trạng chỗ trống theo ca.
 */
@Slf4j
class RoomSlotAllocationPolicy {
    private static final ZoneId HOSPITAL_ZONE = ZoneId.of("Asia/Ho_Chi_Minh");

    record DirectoryAssignment(
            UUID departmentId,
            String roomId,
            String roomDisplayName,
            UUID doctorUserId,
            String doctorName) {
    }

    record WalkInAssignment(DirectoryAssignment assignment, String timeSlot, Instant scheduledStartAt) {
    }

    record WalkInCapacityOption(DirectoryAssignment assignment,
                                String timeSlot,
                                Instant scheduledStartAt,
                                Instant slotEndAt,
                                int remaining,
                                int capacity) {
    }

    private record CandidateSlot(DirectoryAssignment assignment,
                                 String timeSlot,
                                 LocalTime start,
                                 LocalTime end,
                                 int capacity,
                                 int onlineCapacity) {
    }

    private final AppointmentRepository appointmentRepository;
    private final AppointmentSlotLockRepository slotLockRepository;
    private final DirectoryClient directoryClient;
    private final RoomScheduleService schedules;
    private final IntSupplier defaultCapacitySupplier;
    private final WalkInReservationRepository walkInReservations;

    RoomSlotAllocationPolicy(AppointmentRepository appointmentRepository,
                             AppointmentSlotLockRepository slotLockRepository,
                             DirectoryClient directoryClient,
                             RoomScheduleService schedules,
                             IntSupplier defaultCapacitySupplier) {
        this(appointmentRepository, slotLockRepository, directoryClient, schedules,
                defaultCapacitySupplier, null);
    }

    RoomSlotAllocationPolicy(AppointmentRepository appointmentRepository,
                             AppointmentSlotLockRepository slotLockRepository,
                             DirectoryClient directoryClient,
                             RoomScheduleService schedules,
                             IntSupplier defaultCapacitySupplier,
                             WalkInReservationRepository walkInReservations) {
        this.appointmentRepository = appointmentRepository;
        this.slotLockRepository = slotLockRepository;
        this.directoryClient = directoryClient;
        this.schedules = schedules;
        this.defaultCapacitySupplier = defaultCapacitySupplier;
        this.walkInReservations = walkInReservations;
    }

    DirectoryAssignment resolveBookingAssignment(Department department,
                                                 LocalDate date,
                                                 String slot,
                                                 UUID requestedDoctor) {
        List<DirectoryAssignment> candidates = resolveDirectoryAssignments(department, requestedDoctor);
        if (schedules != null) {
            schedules.lockRooms(candidates.stream().map(DirectoryAssignment::roomId).toList());
        }

        DirectoryAssignment selected = null;
        long bestRemaining = 0;
        for (DirectoryAssignment candidate : candidates) {
            lockSlot(candidate.roomId(), date, slot);
            RoomScheduleService.Slot configured = roomSlots(candidate.roomId(), date).stream()
                    .filter(item -> item.timeSlot().equals(slot))
                    .findFirst().orElse(null);
            if (configured == null) continue;
            long booked = occupied(candidate.roomId(), date, slot, Instant.now());
            long onlineBooked = appointmentRepository.countByRoomIdAndAppointmentDateAndTimeSlotAndStatusNot(
                    candidate.roomId(), date, AppointmentService.normalizeTimeSlot(slot), AppointmentStatus.CANCELLED);
            long remaining = Math.min(configured.capacity() - booked, configured.onlineCapacity() - onlineBooked);
            if (remaining > bestRemaining) {
                bestRemaining = remaining;
                selected = candidate;
            }
        }
        if (selected == null) {
            throw new BusinessException(409,
                    "Khung giờ đã đóng hoặc hết chỗ ở các phòng đủ điều kiện. Vui lòng tải lại lịch.");
        }
        return selected;
    }

    List<WalkInCapacityOption> walkInCapacityOptions(Department department,
                                                     LocalDate date,
                                                     Set<String> allowedRoomIds,
                                                     Instant now) {
        if (allowedRoomIds == null || allowedRoomIds.isEmpty()) {
            throw new BusinessException(409, "Không có phòng khám được phép tiếp nhận dịch vụ này.");
        }
        List<DirectoryAssignment> assignments = resolveDirectoryAssignments(department, null).stream()
                .filter(item -> allowedRoomIds.contains(item.roomId()))
                .toList();
        if (assignments.isEmpty()) {
            throw new BusinessException(409, "Không có phòng đang hoạt động và được phân công bác sĩ phù hợp.");
        }
        LocalTime currentTime = LocalDateTime.ofInstant(now, HOSPITAL_ZONE).toLocalTime();
        return assignments.stream()
                .flatMap(assignment -> roomSlots(assignment.roomId(), date).stream()
                        .map(slot -> candidateSlot(assignment, slot)))
                .filter(slot -> slot.end().isAfter(currentTime))
                .sorted(Comparator.comparing(CandidateSlot::start)
                        .thenComparing(slot -> slot.assignment().roomId()))
                .map(slot -> {
                    int remaining = remainingWalkInCapacity(slot, date, now);
                    Instant startAt = LocalDateTime.of(date, slot.start()).atZone(HOSPITAL_ZONE).toInstant();
                    Instant endAt = LocalDateTime.of(date, slot.end()).atZone(HOSPITAL_ZONE).toInstant();
                    return new WalkInCapacityOption(slot.assignment(), slot.timeSlot(), startAt, endAt,
                            remaining, slot.capacity());
                })
                .filter(option -> option.remaining() > 0)
                .toList();
    }

    WalkInAssignment resolveWalkInAssignment(Department department,
                                             LocalDate date,
                                             Set<String> allowedRoomIds,
                                             List<WalkInSlotPreference> preferences,
                                             Instant now) {
        // Keep schedule edits and capacity reservations on the same room-before-slot lock order.
        if (schedules != null) {
            schedules.lockRooms(allowedRoomIds);
        }
        List<CandidateSlot> candidates = walkInCapacityOptions(department, date, allowedRoomIds, now).stream()
                .map(option -> new CandidateSlot(option.assignment(), option.timeSlot(),
                        LocalDateTime.ofInstant(option.scheduledStartAt(), HOSPITAL_ZONE).toLocalTime(),
                        LocalDateTime.ofInstant(option.slotEndAt(), HOSPITAL_ZONE).toLocalTime(), option.capacity(),
                        roomSlots(option.assignment().roomId(), date).stream()
                                .filter(slot -> slot.timeSlot().equals(option.timeSlot()))
                                .mapToInt(RoomScheduleService.Slot::onlineCapacity).findFirst().orElse(0)))
                .sorted(Comparator.comparing((CandidateSlot slot) -> preferenceStartAt(slot, preferences, date))
                        .thenComparing(CandidateSlot::start)
                        .thenComparing(slot -> slot.assignment().roomId()))
                .toList();

        for (CandidateSlot candidate : candidates) {
            Instant predictedStart = preferenceStartAt(candidate, preferences, date);
            Instant slotEndAt = LocalDateTime.of(date, candidate.end()).atZone(HOSPITAL_ZONE).toInstant();
            if (predictedStart != null && !predictedStart.isBefore(slotEndAt)) {
                continue;
            }
            lockSlot(candidate.assignment().roomId(), date, candidate.timeSlot());
            if (remainingWalkInCapacity(candidate, date, now) > 0) {
                Instant scheduledStart = LocalDateTime.of(date, candidate.start())
                        .atZone(HOSPITAL_ZONE).toInstant();
                return new WalkInAssignment(candidate.assignment(), candidate.timeSlot(), scheduledStart);
            }
        }
        throw new BusinessException(409,
                "Các khung giờ còn lại đã đủ sức chứa. Hãy chọn ngày khác hoặc liên hệ điều phối.");
    }

    private Instant preferenceStartAt(CandidateSlot slot,
                                      List<WalkInSlotPreference> preferences,
                                      LocalDate date) {
        if (preferences != null) {
            for (WalkInSlotPreference preference : preferences) {
                if (slot.assignment().roomId().equals(preference.roomId())
                        && AppointmentService.normalizeTimeSlot(slot.timeSlot())
                                .equals(AppointmentService.normalizeTimeSlot(preference.timeSlot()))) {
                    return preference.estimatedStartAt();
                }
            }
        }
        return LocalDateTime.of(date, slot.start()).atZone(HOSPITAL_ZONE).toInstant();
    }

    private CandidateSlot candidateSlot(DirectoryAssignment assignment, RoomScheduleService.Slot slot) {
        String[] bounds = AppointmentService.normalizeTimeSlot(slot.timeSlot()).split("-");
        return new CandidateSlot(assignment, slot.timeSlot(),
                LocalTime.parse(bounds[0]), LocalTime.parse(bounds[1]), slot.capacity(), slot.onlineCapacity());
    }

    private int remainingWalkInCapacity(CandidateSlot slot, LocalDate date, Instant now) {
        String roomId = slot.assignment().roomId();
        String timeSlot = AppointmentService.normalizeTimeSlot(slot.timeSlot());
        long onlineBooked = appointmentRepository.countByRoomIdAndAppointmentDateAndTimeSlotAndStatusNot(
                roomId, date, timeSlot, AppointmentStatus.CANCELLED);
        long walkIns = walkInReservations == null ? 0
                : walkInReservations.countOccupied(roomId, date, timeSlot, now);
        long occupied = onlineBooked + walkIns;
        long totalRemaining = slot.capacity() - occupied;
        Instant slotStart = LocalDateTime.of(date, slot.start()).atZone(HOSPITAL_ZONE).toInstant();
        long counterRemaining = now.isBefore(slotStart)
                ? slot.capacity() - slot.onlineCapacity() - walkIns
                : totalRemaining;
        return (int) Math.max(0, Math.min(totalRemaining, counterRemaining));
    }

    private void lockSlot(String roomId, LocalDate date, String timeSlot) {
        if (slotLockRepository == null) {
            return;
        }
        String normalizedSlot = AppointmentService.normalizeTimeSlot(timeSlot);
        String slotKey = roomId + "|" + date + "|" + normalizedSlot;
        slotLockRepository.ensureSlotExists(slotKey);
        slotLockRepository.findBySlotKeyForUpdate(slotKey)
                .orElseThrow(() -> new BusinessException(500, "Không khởi tạo được khóa khung giờ"));
    }

    private long occupied(String roomId, LocalDate date, String timeSlot, Instant now) {
        long appointments = appointmentRepository.countByRoomIdAndAppointmentDateAndTimeSlotAndStatusNot(
                roomId, date, AppointmentService.normalizeTimeSlot(timeSlot), AppointmentStatus.CANCELLED);
        return appointments + (walkInReservations == null
                ? 0
                : walkInReservations.countOccupied(roomId, date,
                        AppointmentService.normalizeTimeSlot(timeSlot), now));
    }

    void enforceSlotCapacity(String roomId, LocalDate date, String timeSlot) {
        // The lock repository is present in the Spring application. It is null
        // only for older unit-test constructors that intentionally bypass DB locking.
        if (slotLockRepository == null) {
            return;
        }

        String normalizedSlot = AppointmentService.normalizeTimeSlot(timeSlot);
        lockSlot(roomId, date, normalizedSlot);

        Instant now = Instant.now();
        long booked = occupied(roomId, date, normalizedSlot, now);
        RoomScheduleService.Slot configured = roomSlots(roomId, date).stream()
                .filter(item -> item.timeSlot().equals(normalizedSlot))
                .findFirst().orElse(null);
        long onlineBooked = appointmentRepository.countByRoomIdAndAppointmentDateAndTimeSlotAndStatusNot(
                roomId, date, normalizedSlot, AppointmentStatus.CANCELLED);
        if (configured == null || booked >= configured.capacity()
                || onlineBooked >= configured.onlineCapacity()) {
            throw new BusinessException(409,
                    "Khung giờ " + normalizedSlot + " đã đủ sức chứa hoặc hạn mức đặt online");
        }
    }

    List<TimeSlotAvailabilityResponse> getTimeSlotAvailability(Department department,
                                                               LocalDate date,
                                                               UUID doctorId,
                                                               Clock clock) {
        List<DirectoryAssignment> assignments = resolveDirectoryAssignments(department, doctorId);
        var capacityBySlot = new TreeMap<String, Integer>();
        var bookedBySlot = new HashMap<String, Integer>();
        var onlineCapacityBySlot = new HashMap<String, Integer>();
        var onlineBookedBySlot = new HashMap<String, Integer>();

        for (DirectoryAssignment assignment : assignments) {
            var roomBooked = new HashMap<String, Integer>();
            appointmentRepository.findByRoomIdAndAppointmentDateAndStatusNot(
                            assignment.roomId(), date, AppointmentStatus.CANCELLED)
                    .forEach(a -> {
                        String slotKey = AppointmentService.normalizeTimeSlot(a.getTimeSlot());
                        roomBooked.merge(slotKey, 1, Integer::sum);
                        onlineBookedBySlot.merge(slotKey, 1, Integer::sum);
                    });

            for (RoomScheduleService.Slot slot : roomSlots(assignment.roomId(), date)) {
                capacityBySlot.merge(slot.timeSlot(), slot.capacity(), Integer::sum);
                onlineCapacityBySlot.merge(slot.timeSlot(), slot.onlineCapacity(), Integer::sum);
                int booked = roomBooked.getOrDefault(slot.timeSlot(), 0);
                if (walkInReservations != null) {
                    booked += (int) walkInReservations.countOccupied(
                            assignment.roomId(), date, slot.timeSlot(), Instant.now());
                }
                bookedBySlot.merge(slot.timeSlot(), booked, Integer::sum);
            }
        }

        return capacityBySlot.entrySet().stream()
                .map(item -> {
                    int booked = bookedBySlot.getOrDefault(item.getKey(), 0);
                    int onlineBooked = onlineBookedBySlot.getOrDefault(item.getKey(), 0);
                    int onlineCapacity = onlineCapacityBySlot.getOrDefault(item.getKey(), 0);
                    int remaining = Math.max(0, Math.min(item.getValue() - booked,
                            onlineCapacity - onlineBooked));
                    boolean past = AppointmentService.isSlotStartInPast(date, item.getKey(), clock);
                    String unavailableReason = past ? "PAST" : (remaining == 0 ? "FULL" : null);
                    return TimeSlotAvailabilityResponse.builder()
                            .timeSlot(item.getKey())
                            .bookedCount(booked)
                            .capacity(item.getValue())
                            .onlineBookedCount(onlineBooked)
                            .onlineCapacity(onlineCapacity)
                            .onlineRemaining(remaining)
                            .remaining(remaining)
                            .available(!past && remaining > 0)
                            .unavailableReason(unavailableReason)
                            .build();
                })
                .toList();
    }

    List<DirectoryAssignment> resolveDirectoryAssignments(Department department, UUID requestedDoctor) {
        if (directoryClient == null) {
            return List.of(new DirectoryAssignment(
                    department.getId(),
                    department.getRoomId(),
                    department.getRoomDisplayName(),
                    null,
                    null));
        }
        try {
            var departmentResponse = directoryClient.getDepartmentByCode(department.name());
            var master = departmentResponse == null ? null : departmentResponse.getData();
            if (master == null || master.getId() == null || !Boolean.TRUE.equals(master.getIsActive())) {
                throw new BusinessException(409, "DEPARTMENT_INACTIVE: Department is not active");
            }

            var roomsResponse = directoryClient.getAllRooms();
            var doctorsResponse = directoryClient.getDoctors(department.name());
            if (roomsResponse == null || roomsResponse.getData() == null
                    || doctorsResponse == null || doctorsResponse.getData() == null) {
                throw new BusinessException(503, "Không thể xác minh phòng/bác sĩ.");
            }

            List<RoomResponse> rooms = roomsResponse.getData().stream()
                    .filter(room -> Boolean.TRUE.equals(room.getIsActive())
                            && department.name().equals(room.getDepartmentCode())
                            && "CONSULTATION".equalsIgnoreCase(room.getRoomType()))
                    .sorted(Comparator.comparing(RoomResponse::getId))
                    .toList();

            List<DoctorProfileResponse> assignedDoctors = doctorsResponse.getData();
            if (requestedDoctor != null) {
                var requested = directoryClient.getDoctorByUserId(requestedDoctor);
                var profile = requested == null ? null : requested.getData();
                if (profile == null
                        || !requestedDoctor.equals(profile.getUserId())
                        || !Boolean.TRUE.equals(profile.getIsActive())
                        || !department.name().equals(profile.getDepartmentCode())) {
                    throw new BusinessException(409, "Bác sĩ yêu cầu chưa có phân công hợp lệ.");
                }
                assignedDoctors = List.of(profile);
            }

            var result = new ArrayList<DirectoryAssignment>();
            for (RoomResponse room : rooms) {
                List<DoctorProfileResponse> doctorsForRoom = filterDoctorsForRoom(
                        assignedDoctors, department, room.getId(), requestedDoctor);
                if (doctorsForRoom.size() == 1) {
                    DoctorProfileResponse doctor = doctorsForRoom.getFirst();
                    result.add(new DirectoryAssignment(
                            master.getId(),
                            room.getId(),
                            room.getDisplayName(),
                            doctor.getUserId(),
                            doctor.getFullName()));
                }
            }
            if (result.isEmpty()) {
                throw new BusinessException(409,
                        "DOCTOR_CONFIGURATION_INVALID: Chưa có phòng hoạt động với đúng một bác sĩ nhận lịch.");
            }
            return result;
        } catch (FeignException unavailable) {
            throw new BusinessException(503, "Không thể xác minh phân công phòng/bác sĩ.");
        }
    }

    UUID getEffectiveDoctorUserId(Appointment appointment) {
        if (appointment.getDoctorId() != null) {
            return appointment.getDoctorId();
        }
        if (appointment.getDepartment() == null) {
            return null;
        }
        try {
            return resolveDirectoryAssignments(appointment.getDepartment(), null).stream()
                    .filter(a -> a.roomId().equals(appointment.getRoomId()))
                    .map(DirectoryAssignment::doctorUserId)
                    .findFirst()
                    .orElse(null);
        } catch (RuntimeException ex) {
            log.warn("Cannot resolve current doctor assignment for legacy appointment {}", appointment.getId(), ex);
            return null;
        }
    }

    boolean hasStaffRoomAccess(UUID userId, String roomId) {
        if (directoryClient == null) {
            return true;
        }
        try {
            ApiResponse<Boolean> response = directoryClient.hasStaffRoomAccess(userId, roomId);
            return response != null && Boolean.TRUE.equals(response.getData());
        } catch (RuntimeException ex) {
            log.warn("Cannot verify staff room assignment for {} / {}", userId, roomId, ex);
            return false;
        }
    }

    private List<DoctorProfileResponse> filterDoctorsForRoom(List<DoctorProfileResponse> assignedDoctors,
                                                             Department department,
                                                             String roomId,
                                                             UUID requestedDoctor) {
        List<DoctorProfileResponse> doctors = assignedDoctors.stream()
                .filter(doctor -> Boolean.TRUE.equals(doctor.getIsActive())
                        && doctor.getUserId() != null
                        && department.name().equals(doctor.getDepartmentCode())
                        && roomId.equals(doctor.getAssignedRoomId())
                        && (requestedDoctor == null || requestedDoctor.equals(doctor.getUserId())))
                .toList();
        if (doctors.size() > 1) {
            doctors = doctors.stream()
                    .filter(d -> Boolean.TRUE.equals(d.getPrimaryForBooking()))
                    .toList();
        }
        return doctors;
    }

    private List<RoomScheduleService.Slot> roomSlots(String roomId, LocalDate date) {
        if (schedules == null) {
            int fallbackCapacity = Math.max(1, defaultCapacitySupplier.getAsInt());
            return RoomScheduleService.slots(RoomScheduleService.defaults(fallbackCapacity), date);
        }
        return schedules.slots(roomId, date);
    }
}
