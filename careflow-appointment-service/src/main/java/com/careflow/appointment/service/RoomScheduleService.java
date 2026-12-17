package com.careflow.appointment.service;

import com.careflow.appointment.client.DirectoryClient;
import com.careflow.common.exception.BusinessException;
import com.fasterxml.jackson.databind.ObjectMapper;
import feign.FeignException;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.sql.Date;
import java.time.Duration;
import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalTime;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.time.format.DateTimeParseException;
import java.util.ArrayList;
import java.util.Collection;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.UUID;

@Service
public class RoomScheduleService {

    public static final ZoneId ZONE = ZoneId.of("Asia/Ho_Chi_Minh");
    private static final DateTimeFormatter HOUR_MINUTE_FORMAT = DateTimeFormatter.ofPattern("HH:mm");

    private final JdbcTemplate jdbc;
    private final ObjectMapper json;
    private final DirectoryClient directory;
    private final int defaultCapacity;

    public RoomScheduleService(JdbcTemplate jdbc,
                               ObjectMapper json,
                               DirectoryClient directory,
                               @Value("${appointment.max-appointments-per-slot:5}") int defaultCapacity) {
        this.jdbc = jdbc;
        this.json = json;
        this.directory = directory;
        this.defaultCapacity = Math.max(1, defaultCapacity);
    }

    public record Window(String start, String end, int slotMinutes, int capacity, Integer onlineCapacity) {
        public Window(String start, String end, int slotMinutes, int capacity) {
            this(start, end, slotMinutes, capacity, capacity);
        }
    }

    public record ExceptionDay(LocalDate date, boolean closed, List<Window> windows) {
    }

    public record Definition(
            LocalDate effectiveFrom,
            String timeZone,
            List<Integer> weekdays,
            List<Window> windows,
            List<ExceptionDay> exceptions) {
    }

    public record Update(long expectedVersion, Definition definition) {
    }

    public record Revision(long version, LocalDate effectiveFrom, Instant createdAt) {
    }

    public record View(String roomId, long version, Definition definition, List<Revision> history) {
    }

    public record Slot(String timeSlot, int capacity, int onlineCapacity) {
        public Slot(String timeSlot, int capacity) {
            this(timeSlot, capacity, capacity);
        }
    }

    public static Definition defaults(int capacity) {
        return new Definition(
                LocalDate.of(1900, 1, 1),
                ZONE.getId(),
                List.of(1, 2, 3, 4, 5, 6, 7),
                List.of(
                        new Window("07:30", "11:30", 30, capacity),
                        new Window("13:30", "16:30", 30, capacity)),
                List.of());
    }

    @Transactional(readOnly = true)
    public View get(String roomId) {
        requireRoom(roomId);
        var rows = jdbc.queryForList(
                "SELECT version, definition::text FROM appointment_room_schedules WHERE room_id = ?",
                roomId);
        if (rows.isEmpty()) {
            return new View(roomId, 0, defaults(defaultCapacity), List.of());
        }
        var history = jdbc.query(
                """
                SELECT version, effective_from, created_at
                FROM appointment_schedule_revisions
                WHERE room_id = ?
                ORDER BY version DESC
                LIMIT 20
                """,
                (rs, n) -> new Revision(
                        rs.getLong(1),
                        rs.getDate(2).toLocalDate(),
                        rs.getTimestamp(3).toInstant()),
                roomId);

        long currentVersion = ((Number) rows.getFirst().get("version")).longValue();
        Definition currentDefinition = decode((String) rows.getFirst().get("definition"));
        return new View(roomId, currentVersion, currentDefinition, history);
    }

