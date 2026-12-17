package com.careflow.appointment.controller;

import com.careflow.appointment.dto.request.CommitWalkInReservationRequest;
import com.careflow.appointment.dto.request.WalkInReservationRequest;
import com.careflow.appointment.dto.response.WalkInCapacityOptionResponse;
import com.careflow.appointment.dto.response.WalkInReservationResponse;
import com.careflow.appointment.service.AppointmentService;
import com.careflow.common.constants.AppConstants;
import com.careflow.common.dto.ApiResponse;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.UUID;

@RestController
@RequestMapping("/internal/queue-capacity/walk-in-reservations")
public class QueueCapacityReservationController {
    @PostMapping("/admit/{appointmentId}")
    public ApiResponse<AppointmentService.Admission> admit(
            @PathVariable UUID appointmentId, @RequestBody AdmissionRequest request,
            @RequestHeader(AppConstants.HEADER_USER_ID) UUID actor,
            @RequestHeader(AppConstants.HEADER_USER_ROLE) String role) {
        return ApiResponse.success(appointmentService.admit(appointmentId, request.patientId(),
                request.entryId(), request.roomId(), actor, role));
    }

    public record AdmissionRequest(UUID patientId, UUID entryId, String roomId) {}

    private final AppointmentService appointmentService;

    public QueueCapacityReservationController(AppointmentService appointmentService) {
        this.appointmentService = appointmentService;
    }

    @PostMapping("/options")
    public ResponseEntity<ApiResponse<List<WalkInCapacityOptionResponse>>> options(
            @Valid @RequestBody WalkInReservationRequest request,
            @RequestHeader(AppConstants.HEADER_USER_ID) UUID userId,
            @RequestHeader(AppConstants.HEADER_USER_ROLE) String role) {
        return ResponseEntity.ok(ApiResponse.success("Đã tải khung giờ còn sức chứa",
                appointmentService.walkInCapacityOptions(request, userId, role)));
    }

    @PostMapping
    public ResponseEntity<ApiResponse<WalkInReservationResponse>> reserve(
            @Valid @RequestBody WalkInReservationRequest request,
            @RequestHeader(AppConstants.HEADER_USER_ID) UUID userId,
            @RequestHeader(AppConstants.HEADER_USER_ROLE) String role,
            @RequestHeader(value = AppConstants.HEADER_IDEMPOTENCY_KEY, required = false) String idempotencyKey) {
        WalkInReservationResponse response = appointmentService.reserveWalkIn(
                request, userId, role, idempotencyKey);
        return ResponseEntity.status(HttpStatus.CREATED)
                .body(ApiResponse.success("Đã giữ suất tiếp nhận", response));
    }

    @PostMapping("/{reservationId}/commit")
    public ResponseEntity<ApiResponse<WalkInReservationResponse>> commit(
            @PathVariable UUID reservationId,
            @Valid @RequestBody CommitWalkInReservationRequest request,
            @RequestHeader(AppConstants.HEADER_USER_ID) UUID userId,
            @RequestHeader(AppConstants.HEADER_USER_ROLE) String role) {
        return ResponseEntity.ok(ApiResponse.success("Đã gắn suất với lượt hàng đợi",
                appointmentService.commitWalkInReservation(reservationId, userId, role, request.queueEntryId())));
    }

    @PostMapping("/{reservationId}/release")
    public ResponseEntity<ApiResponse<Void>> release(
            @PathVariable UUID reservationId,
            @RequestHeader(AppConstants.HEADER_USER_ID) UUID userId,
            @RequestHeader(AppConstants.HEADER_USER_ROLE) String role) {
        appointmentService.releaseWalkInReservation(reservationId, userId, role);
        return ResponseEntity.ok(ApiResponse.success("Đã giải phóng suất tiếp nhận", null));
    }
}
