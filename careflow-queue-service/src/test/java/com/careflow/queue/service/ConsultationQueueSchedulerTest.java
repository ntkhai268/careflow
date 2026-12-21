package com.careflow.queue.service;

import com.careflow.queue.domain.*;
import org.junit.jupiter.api.Test;

import java.time.Duration;
import java.time.Instant;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;

class ConsultationQueueSchedulerTest {
    private static final Instant NOW = Instant.parse("2026-12-16T08:00:00Z");

    @Test
    void rotatesPriorityNormalAndResultReviewAndKeepsFifoInsideEachLane() {
        QueueEntry p1 = entry(QueueClass.PRIORITY, ConsultationPhase.INITIAL, 1);
        QueueEntry p2 = entry(QueueClass.PRIORITY, ConsultationPhase.INITIAL, 2);
        QueueEntry n1 = entry(QueueClass.NORMAL, ConsultationPhase.INITIAL, 3);
        QueueEntry r1 = entry(null, ConsultationPhase.RESULT_REVIEW, 4);

        var scheduled = ConsultationQueueScheduler.schedule(
                List.of(n1, p2, r1, p1), SchedulingLane.RESULT_REVIEW, Instant.EPOCH, 10);

        assertThat(scheduled).extracting(ConsultationQueueScheduler.ScheduledEntry::entryId)
                .containsExactly(p1.getId(), n1.getId(), r1.getId(), p2.getId());
    }

    @Test
    void skipsEmptyLane() {
        QueueEntry p1 = entry(QueueClass.PRIORITY, ConsultationPhase.INITIAL, 1);
        QueueEntry r1 = entry(null, ConsultationPhase.RESULT_REVIEW, 2);

        assertThat(ConsultationQueueScheduler.next(List.of(p1, r1), SchedulingLane.PRIORITY))
                .isSameAs(r1);
    }

    @Test
    void defaultConfigurationKeepsOneToOneToOneEvenWhenOneLaneWaitsLonger() {
        QueueConfig config = config(false);
        List<QueueEntry> waiting = List.of(
                laneEntry(SchedulingLane.PRIORITY, 1, NOW.minus(Duration.ofMinutes(10))),
                laneEntry(SchedulingLane.PRIORITY, 2, NOW.minus(Duration.ofMinutes(10))),
                laneEntry(SchedulingLane.NORMAL, 3, NOW.minus(Duration.ofMinutes(60))),
                laneEntry(SchedulingLane.NORMAL, 4, NOW.minus(Duration.ofMinutes(60))),
                laneEntry(SchedulingLane.RESULT_REVIEW, 5, NOW.minus(Duration.ofMinutes(35))),
                laneEntry(SchedulingLane.RESULT_REVIEW, 6, NOW.minus(Duration.ofMinutes(35))));

        assertThat(takeLanes(waiting, config, 6)).containsExactly(
                SchedulingLane.PRIORITY, SchedulingLane.NORMAL, SchedulingLane.RESULT_REVIEW,
                SchedulingLane.PRIORITY, SchedulingLane.NORMAL, SchedulingLane.RESULT_REVIEW);
        assertThat(config.getSchedulerCyclePlan()).isEqualTo("PNR");
        assertThat(config.isDynamicWeightsEnabled()).isFalse();
    }

    @Test
    void dynamicModeAddsOneSlotToLaneWithHighestOverdueWaitRatio() {
        QueueConfig config = config(true);
        List<QueueEntry> waiting = List.of(
                laneEntry(SchedulingLane.PRIORITY, 1, NOW.minus(Duration.ofMinutes(10))),
                laneEntry(SchedulingLane.PRIORITY, 2, NOW.minus(Duration.ofMinutes(10))),
                laneEntry(SchedulingLane.NORMAL, 3, NOW.minus(Duration.ofMinutes(60))),
                laneEntry(SchedulingLane.NORMAL, 4, NOW.minus(Duration.ofMinutes(60))),
                laneEntry(SchedulingLane.RESULT_REVIEW, 5, NOW.minus(Duration.ofMinutes(35))),
                laneEntry(SchedulingLane.RESULT_REVIEW, 6, NOW.minus(Duration.ofMinutes(35))));

        List<ConsultationQueueScheduler.Selection> selections = takeSelections(waiting, config, 4);

        assertThat(selections).extracting(ConsultationQueueScheduler.Selection::lane).containsExactly(
                SchedulingLane.PRIORITY, SchedulingLane.NORMAL,
                SchedulingLane.RESULT_REVIEW, SchedulingLane.RESULT_REVIEW);
        assertThat(selections).extracting(ConsultationQueueScheduler.Selection::cyclePlan)
                .containsOnly("PNRR");
        assertThat(selections.getFirst().resultWaitRatio()).isEqualTo(1.75);
        assertThat(selections.getFirst().normalWaitRatio()).isEqualTo(1.33, org.assertj.core.data.Offset.offset(0.01));
    }

