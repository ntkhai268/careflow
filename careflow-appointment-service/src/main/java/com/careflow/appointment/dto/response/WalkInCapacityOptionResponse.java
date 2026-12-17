package com.careflow.appointment.dto.response;

import java.time.Instant;

public record WalkInCapacityOptionResponse(
        String roomId,
        String roomDisplayName,
        String timeSlot,
        Instant scheduledStartAt,
        Instant slotEndAt,
        int remaining,
        int capacity) {
}
