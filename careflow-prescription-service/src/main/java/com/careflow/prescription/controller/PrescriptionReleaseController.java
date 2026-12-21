package com.careflow.prescription.controller;

import com.careflow.common.dto.ApiResponse;
import com.careflow.common.exception.BusinessException;
import com.careflow.prescription.dto.response.PrescriptionResponse;
import com.careflow.prescription.service.PrescriptionFollowUpService;
import com.careflow.prescription.service.PrescriptionService;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.UUID;

@RestController
@RequestMapping("/api/prescriptions")
public class PrescriptionReleaseController {

    private final PrescriptionService prescriptions;
    private final PrescriptionFollowUpService followUps;

    public PrescriptionReleaseController(PrescriptionService prescriptions,
                                         PrescriptionFollowUpService followUps) {
        this.prescriptions = prescriptions;
        this.followUps = followUps;
    }

    public ApiResponse<PrescriptionResponse> release(
            UUID id, UUID actor, String role) {
        return release(id, actor, role, null);
    }

    public record ReleaseRequest(boolean externalPurchase) {}

    @PostMapping("/{id}/release")
    public ApiResponse<PrescriptionResponse> release(
            @PathVariable UUID id,
            @RequestHeader("X-User-Id") UUID actor,
            @RequestHeader("X-User-Role") String role,
            @RequestBody(required = false) ReleaseRequest request) {
        // This controller has no spanning transaction: signature commits before appointment delivery.
        PrescriptionResponse signed = prescriptions.confirmPrescription(id, actor, role,
                request != null && request.externalPurchase());
        if (signed.getFollowUpDate() == null) {
            return ApiResponse.success(signed);
        }
        try {
            return ApiResponse.success(followUps.attempt(id, actor, role));
        } catch (BusinessException e) {
            return ApiResponse.success(signed);
        }
    }

    @PostMapping("/{id}/follow-up/retry")
    public ApiResponse<PrescriptionResponse> retry(
            @PathVariable UUID id,
            @RequestHeader("X-User-Id") UUID actor,
            @RequestHeader("X-User-Role") String role) {
        return ApiResponse.success(followUps.attempt(id, actor, role));
    }
}
