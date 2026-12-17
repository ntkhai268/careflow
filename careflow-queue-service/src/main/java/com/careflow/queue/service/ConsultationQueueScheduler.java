package com.careflow.queue.service;

import com.careflow.queue.domain.QueueConfig;
import com.careflow.queue.domain.QueueEntry;
import com.careflow.queue.domain.ConsultationPhase;
import com.careflow.queue.domain.SchedulingLane;

import java.time.Duration;
import java.time.Instant;
import java.util.*;

final class ConsultationQueueScheduler {
    private static final List<SchedulingLane> ORDER = List.of(
            SchedulingLane.PRIORITY, SchedulingLane.NORMAL, SchedulingLane.RESULT_REVIEW);

    private ConsultationQueueScheduler() {}

    record Selection(QueueEntry entry, SchedulingLane lane, String cyclePlan, String reason,
                     long policyVersion, double priorityWaitRatio, double normalWaitRatio,
                     double resultWaitRatio) {}

    record ScheduledEntry(UUID entryId, SchedulingLane lane, Instant projectedStartAt) {}

    static Selection next(List<QueueEntry> waiting, QueueConfig config, Instant now) {
        Map<SchedulingLane, ArrayDeque<QueueEntry>> lanes = lanes(waiting, now, config);
        if (lanes.values().stream().allMatch(Collection::isEmpty)) return null;
        // Skip the unfinished tail, then at most one full cycle containing all three lanes.
        int remaining = config.getSchedulerCyclePlan() == null ? 0 : config.getSchedulerCyclePlan().length();
        for (int step = 0; step < remaining + ORDER.size() + 1; step++) {
            ensureCycle(config, lanes, now);
            int position = config.getSchedulerCycleCursor();
            int mask = config.getSchedulerCycleConsumedMask();
            int bit = 1 << position;
            config.setSchedulerCycleCursor(position + 1);
            if ((mask & bit) != 0) continue;
            config.setSchedulerCycleConsumedMask(mask | bit);
            SchedulingLane lane = lane(config.getSchedulerCyclePlan().charAt(position));
            QueueEntry candidate = lanes.get(lane).pollFirst();
            if (candidate != null) return selection(candidate, lane, config);
        }
        return null;
    }

    static QueueEntry previewNext(List<QueueEntry> waiting, QueueConfig config, Instant now) {
        Selection selected = next(waiting, previewConfig(config), now);
        return selected == null ? null : selected.entry();
    }

    static void markManualSelection(List<QueueEntry> waiting, QueueConfig config,
                                    SchedulingLane lane, Instant now) {
        Map<SchedulingLane, ArrayDeque<QueueEntry>> lanes = lanes(waiting, now, config);
        ensureCycle(config, lanes, now);
        String code = code(lane);
        for (int position = config.getSchedulerCycleCursor();
             position < config.getSchedulerCyclePlan().length(); position++) {
            if (config.getSchedulerCyclePlan().charAt(position) != code.charAt(0)) continue;
            int bit = 1 << position;
            if ((config.getSchedulerCycleConsumedMask() & bit) == 0) {
                config.setSchedulerCycleConsumedMask(config.getSchedulerCycleConsumedMask() | bit);
                return;
            }
        }
    }

    private static Selection selection(QueueEntry candidate, SchedulingLane lane, QueueConfig config) {
        return new Selection(candidate, lane, config.getSchedulerCyclePlan(),
                config.getSchedulerCycleReason(), config.getSchedulerCyclePolicyVersion(),
                config.getSchedulerCyclePriorityWaitRatio(), config.getSchedulerCycleNormalWaitRatio(),
                config.getSchedulerCycleResultWaitRatio());
    }

    private static void ensureCycle(QueueConfig config,
                                    Map<SchedulingLane, ArrayDeque<QueueEntry>> lanes,
                                    Instant at) {
        String plan = config.getSchedulerCyclePlan();
        boolean finished = plan == null || plan.isBlank()
                || config.getSchedulerCycleCursor() >= plan.length()
                || config.getSchedulerCycleConsumedMask() == (1 << plan.length()) - 1;
        if (!finished) return;

        double[] ratios = waitRatios(lanes, config, at);
        SchedulingLane extra = config.isDynamicWeightsEnabled()
                ? selectOverdueLane(ratios, config)
                : null;
        String planValue = "PNR";
        String reason = "BASE_1_1_1";
        if (extra != null) {
            int insertionPoint = ORDER.indexOf(extra) + 1;
            planValue = planValue.substring(0, insertionPoint) + code(extra)
                    + planValue.substring(insertionPoint);
            reason = "WAIT_THRESHOLD_EXCEEDED_" + code(extra);
        }
        config.setSchedulerCyclePlan(planValue);
        config.setSchedulerCycleCursor(0);
        config.setSchedulerCycleConsumedMask(0);
        config.setSchedulerCyclePolicyVersion(config.getPolicyVersion());
        config.setSchedulerCycleReason(reason);
        config.setSchedulerCycleDynamicEnabled(config.isDynamicWeightsEnabled());
        config.setSchedulerCyclePriorityWaitRatio(ratios[0]);
        config.setSchedulerCycleNormalWaitRatio(ratios[1]);
        config.setSchedulerCycleResultWaitRatio(ratios[2]);
    }

