package com.careflow.queue.dto;

import jakarta.validation.constraints.NotNull;

public record EarlyInvitationResponseRequest(@NotNull Boolean accepted) {}