    @Transactional
    public View save(String roomId, Update request, UUID actor) {
        if (actor == null) {
            throw new BusinessException(401, "Thiếu người quản trị.");
        }
        requireRoom(roomId);
        if (request == null || request.expectedVersion() < 0) {
            throw new BusinessException(400, "Phiên bản lịch không hợp lệ.");
        }

        Definition definition = validate(request.definition());
        if (definition.effectiveFrom().isBefore(LocalDate.now(ZONE))) {
            throw new BusinessException(400, "Ngày hiệu lực phải từ hôm nay.");
        }

        lockRooms(List.of(roomId));
        Long current = jdbc.queryForObject(
                "SELECT coalesce((SELECT version FROM appointment_room_schedules WHERE room_id = ?), 0)",
                Long.class,
                roomId);
        if (current == null || current != request.expectedVersion()) {
            throw new BusinessException(409, "Lịch đã được thay đổi. Hãy tải lại trước khi lưu.");
        }

        // The booking transaction acquires the same room lock before reserving any slot.
        verifyExistingBookingsRemainCovered(roomId, definition);

        long next = current + 1;
        String document = encode(definition);
        jdbc.update("""
                INSERT INTO appointment_room_schedules(room_id, version, effective_from, definition, updated_by)
                VALUES (?, ?, ?, ?::jsonb, ?)
                ON CONFLICT(room_id) DO UPDATE
                    SET version = EXCLUDED.version,
                        effective_from = EXCLUDED.effective_from,
                        definition = EXCLUDED.definition,
                        updated_by = EXCLUDED.updated_by,
                        updated_at = CURRENT_TIMESTAMP
                """, roomId, next, definition.effectiveFrom(), document, actor);
        jdbc.update("""
                INSERT INTO appointment_schedule_revisions(room_id, version, effective_from, definition, created_by)
                VALUES (?, ?, ?, ?::jsonb, ?)
                """, roomId, next, definition.effectiveFrom(), document, actor);
        return get(roomId);
    }

    public void lockRooms(Collection<String> rooms) {
        rooms.stream()
                .distinct()
                .sorted()
                .forEach(room -> jdbc.queryForList(
                        "SELECT pg_advisory_xact_lock(hashtextextended(?, 0))",
                        "appointment-schedule:" + room));
    }

    public List<Slot> slots(String roomId, LocalDate date) {
        var documents = jdbc.queryForList(
                """
                SELECT definition::text
                FROM appointment_schedule_revisions
                WHERE room_id = ? AND effective_from <= ?
                ORDER BY version DESC
                LIMIT 1
                """,
                roomId, date);
        Definition definition = documents.isEmpty()
                ? defaults(defaultCapacity)
                : decode((String) documents.getFirst().get("definition"));
        return slots(definition, date);
    }

    public LocalTime closingTime(String roomId, LocalDate date) {
        return slots(roomId, date).stream()
                .map(Slot::timeSlot)
                .map(timeSlot -> LocalTime.parse(timeSlot.substring(timeSlot.indexOf('-') + 1)))
                .max(Comparator.naturalOrder())
                .orElse(null);
    }

    public static List<Slot> slots(Definition definition, LocalDate date) {
        ExceptionDay exception = definition.exceptions().stream()
                .filter(e -> e.date().equals(date))
                .findFirst()
                .orElse(null);
        if (exception != null && exception.closed()) {
            return List.of();
        }
        if (exception == null && !definition.weekdays().contains(date.getDayOfWeek().getValue())) {
            return List.of();
        }

        List<Window> windows = (exception != null && exception.windows() != null && !exception.windows().isEmpty())
                ? exception.windows()
                : definition.windows();

        var result = new ArrayList<Slot>();
        for (Window window : windows) {
            LocalTime end = LocalTime.parse(window.end());
            for (LocalTime start = LocalTime.parse(window.start()); start.isBefore(end); ) {
                LocalTime next = start.plusMinutes(window.slotMinutes());
                String timeSlot = start.format(HOUR_MINUTE_FORMAT) + "-" + next.format(HOUR_MINUTE_FORMAT);
                result.add(new Slot(timeSlot, window.capacity(), effectiveOnlineCapacity(window)));
                start = next;
            }
        }
        return result.stream()
                .sorted(Comparator.comparing(Slot::timeSlot))
                .toList();
    }

