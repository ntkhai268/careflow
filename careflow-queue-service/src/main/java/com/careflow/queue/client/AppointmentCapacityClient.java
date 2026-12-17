package com.careflow.queue.client;

import com.careflow.common.dto.ApiResponse;
import org.springframework.cloud.openfeign.FeignClient;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;

import java.time.Instant;
import java.time.LocalDate;
import java.util.List;
import java.util.UUID;

@FeignClient(name = "appointment-service", contextId = "queueAppointmentCapacity",
        path = "/internal/queue-capacity/walk-in-reservations")
public interface AppointmentCapacityClient {
    @PostMapping("/admit/{appointmentId}")
    ApiResponse<Admission> admit(@PathVariable("appointmentId") UUID appointmentId,
                                 @RequestBody AdmissionRequest request);

    record AdmissionRequest(UUID patientId, UUID entryId, String roomId) {}
    record Admission(Instant checkedInAt, UUID reservationId, Instant scheduledStartAt, String opensAt) {}

    @PostMapping("/options")
    ApiResponse<List<CapacityOption>> options(@RequestBody ReservationRequest request);

    @PostMapping
    ApiResponse<Reservation> reserve(@RequestBody ReservationRequest request,
                                     @org.springframework.web.bind.annotation.RequestHeader("Idempotency-Key") String key);

    @PostMapping("/{reservationId}/commit")
    ApiResponse<Reservation> commit(@PathVariable("reservationId") UUID reservationId,
                                    @RequestBody CommitRequest request);

    @PostMapping("/{reservationId}/release")
    ApiResponse<Void> release(@PathVariable("reservationId") UUID reservationId);

    record ReservationRequest(UUID patientId,
                              String departmentCode,
                              String serviceCode,
                              LocalDate serviceDate,
                              List<String> allowedRoomIds,
                              List<Preference> preferences) {
        public ReservationRequest(UUID patientId,
                                  String departmentCode,
                                  String serviceCode,
                                  LocalDate serviceDate,
                                  List<String> allowedRoomIds) {
            this(patientId, departmentCode, serviceCode, serviceDate, allowedRoomIds, List.of());
        }
    }

    record Preference(String roomId, String timeSlot, Instant estimatedStartAt) {
    }

    record CommitRequest(UUID queueEntryId) {
    }

    record Reservation(UUID reservationId,
                       UUID departmentId,
                       String departmentCode,
                       UUID patientId,
                       String serviceCode,
                       String roomId,
                       String roomDisplayName,
                       LocalDate serviceDate,
                       String timeSlot,
                       Instant scheduledStartAt,
                       Instant expiresAt,
                       String status) {
    }

    record CapacityOption(String roomId,
                          String roomDisplayName,
                          String timeSlot,
                          Instant scheduledStartAt,
                          Instant slotEndAt,
                          int remaining,
                          int capacity) {
    }
}
