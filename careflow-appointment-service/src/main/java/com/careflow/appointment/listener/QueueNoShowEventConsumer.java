package com.careflow.appointment.listener;

import com.careflow.appointment.model.Appointment;
import com.careflow.appointment.model.AppointmentStatus;
import com.careflow.appointment.repository.AppointmentRepository;
import com.careflow.appointment.config.RabbitMQConfig;
import com.careflow.appointment.service.AppointmentEventService;
import com.careflow.common.event.EventEnvelope;
import lombok.extern.slf4j.Slf4j;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.util.UUID;

@Component
@Slf4j
public class QueueNoShowEventConsumer {
    private final AppointmentRepository appointments;
    private final AppointmentEventService events;

    public QueueNoShowEventConsumer(AppointmentRepository appointments, AppointmentEventService events) {
        this.appointments = appointments;
        this.events = events;
    }

    @RabbitListener(queues = RabbitMQConfig.QUEUE_APPOINTMENT_NO_SHOW)
    @Transactional
    public void consume(EventEnvelope envelope) {
        if (envelope == null || !"QueueEntryNoShow".equals(envelope.eventType())
                || envelope.payload() == null || !envelope.payload().hasNonNull("appointmentId")) {
            throw new IllegalArgumentException("Sự kiện NO_SHOW không hợp lệ");
        }
        UUID appointmentId = UUID.fromString(envelope.payload().get("appointmentId").asText());
        Appointment appointment = appointments.findByIdForUpdate(appointmentId).orElse(null);
        if (appointment == null) {
            log.warn("Ignoring NO_SHOW event for missing appointment {}", appointmentId);
            return;
        }
        if (appointment.getStatus() == AppointmentStatus.NO_SHOW) return;
        if (appointment.getStatus() != AppointmentStatus.CONFIRMED) {
            log.info("Ignoring NO_SHOW for appointment {} with status {}",
                    appointmentId, appointment.getStatus());
            return;
        }

        appointment.applyStatusUpdate(AppointmentStatus.NO_SHOW, null);
        Appointment updated = appointments.save(appointment);
        UUID queueEntryId = envelope.payload().hasNonNull("entryId")
                ? UUID.fromString(envelope.payload().get("entryId").asText())
                : null;
        String queueNumber = envelope.payload().hasNonNull("queueNumber")
                ? envelope.payload().get("queueNumber").asText()
                : null;
        events.noShow(updated, queueEntryId, queueNumber, envelope.correlationId());
    }
}
