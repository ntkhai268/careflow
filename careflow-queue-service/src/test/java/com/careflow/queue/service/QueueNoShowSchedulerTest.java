package com.careflow.queue.service;

import com.careflow.queue.domain.QueueConfig;
import com.careflow.queue.repository.QueueConfigRepository;
import org.junit.jupiter.api.Test;

import java.time.LocalDate;
import java.time.ZoneId;
import java.util.List;
import java.util.UUID;

import static org.mockito.Mockito.*;

class QueueNoShowSchedulerTest {
    @Test void onlyClosesAppointmentsFromPreviousDay() {
        var configs = mock(QueueConfigRepository.class);
        var noShows = mock(QueueNoShowService.class);
        var config = new QueueConfig();
        config.setId(UUID.randomUUID());
        config.setRoomCode("ROOM-01");
        when(configs.findAllByRoomCodeIsNotNullOrderByRoomCodeAsc()).thenReturn(List.of(config));

        new QueueNoShowScheduler(configs, noShows).closeExpiredAppointments();

        verify(noShows).markWaitingAppointmentsNoShow(config.getId(),
                LocalDate.now(ZoneId.of("Asia/Ho_Chi_Minh")).minusDays(1));
    }
}
