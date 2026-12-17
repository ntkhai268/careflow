package com.careflow.appointment.service;

import com.careflow.appointment.repository.WalkInReservationRepository;
import lombok.extern.slf4j.Slf4j;
import org.springframework.amqp.rabbit.core.RabbitTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;

import java.util.UUID;

@Service
@Slf4j
public class ReservationReconciliation {
    private final WalkInReservationRepository reservations;
    private final RabbitTemplate rabbit;

    public ReservationReconciliation(WalkInReservationRepository reservations, RabbitTemplate rabbit) {
        this.reservations = reservations;
        this.rabbit = rabbit;
    }

    @Scheduled(fixedDelayString = "${appointment.reconciliation-ms:30000}")
    public void reconcilePending() {
        for (UUID id : reservations.pendingReconciliation()) {
            try {
                if (!reconcile(id)) break;
            } catch (RuntimeException unavailable) {
                log.warn("Capacity reconciliation deferred for {} ({})", id, unavailable.getClass().getSimpleName());
            }
        }
    }

    boolean reconcile(UUID id) {
        Object reply = rabbit.convertSendAndReceive("", "queue.capacity.reconcile", id.toString());
        if (!(reply instanceof String result)) return false;
        if ("UNUSED".equals(result)) reservations.releaseUnused(id);
        else reservations.confirmLinked(id, UUID.fromString(result));
        return true;
    }
}
