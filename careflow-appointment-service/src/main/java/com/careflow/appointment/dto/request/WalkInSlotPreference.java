package com.careflow.appointment.dto.request;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;

import java.time.Instant;

public record WalkInSlotPreference(
        @NotBlank @Size(max = 50) String roomId,
        @NotBlank @Size(max = 20) String timeSlot,
        @NotNull Instant estimatedStartAt) {
}
