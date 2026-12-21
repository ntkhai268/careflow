package com.careflow.prescription.controller;

import com.careflow.prescription.dto.response.PrescriptionResponse;
import com.careflow.prescription.service.PrescriptionFollowUpService;
import com.careflow.prescription.service.PrescriptionService;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.util.UUID;

import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class PrescriptionReleaseChoiceTest {
    @Test
    void acceptsExternalPurchaseAndDefaultsOldRequestsToHospital() throws Exception {
        var prescriptions = mock(PrescriptionService.class);
        var followUps = mock(PrescriptionFollowUpService.class);
        var mvc = MockMvcBuilders.standaloneSetup(new PrescriptionReleaseController(prescriptions, followUps)).build();
        var id = UUID.randomUUID();
        var doctor = UUID.randomUUID();
        when(prescriptions.confirmPrescription(eq(id), eq(doctor), eq("DOCTOR"), anyBoolean()))
                .thenReturn(new PrescriptionResponse());

        mvc.perform(post("/api/prescriptions/{id}/release", id)
                .header("X-User-Id", doctor).header("X-User-Role", "DOCTOR")
                .contentType(MediaType.APPLICATION_JSON).content("{\"externalPurchase\":true}"))
                .andExpect(status().isOk());
        mvc.perform(post("/api/prescriptions/{id}/release", id)
                .header("X-User-Id", doctor).header("X-User-Role", "DOCTOR"))
                .andExpect(status().isOk());

        verify(prescriptions).confirmPrescription(id, doctor, "DOCTOR", true);
        verify(prescriptions).confirmPrescription(id, doctor, "DOCTOR", false);
        verifyNoInteractions(followUps);
    }
}
