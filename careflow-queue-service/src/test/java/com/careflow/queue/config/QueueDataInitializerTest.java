package com.careflow.queue.config;

import com.careflow.queue.domain.QueueClass;
import com.careflow.queue.domain.QueueConfig;
import com.careflow.queue.domain.QueueEntry;
import com.careflow.queue.domain.PriorityLevel;
import com.careflow.queue.domain.QueueStatus;
import com.careflow.queue.domain.SchedulingLane;
import com.careflow.queue.repository.IdempotencyRecordRepository;
import com.careflow.queue.repository.QueueConfigRepository;
import com.careflow.queue.repository.QueueEntryRepository;
import com.careflow.queue.service.HospitalCheckInConfigService;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.core.env.Environment;

import java.util.Optional;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.*;

class QueueDataInitializerTest {
    @Test
    void seededAppointmentQueueMatchesPatientOnAppointmentFixture() {
        var configs = mock(QueueConfigRepository.class);
        var entries = mock(QueueEntryRepository.class);
        var idempotency = mock(IdempotencyRecordRepository.class);
        var hospital = mock(HospitalCheckInConfigService.class);
        var environment = mock(Environment.class);
        var config = new QueueConfig();
        config.setId(UUID.randomUUID());
        when(configs.findByRoomCodeAndActiveTrue("ROOM-01")).thenReturn(Optional.of(config));
        when(environment.getActiveProfiles()).thenReturn(new String[]{"demo"});
        when(entries.save(any(QueueEntry.class))).thenAnswer(invocation -> invocation.getArgument(0));

        new QueueDataInitializer(configs, entries, idempotency, null, hospital, environment).run();

        var captured = ArgumentCaptor.forClass(QueueEntry.class);
        verify(entries, atLeastOnce()).save(captured.capture());
        var entry = captured.getAllValues().stream()
                .filter(item -> "NOI-003".equals(item.getQueueNumber()))
                .findFirst().orElseThrow();
        assertThat(entry.getAppointmentId()).isEqualTo(UUID.fromString("a0000001-0000-0000-0000-000000000003"));
        assertThat(entry.getPatientId()).isEqualTo(UUID.fromString("f0000001-0000-0000-0000-000000000003"));
        assertThat(entry.getUserId()).isEqualTo(UUID.fromString("00000001-0000-0000-0000-000000000003"));

        var activeConsultation = captured.getAllValues().stream()
                .filter(item -> "NOI-001".equals(item.getQueueNumber()))
                .findFirst().orElseThrow();
        assertThat(activeConsultation.getStatus()).isEqualTo(QueueStatus.IN_PROGRESS);
        assertThat(activeConsultation.getCheckedInAt()).isNotNull();
        assertThat(activeConsultation.getStartedAt()).isNotNull();
        assertThat(activeConsultation.getPriorityLevel()).isEqualTo(PriorityLevel.APPOINTMENT);
        assertThat(activeConsultation.getQueueClass()).isEqualTo(QueueClass.NORMAL);
        assertThat(activeConsultation.getSchedulingLane()).isEqualTo(SchedulingLane.NORMAL);
        assertThat(activeConsultation.getPriorityReasonCode()).isNull();

        var qrCheckInCandidate = captured.getAllValues().stream()
                .filter(item -> "NOI-002".equals(item.getQueueNumber()))
                .findFirst().orElseThrow();
        assertThat(qrCheckInCandidate.getAppointmentId()).isEqualTo(UUID.fromString("a0000001-0000-0000-0000-000000000002"));
        assertThat(qrCheckInCandidate.getStatus()).isEqualTo(QueueStatus.WAITING);
        assertThat(qrCheckInCandidate.getCheckedInAt()).isNull();
        assertThat(qrCheckInCandidate.getPriorityLevel()).isEqualTo(PriorityLevel.APPOINTMENT);
        assertThat(qrCheckInCandidate.getQueueClass()).isEqualTo(QueueClass.NORMAL);
        assertThat(qrCheckInCandidate.getSchedulingLane()).isEqualTo(SchedulingLane.NORMAL);
        assertThat(qrCheckInCandidate.getPriorityReasonCode()).isNull();

    }
}
