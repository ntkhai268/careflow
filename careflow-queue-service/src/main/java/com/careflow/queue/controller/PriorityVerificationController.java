package com.careflow.queue.controller;
import com.careflow.common.constants.AppConstants;
import com.careflow.common.dto.ApiResponse;
import com.careflow.queue.service.PriorityVerificationService;
import org.springframework.web.bind.annotation.*;
import java.util.UUID;
@RestController
@RequestMapping("/api/queues/entries")
public class PriorityVerificationController {
    private final PriorityVerificationService service;
    public PriorityVerificationController(PriorityVerificationService service) { this.service=service; }
    public record Request(String priorityReasonCode) {}
    @PutMapping("/{id}/priority")
    public ApiResponse<Void> change(@PathVariable UUID id, @RequestHeader(AppConstants.HEADER_USER_ID) UUID actor, @RequestHeader(AppConstants.HEADER_USER_ROLE) String role, @RequestBody Request request) {
        service.change(id,actor,role,request.priorityReasonCode());
        return ApiResponse.success(null);
    }
}