    @Test
    void dynamicModeKeepsBaseCycleWhenNoLaneReachesItsWaitThreshold() {
        QueueConfig config = config(true);
        List<QueueEntry> waiting = List.of(
                laneEntry(SchedulingLane.PRIORITY, 1, NOW.minus(Duration.ofMinutes(14))),
                laneEntry(SchedulingLane.PRIORITY, 2, NOW.minus(Duration.ofMinutes(14))),
                laneEntry(SchedulingLane.NORMAL, 3, NOW.minus(Duration.ofMinutes(44))),
                laneEntry(SchedulingLane.RESULT_REVIEW, 4, NOW.minus(Duration.ofMinutes(19))));

        var selection = ConsultationQueueScheduler.next(waiting, config, NOW);

        assertThat(selection.cyclePlan()).isEqualTo("PNR");
        assertThat(selection.reason()).isEqualTo("BASE_1_1_1");
    }

    @Test
    void equalOverdueRatiosChooseLeastRecentlyServedThenUsePnrOrderForTie() {
        QueueConfig config = config(true);
        config.setLastPriorityCalledAt(NOW.minus(Duration.ofMinutes(1)));
        config.setLastNormalCalledAt(NOW.minus(Duration.ofMinutes(5)));
        config.setLastResultReviewCalledAt(NOW.minus(Duration.ofMinutes(5)));
        List<QueueEntry> waiting = List.of(
                laneEntry(SchedulingLane.PRIORITY, 1, NOW.minus(Duration.ofMinutes(15))),
                laneEntry(SchedulingLane.PRIORITY, 2, NOW.minus(Duration.ofMinutes(15))),
                laneEntry(SchedulingLane.NORMAL, 3, NOW.minus(Duration.ofMinutes(45))),
                laneEntry(SchedulingLane.RESULT_REVIEW, 4, NOW.minus(Duration.ofMinutes(20))));

        var selection = ConsultationQueueScheduler.next(waiting, config, NOW);

        assertThat(selection.cyclePlan()).isEqualTo("PNNR");
        assertThat(selection.lane()).isEqualTo(SchedulingLane.PRIORITY);
    }

    @Test
    void adminToggleTakesEffectAtTheNextCycleBoundary() {
        QueueConfig config = config(false);
        List<QueueEntry> waiting = List.of(
                laneEntry(SchedulingLane.PRIORITY, 1, NOW.minus(Duration.ofMinutes(15))),
                laneEntry(SchedulingLane.PRIORITY, 2, NOW.minus(Duration.ofMinutes(15))),
                laneEntry(SchedulingLane.NORMAL, 3, NOW.minus(Duration.ofMinutes(45))),
                laneEntry(SchedulingLane.NORMAL, 4, NOW.minus(Duration.ofMinutes(45))),
                laneEntry(SchedulingLane.RESULT_REVIEW, 5, NOW.minus(Duration.ofMinutes(20))),
                laneEntry(SchedulingLane.RESULT_REVIEW, 6, NOW.minus(Duration.ofMinutes(20))));

        takeSelections(waiting, config, 3);
        config.setDynamicWeightsEnabled(true);

        var nextCycle = ConsultationQueueScheduler.next(waiting, config, NOW);

        assertThat(nextCycle.cyclePlan()).isEqualTo("PPNR");
        assertThat(nextCycle.policyVersion()).isEqualTo(config.getPolicyVersion());
    }

    @Test
    void nextAndPreviewCrossAnEmptyCycleTailWithoutAnEmptyCall() {
        var config = config(false);
        var first = laneEntry(SchedulingLane.NORMAL, 1, NOW.minusSeconds(60));
        var second = laneEntry(SchedulingLane.NORMAL, 2, NOW);
        assertThat(ConsultationQueueScheduler.next(List.of(first), config, NOW).entry()).isSameAs(first);
        int cursor = config.getSchedulerCycleCursor();
        assertThat(ConsultationQueueScheduler.previewNext(List.of(second), config, NOW)).isSameAs(second);
        assertThat(config.getSchedulerCycleCursor()).isEqualTo(cursor);
        assertThat(ConsultationQueueScheduler.next(List.of(second), config, NOW).entry()).isSameAs(second);
    }

    @Test
    void lateAppointmentQueuesAfterPatientWhoArrivedEarlier() {
        var late = laneEntry(SchedulingLane.NORMAL, 1, NOW);
        late.setAppointmentId(UUID.randomUUID());
        late.setScheduledStartAt(NOW.minusSeconds(3600));
        late.setLateCheckIn(true);
        var earlier = laneEntry(SchedulingLane.NORMAL, 2, NOW.minusSeconds(60));
        earlier.setScheduledStartAt(NOW.minusSeconds(60));

        assertThat(ConsultationQueueScheduler.previewNext(List.of(late, earlier), config(false), NOW))
                .isSameAs(earlier);
    }

