package com.careflow.appointment.listener;

import com.careflow.appointment.config.RabbitMQConfig;
import com.careflow.appointment.dto.request.UpdateAppointmentStatusRequest;
import com.careflow.appointment.service.AppointmentService;
import com.careflow.common.exception.BusinessException;
import com.careflow.common.exception.ResourceNotFoundException;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.stereotype.Component;

import java.util.Map;
import java.util.UUID;

@Component
@RequiredArgsConstructor
@Slf4j
public class ConsultationCompletedConsumer {

    private final AppointmentService appointmentService;

    @RabbitListener(queues = RabbitMQConfig.QUEUE_CONSULTATION_COMPLETED)
    public void handleConsultationCompleted(Map<String, Object> event) {
        if (event == null) {
            log.warn("Received null consultation.completed event, skipping");
            return;
        }
        Object appointmentIdObj = event.get("appointmentId");
        if (appointmentIdObj == null || appointmentIdObj.toString().isBlank()) {
            log.debug("Event consultation.completed has no appointmentId (walk-in visit), skipping");
            return;
        }

        UUID appointmentId;
        try {
            appointmentId = UUID.fromString(appointmentIdObj.toString());
        } catch (IllegalArgumentException e) {
            log.warn("Invalid appointmentId in consultation.completed event: {}", appointmentIdObj);
            return;
        }

        UpdateAppointmentStatusRequest updateRequest = new UpdateAppointmentStatusRequest();
        updateRequest.setStatus("COMPLETED");
        updateRequest.setNotes("Hoàn thành khám bệnh theo phiên khám " + event.get("id"));

        try {
            appointmentService.updateAppointmentStatus(appointmentId, updateRequest);
            log.info("Synchronized appointment {} to COMPLETED from consultation event", appointmentId);
        } catch (ResourceNotFoundException e) {
            log.warn("Appointment {} not found when processing consultation.completed event, acknowledging", appointmentId);
        } catch (BusinessException e) {
            if (e.getStatus() < 500) {
                log.warn("Non-retryable transition for appointment {} ({}): {}",
                        appointmentId, e.getStatus(), e.getMessage());
                return;
            }
            throw e;
        }
    }
}