    private static SchedulingLane selectOverdueLane(double[] ratios, QueueConfig config) {
        double max = Arrays.stream(ratios).max().orElse(0);
        if (max < 1.0) return null;
        return ORDER.stream()
                .filter(lane -> Math.abs(ratios[ORDER.indexOf(lane)] - max) < 0.0000001)
                .min(Comparator.comparing((SchedulingLane lane) -> lastServedAt(config, lane),
                                Comparator.nullsFirst(Comparator.naturalOrder()))
                        .thenComparingInt(ORDER::indexOf))
                .orElse(null);
    }

    private static double[] waitRatios(Map<SchedulingLane, ArrayDeque<QueueEntry>> lanes,
                                       QueueConfig config, Instant at) {
        int[] thresholds = {
                config.getPriorityWaitThresholdMinutes(),
                config.getNormalWaitThresholdMinutes(),
                config.getResultWaitThresholdMinutes()
        };
        double[] result = new double[ORDER.size()];
        for (int index = 0; index < ORDER.size(); index++) {
            ArrayDeque<QueueEntry> entries = lanes.get(ORDER.get(index));
            if (entries == null || entries.isEmpty()) continue;
            long longestWaitMinutes = entries.stream()
                    .map(ConsultationQueueScheduler::waitFrom)
                    .filter(Objects::nonNull)
                    .mapToLong(eligible -> Math.max(0, Duration.between(eligible, at).toSeconds()))
                    .max()
                    .orElse(0) / 60;
            result[index] = (double) longestWaitMinutes / thresholds[index];
        }
        return result;
    }

    static Instant waitFrom(QueueEntry entry) {
        if (entry.getRequeuedAt() != null) return entry.getRequeuedAt();
        Instant since = eligibleSince(entry);
        Instant slot = entry.getScheduledStartAt();
        if (slot == null || since == null) return since;
        if (entry.getAppointmentId() != null && !entry.isLateCheckIn()) {
            return slot.isAfter(since) ? slot : since;
        }
        if (entry.getAwaySince() != null && slot.isAfter(entry.getAwaySince())) {
            return since.plus(Duration.between(entry.getAwaySince(), slot));
        }
        return since;
    }

    private static Instant eligibleSince(QueueEntry entry) {
        if (entry.getEligibleSinceAt() != null) return entry.getEligibleSinceAt();
        if (entry.getCheckedInAt() != null) return entry.getCheckedInAt();
        return entry.getCreatedAt();
    }

    private static Instant lastServedAt(QueueConfig config, SchedulingLane lane) {
        return switch (lane) {
            case PRIORITY -> config.getLastPriorityCalledAt();
            case NORMAL -> config.getLastNormalCalledAt();
            case RESULT_REVIEW -> config.getLastResultReviewCalledAt();
        };
    }

    private static String code(SchedulingLane lane) {
        return switch (lane) {
            case PRIORITY -> "P";
            case NORMAL -> "N";
            case RESULT_REVIEW -> "R";
        };
    }

    private static SchedulingLane lane(char code) {
        return switch (code) {
            case 'P' -> SchedulingLane.PRIORITY;
            case 'N' -> SchedulingLane.NORMAL;
            case 'R' -> SchedulingLane.RESULT_REVIEW;
            default -> throw new IllegalStateException("Unknown scheduler lane " + code);
        };
    }

