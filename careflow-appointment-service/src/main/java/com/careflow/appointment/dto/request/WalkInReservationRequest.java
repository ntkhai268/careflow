package com.careflow.appointment.dto.request;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotEmpty;
import jakarta.validation.constraints.NotNull;
import jakarta.validation.constraints.Size;
import jakarta.validation.Valid;

import java.time.LocalDate;
import java.util.List;
import java.util.UUID;

public record WalkInReservationRequest(
        @NotNull UUID patientId,
        @NotBlank @Size(max = 50) String departmentCode,
        @NotBlank @Size(max = 50) String serviceCode,
        @NotNull LocalDate serviceDate,
        @NotEmpty List<@NotBlank @Size(max = 50) String> allowedRoomIds,
        @Size(max = 1000) List<@Valid WalkInSlotPreference> preferences) {
}
