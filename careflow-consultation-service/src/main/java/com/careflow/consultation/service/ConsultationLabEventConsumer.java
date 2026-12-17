package com.careflow.consultation.service;

import com.careflow.common.event.EventEnvelope;
import com.careflow.common.exception.BusinessException;
import com.careflow.consultation.config.RabbitMQConfig;
import com.fasterxml.jackson.databind.JsonNode;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.amqp.rabbit.annotation.RabbitListener;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.util.UUID;

@Component
@RequiredArgsConstructor
@Slf4j
public class ConsultationLabEventConsumer {

    private static final String LAB_SERVICE = "lab-service";

    private final ConsultationService consultationService;

    @RabbitListener(queues = RabbitMQConfig.LAB_RESULTS_QUEUE)
    @Transactional
    public void consume(EventEnvelope envelope) {
        if (envelope == null
                || envelope.eventId() == null
                || envelope.payload() == null
                || envelope.eventVersion() != 1
                || envelope.aggregateId() == null
                || envelope.occurredAt() == null
                || !LAB_SERVICE.equals(envelope.producer())
                || !"AllRequiredResultsAvailable".equals(envelope.eventType())) {
            throw new BusinessException(422, "Invalid AllRequiredResultsAvailable event envelope");
        }
        JsonNode payload = envelope.payload();
        UUID consultationId = requiredUuid(payload, "consultationId");
        UUID patientId = requiredUuid(payload, "patientId");
        UUID orderId = requiredUuid(payload, "orderId");
        UUID reviewBatchId = requiredUuid(payload, "reviewBatchId");
        if (!orderId.equals(envelope.aggregateId())) {
            throw new BusinessException(422, "Lab result event aggregate does not match its order");
        }

        consultationService.markAwaitingReviewFromLabEvent(
                consultationId, patientId, orderId, reviewBatchId);
    }

    private UUID requiredUuid(JsonNode payload, String field) {
        if (!payload.hasNonNull(field) || payload.get(field).asText().isBlank()) {
            throw new BusinessException(422, "Missing required field: " + field);
        }
        try {
            return UUID.fromString(payload.get(field).asText());
        } catch (IllegalArgumentException exception) {
            throw new BusinessException(422, "Invalid UUID field: " + field);
        }
    }
}
