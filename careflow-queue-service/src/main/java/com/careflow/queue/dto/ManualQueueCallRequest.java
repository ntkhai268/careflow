package com.careflow.queue.dto;

import jakarta.validation.constraints.Pattern;

public record ManualQueueCallRequest(
        @Pattern(regexp = "CLINICAL_URGENCY|PATIENT_REQUEST|OPERATIONAL") String overrideReasonCode) {
}
