package com.careflow.queue.service;

import com.careflow.common.exception.BusinessException;
import com.careflow.common.exception.ResourceNotFoundException;
import com.careflow.queue.client.DirectoryClient;
import com.careflow.queue.domain.*;
import com.careflow.queue.dto.QueueConfigResponse;
import com.careflow.queue.dto.QueueEntryResponse;
import com.careflow.queue.dto.EarlyInvitationCandidateResponse;
import com.careflow.queue.repository.QueueConfigRepository;
import com.careflow.queue.repository.QueueEntryRepository;
import org.springframework.stereotype.Service;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.transaction.annotation.Transactional;

import java.time.Duration;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.Comparator;
import java.util.List;
import java.util.Set;
import java.util.UUID;

@Service
public class EarlyInvitationService {
    private static final Duration INVITATION_WINDOW = Duration.ofMinutes(2);
    private static final Duration APPOINTMENT_LOOKAHEAD = Duration.ofMinutes(10);
    private static final Duration WALK_IN_WAIT_THRESHOLD = Duration.ofMinutes(45);
    private static final ZoneId BUSINESS_ZONE = ZoneId.of("Asia/Ho_Chi_Minh");
    private static final Set<QueueStatus> ROOM_ACTIVE_STATUSES = Set.of(
            QueueStatus.CHECKED_IN, QueueStatus.QUEUED, QueueStatus.CALLED, QueueStatus.IN_PROGRESS);

    private final QueueConfigRepository configs;
    private final QueueEntryRepository entries;
    private final QueueAccessValidator accessValidator;
    private final QueueEventService events;

    public EarlyInvitationService(QueueConfigRepository configs, QueueEntryRepository entries,
                                  DirectoryClient directoryClient, QueueEventService events) {
        this.configs = configs;
        this.entries = entries;
        this.accessValidator = new QueueAccessValidator(entries, directoryClient);
        this.events = events;
    }

    @Transactional(readOnly = true)
    public EarlyInvitationCandidateResponse candidate(String roomCode, UUID actorUserId, String role) {
        accessValidator.requireRoomAccess(roomCode, actorUserId, role);
        QueueConfig config = configs.findByRoomCodeAndActiveTrue(roomCode)
                .orElseThrow(() -> new ResourceNotFoundException("QueueConfig", "roomCode", roomCode));
        Instant now = Instant.now();
        QueueEntry candidate = findCandidate(config, now);
        return candidate == null ? null : candidateResponse(candidate, now);
    }

    @Transactional
    public QueueEntryResponse invite(String roomCode, UUID entryId, UUID actorUserId, String role,
                                     String correlationId) {
        accessValidator.requireRoomAccess(roomCode, actorUserId, role);
        QueueConfig config = configs.findFirstByRoomCodeAndActiveTrue(roomCode)
                .orElseThrow(() -> new ResourceNotFoundException("QueueConfig", "roomCode", roomCode));
        Instant requestAt = Instant.now();
        QueueEntry entry = entries.findFirstById(entryId)
                .orElseThrow(() -> new ResourceNotFoundException("QueueEntry", "id", entryId));
        if (!config.getId().equals(entry.getQueueConfigId())
                || !entry.getQueueDate().equals(requestAt.atZone(BUSINESS_ZONE).toLocalDate())) {
            throw new BusinessException(409, "Lượt khám không thuộc hàng đợi đang mở của phòng");
        }
        if (entry.getEarlyInvitationStatus() == EarlyInvitationStatus.PENDING) {
            entry.expireEarlyInvitationIfDue(requestAt);
            if (entry.getEarlyInvitationStatus() == EarlyInvitationStatus.PENDING) {
                return response(entry, config);
            }
        }
        QueueEntry currentCandidate = findCandidate(config, requestAt);
        if (currentCandidate == null || !currentCandidate.getId().equals(entryId)) {
            throw new BusinessException(409, "Đề xuất mời sớm đã thay đổi; hãy tải lại hàng đợi");
        }
        if (entry.getEarlyInvitationStatus() != EarlyInvitationStatus.NOT_OFFERED) {
            throw new BusinessException(409, "Phiếu này đã được mời sớm hoặc đã từ chối lời mời");
        }
        Instant now = Instant.now();
        entry.offerEarlyInvitation(actorUserId, now, now.plus(INVITATION_WINDOW));
        entries.saveAndFlush(entry);
        events.append(entry, config, "QueueEarlyInvitationOffered", "queue.early-invitation-offered",
                correlationId, java.util.Map.of(
                        "invitedByUserId", actorUserId,
                        "invitationExpiresAt", entry.getEarlyInvitationExpiresAt()));
        return response(entry, config);
    }