    public static Definition validate(Definition definition) {
        if (definition == null
                || definition.effectiveFrom() == null
                || !ZONE.getId().equals(definition.timeZone())
                || definition.weekdays() == null
                || definition.weekdays().size() > 7
                || new HashSet<>(definition.weekdays()).size() != definition.weekdays().size()
                || definition.weekdays().stream().anyMatch(day -> day == null || day < 1 || day > 7)) {
            throw new BusinessException(400, "Ngày làm việc hoặc múi giờ không hợp lệ.");
        }

        List<Window> windows = normalizeWindows(definition.windows());
        validateWindows(windows);
        List<ExceptionDay> exceptions = definition.exceptions() == null ? List.of()
                : definition.exceptions().stream()
                        .map(exception -> exception == null ? null : new ExceptionDay(exception.date(),
                                exception.closed(), normalizeWindows(exception.windows())))
                        .toList();
        if (exceptions.size() > 366) {
            throw new BusinessException(400, "Tối đa366 ngày ngoại lệ.");
        }

        var dates = new HashSet<LocalDate>();
        for (ExceptionDay exception : exceptions) {
            if (exception == null
                    || exception.date() == null
                    || exception.date().isBefore(definition.effectiveFrom())
                    || !dates.add(exception.date())) {
                throw new BusinessException(400, "Ngày ngoại lệ bị trùng hoặc nằm trước hiệu lực.");
            }
            if (exception.closed() && exception.windows() != null && !exception.windows().isEmpty()) {
                throw new BusinessException(400, "Ngày nghỉ không được có khung khám.");
            }
            if (exception.windows() != null && !exception.windows().isEmpty()) {
                validateWindows(exception.windows());
            }
        }
        return new Definition(
                definition.effectiveFrom(),
                ZONE.getId(),
                List.copyOf(definition.weekdays()),
                List.copyOf(windows),
                List.copyOf(exceptions));
    }

    @Transactional
    public void seedDemo() {
        Definition definition = defaults(defaultCapacity);
        String document = encode(definition);
        int inserted = jdbc.update("""
                INSERT INTO appointment_room_schedules(room_id, version, effective_from, definition)
                VALUES ('ROOM-01', 1, ?, ?::jsonb)
                ON CONFLICT(room_id) DO NOTHING
                """, definition.effectiveFrom(), document);
        if (inserted == 1) {
            jdbc.update("""
                    INSERT INTO appointment_schedule_revisions(room_id, version, effective_from, definition)
                    VALUES ('ROOM-01', 1, ?, ?::jsonb)
                    """, definition.effectiveFrom(), document);
        }
    }

    private void verifyExistingBookingsRemainCovered(String roomId, Definition definition) {
        var booked = jdbc.queryForList("""
                SELECT service_date AS appointment_date, time_slot, sum(total) AS total
                FROM (
                    SELECT appointment_date AS service_date, time_slot, count(*) AS total
                    FROM appointments
                    WHERE room_id = ? AND appointment_date >= ? AND status <> 'CANCELLED'
                    GROUP BY appointment_date, time_slot
                    UNION ALL
                    SELECT service_date, time_slot, count(*) AS total
                    FROM appointment_walk_in_reservations
                    WHERE room_id = ? AND service_date >= ?
                      AND (status = 'COMMITTED' OR (status = 'HELD' AND expires_at > now()))
                    GROUP BY service_date, time_slot
                ) capacity_usage
                GROUP BY service_date, time_slot
                """, roomId, definition.effectiveFrom(), roomId, definition.effectiveFrom());
        for (var item : booked) {
            LocalDate date = ((Date) item.get("appointment_date")).toLocalDate();
            String slot = AppointmentService.normalizeTimeSlot((String) item.get("time_slot"));
            int capacity = slots(definition, date).stream()
                    .filter(s -> s.timeSlot().equals(slot))
                    .mapToInt(Slot::capacity)
                    .findFirst()
                    .orElse(0);
            int totalBooked = ((Number) item.get("total")).intValue();
            if (capacity < totalBooked) {
                throw new BusinessException(409,
                        "Lịch mới ảnh hưởng lịch khám đã đặt ngày " + date + " ca " + slot
                                + ". Chọn ngày hiệu lực khác hoặc giữ khung giờ/sức chứa.");
            }
        }

        var onlineBooked = jdbc.queryForList("""
                SELECT appointment_date, time_slot, count(*) AS total
                FROM appointments
                WHERE room_id = ? AND appointment_date >= ? AND status <> 'CANCELLED'
                GROUP BY appointment_date, time_slot
                """, roomId, definition.effectiveFrom());
        for (var item : onlineBooked) {
            LocalDate date = ((Date) item.get("appointment_date")).toLocalDate();
            String slot = AppointmentService.normalizeTimeSlot((String) item.get("time_slot"));
            int onlineCapacity = slots(definition, date).stream()
                    .filter(s -> s.timeSlot().equals(slot))
                    .mapToInt(Slot::onlineCapacity)
                    .findFirst()
                    .orElse(0);
            int totalBooked = ((Number) item.get("total")).intValue();
            if (onlineCapacity < totalBooked) {
                throw new BusinessException(409,
                        "Lịch mới giảm hạn mức đặt trước dưới số lịch đã có ngày " + date + " ca " + slot
                                + ". Chọn ngày hiệu lực khác hoặc giữ hạn mức đặt trước.");
            }
        }
    }

