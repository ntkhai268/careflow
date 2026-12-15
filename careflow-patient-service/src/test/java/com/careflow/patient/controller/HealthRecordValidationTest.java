package com.careflow.patient.controller;

import com.careflow.common.exception.GlobalExceptionHandler;
import com.careflow.patient.dto.request.CreateHealthRecordRequest;
import com.careflow.patient.dto.request.UpdateHealthRecordRequest;
import com.careflow.patient.dto.response.HealthRecordResponse;
import com.careflow.patient.repository.HealthRecordFileRepository;
import com.careflow.patient.repository.HealthRecordRepository;
import com.careflow.patient.service.FileStorageService;
import com.careflow.patient.service.HealthRecordAccessService;
import com.careflow.patient.service.HealthRecordService;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.datatype.jsr310.JavaTimeModule;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.time.LocalDate;
import java.util.UUID;

import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.multipart;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class HealthRecordValidationTest {

    private final HealthRecordService healthRecordService = mock(HealthRecordService.class);
    private final HealthRecordAccessService accessService = mock(HealthRecordAccessService.class);
    private final ObjectMapper objectMapper = new ObjectMapper().registerModule(new JavaTimeModule());
    private MockMvc mvc;

    @BeforeEach
    void setUp() {
        HealthRecordController controller = new HealthRecordController(
                healthRecordService,
                mock(FileStorageService.class),
                mock(HealthRecordFileRepository.class),
                mock(HealthRecordRepository.class),
                accessService);
        mvc = MockMvcBuilders.standaloneSetup(controller)
                .setControllerAdvice(new GlobalExceptionHandler())
                .build();
    }

    @Test
    void createRejectsOutOfRangeHealthMetricsBeforeCallingService() throws Exception {
        CreateHealthRecordRequest invalid = new CreateHealthRecordRequest();
        invalid.setTitle("Khám định kỳ");
        invalid.setRecordDate(LocalDate.of(2026, 12, 10));
        invalid.setFacilityName("BV CareFlow");
        invalid.setHeightCm(new BigDecimal("350.0"));
        invalid.setWeightKg(new BigDecimal("0.2"));
        invalid.setPulse(500);
        invalid.setTemperature(new BigDecimal("49.5"));
        invalid.setRespiratoryRate(2);
        invalid.setBloodSugar(new BigDecimal("120.0"));
        invalid.setWaistCm(new BigDecimal("10.0"));

        MockMultipartFile part = new MockMultipartFile(
                "request",
                "request.json",
                MediaType.APPLICATION_JSON_VALUE,
                objectMapper.writeValueAsString(invalid).getBytes(StandardCharsets.UTF_8));

        mvc.perform(multipart("/api/patients/{patientId}/health-records", UUID.randomUUID()).file(part))
                .andExpect(status().isBadRequest());

        verifyNoInteractions(healthRecordService);
    }

    @Test
    void updateRejectsOutOfRangeHealthMetricsAndAcceptsValidBounds() throws Exception {
        UUID patientId = UUID.randomUUID();
        UUID recordId = UUID.randomUUID();

        UpdateHealthRecordRequest invalid = new UpdateHealthRecordRequest();
        invalid.setPulse(10);
        invalid.setTemperature(new BigDecimal("25.0"));

        mvc.perform(put("/api/patients/{patientId}/health-records/{id}", patientId, recordId)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(invalid)))
                .andExpect(status().isBadRequest());

        verifyNoInteractions(healthRecordService);

        UpdateHealthRecordRequest valid = new UpdateHealthRecordRequest();
        valid.setTitle("Khám tổng quát");
        valid.setHeightCm(new BigDecimal("168.5"));
        valid.setWeightKg(new BigDecimal("62.0"));
        valid.setWaistCm(new BigDecimal("78.0"));
        valid.setBloodSugar(new BigDecimal("5.4"));
        valid.setPulse(76);
        valid.setTemperature(new BigDecimal("36.8"));
        valid.setRespiratoryRate(16);
        valid.setBloodPressure("120/80");
        when(healthRecordService.update(eq(patientId), eq(recordId), any(), anyString()))
                .thenReturn(HealthRecordResponse.builder().id(recordId).patientId(patientId).build());

        mvc.perform(put("/api/patients/{patientId}/health-records/{id}", patientId, recordId)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(valid)))
                .andExpect(status().isOk());

        verify(healthRecordService).update(eq(patientId), eq(recordId), any(), anyString());
    }
}
