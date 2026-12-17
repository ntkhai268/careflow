package com.careflow.appointment.config;

import com.careflow.appointment.repository.AppointmentRepository;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.jdbc.core.JdbcTemplate;

import java.util.Map;
import java.util.UUID;
import java.util.stream.Collectors;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class AppointmentDataInitializerTest {
    @Test
    void demoAppointmentStatusesMatchActiveAndUnarrivedQueueFixtures() {
        var appointments = mock(AppointmentRepository.class);
        var jdbc = mock(JdbcTemplate.class);
        when(appointments.count()).thenReturn(0L);

        new DataInitializer(appointments, jdbc).run();

        var parameters = ArgumentCaptor.forClass(Object[].class);
        verify(jdbc, times(6)).update(anyString(), parameters.capture());
        Map<UUID, String> statusByAppointment = parameters.getAllValues().stream()
                .collect(Collectors.toMap(args -> (UUID) args[0], args -> (String) args[12]));

        assertThat(statusByAppointment.get(UUID.fromString("a0000001-0000-0000-0000-000000000001")))
                .isEqualTo("IN_PROGRESS");
        assertThat(statusByAppointment.get(UUID.fromString("a0000001-0000-0000-0000-000000000002")))
                .isEqualTo("CONFIRMED");
    }
}