    static List<ScheduledEntry> schedule(List<QueueEntry> waiting,
                                         QueueConfig config,
                                         Instant firstStart,
                                         int averageMinutes) {
        List<QueueEntry> remaining = waiting.stream()
                .filter(QueueEntry::isWaitingForCall)
                .collect(java.util.stream.Collectors.toCollection(ArrayList::new));
        List<ScheduledEntry> result = new ArrayList<>();
        QueueConfig preview = previewConfig(config);
        Instant projected = firstStart;
        int safety = waiting.size() * 8 + 16;
        while (!remaining.isEmpty() && safety-- > 0) {
            Map<SchedulingLane, ArrayDeque<QueueEntry>> lanes = lanes(remaining, projected, preview);
            if (lanes.values().stream().allMatch(Collection::isEmpty)) {
                Instant projectionAt = projected;
                Instant nextDue = remaining.stream()
                        .map(QueueEntry::getScheduledStartAt)
                        .filter(Objects::nonNull)
                        .filter(start -> start.isAfter(projectionAt))
                        .min(Comparator.naturalOrder())
                        .orElse(null);
                if (nextDue == null) break;
                projected = nextDue;
                continue;
            }
            ensureCycle(preview, lanes, projected);
            int position = preview.getSchedulerCycleCursor();
            int mask = preview.getSchedulerCycleConsumedMask();
            if (position >= preview.getSchedulerCyclePlan().length()) continue;
            preview.setSchedulerCycleCursor(position + 1);
            int bit = 1 << position;
            if ((mask & bit) != 0) continue;
            preview.setSchedulerCycleConsumedMask(mask | bit);
            SchedulingLane lane = lane(preview.getSchedulerCyclePlan().charAt(position));
            QueueEntry entry = lanes.get(lane).pollFirst();
            if (entry == null) continue;
            remaining.remove(entry);
            result.add(new ScheduledEntry(entry.getId(), lane, projected));
            preview.recordLaneCall(lane, projected);
            projected = projected.plus(Duration.ofMinutes(estimatedMinutes(entry, config, averageMinutes)));
        }
        return result;
    }

    private static int estimatedMinutes(QueueEntry entry, QueueConfig config, int averageMinutes) {
        return entry.getConsultationPhase() == ConsultationPhase.RESULT_REVIEW && config != null
                ? config.getAvgResultReviewMinutes()
                : averageMinutes;
    }

    private static QueueConfig previewConfig(QueueConfig source) {
        QueueConfig preview = new QueueConfig();
        preview.setDynamicWeightsEnabled(source.isDynamicWeightsEnabled());
        preview.setPriorityWaitThresholdMinutes(source.getPriorityWaitThresholdMinutes());
        preview.setNormalWaitThresholdMinutes(source.getNormalWaitThresholdMinutes());
        preview.setResultWaitThresholdMinutes(source.getResultWaitThresholdMinutes());
        preview.setSchedulerCyclePlan(source.getSchedulerCyclePlan());
        preview.setSchedulerCycleCursor(source.getSchedulerCycleCursor());
        preview.setSchedulerCycleConsumedMask(source.getSchedulerCycleConsumedMask());
        preview.setSchedulerCyclePolicyVersion(source.getSchedulerCyclePolicyVersion());
        preview.setSchedulerCycleReason(source.getSchedulerCycleReason());
        preview.setSchedulerCycleDynamicEnabled(source.isSchedulerCycleDynamicEnabled());
        preview.setSchedulerCyclePriorityWaitRatio(source.getSchedulerCyclePriorityWaitRatio());
        preview.setSchedulerCycleNormalWaitRatio(source.getSchedulerCycleNormalWaitRatio());
        preview.setSchedulerCycleResultWaitRatio(source.getSchedulerCycleResultWaitRatio());
        preview.setLastPriorityCalledAt(source.getLastPriorityCalledAt());
        preview.setLastNormalCalledAt(source.getLastNormalCalledAt());
        preview.setLastResultReviewCalledAt(source.getLastResultReviewCalledAt());
        preview.setPolicyVersion(source.getPolicyVersion());
        return preview;
    }

    // Kept for existing callers that only need the fixed round-robin preview.
    static List<ScheduledEntry> schedule(List<QueueEntry> waiting, SchedulingLane lastServedLane,
                                         Instant firstStart, int averageMinutes) {
        Map<SchedulingLane, ArrayDeque<QueueEntry>> lanes = lanes(waiting);
        List<ScheduledEntry> result = new ArrayList<>();
        SchedulingLane cursor = lastServedLane;
        Instant projected = firstStart;
        while (lanes.values().stream().anyMatch(queue -> !queue.isEmpty())) {
            SchedulingLane selected = nextNonEmptyLane(lanes, cursor);
            QueueEntry entry = lanes.get(selected).removeFirst();
            result.add(new ScheduledEntry(entry.getId(), selected, projected));
            cursor = selected;
            projected = projected.plus(Duration.ofMinutes(averageMinutes));
        }
        return result;
    }

    static QueueEntry next(List<QueueEntry> waiting, SchedulingLane lastServedLane) {
        Map<SchedulingLane, ArrayDeque<QueueEntry>> lanes = lanes(waiting);
        if (lanes.values().stream().allMatch(Collection::isEmpty)) return null;
        return lanes.get(nextNonEmptyLane(lanes, lastServedLane)).getFirst();
    }

    private static Map<SchedulingLane, ArrayDeque<QueueEntry>> lanes(List<QueueEntry> waiting) {
        return lanes(waiting, null);
    }

