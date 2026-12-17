package com.careflow.queue.controller;

import com.careflow.common.constants.AppConstants;
import com.careflow.common.dto.ApiResponse;
import com.careflow.common.exception.BusinessException;
import com.careflow.queue.dto.EarlyInvitationResponseRequest;
import com.careflow.queue.dto.EarlyInvitationCandidateResponse;
import com.careflow.queue.dto.QueueEntryResponse;
import com.careflow.queue.service.EarlyInvitationService;
import jakarta.validation.Valid;
import org.springframework.web.bind.annotation.*;

import java.util.Set;
import java.util.UUID;

@RestController
@RequestMapping("/api/queues")
public class QueueEarlyInvitationController {
    private static final Set<String> DOCTOR_ROLES = Set.of(AppConstants.ROLE_DOCTOR, AppConstants.ROLE_ADMIN);

    private final EarlyInvitationService invitations;

    public QueueEarlyInvitationController(EarlyInvitationService invitations) {
        this.invitations = invitations;
    }

    @GetMapping("/rooms/{roomCode}/early-invitation-candidate")
    public ApiResponse<EarlyInvitationCandidateResponse> candidate(
            @PathVariable String roomCode,
            @RequestHeader(AppConstants.HEADER_USER_ID) UUID actorUserId,
            @RequestHeader(AppConstants.HEADER_USER_ROLE) String role) {
        requireDoctor(role);
        return ApiResponse.success(invitations.candidate(roomCode, actorUserId, role));
    }

    @PostMapping("/rooms/{roomCode}/entries/{entryId}/early-invitation")
    public ApiResponse<QueueEntryResponse> invite(
            @PathVariable String roomCode,
            @PathVariable UUID entryId,
            @RequestHeader(AppConstants.HEADER_USER_ID) UUID actorUserId,
            @RequestHeader(AppConstants.HEADER_USER_ROLE) String role,
            @RequestHeader(value = AppConstants.HEADER_CORRELATION_ID, required = false) String correlationId) {
        requireDoctor(role);
        return ApiResponse.success("Đã gửi lời mời khám sớm",
                invitations.invite(roomCode, entryId, actorUserId, role, correlationId));
    }

    @PostMapping("/entries/{entryId}/presence")
    public ApiResponse<QueueEntryResponse> presence(
            @PathVariable UUID entryId, @RequestParam boolean present,
            @RequestHeader(AppConstants.HEADER_USER_ID) UUID userId,
            @RequestHeader(AppConstants.HEADER_USER_ROLE) String role) {
        if (!AppConstants.ROLE_PATIENT.equalsIgnoreCase(role)) {
            throw new BusinessException(403, "Chỉ bệnh nhân mới có thể báo có mặt.");
        }
        return ApiResponse.success(invitations.presence(entryId, userId, present));
    }

    @PostMapping("/entries/{entryId}/early-invitation/response")
    public ApiResponse<QueueEntryResponse> respond(
            @PathVariable UUID entryId,
            @Valid @RequestBody EarlyInvitationResponseRequest request,
            @RequestHeader(AppConstants.HEADER_USER_ID) UUID userId,
            @RequestHeader(AppConstants.HEADER_USER_ROLE) String role) {
        if (!AppConstants.ROLE_PATIENT.equalsIgnoreCase(role)) {
            throw new BusinessException(403, "Chỉ bệnh nhân mới có thể phản hồi lời mời khám sớm");
        }
        return ApiResponse.success(invitations.respond(entryId, userId, request.accepted()));
    }

    private void requireDoctor(String role) {
        if (role == null || DOCTOR_ROLES.stream().noneMatch(role::equalsIgnoreCase)) {
            throw new BusinessException(403, "Không có quyền điều phối hàng đợi phòng khám");
        }
    }
}
