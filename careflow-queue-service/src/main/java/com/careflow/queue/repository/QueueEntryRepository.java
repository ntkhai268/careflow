package com.careflow.queue.repository;

import com.careflow.queue.domain.*;
import jakarta.persistence.LockModeType;
import org.springframework.data.domain.Pageable;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.time.LocalDate;
import java.time.Instant;
import java.util.Collection;
import java.util.List;
import java.util.Optional;
import java.util.UUID;

public interface QueueEntryRepository extends JpaRepository<QueueEntry, UUID> {
    @Query("select e.queueConfigId from QueueEntry e where e.id = :id")
    Optional<UUID> findConfigIdForCall(@Param("id") UUID id);

    @Query("select coalesce(max(e.sequenceNumber), 0) from QueueEntry e where e.queueConfigId = :configId and e.queueDate = :date")
    int maximumSequence(@Param("configId") UUID configId, @Param("date") LocalDate date);
    Optional<QueueEntry> findByAppointmentId(UUID appointmentId);
    Optional<QueueEntry> findByPrescriptionId(UUID prescriptionId);
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    List<QueueEntry> findAllByEarlyInvitationStatusAndEarlyInvitationExpiresAtLessThanEqual(
            EarlyInvitationStatus status, Instant expiresAt);
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    List<QueueEntry> findByQueueConfigIdAndQueueDateAndEarlyInvitationStatusOrderByIdAsc(
            UUID queueConfigId, LocalDate queueDate, EarlyInvitationStatus status);
    @Query("""
            select e from QueueEntry e where e.consultationId = :consultationId
              and e.queueType = :queueType and e.consultationPhase = :consultationPhase
            order by e.createdAt desc, e.id desc limit 1
            """)
    Optional<QueueEntry> findByConsultationIdAndQueueTypeAndConsultationPhase(
            UUID consultationId, QueueType queueType, ConsultationPhase consultationPhase);
    long countByConsultationIdAndConsultationPhase(UUID consultationId, ConsultationPhase phase);
    List<QueueEntry> findByPatientIdAndQueueTypeAndConsultationPhaseAndStatusInOrderByCreatedAtDesc(
            UUID patientId, QueueType queueType, ConsultationPhase consultationPhase,
            Collection<QueueStatus> statuses);
    Optional<QueueEntry> findByLabOrderIdAndServicePointId(UUID labOrderId, String servicePointId);
    Optional<QueueEntry> findFirstByLabOrderIdOrderByCreatedAtDesc(UUID labOrderId);
    Optional<QueueEntry> findByAppointmentIdAndUserId(UUID appointmentId, UUID userId);
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    Optional<QueueEntry> findFirstByQueueConfigIdAndQueueDateAndQueueNumber(
            UUID queueConfigId, LocalDate queueDate, String queueNumber);
    List<QueueEntry> findByUserIdAndQueueDateOrderByCreatedAtDesc(UUID userId, LocalDate date);
    Optional<QueueEntry> findFirstByPatientIdAndUserIdIsNotNullOrderByCreatedAtDesc(UUID patientId);
    Optional<QueueEntry> findFirstByPatientIdAndUserIdAndQueueDateAndStatusInOrderByCreatedAtDesc(
            UUID patientId, UUID userId, LocalDate queueDate, Collection<QueueStatus> statuses);
    Optional<QueueEntry> findFirstByPatientIdAndQueueDateAndStatusInOrderByCreatedAtDesc(
            UUID patientId, LocalDate queueDate, Collection<QueueStatus> statuses);
    boolean existsByQueueConfigIdAndQueueDateAndStatusIn(
            UUID configId, LocalDate date, Collection<QueueStatus> statuses);
    boolean existsByPatientIdAndDepartmentIdAndQueueDateAndStatusIn(
            UUID patientId, UUID departmentId, LocalDate date, Collection<QueueStatus> statuses);
    List<QueueEntry> findByQueueConfigIdAndQueueDateAndStatusInOrderByEligibleSinceAtAscSequenceNumberAsc(
            UUID configId, LocalDate date, Collection<QueueStatus> statuses);
    List<QueueEntry> findByServicePointIdAndQueueDateAndStatusInOrderByEligibleSinceAtAscSequenceNumberAsc(
            String servicePointId, LocalDate date, Collection<QueueStatus> statuses);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    List<QueueEntry> findByQueueConfigIdAndQueueDateAndQueueTypeAndStatusAndAppointmentIdIsNotNullOrderBySequenceNumberAsc(
            UUID queueConfigId, LocalDate queueDate, QueueType queueType, QueueStatus status);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    Optional<QueueEntry> findFirstById(UUID id);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    Optional<QueueEntry> findFirstByAppointmentId(UUID appointmentId);

    List<QueueEntry> findByQueueConfigIdAndQueueDateAndStatusAndStartedAtIsNotNullAndCompletedAtIsNotNullOrderByCompletedAtDesc(
            UUID configId, LocalDate date, QueueStatus status, Pageable pageable);
    List<QueueEntry> findByQueueConfigIdAndQueueDateAndStatusAndConsultationPhaseAndStartedAtIsNotNullAndCompletedAtIsNotNullOrderByCompletedAtDesc(
            UUID configId, LocalDate date, QueueStatus status, ConsultationPhase phase, Pageable pageable);

    long countByQueueDate(LocalDate queueDate);
}