    private static void validateWindows(List<Window> windows) {
        if (windows == null || windows.isEmpty() || windows.size() > 8) {
            throw new BusinessException(400, "Chọn từ1 đến8 khoảng làm việc.");
        }
        var sorted = new ArrayList<>(windows);
        for (Window w : windows) {
            if (w == null
                    || w.start() == null
                    || w.end() == null
                    || !w.start().matches("\\d{2}:\\d{2}")
                    || !w.end().matches("\\d{2}:\\d{2}")
                    || w.slotMinutes() < 5
                    || w.slotMinutes() > 120
                    || w.capacity() < 1
                    || w.capacity() > 200
                    || w.onlineCapacity() == null
                    || w.onlineCapacity() < 0
                    || w.onlineCapacity() > w.capacity()) {
                throw new BusinessException(400, "Thời gian, thời lượng ca hoặc sức chứa không hợp lệ.");
            }
            try {
                long minutes = Duration.between(LocalTime.parse(w.start()), LocalTime.parse(w.end())).toMinutes();
                if (minutes <= 0 || minutes % w.slotMinutes() != 0) {
                    throw new BusinessException(400, "Khoảng làm việc phải chia hết cho thời lượng ca, không qua ngày.");
                }
            } catch (DateTimeParseException invalid) {
                throw new BusinessException(400, "Giờ phải theo định dạng HH:mm hợp lệ.");
            }
        }
        sorted.sort(Comparator.comparing(Window::start));
        for (int i = 1; i < sorted.size(); i++) {
            if (sorted.get(i).start().compareTo(sorted.get(i - 1).end()) < 0) {
                throw new BusinessException(400, "Các khoảng làm việc bị chồng nhau.");
            }
        }
    }

    private static List<Window> normalizeWindows(List<Window> windows) {
        if (windows == null) return null;
        return windows.stream()
                .map(window -> window == null || window.onlineCapacity() != null ? window
                        : new Window(window.start(), window.end(), window.slotMinutes(), window.capacity(),
                                window.capacity()))
                .toList();
    }

    private static int effectiveOnlineCapacity(Window window) {
        return window.onlineCapacity() == null
                ? window.capacity()
                : window.onlineCapacity();
    }

    private void requireRoom(String roomId) {
        if (roomId == null || !roomId.matches("[A-Za-z0-9][A-Za-z0-9_-]{0,49}")) {
            throw new BusinessException(400, "Phòng không hợp lệ.");
        }
        try {
            var response = directory.getAllRooms();
            if (response == null || response.getData() == null) {
                throw new BusinessException(503, "Chưa xác minh được danh mục phòng.");
            }
            boolean isActiveConsultationRoom = response.getData().stream()
                    .anyMatch(room -> roomId.equals(room.getId())
                            && Boolean.TRUE.equals(room.getIsActive())
                            && "CONSULTATION".equals(room.getRoomType()));
            if (!isActiveConsultationRoom) {
                throw new BusinessException(409, "Chọn phòng khám đang hoạt động trong Directory.");
            }
        } catch (FeignException unavailable) {
            throw new BusinessException(503, "Không thể xác minh phòng khám.");
        }
    }

    private String encode(Definition definition) {
        try {
            return json.writeValueAsString(definition);
        } catch (Exception error) {
            throw new IllegalStateException(error);
        }
    }

    private Definition decode(String document) {
        try {
            return validate(json.readValue(document, Definition.class));
        } catch (Exception error) {
            throw new IllegalStateException("Invalid persisted room schedule", error);
        }
    }
}
