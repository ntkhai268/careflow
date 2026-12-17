package com.careflow.appointment.listener;

import com.careflow.appointment.config.RabbitMQConfig;
import com.careflow.appointment.model.AppointmentStatus;
import com.careflow.appointment.repository.AppointmentRepository;
import com.careflow.common.event.EventEnvelope;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.util.UUID;

@Component
public class QueueCheckInConsumer {
    private final AppointmentRepository appointments;

    public QueueCheckInConsumer(AppointmentRepository appointments) {
        this.appointments = appointments;
    }

    @RabbitListener(queues = RabbitMQConfig.QUEUE_CHECK_IN)
    @Transactional
    public void consume(EventEnvelope event) {
        if (!"queue-service".equals(event.producer()) || !"PatientCheckedIn".equals(event.eventType())
                || event.payload() == null || !event.payload().hasNonNull("appointmentId")) return;
        var data = event.payload();
        var booking = appointments.findByIdForUpdate(UUID.fromString(data.get("appointmentId").asText())).orElse(null);
        if (booking == null || booking.getStatus() != AppointmentStatus.CONFIRMED) return;
        if (!booking.getPatientId().toString().equals(data.path("patientId").asText())
                || !data.path("roomId").asText().equals(booking.getRoomId())) {
            throw new IllegalArgumentException("Thông tin tiếp nhận không khớp lịch hẹn.");
        }
        booking.applyStatusUpdate(AppointmentStatus.CHECKED_IN, null);
        appointments.save(booking);
    }
}
