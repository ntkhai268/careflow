package com.careflow.queue.service;

import com.careflow.common.constants.AppConstants;
import com.careflow.queue.domain.QueueConfig;
import com.careflow.queue.domain.QueueEntry;
import com.careflow.queue.domain.QueueStatus;
import com.careflow.queue.domain.QueueType;
import com.careflow.queue.repository.QueueConfigRepository;
import com.careflow.queue.repository.QueueEntryRepository;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.Instant;
import java.time.LocalDate;
import java.util.Map;
import java.util.UUID;

@Service
public class QueueNoShowService {
    private final QueueConfigRepository configs;
    private final QueueEntryRepository entries;
    private final QueueEventService events;

    public QueueNoShowService(QueueConfigRepository configs,
                              QueueEntryRepository entries,
                              QueueEventService events) {
        this.configs = configs;
        this.entries = entries;
        this.events = events;
    }

    @Transactional
    public int markWaitingAppointmentsNoShow(UUID queueConfigId, LocalDate date) {
        QueueConfig config = configs.findByIdForUpdate(queueConfigId).orElse(null);
        if (config == null || config.getRoomCode() == null) return 0;

        Instant now = Instant.now();
        var candidates = entries.findByQueueConfigIdAndQueueDateAndQueueTypeAndStatusAndAppointmentIdIsNotNullOrderBySequenceNumberAsc(
                queueConfigId, date, QueueType.CONSULTATION, QueueStatus.WAITING);
        for (QueueEntry entry : candidates) {
            entry.markNoShow(now);
            entries.saveAndFlush(entry);
            events.append(entry, config, "QueueEntryNoShow", AppConstants.RK_QUEUE_NO_SHOW, null, Map.of(
                    "appointmentId", entry.getAppointmentId().toString(),
                    "queueDate", date.toString(),
                    "reason", "RECEPTION_CLOSED_NOT_CHECKED_IN"));
        }
        return candidates.size();
    }
}
