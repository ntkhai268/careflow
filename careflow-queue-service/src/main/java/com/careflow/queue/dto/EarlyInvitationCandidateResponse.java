package com.careflow.queue.dto;

import java.util.UUID;

public record EarlyInvitationCandidateResponse(
        UUID entryId,
        String queueNumber,
        String patientName,
        int waitMinutes,
        String reason) {}
