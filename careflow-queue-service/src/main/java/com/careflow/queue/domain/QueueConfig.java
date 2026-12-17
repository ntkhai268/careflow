package com.careflow.queue.domain;

import jakarta.persistence.*;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;
import org.hibernate.annotations.CreationTimestamp;
import org.hibernate.annotations.UpdateTimestamp;

import java.time.Instant;
import java.time.LocalDate;
import java.util.UUID;

@Entity
@Table(name = "queue_configs", schema = "queue")
@Getter @Setter @NoArgsConstructor
public class QueueConfig {
    @Id private UUID id;
    @Column(name = "department_id", nullable = false) private UUID departmentId;
    @Column(name = "department_name_snapshot", nullable = false, length = 100) private String departmentNameSnapshot;
    @Column(name = "queue_prefix", nullable = false, length = 10) private String queuePrefix;
    @Column(name = "room_code", length = 50) private String roomCode;
    @Column(name = "priority_ratio_n", nullable = false) private int priorityRatioN = 1;
    @Column(name = "normal_ratio_m", nullable = false) private int normalRatioM = 1;
    @Column(name = "avg_consultation_minutes", nullable = false) private int avgConsultationMinutes = 15;
    @Column(name = "avg_result_review_minutes", nullable = false) private int avgResultReviewMinutes = 5;
    @Column(name = "near_turn_threshold", nullable = false) private int nearTurnThreshold = 3;
    @Enumerated(EnumType.STRING) @Column(name = "missed_policy", nullable = false) private MissedPolicy missedPolicy = MissedPolicy.REQUEUE_BACK;
    @Column(name = "scheduler_date") private LocalDate schedulerDate;
    @Enumerated(EnumType.STRING) @Column(name = "cycle_phase", nullable = false) private CyclePhase cyclePhase = CyclePhase.PRIORITY;
    @Column(name = "served_in_phase", nullable = false) private int servedInPhase;
    @Enumerated(EnumType.STRING) @Column(name = "normal_cursor", nullable = false) private NormalCursor normalCursor = NormalCursor.APPOINTMENT;
    @Enumerated(EnumType.STRING) @Column(name = "last_served_lane") private SchedulingLane lastServedLane;
    @Column(name = "dynamic_weights_enabled", nullable = false) private boolean dynamicWeightsEnabled;
    @Column(name = "priority_wait_threshold_minutes", nullable = false) private int priorityWaitThresholdMinutes = 15;
    @Column(name = "normal_wait_threshold_minutes", nullable = false) private int normalWaitThresholdMinutes = 45;
    @Column(name = "result_wait_threshold_minutes", nullable = false) private int resultWaitThresholdMinutes = 20;
    @Column(name = "scheduler_cycle_plan", nullable = false, length = 4) private String schedulerCyclePlan = "";
    @Column(name = "scheduler_cycle_cursor", nullable = false) private int schedulerCycleCursor;
    @Column(name = "scheduler_cycle_consumed_mask", nullable = false) private int schedulerCycleConsumedMask;
    @Column(name = "scheduler_cycle_policy_version", nullable = false) private long schedulerCyclePolicyVersion;
    @Column(name = "scheduler_cycle_reason", nullable = false, length = 60) private String schedulerCycleReason = "BASE_1_1_1";
    @Column(name = "scheduler_cycle_dynamic_enabled", nullable = false) private boolean schedulerCycleDynamicEnabled;
    @Column(name = "scheduler_cycle_priority_wait_ratio", nullable = false) private double schedulerCyclePriorityWaitRatio;
    @Column(name = "scheduler_cycle_normal_wait_ratio", nullable = false) private double schedulerCycleNormalWaitRatio;
    @Column(name = "scheduler_cycle_result_wait_ratio", nullable = false) private double schedulerCycleResultWaitRatio;
    @Column(name = "last_priority_called_at") private Instant lastPriorityCalledAt;
    @Column(name = "last_normal_called_at") private Instant lastNormalCalledAt;
    @Column(name = "last_result_review_called_at") private Instant lastResultReviewCalledAt;
    @Column(name = "is_active", nullable = false) private boolean active = true;
    @Column(name="policy_version",nullable=false) private long policyVersion;
    @Version @Column(nullable = false) private long version;
    @CreationTimestamp @Column(name = "created_at", nullable = false, updatable = false) private Instant createdAt;
    @UpdateTimestamp @Column(name = "updated_at", nullable = false) private Instant updatedAt;

    @PrePersist void assignId() { if (id == null) id = UUID.randomUUID(); }

    public void resetScheduler(LocalDate date) {
        schedulerDate = date;
        cyclePhase = CyclePhase.PRIORITY;
        servedInPhase = 0;
        normalCursor = NormalCursor.APPOINTMENT;
        lastServedLane = null;
        schedulerCyclePlan = "";
        schedulerCycleCursor = 0;
        schedulerCycleConsumedMask = 0;
        schedulerCyclePolicyVersion = policyVersion;
        schedulerCycleReason = "BASE_1_1_1";
        schedulerCycleDynamicEnabled = false;
        schedulerCyclePriorityWaitRatio = 0;
        schedulerCycleNormalWaitRatio = 0;
        schedulerCycleResultWaitRatio = 0;
        lastPriorityCalledAt = null;
        lastNormalCalledAt = null;
        lastResultReviewCalledAt = null;
    }

    public void recordLaneCall(SchedulingLane lane, Instant calledAt) {
        lastServedLane = lane;
        switch (lane) {
            case PRIORITY -> lastPriorityCalledAt = calledAt;
            case NORMAL -> lastNormalCalledAt = calledAt;
            case RESULT_REVIEW -> lastResultReviewCalledAt = calledAt;
        }
    }
}
