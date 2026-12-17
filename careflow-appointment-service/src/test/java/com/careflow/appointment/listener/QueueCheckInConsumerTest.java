package com.careflow.appointment.listener;

import com.careflow.appointment.model.Appointment;
import com.careflow.appointment.model.AppointmentStatus;
import com.careflow.appointment.repository.AppointmentRepository;
import com.careflow.common.event.EventEnvelope;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;

import java.time.Instant;
import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.*;

class QueueCheckInConsumerTest {
    @Test void duplicatesAndLateEventsCannotReopenAnAppointment() {
        var repo = mock(AppointmentRepository.class);
        var listener = new QueueCheckInConsumer(repo);
        UUID id = UUID.randomUUID(), patient = UUID.randomUUID();
        var booking = Appointment.builder().patientId(patient).roomId("ROOM-01")
                .status(AppointmentStatus.CONFIRMED).build();
        when(repo.findByIdForUpdate(id)).thenReturn(Optional.of(booking));
        var payload = new ObjectMapper().createObjectNode().put("appointmentId", id.toString())
                .put("patientId", patient.toString()).put("roomId", "ROOM-01");
        var event = new EventEnvelope(UUID.randomUUID(), "PatientCheckedIn", 1, UUID.randomUUID(),
                1, Instant.now(), "queue-service", "test", payload);
        listener.consume(event);
        listener.consume(event);
        assertThat(booking.getStatus()).isEqualTo(AppointmentStatus.CHECKED_IN);
        for (var status : AppointmentStatus.values()) {
            if (status == AppointmentStatus.CONFIRMED) continue;
            booking.setStatus(status);
            listener.consume(event);
            assertThat(booking.getStatus()).isEqualTo(status);
        }
        verify(repo, times(1)).save(booking);
    }
}