    static boolean isCallEligible(QueueEntry entry, Instant at) {
        return entry.isWaitingForCall()
                && (entry.getEarlyInvitationStatus() == com.careflow.queue.domain.EarlyInvitationStatus.ACCEPTED
                || entry.getScheduledStartAt() == null || !entry.getScheduledStartAt().isAfter(at));
    }

    private static Map<SchedulingLane, ArrayDeque<QueueEntry>> lanes(List<QueueEntry> waiting, Instant at) {
        return lanes(waiting, at, null);
    }

    private static Map<SchedulingLane, ArrayDeque<QueueEntry>> lanes(List<QueueEntry> waiting,
                                                                     Instant at,
                                                                     QueueConfig config) {
        Map<SchedulingLane, ArrayDeque<QueueEntry>> lanes = new EnumMap<>(SchedulingLane.class);
        ORDER.forEach(lane -> lanes.put(lane, new ArrayDeque<>()));
        waiting.stream()
                .filter(entry -> at == null ? entry.isWaitingForCall() : isCallEligible(entry, at))
                .sorted((left, right) -> withinLaneOrder(left, right, config, at))
                .forEach(entry -> lanes.get(entry.getSchedulingLane()).add(entry));
        return lanes;
    }

    private static int withinLaneOrder(QueueEntry left, QueueEntry right,
                                      QueueConfig config, Instant at) {
        SchedulingLane leftLane = left.getSchedulingLane();
        SchedulingLane rightLane = right.getSchedulingLane();
        int laneOrder = Integer.compare(ORDER.indexOf(leftLane), ORDER.indexOf(rightLane));
        if (laneOrder != 0) return laneOrder;

        if (at != null) {
            int leftWait = waitSeconds(left, at);
            int rightWait = waitSeconds(right, at);
            boolean leftAged = leftWait >= agingThresholdSeconds(leftLane, config);
            boolean rightAged = rightWait >= agingThresholdSeconds(rightLane, config);
            if (leftAged != rightAged) return leftAged ? -1 : 1;
            if (leftAged && rightAged && leftWait != rightWait) {
                return Integer.compare(rightWait, leftWait);
            }
        }

        if (leftLane == SchedulingLane.NORMAL) {
            int slotOrder = effectiveNormalStart(left).compareTo(effectiveNormalStart(right));
            if (slotOrder != 0) return slotOrder;
            int appointmentOrder = Integer.compare(onTimeAppointmentOrder(left), onTimeAppointmentOrder(right));
            if (appointmentOrder != 0) return appointmentOrder;
        }
        int eligibilityOrder = eligibleSince(left).compareTo(eligibleSince(right));
        if (eligibilityOrder != 0) return eligibilityOrder;
        int sequenceOrder = Integer.compare(left.getSequenceNumber(), right.getSequenceNumber());
        if (sequenceOrder != 0) return sequenceOrder;
        return Comparator.nullsLast(Comparator.<UUID>naturalOrder()).compare(left.getId(), right.getId());
    }

    private static int waitSeconds(QueueEntry entry, Instant at) {
        return Math.toIntExact(Math.min(Integer.MAX_VALUE,
                Math.max(0, Duration.between(waitFrom(entry), at).getSeconds())));
    }

    private static int agingThresholdSeconds(SchedulingLane lane, QueueConfig config) {
        int minutes = config == null ? 45 : switch (lane) {
            case PRIORITY -> config.getPriorityWaitThresholdMinutes();
            case NORMAL -> config.getNormalWaitThresholdMinutes();
            case RESULT_REVIEW -> config.getResultWaitThresholdMinutes();
        };
        return Math.multiplyExact(minutes, 60);
    }

    private static Instant effectiveNormalStart(QueueEntry entry) {
        if (entry.getRequeuedAt() != null) {
            return eligibleSince(entry).isBefore(entry.getRequeuedAt()) ? Instant.MIN : entry.getRequeuedAt();
        }
        return entry.getScheduledStartAt() == null ? eligibleSince(entry) : entry.getScheduledStartAt();
    }

    private static int onTimeAppointmentOrder(QueueEntry entry) {
        return entry.getAppointmentId() != null && !entry.isLateCheckIn() ? 0 : 1;
    }

    private static SchedulingLane nextNonEmptyLane(
            Map<SchedulingLane, ArrayDeque<QueueEntry>> lanes, SchedulingLane lastServedLane) {
        int start = lastServedLane == null ? 0 : (ORDER.indexOf(lastServedLane) + 1) % ORDER.size();
        for (int offset = 0; offset < ORDER.size(); offset++) {
            SchedulingLane lane = ORDER.get((start + offset) % ORDER.size());
            if (!lanes.get(lane).isEmpty()) return lane;
        }
        throw new IllegalStateException("No non-empty scheduling lane");
    }
}
