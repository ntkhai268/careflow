package com.careflow.consultation.service;

import com.careflow.common.constants.AppConstants;
import com.careflow.common.exception.GlobalExceptionHandler;
import com.careflow.consultation.client.AppointmentClient;
import com.careflow.consultation.client.ConsultationLabClient;
import com.careflow.consultation.client.ConsultationQueueClient;
import com.careflow.consultation.client.DirectoryClient;
import com.careflow.consultation.controller.ConsultationController;
import com.careflow.consultation.dto.request.UpdateConsultationRequest;
import com.careflow.consultation.handover.DoctorWorkloadLock;
import com.careflow.consultation.mapper.ConsultationMapper;
import com.careflow.consultation.repository.ConsultationRepository;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.math.BigDecimal;
import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalTime;
import java.time.ZoneId;
import java.util.List;
import java.util.TimeZone;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.put;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class ConsultationVitalsAndZoneTest {

    private final ObjectMapper objectMapper = new ObjectMapper();

    @Test
    void updateClinicalDataRejectsPhysiologicallyImpossibleVitalsWithBadRequest() throws Exception {
        ConsultationService consultationService = mock(ConsultationService.class);
        MockMvc mvc = MockMvcBuilders.standaloneSetup(new ConsultationController(consultationService))
                .setControllerAdvice(new GlobalExceptionHandler())
                .build();

        UpdateConsultationRequest invalid = UpdateConsultationRequest.builder()
                .temperature(new BigDecimal("55.0"))
                .heartRate(10)
                .spo2(120)
                .height(new BigDecimal("15.0"))
                .weight(new BigDecimal("500.0"))
                .build();

        mvc.perform(put("/api/consultations/{id}/clinical-data", UUID.randomUUID())
                        .header(AppConstants.HEADER_USER_ID, UUID.randomUUID().toString())
                        .header(AppConstants.HEADER_USER_ROLE, AppConstants.ROLE_DOCTOR)
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(objectMapper.writeValueAsString(invalid)))
                .andExpect(status().isBadRequest());

        verifyNoInteractions(consultationService);
    }

    @Test
    void getTodayConsultationsUsesHoChiMinhTimezoneEvenWhenJvmRunsInUtc() {
        ConsultationRepository repository = mock(ConsultationRepository.class);
        ConsultationService service = new ConsultationService(
                repository,
                new ConsultationMapper(),
                mock(RabbitTemplate.class),
                mock(AppointmentClient.class),
                mock(ConsultationQueueClient.class),
                mock(DirectoryClient.class),
                mock(DoctorWorkloadLock.class),
                mock(ConsultationLabClient.class));
        UUID doctorId = UUID.randomUUID();
        when(repository.findCurrentByDoctorAndDate(eq(doctorId), any(), any())).thenReturn(List.of());

        ZoneId clinicZone = ZoneId.of("Asia/Ho_Chi_Minh");
        TimeZone previous = TimeZone.getDefault();
        try {
            TimeZone.setDefault(TimeZone.getTimeZone("UTC"));
            service.getTodayConsultationsByDoctor(doctorId, doctorId, AppConstants.ROLE_DOCTOR);
        } finally {
            TimeZone.setDefault(previous);
        }

        ArgumentCaptor<Instant> startCaptor = ArgumentCaptor.forClass(Instant.class);
        ArgumentCaptor<Instant> endCaptor = ArgumentCaptor.forClass(Instant.class);
        verify(repository).findCurrentByDoctorAndDate(eq(doctorId), startCaptor.capture(), endCaptor.capture());

        LocalDate clinicToday = LocalDate.now(clinicZone);
        assertThat(startCaptor.getValue()).isEqualTo(clinicToday.atStartOfDay(clinicZone).toInstant());
        assertThat(endCaptor.getValue()).isEqualTo(clinicToday.atTime(LocalTime.MAX).atZone(clinicZone).toInstant());
    }
}