    @Test
    void futureAppointmentDoesNotBlockEarlyInvitation() {
        var future = laneEntry(SchedulingLane.NORMAL, 1, NOW);
        future.setScheduledStartAt(NOW.plusSeconds(360));
        assertThat(ConsultationQueueScheduler.previewNext(List.of(future), config(false), NOW)).isSameAs(future);
    }

    @Test
    void togglingDynamicPolicyOnlyBoostsReviewForTheMiddleCycle() {
        var config = config(false);
        var waiting = new ArrayList<QueueEntry>();
        for (int i = 0; i < 4; i++) {
            waiting.add(laneEntry(SchedulingLane.PRIORITY, i * 3 + 1, NOW.minusSeconds(60)));
            waiting.add(laneEntry(SchedulingLane.NORMAL, i * 3 + 2, NOW.minusSeconds(60)));
            waiting.add(laneEntry(SchedulingLane.RESULT_REVIEW, i * 3 + 3, NOW.minusSeconds(1800)));
        }
        assertThat(takeSelections(waiting, config, 3)).allMatch(s -> s.cyclePlan().equals("PNR"));
        config.setDynamicWeightsEnabled(true);
        assertThat(takeSelections(waiting, config, 4)).allMatch(s -> s.cyclePlan().equals("PNRR"));
        config.setDynamicWeightsEnabled(false);
        assertThat(takeSelections(waiting, config, 3)).allMatch(s -> s.cyclePlan().equals("PNR"));
    }

    @Test void earlyArrivalAbsenceAndRequeueDoNotInflateWaitingTime() {
        var entry = laneEntry(SchedulingLane.NORMAL, 7, NOW.minusSeconds(3600));
        entry.setScheduledStartAt(NOW.minusSeconds(1800));
        entry.setAppointmentId(UUID.randomUUID());
        assertThat(ConsultationQueueScheduler.waitFrom(entry)).isEqualTo(NOW.minusSeconds(3600));
        entry.setLateCheckIn(true);
        entry.setAwaySince(NOW.minusSeconds(2400));
        assertThat(ConsultationQueueScheduler.waitFrom(entry)).isEqualTo(NOW.minusSeconds(3000));
        entry.setRequeuedAt(NOW.minusSeconds(10));
        assertThat(ConsultationQueueScheduler.waitFrom(entry)).isEqualTo(NOW.minusSeconds(10));
    }

    private QueueConfig config(boolean dynamic) {
        QueueConfig config = new QueueConfig();
        config.setDynamicWeightsEnabled(dynamic);
        config.setPriorityWaitThresholdMinutes(15);
        config.setNormalWaitThresholdMinutes(45);
        config.setResultWaitThresholdMinutes(20);
        return config;
    }

    private List<SchedulingLane> takeLanes(List<QueueEntry> waiting, QueueConfig config, int count) {
        return takeSelections(waiting, config, count).stream()
                .map(ConsultationQueueScheduler.Selection::lane)
                .toList();
    }

    private List<ConsultationQueueScheduler.Selection> takeSelections(
            List<QueueEntry> waiting, QueueConfig config, int count) {
        ArrayList<ConsultationQueueScheduler.Selection> selections = new ArrayList<>();
        for (int i = 0; i < count; i++) {
            var selection = ConsultationQueueScheduler.next(waiting, config, NOW);
            selections.add(selection);
            selection.entry().setStatus(QueueStatus.CALLED);
            config.recordLaneCall(selection.lane(), NOW);
        }
        return selections;
    }

    private QueueEntry laneEntry(SchedulingLane lane, int sequence, Instant eligibleSince) {
        QueueClass queueClass = lane == SchedulingLane.PRIORITY ? QueueClass.PRIORITY : QueueClass.NORMAL;
        ConsultationPhase phase = lane == SchedulingLane.RESULT_REVIEW
                ? ConsultationPhase.RESULT_REVIEW : ConsultationPhase.INITIAL;
        QueueEntry entry = entry(queueClass, phase, sequence);
        entry.setEligibleSinceAt(eligibleSince);
        return entry;
    }

    private QueueEntry entry(QueueClass queueClass, ConsultationPhase phase, int sequence) {
        QueueEntry entry = new QueueEntry();
        entry.setId(UUID.randomUUID());
        entry.setQueueType(QueueType.CONSULTATION);
        entry.setConsultationPhase(phase);
        entry.setQueueClass(queueClass);
        entry.setStatus(phase == ConsultationPhase.INITIAL ? QueueStatus.CHECKED_IN : QueueStatus.QUEUED);
        entry.setSequenceNumber(sequence);
        entry.setEligibleSinceAt(Instant.EPOCH.plusSeconds(sequence));
        return entry;
    }
}
