package com.careflow.appointment.dto.response;

import java.time.Instant;
import java.time.LocalDate;
import java.util.UUID;

public record WalkInReservationResponse(
        UUID reservationId,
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
