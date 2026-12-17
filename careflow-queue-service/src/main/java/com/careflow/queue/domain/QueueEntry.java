package com.careflow.queue.domain;

import com.careflow.common.exception.BusinessException;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.Id;
import jakarta.persistence.PrePersist;
import jakarta.persistence.Table;
import jakarta.persistence.Transient;
import jakarta.persistence.Version;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;
import org.hibernate.annotations.CreationTimestamp;
import org.hibernate.annotations.UpdateTimestamp;

import java.time.Instant;
import java.time.LocalDate;
import java.util.UUID;

@Entity
@Table(name = "queue_entries", schema = "queue")
@Getter
@Setter
@NoArgsConstructor
public class QueueEntry {
    @Id
    private UUID id;

    @Column(name = "queue_config_id")
    private UUID queueConfigId;

    @Column(name = "department_id")
    private UUID departmentId;

    @Column(name = "department_code", length = 50)
    private String departmentCode;

    @Column(name = "appointment_id", unique = true)
    private UUID appointmentId;

    @Column(name = "consultation_id")
    private UUID consultationId;

    @Column(name = "lab_order_id")
    private UUID labOrderId;

    @Column(name = "prescription_id")
    private UUID prescriptionId;

    @Column(name = "patient_id", nullable = false)
    private UUID patientId;

    @Column(name = "patient_name_snapshot", length = 150)
    private String patientNameSnapshot;

    @Column(name = "service_code", length = 50)
    private String serviceCode;

    @Column(name = "capacity_reservation_id")
    private UUID capacityReservationId;

    @Column(name = "user_id")
    private UUID userId;

    @Enumerated(EnumType.STRING)
    @Column(name = "queue_type", nullable = false)
    private QueueType queueType = QueueType.CONSULTATION;

    @Enumerated(EnumType.STRING)
    @Column(name = "consultation_phase")
    private ConsultationPhase consultationPhase = ConsultationPhase.INITIAL;

    @Enumerated(EnumType.STRING)
    @Column(name = "queue_class")
    private QueueClass queueClass = QueueClass.NORMAL;

    @Column(name = "service_point_id", length = 80)
    private String servicePointId;

    @Column(name = "queue_date", nullable = false)
    private LocalDate queueDate;

    @Column(name = "sequence_number", nullable = false)
    private int sequenceNumber;

    @Column(name = "queue_number", nullable = false, length = 20)
    private String queueNumber;

    @Enumerated(EnumType.STRING)
    @Column(name = "priority_level", nullable = false)
    private PriorityLevel priorityLevel;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private QueueStatus status = QueueStatus.WAITING;

    @Column(name = "scheduled_start_at")
    private Instant scheduledStartAt;

    @Column(name = "time_slot", length = 20)
    private String timeSlot;

    @Column(name = "late_check_in", nullable = false)
    private boolean lateCheckIn;

    @Column(name = "room_display_name_snapshot", length = 150)
    private String roomDisplayNameSnapshot;

    @Column(name = "checked_in_at")
    private Instant checkedInAt;

    @Column(name = "checked_in_by_user_id")
    private UUID checkedInByUserId;

    @Column(name = "check_in_method", length = 40)
    private String checkInMethod;

    @Column(name = "check_in_distance_meters")
    private Double checkInDistanceMeters;

    @Column(name = "check_in_accuracy_meters")
    private Double checkInAccuracyMeters;

    @Column(name = "check_in_latitude")
    private Double checkInLatitude;

    @Column(name = "check_in_longitude")
    private Double checkInLongitude;

    @Column(name = "priority_reason_code", length = 50)
    private String priorityReasonCode;

    @Column(name = "eligible_since_at")
    private Instant eligibleSinceAt;

    @Column(name = "away_since")
    private Instant awaySince;

    @Column(name = "requeued_at")
    private Instant requeuedAt;

    public boolean canChangePresence(Instant now) {
        return queueType == QueueType.CONSULTATION && consultationPhase == ConsultationPhase.INITIAL
                && isWaitingForCall() && scheduledStartAt != null && now.isBefore(scheduledStartAt)
                && earlyInvitationStatus == EarlyInvitationStatus.NOT_OFFERED;
    }

    public void changePresence(boolean present, Instant now) {
        if (!canChangePresence(now)) {
            throw new BusinessException(409, "Chỉ thay đổi trạng thái có mặt trước khung giờ và khi chưa có lời mời.");
        }
        if (!present && awaySince == null) awaySince = now;
        if (present && awaySince != null) {
            if (eligibleSinceAt != null) eligibleSinceAt = eligibleSinceAt.plus(java.time.Duration.between(awaySince, now));
            awaySince = null;
        }
    }

    @Column(name = "called_at")
    private Instant calledAt;

    @Column(name = "called_by_user_id")
    private UUID calledByUserId;

    @Column(name = "call_attempts", nullable = false)
    private int callAttempts;

    @Column(name = "started_at")
    private Instant startedAt;

    @Column(name = "completed_at")
    private Instant completedAt;

    @Column(name = "missed_at")
    private Instant missedAt;

    @Column(name = "cancelled_at")
    private Instant cancelledAt;

