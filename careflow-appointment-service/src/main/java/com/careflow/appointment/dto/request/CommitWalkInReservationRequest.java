package com.careflow.appointment.dto.request;

import jakarta.validation.constraints.NotNull;

import java.util.UUID;

public record CommitWalkInReservationRequest(@NotNull UUID queueEntryId) {
}