    @Transactional
    public QueueEntryResponse presence(UUID entryId, UUID actorUserId, boolean present) {
        UUID configId = entries.findConfigIdForCall(entryId)
                .orElseThrow(() -> new ResourceNotFoundException("QueueEntry", "id", entryId));
        var config = configs.findByIdForUpdate(configId)
                .orElseThrow(() -> new ResourceNotFoundException("QueueConfig", "id", configId));
        var entry = entries.findFirstById(entryId)
                .orElseThrow(() -> new ResourceNotFoundException("QueueEntry", "id", entryId));
        if (!actorUserId.equals(entry.getUserId()) || !configId.equals(entry.getQueueConfigId())) {
            throw new BusinessException(403, "Không thể cập nhật phiếu này.");
        }
        entry.changePresence(present, Instant.now());
        return response(entry, config);
    }

    @Transactional
    public QueueEntryResponse respond(UUID entryId, UUID actorUserId, boolean accepted) {
        // Serialize the reply with both automatic and manual calls for this room.
        entries.findConfigIdForCall(entryId).ifPresent(configId -> configs.findByIdForUpdate(configId)
                .orElseThrow(() -> new ResourceNotFoundException("QueueConfig", "id", configId)));
        QueueEntry entry = entries.findFirstById(entryId)
                .orElseThrow(() -> new ResourceNotFoundException("QueueEntry", "id", entryId));
        if (entry.getUserId() == null || !entry.getUserId().equals(actorUserId)) {
            throw new BusinessException(403, "Phiếu khám không thuộc tài khoản hiện tại");
        }
        QueueConfig config = configs.findById(entry.getQueueConfigId())
                .orElseThrow(() -> new ResourceNotFoundException("QueueConfig", "id", entry.getQueueConfigId()));
        Instant now = Instant.now();
        if (!entry.isWaitingForCall()) {
            if (entry.getEarlyInvitationStatus() == EarlyInvitationStatus.PENDING) {
                entry.closePendingEarlyInvitation(now);
                return response(entry, config);
            }
            if (entry.getEarlyInvitationStatus() == EarlyInvitationStatus.ACCEPTED && accepted) {
                return response(entry, config);
            }
            throw new BusinessException(409, "Lượt khám không còn chờ phản hồi lời mời sớm");
        }
        if (entry.expireEarlyInvitationIfDue(now)) {
            return response(entry, config);
        }
        if (entry.getEarlyInvitationStatus() == EarlyInvitationStatus.ACCEPTED && accepted
                || entry.getEarlyInvitationStatus() == EarlyInvitationStatus.DECLINED && !accepted) {
            return response(entry, config);
        }
        if (entry.getEarlyInvitationStatus() != EarlyInvitationStatus.PENDING) {
            throw new BusinessException(409, "Lời mời sớm không còn hiệu lực");
        }
        entry.respondToEarlyInvitation(accepted, now);
        return response(entry, config);
    }

    @Scheduled(fixedDelayString = "${careflow.queue.early-invitation-expiry-scan-ms:30000}")
    @Transactional
    public void expireInvitations() {
        Instant now = Instant.now();
        entries.findAllByEarlyInvitationStatusAndEarlyInvitationExpiresAtLessThanEqual(
                        EarlyInvitationStatus.PENDING, now)
                .forEach(entry -> entry.expireEarlyInvitationIfDue(now));
    }

