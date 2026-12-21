package com.careflow.queue.service;

import com.careflow.queue.domain.QueueConfig;
import com.careflow.queue.repository.QueueConfigRepository;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import java.time.LocalDate;
import java.time.ZoneId;

@Component
@Slf4j
public class QueueNoShowScheduler {
    private static final ZoneId HOSPITAL_ZONE = ZoneId.of("Asia/Ho_Chi_Minh");

    private final QueueConfigRepository configs;
    private final QueueNoShowService noShows;

    public QueueNoShowScheduler(QueueConfigRepository configs,
                                QueueNoShowService noShows) {
        this.configs = configs;
        this.noShows = noShows;
    }

    @Scheduled(cron = "${queue.no-show-cron:0 * 0 * * *}", zone = "Asia/Ho_Chi_Minh")
    public void closeExpiredAppointments() {
        LocalDate previousDay = LocalDate.now(HOSPITAL_ZONE).minusDays(1);
        for (QueueConfig config : configs.findAllByRoomCodeIsNotNullOrderByRoomCodeAsc()) {
            try {
                int count = noShows.markWaitingAppointmentsNoShow(config.getId(), previousDay);
                if (count > 0) {
                    log.info("Marked {} unchecked appointment(s) as NO_SHOW for room {} on {}",
                            count, config.getRoomCode(), previousDay);
                }
            } catch (RuntimeException exception) {
                log.error("Could not finalize no-show appointments for room {} on {}",
                        config.getRoomCode(), previousDay, exception);
            }
        }
    }
}
