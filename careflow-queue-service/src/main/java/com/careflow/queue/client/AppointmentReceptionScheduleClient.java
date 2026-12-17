package com.careflow.queue.client;

import com.careflow.common.dto.ApiResponse;
import org.springframework.cloud.openfeign.FeignClient;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestParam;

import java.time.LocalDate;
import java.time.LocalTime;

@FeignClient(name = "appointment-service", contextId = "queueAppointmentReceptionSchedule",
        path = "/internal/queue-capacity/rooms")
public interface AppointmentReceptionScheduleClient {
    @GetMapping("/{roomId}/closing-time")
    ApiResponse<RoomClosingTime> closingTime(@PathVariable("roomId") String roomId,
                                             @RequestParam("date") LocalDate date);

    record RoomClosingTime(String roomId, LocalDate date, LocalTime closesAt) {
    }
}