    private QueueEntry findCandidate(QueueConfig config, Instant now) {
        LocalDate today = now.atZone(BUSINESS_ZONE).toLocalDate();
        List<QueueEntry> active = entries.findByQueueConfigIdAndQueueDateAndStatusInOrderByEligibleSinceAtAscSequenceNumberAsc(
                config.getId(), today, ROOM_ACTIVE_STATUSES);
        if (active.stream().anyMatch(entry -> entry.getStatus() == QueueStatus.CALLED
                || entry.getStatus() == QueueStatus.IN_PROGRESS)) {
            return null;
        }
        if (active.stream().anyMatch(entry -> entry.getEarlyInvitationStatus() == EarlyInvitationStatus.PENDING
                && entry.getEarlyInvitationExpiresAt() != null
                && entry.getEarlyInvitationExpiresAt().isAfter(now))) {
            return null;
        }
        List<QueueEntry> waiting = active.stream()
                .filter(entry -> entry.getQueueType() == QueueType.CONSULTATION)
                .filter(QueueEntry::isWaitingForCall)
                .toList();
        List<QueueEntry> due = waiting.stream()
                .filter(entry -> entry.getEarlyInvitationStatus() == EarlyInvitationStatus.ACCEPTED
                        || entry.getScheduledStartAt() == null || !entry.getScheduledStartAt().isAfter(now))
                .toList();
        if (ConsultationQueueScheduler.previewNext(due, config, now) != null) {
            return null;
        }
        return waiting.stream()
                .filter(entry -> entry.getConsultationPhase() == ConsultationPhase.INITIAL)
                .filter(entry -> entry.getSchedulingLane() == SchedulingLane.NORMAL)
                .filter(entry -> entry.getUserId() != null)
                .filter(entry -> entry.getEarlyInvitationStatus() == EarlyInvitationStatus.NOT_OFFERED)
                .filter(entry -> isEligibleForEarlyInvitation(entry, now))
                .min(Comparator.comparingInt((QueueEntry entry) -> invitationTier(entry, now))
                        .thenComparing(this::invitationSortTime)
                        .thenComparing(this::eligibilityTime)
                        .thenComparingInt(QueueEntry::getSequenceNumber))
                .orElse(null);
    }

    private boolean isEligibleForEarlyInvitation(QueueEntry entry, Instant now) {
        if (entry.getAwaySince() != null) return false;
        if (isDirect(entry)) {
            return true;
        }
        return entry.getScheduledStartAt() != null
                && entry.getScheduledStartAt().isAfter(now)
                && !entry.getScheduledStartAt().isAfter(now.plus(APPOINTMENT_LOOKAHEAD));
    }

    private int invitationTier(QueueEntry entry, Instant now) {
        if (isDirect(entry) && Duration.between(eligibilityTime(entry), now).compareTo(WALK_IN_WAIT_THRESHOLD) >= 0) {
            return 0;
        }
        return isDirect(entry) ? 2 : 1;
    }

    private Instant invitationSortTime(QueueEntry entry) {
        return !isDirect(entry) && entry.getScheduledStartAt() != null
                ? entry.getScheduledStartAt()
                : eligibilityTime(entry);
    }

    private boolean isDirect(QueueEntry entry) {
        return entry.getAppointmentId() == null || entry.isLateCheckIn();
    }

    private Instant eligibilityTime(QueueEntry entry) {
        return entry.getEligibleSinceAt() != null ? entry.getEligibleSinceAt()
                : entry.getCheckedInAt() != null ? entry.getCheckedInAt() : entry.getCreatedAt();
    }

    private QueueEntryResponse response(QueueEntry entry, QueueConfig config) {
        return QueueEntryResponse.from(entry, QueueConfigResponse.from(config), null, null);
    }

    private EarlyInvitationCandidateResponse candidateResponse(QueueEntry entry, Instant now) {
        return new EarlyInvitationCandidateResponse(
                entry.getId(),
                entry.getQueueNumber(),
                entry.getPatientNameSnapshot(),
                Math.toIntExact(Math.max(0, Duration.between(eligibilityTime(entry), now).toMinutes())),
                invitationReason(entry, now));
    }

    private String invitationReason(QueueEntry entry, Instant now) {
        if (isDirect(entry) && Duration.between(eligibilityTime(entry), now).compareTo(WALK_IN_WAIT_THRESHOLD) >= 0) {
            return "Lượt trực tiếp đã chờ ít nhất 45 phút";
        }
        if (!isDirect(entry)) {
            return "Lịch hẹn bắt đầu trong 10 phút";
        }
        return "Lượt trực tiếp đã có mặt; xét theo giờ đến";
    }
}
