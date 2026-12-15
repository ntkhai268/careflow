package com.careflow.appointment.listener;

import com.careflow.appointment.config.RabbitMQConfig;
import com.careflow.appointment.dto.response.AppointmentResponse;
import com.careflow.appointment.service.AppointmentService;
import com.careflow.common.constants.AppConstants;
import com.careflow.common.exception.BusinessException;
import com.careflow.common.exception.ResourceNotFoundException;
import org.junit.jupiter.api.Test;

import java.util.Map;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

class ConsultationCompletedConsumerTest {

    @Test
    void bindingUsesRealConsultationExchangeAndRoutingKey() {
        assertThat(RabbitMQConfig.EXCHANGE_CONSULTATION).isEqualTo(AppConstants.EXCHANGE_CONSULTATION);
        assertThat(RabbitMQConfig.ROUTING_KEY_CONSULTATION_COMPLETED).isEqualTo(AppConstants.RK_CONSULTATION_COMPLETED);
    }

    @Test
    void handlesValidCompletedEventAndAcknowledgesNonRetryableDomainErrors() {
        AppointmentService appointmentService = mock(AppointmentService.class);
        ConsultationCompletedConsumer consumer = new ConsultationCompletedConsumer(appointmentService);

        UUID appointmentId = UUID.randomUUID();
        when(appointmentService.updateAppointmentStatus(eq(appointmentId), any()))
                .thenReturn(new AppointmentResponse());

        consumer.handleConsultationCompleted(Map.of("id", UUID.randomUUID().toString(), "appointmentId", appointmentId.toString()));
        verify(appointmentService).updateAppointmentStatus(eq(appointmentId), any());

        // Non-retryable 404 / 400 should be acknowledged without throwing
        UUID missingId = UUID.randomUUID();
        when(appointmentService.updateAppointmentStatus(eq(missingId), any()))
                .thenThrow(new ResourceNotFoundException("Appointment", "id", missingId));
        consumer.handleConsultationCompleted(Map.of("appointmentId", missingId.toString()));

        UUID cancelledId = UUID.randomUUID();
        when(appointmentService.updateAppointmentStatus(eq(cancelledId), any()))
                .thenThrow(new BusinessException(400, "Invalid state"));
        consumer.handleConsultationCompleted(Map.of("appointmentId", cancelledId.toString()));

        // Walk-in without appointmentId skips cleanly
        AppointmentService cleanMock = mock(AppointmentService.class);
        new ConsultationCompletedConsumer(cleanMock).handleConsultationCompleted(Map.of("id", UUID.randomUUID().toString()));
        verifyNoInteractions(cleanMock);
    }

    @Test
    void rethrowsTransientErrorsForBoundedRabbitMqRetry() {
        AppointmentService appointmentService = mock(AppointmentService.class);
        ConsultationCompletedConsumer consumer = new ConsultationCompletedConsumer(appointmentService);

        UUID appointmentId = UUID.randomUUID();
        when(appointmentService.updateAppointmentStatus(eq(appointmentId), any()))
                .thenThrow(new BusinessException(503, "Consultation service unavailable"));

        assertThatThrownBy(() -> consumer.handleConsultationCompleted(Map.of("appointmentId", appointmentId.toString())))
                .isInstanceOf(BusinessException.class)
                .extracting("status").isEqualTo(503);
    }
}
