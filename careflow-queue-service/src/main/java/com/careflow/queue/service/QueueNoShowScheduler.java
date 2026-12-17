package com.careflow.queue.service;

import com.careflow.queue.client.AppointmentReceptionScheduleClient;
import com.careflow.queue.domain.QueueConfig;
import com.careflow.queue.repository.QueueConfigRepository;
import feign.FeignException;
import lombok.extern.slf4j.Slf4j;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Component;

import java.time.LocalDate;
import java.time.LocalTime;
import java.time.ZoneId;

@Component
@Slf4j
public class QueueNoShowScheduler {
    private static final ZoneId HOSPITAL_ZONE = ZoneId.of("Asia/Ho_Chi_Minh");

    private final QueueConfigRepository configs;
    private final AppointmentReceptionScheduleClient schedules;
    private final QueueNoShowService noShows;

    public QueueNoShowScheduler(QueueConfigRepository configs,
                                AppointmentReceptionScheduleClient schedules,
                                QueueNoShowService noShows) {
        this.configs = configs;
        this.schedules = schedules;
        this.noShows = noShows;
    }

    @Scheduled(fixedDelayString = "${queue.no-show-poll-ms:60000}")
    public void closeExpiredAppointments() {
        LocalDate today = LocalDate.now(HOSPITAL_ZONE);
        LocalTime now = LocalTime.now(HOSPITAL_ZONE);
        for (QueueConfig config : configs.findAllByRoomCodeIsNotNullOrderByRoomCodeAsc()) {
            try {
                var response = schedules.closingTime(config.getRoomCode(), today);
                var data = response == null ? null : response.getData();
                LocalTime closesAt = data == null ? null : data.closesAt();
                if (closesAt == null || now.isBefore(closesAt)) continue;

                int count = noShows.markWaitingAppointmentsNoShow(config.getId(), today);
                if (count > 0) {
                    log.info("Marked {} unchecked appointment(s) as NO_SHOW for room {} on {}",
                            count, config.getRoomCode(), today);
                }
            } catch (FeignException exception) {
                log.warn("Could not read reception closing time for room {} on {}: {}",
                        config.getRoomCode(), today, exception.getMessage());
            } catch (RuntimeException exception) {
                log.error("Could not finalize no-show appointments for room {} on {}",
                        config.getRoomCode(), today, exception);
            }
        }
    }
}