    @Column(name = "no_show_at")
    private Instant noShowAt;

    @Enumerated(EnumType.STRING)
    @Column(name = "early_invitation_status", nullable = false)
    private EarlyInvitationStatus earlyInvitationStatus = EarlyInvitationStatus.NOT_OFFERED;

    @Column(name = "early_invitation_sent_at")
    private Instant earlyInvitationSentAt;

    @Column(name = "early_invitation_by_user_id")
    private UUID earlyInvitationByUserId;

    @Column(name = "early_invitation_expires_at")
    private Instant earlyInvitationExpiresAt;

    @Column(name = "early_invitation_responded_at")
    private Instant earlyInvitationRespondedAt;

    @Column(name = "missed_count", nullable = false)
    private int missedCount;

    @Column(name = "estimated_wait_minutes")
    private Integer estimatedWaitMinutes;

    @Column(name = "near_turn_notified_at")
    private Instant nearTurnNotifiedAt;

    @Version
    @Column(nullable = false)
    private long version;

    @CreationTimestamp
    @Column(name = "created_at", nullable = false, updatable = false)
    private Instant createdAt;

    @UpdateTimestamp
    @Column(name = "updated_at", nullable = false)
    private Instant updatedAt;

    @PrePersist
    void assignId() {
        if (id == null) {
            id = UUID.randomUUID();
        }
    }

    @Transient
    public SchedulingLane getSchedulingLane() {
        if (queueType != QueueType.CONSULTATION) {
            return null;
        }
        if (consultationPhase == ConsultationPhase.RESULT_REVIEW) {
            return SchedulingLane.RESULT_REVIEW;
        }
        return queueClass == QueueClass.PRIORITY ? SchedulingLane.PRIORITY : SchedulingLane.NORMAL;
    }

    @Transient
    public boolean isWaitingForCall() {
        return queueType == QueueType.CONSULTATION && consultationPhase == ConsultationPhase.INITIAL
                ? status == QueueStatus.CHECKED_IN
                : status == QueueStatus.QUEUED;
    }

    public void markCalled(UUID actorUserId, Instant calledTime) {
        closePendingEarlyInvitation(calledTime);
        status = QueueStatus.CALLED;
        calledAt = calledTime;
        calledByUserId = actorUserId;
        callAttempts = 1;
    }

    public void recordRecall(UUID actorUserId, Instant calledTime, int maxCallAttempts) {
        if (callAttempts >= maxCallAttempts) {
            throw new BusinessException(409, "Đã gọi đủ " + maxCallAttempts + " lần; hãy đánh dấu lỡ lượt");
        }
        callAttempts = callAttempts + 1;
        calledAt = calledTime;
        calledByUserId = actorUserId;
    }

    public void markMissed(Instant missedTime, int maxCallAttempts) {
        if (callAttempts < maxCallAttempts) {
            throw new BusinessException(
                    409,
                    "Phải gọi đủ " + maxCallAttempts + " lần trước khi đánh dấu lỡ lượt");
        }
        status = QueueStatus.MISSED;
        missedAt = missedTime;
        missedCount = missedCount + 1;
    }

    public void markRequeued(QueueStatus targetStatus, Instant newEligibleSinceAt) {
        eligibleSinceAt = newEligibleSinceAt;
        status = targetStatus;
        calledAt = null;
        calledByUserId = null;
        callAttempts = 0;
        nearTurnNotifiedAt = null;
    }

    public void markStarted(Instant startedTime) {
        status = QueueStatus.IN_PROGRESS;
        startedAt = startedTime;
    }

    public void markCompleted(Instant completedTime) {
        status = QueueStatus.COMPLETED;
        completedAt = completedTime;
    }

    public void markNoShow(Instant noShowTime) {
        status = QueueStatus.NO_SHOW;
        noShowAt = noShowTime;
    }

    public void offerEarlyInvitation(UUID actorUserId, Instant sentAt, Instant expiresAt) {
        earlyInvitationStatus = EarlyInvitationStatus.PENDING;
        earlyInvitationByUserId = actorUserId;
        earlyInvitationSentAt = sentAt;
        earlyInvitationExpiresAt = expiresAt;
        earlyInvitationRespondedAt = null;
    }

    public void respondToEarlyInvitation(boolean accepted, Instant respondedAt) {
        earlyInvitationStatus = accepted ? EarlyInvitationStatus.ACCEPTED : EarlyInvitationStatus.DECLINED;
        earlyInvitationRespondedAt = respondedAt;
    }

    public boolean expireEarlyInvitationIfDue(Instant now) {
        if (earlyInvitationStatus != EarlyInvitationStatus.PENDING
                || earlyInvitationExpiresAt == null
                || earlyInvitationExpiresAt.isAfter(now)) {
            return false;
        }
        closePendingEarlyInvitation(now);
        return true;
    }

    public void closePendingEarlyInvitation(Instant closedAt) {
        if (earlyInvitationStatus == EarlyInvitationStatus.PENDING) {
            earlyInvitationStatus = EarlyInvitationStatus.EXPIRED;
            earlyInvitationRespondedAt = closedAt;
        }
    }
}
