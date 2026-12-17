package com.careflow.appointment.controller;

import com.careflow.appointment.service.RoomScheduleService;
import com.careflow.common.dto.ApiResponse;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.time.LocalDate;
import java.time.LocalTime;

@RestController
@RequestMapping("/internal/queue-capacity/rooms")
public class QueueReceptionScheduleController {
    private final RoomScheduleService schedules;

    public QueueReceptionScheduleController(RoomScheduleService schedules) {
        this.schedules = schedules;
    }

    @GetMapping("/{roomId}/closing-time")
    public ApiResponse<RoomClosingTimeResponse> closingTime(
            @PathVariable String roomId,
            @RequestParam LocalDate date) {
        LocalTime closesAt = schedules.closingTime(roomId, date);
        return ApiResponse.success("Đã tải giờ kết thúc tiếp nhận", new RoomClosingTimeResponse(
                roomId, date, closesAt));
    }

    public record RoomClosingTimeResponse(String roomId, LocalDate date, LocalTime closesAt) {
    }
}
