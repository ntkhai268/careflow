package com.careflow.appointment.repository;

import com.careflow.appointment.dto.response.WalkInReservationResponse;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Repository;

import java.sql.Timestamp;
import java.time.Instant;
import java.time.LocalDate;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

@Repository
public class WalkInReservationRepository {
    private final JdbcTemplate jdbc;

    public WalkInReservationRepository(JdbcTemplate jdbc) {
        this.jdbc = jdbc;
    }

    public void lockRequest(UUID actorId, String idempotencyKey) {
        jdbc.queryForList("SELECT pg_advisory_xact_lock(hashtextextended(?, 0))",
                "walk-in-reservation:" + actorId + ":" + idempotencyKey);
    }

    public Optional<WalkInReservationResponse> findByRequestKeyForUpdate(UUID actorId, String idempotencyKey) {
        return jdbc.query("""
                        SELECT reservation_id, department_id, department_code, patient_id, service_code,
                               room_id, room_display_name, service_date, time_slot, scheduled_start_at,
                               expires_at, status
                        FROM appointment_walk_in_reservations
                        WHERE created_by_user_id = ? AND idempotency_key = ?
                        FOR UPDATE
                        """,
                (rs, row) -> map(rs), actorId, idempotencyKey).stream().findFirst();
    }

    public Optional<WalkInReservationResponse> findByIdForUpdate(UUID reservationId) {
        return jdbc.query("""
                        SELECT reservation_id, department_id, department_code, patient_id, service_code,
                               room_id, room_display_name, service_date, time_slot, scheduled_start_at,
                               expires_at, status
                        FROM appointment_walk_in_reservations
                        WHERE reservation_id = ?
                        FOR UPDATE
                        """,
                (rs, row) -> map(rs), reservationId).stream().findFirst();
    }

    public void insert(UUID reservationId,
                       UUID actorId,
                       String idempotencyKey,
                       String fingerprint,
                       UUID departmentId,
                       String departmentCode,
                       UUID patientId,
                       String serviceCode,
                       String roomId,
                       String roomDisplayName,
                       LocalDate serviceDate,
                       String timeSlot,
                       Instant scheduledStartAt,
                       Instant expiresAt) {
        jdbc.update("""
                        INSERT INTO appointment_walk_in_reservations(
                            reservation_id, created_by_user_id, idempotency_key, request_fingerprint,
                            department_id, department_code, patient_id, service_code, room_id,
                            room_display_name, service_date, time_slot, scheduled_start_at,
                            expires_at, status)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'HELD')
                        """,
                reservationId, actorId, idempotencyKey, fingerprint, departmentId, departmentCode,
                patientId, serviceCode, roomId, roomDisplayName, serviceDate, timeSlot,
                Timestamp.from(scheduledStartAt), Timestamp.from(expiresAt));
    }

    public long countOccupied(String roomId, LocalDate date, String timeSlot, Instant now) {
        Long count = jdbc.queryForObject("""
                SELECT count(*)
                FROM appointment_walk_in_reservations
                WHERE room_id = ? AND service_date = ? AND time_slot = ?
                  AND (status = 'COMMITTED' OR (status = 'HELD' AND expires_at > ?))
                """, Long.class, roomId, date, timeSlot, Timestamp.from(now));
        return count == null ? 0 : count;
    }

    public boolean matchesFingerprint(UUID actorId, String idempotencyKey, String fingerprint) {
        Integer count = jdbc.queryForObject("""
                SELECT count(*) FROM appointment_walk_in_reservations
                WHERE created_by_user_id = ? AND idempotency_key = ? AND request_fingerprint = ?
                """, Integer.class, actorId, idempotencyKey, fingerprint);
        return count != null && count == 1;
    }

    public void linkPending(UUID id, UUID entryId) {
        jdbc.update("""
                UPDATE appointment_walk_in_reservations SET queue_entry_id=?
                WHERE reservation_id=? AND status='HELD'
                """, entryId, id);
    }

    public List<UUID> pendingReconciliation() {
        return jdbc.queryForList("""
                SELECT reservation_id FROM appointment_walk_in_reservations
                WHERE status='HELD' AND updated_at < now() - interval '1 minute'
                ORDER BY updated_at, reservation_id LIMIT 25
                """, UUID.class);
    }

    public void confirmLinked(UUID id, UUID entryId) {
        jdbc.update("""
                UPDATE appointment_walk_in_reservations
                SET status='COMMITTED', queue_entry_id=?, updated_at=now()
                WHERE reservation_id=? AND status='HELD' AND (queue_entry_id IS NULL OR queue_entry_id=?)
                """, entryId, id, entryId);
    }

    public void releaseUnused(UUID id) {
        jdbc.update("""
                UPDATE appointment_walk_in_reservations
                SET status='RELEASED', updated_at=now(), queue_entry_id=NULL,
                    idempotency_key=CASE WHEN queue_entry_id IS NOT NULL
                        THEN 'released:' || reservation_id::text ELSE idempotency_key END
                WHERE reservation_id=? AND status='HELD'
                """, id);
    }

    public UUID createdBy(UUID reservationId) {
        return jdbc.queryForObject("SELECT created_by_user_id FROM appointment_walk_in_reservations WHERE reservation_id = ?",
                UUID.class, reservationId);
    }

    public UUID queueEntryId(UUID reservationId) {
        return jdbc.queryForObject("SELECT queue_entry_id FROM appointment_walk_in_reservations WHERE reservation_id = ?",
                UUID.class, reservationId);
    }

    public void commit(UUID reservationId, UUID actorId, UUID queueEntryId) {
        jdbc.update("""
                UPDATE appointment_walk_in_reservations
                SET status = 'COMMITTED', queue_entry_id = ?, updated_at = now()
                WHERE reservation_id = ? AND created_by_user_id = ? AND status = 'HELD'
                """, queueEntryId, reservationId, actorId);
    }

    private WalkInReservationResponse map(java.sql.ResultSet rs) throws java.sql.SQLException {
        return new WalkInReservationResponse(
                rs.getObject("reservation_id", UUID.class),
                rs.getObject("department_id", UUID.class),
                rs.getString("department_code"),
                rs.getObject("patient_id", UUID.class),
                rs.getString("service_code"),
                rs.getString("room_id"),
                rs.getString("room_display_name"),
                rs.getDate("service_date").toLocalDate(),
                rs.getString("time_slot"),
                rs.getTimestamp("scheduled_start_at").toInstant(),
                rs.getTimestamp("expires_at").toInstant(),
                rs.getString("status"));
    }
}
