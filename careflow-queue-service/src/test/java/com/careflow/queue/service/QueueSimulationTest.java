package com.careflow.queue.service;

import com.careflow.queue.domain.*;
import org.junit.jupiter.api.Test;

import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Instant;
import java.util.*;

import static org.assertj.core.api.Assertions.assertThat;

class QueueSimulationTest {
    enum Policy { FIFO, FIXED, DYNAMIC }
    enum Group { BOOKED, DIRECT, REVIEW }
    record Visit(QueueEntry entry, Group group, int arrival, int minutes, boolean miss) {}
    record Sample(Group group, int waitMinutes, int error, boolean onTime) {}
    private static final int CLOSE = 480;
    private static final Comparator<QueueEntry> FIFO = Comparator.comparing(QueueEntry::getEligibleSinceAt)
            .thenComparingInt(QueueEntry::getSequenceNumber);

    @Test void compareSameWorkloadAcrossPolicies() throws Exception {
        var lines = new ArrayList<String>();
        lines.add("visits,seed,mode,policy,group,served,unserved,median_min,p95_min,max_min,on_time_pct,eta_mae_min");
        for (int size : List.of(100, 500, 1000)) {
            for (int seed : List.of(17, 42, 91)) {
                for (boolean manual : List.of(false, true)) {
                    for (var policy : Policy.values()) {
                        var samples = new ArrayList<Sample>();
                        for (int room = 0; room < size / 50; room++) {
                            simulate(new Random(seed * 1000L + room), policy, manual, samples);
                        }
                        assertThat(samples).hasSize(size);
                        for (var group : Group.values()) {
                            var all = samples.stream().filter(s -> s.group() == group).toList();
                            var served = all.stream().filter(s -> s.waitMinutes() >= 0).toList();
                            var waits = served.stream().mapToInt(Sample::waitMinutes).sorted().toArray();
                            assertThat(waits).isNotEmpty();
                            String onTime = group != Group.BOOKED ? "" : String.format(Locale.ROOT, "%.2f",
                                    100.0 * served.stream().filter(Sample::onTime).count() / all.size());
                            lines.add(String.format(Locale.ROOT, "%d,%d,%s,%s,%s,%d,%d,%d,%d,%d,%s,%.2f",
                                    size, seed, manual ? "MANUAL" : "AUTO", policy, group, served.size(),
                                    all.size() - served.size(), waits[(waits.length - 1) / 2],
                                    waits[(int) Math.ceil(waits.length * .95) - 1], waits[waits.length - 1],
                                    onTime, served.stream().mapToInt(Sample::error).average().orElseThrow()));
                        }
                    }
                }
            }
        }
        Files.createDirectories(Path.of("target"));
        Files.write(Path.of("target", "queue-simulation.csv"), lines);
    }

    private void simulate(Random random, Policy policy, boolean manual, List<Sample> samples) {
        var config = new QueueConfig();
        config.setDynamicWeightsEnabled(policy == Policy.DYNAMIC);
        config.setAvgConsultationMinutes(10);
        var visits = new LinkedHashMap<UUID, Visit>();
        for (int i = 0; i < 50; i++) {
            int kind = random.nextInt(10);
            Group group = kind < 5 ? Group.BOOKED : kind < 8 ? Group.DIRECT : Group.REVIEW;
            int slot = 30 * random.nextInt(15);
            int arrival = group == Group.BOOKED ? Math.max(0, slot - random.nextInt(11)) : random.nextInt(450);
            QueueEntry entry = new QueueEntry();
            entry.setId(new UUID(0, i + 1));
            entry.setSequenceNumber(i + 1);
            entry.setQueueType(QueueType.CONSULTATION);
            entry.setConsultationPhase(group == Group.REVIEW ? ConsultationPhase.RESULT_REVIEW : ConsultationPhase.INITIAL);
            entry.setQueueClass(group != Group.REVIEW && random.nextInt(8) == 0 ? QueueClass.PRIORITY : QueueClass.NORMAL);
            entry.setStatus(group == Group.REVIEW ? QueueStatus.QUEUED : QueueStatus.CHECKED_IN);
            entry.setEligibleSinceAt(at(arrival));
            if (group == Group.BOOKED) {
                entry.setAppointmentId(entry.getId());
                entry.setScheduledStartAt(at(slot));
            }
            int duration = group == Group.REVIEW ? 3 + random.nextInt(5) : 6 + random.nextInt(10);
            visits.put(entry.getId(), new Visit(entry, group, arrival, duration, random.nextInt(30) == 0));
        }

        var forecast = new HashMap<UUID, Instant>();
        var missed = new HashSet<UUID>();
        int calls = 0;
        for (int minute = 0; minute < CLOSE && !visits.isEmpty();) {
            var now = at(minute);
            var waiting = visits.values().stream().map(Visit::entry)
                    .filter(e -> !e.getEligibleSinceAt().isAfter(now)).toList();
            var eligible = waiting.stream().filter(e -> ConsultationQueueScheduler.isCallEligible(e, now))
                    .sorted(FIFO).toList();
            if (eligible.isEmpty()) { minute++; continue; }
            if (policy == Policy.FIFO) {
                var remaining = new ArrayList<>(waiting);
                Instant cursor = now;
                while (!remaining.isEmpty()) {
                    Instant start = cursor;
                    var next = remaining.stream().filter(e -> ConsultationQueueScheduler.isCallEligible(e, start))
                            .min(FIFO).orElse(null);
                    if (next == null) {
                        cursor = remaining.stream().map(QueueEntry::getScheduledStartAt).min(Instant::compareTo).orElseThrow();
                        continue;
                    }
                    forecast.putIfAbsent(next.getId(), cursor);
                    cursor = cursor.plusSeconds(visits.get(next.getId()).group() == Group.REVIEW ? 300 : 600);
                    remaining.remove(next);
                }
            } else {
                ConsultationQueueScheduler.schedule(waiting, config, now, 10)
                        .forEach(e -> forecast.putIfAbsent(e.entryId(), e.projectedStartAt()));
            }
            QueueEntry selected;
            calls++;
            if (manual && calls % 5 == 0) {
                selected = eligible.getLast();
                if (policy != Policy.FIFO) ConsultationQueueScheduler.markManualSelection(
                        waiting, config, selected.getSchedulingLane(), now);
            } else {
                selected = policy == Policy.FIFO ? eligible.getFirst()
                        : ConsultationQueueScheduler.next(waiting, config, now).entry();
            }
            assertThat(eligible).contains(selected);
            config.recordLaneCall(selected.getSchedulingLane(), now);
            var visit = visits.get(selected.getId());
            if (visit.miss() && missed.add(selected.getId())) {
                selected.setEligibleSinceAt(at(minute + 10));
                minute++;
                continue;
            }
            visits.remove(selected.getId());
            var eta = Objects.requireNonNull(forecast.get(selected.getId()));
            samples.add(new Sample(visit.group(), minute - visit.arrival(),
                    (int) Math.abs(eta.getEpochSecond() / 60 - minute),
                    visit.group() == Group.BOOKED && now.isBefore(selected.getScheduledStartAt().plusSeconds(1800))));
            minute += visit.minutes();
        }
        visits.values().forEach(v -> samples.add(new Sample(v.group(), -1, -1, false)));
    }

    private static Instant at(int minute) { return Instant.ofEpochSecond(minute * 60L); }
}
