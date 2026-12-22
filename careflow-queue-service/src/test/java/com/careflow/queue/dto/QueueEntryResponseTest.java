package com.careflow.queue.dto;

import com.careflow.queue.domain.QueueEntry;
import com.careflow.queue.domain.QueueType;
import org.junit.jupiter.api.Test;

import java.time.Instant;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.*;

class QueueEntryResponseTest {
    @Test
    void consultationWaitingBeforeScheduledTimeIsCallable() {
        var entry = mock(QueueEntry.class);
        when(entry.getQueueType()).thenReturn(QueueType.CONSULTATION);
        when(entry.isWaitingForCall()).thenReturn(true);
        when(entry.getScheduledStartAt()).thenReturn(Instant.now().plusSeconds(3600));

        var response = QueueEntryResponse.fromServicePoint(entry, null, null);
        assertThat(response.callEligible()).isTrue();
        assertThat(response.callEligibilityReason()).isNull();
    }

    @Test
    void nonConsultationRetainsScheduledTimeGate() {
        var entry = mock(QueueEntry.class);
        when(entry.getQueueType()).thenReturn(QueueType.LAB_EXECUTION);
        when(entry.isWaitingForCall()).thenReturn(true);
        when(entry.getScheduledStartAt()).thenReturn(Instant.now().plusSeconds(3600));

        var response = QueueEntryResponse.fromServicePoint(entry, null, null);
        assertThat(response.callEligible()).isFalse();
        assertThat(response.callEligibilityReason()).isEqualTo("NOT_YET_DUE");
    }

    @Test
    void consultationNotWaitingIsNotCallable() {
        var entry = mock(QueueEntry.class);
        when(entry.getQueueType()).thenReturn(QueueType.CONSULTATION);
        when(entry.isWaitingForCall()).thenReturn(false);

        var response = QueueEntryResponse.fromServicePoint(entry, null, null);
        assertThat(response.callEligible()).isFalse();
        assertThat(response.callEligibilityReason()).isNull();
    }
}
