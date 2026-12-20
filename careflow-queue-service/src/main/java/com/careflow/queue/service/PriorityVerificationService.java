package com.careflow.queue.service;

import com.careflow.common.exception.BusinessException;
import com.careflow.queue.client.DirectoryClient;
import com.careflow.queue.domain.*;
import com.careflow.queue.repository.QueueConfigRepository;
import com.careflow.queue.repository.QueueEntryRepository;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.util.Set;
import java.util.UUID;

@Service
public class PriorityVerificationService {
    private static final Set<String> REASONS = Set.of("AGE_UNDER_6", "AGE_75_PLUS", "PREGNANT", "DISABILITY_SEVERE", "DISABILITY_VERY_SEVERE", "MERITORIOUS");
    private final QueueEntryRepository entries;
    private final QueueConfigRepository configs;
    private final QueueAccessValidator access;
    private final JdbcTemplate jdbc;
    public PriorityVerificationService(QueueEntryRepository entries, QueueConfigRepository configs, DirectoryClient directory, JdbcTemplate jdbc) {
        this.entries=entries; this.configs=configs; this.access=new QueueAccessValidator(entries,directory); this.jdbc=jdbc;
    }
    @Transactional
    public void change(UUID id, UUID actor, String role, String reason) {
        if (!"STAFF".equals(role) && !"ADMIN".equals(role)) throw new BusinessException(403,"Không có quyền xác nhận ưu tiên.");
        if (reason != null && !REASONS.contains(reason)) throw new BusinessException(400,"Lý do ưu tiên không hợp lệ.");
        UUID configId=entries.findConfigIdForCall(id).orElseThrow(() -> new BusinessException(404,"Không tìm thấy lượt khám."));
        QueueConfig config=configs.findById(configId).orElseThrow(() -> new BusinessException(404,"Không tìm thấy phòng khám."));
        access.requireRoomAccess(config.getRoomCode(),actor,role);
        configs.findByIdForUpdate(configId).orElseThrow(() -> new BusinessException(404,"Không tìm thấy phòng khám."));
        QueueEntry entry=entries.findFirstById(id).orElseThrow(() -> new BusinessException(404,"Không tìm thấy lượt khám."));
        if (!configId.equals(entry.getQueueConfigId()) || entry.getQueueType()!=QueueType.CONSULTATION || entry.getConsultationPhase()!=ConsultationPhase.INITIAL || entry.getPriorityLevel()==PriorityLevel.EMERGENCY || !Set.of(QueueStatus.WAITING,QueueStatus.CHECKED_IN,QueueStatus.QUEUED).contains(entry.getStatus())) throw new BusinessException(409,"Không thể thay đổi ưu tiên của lượt này.");
        String previous=entry.getPriorityReasonCode();
        if (reason==null && entry.getQueueClass()!=QueueClass.PRIORITY) return;
        if (reason!=null && reason.equals(previous) && entry.getQueueClass()==QueueClass.PRIORITY) return;
        entry.setQueueClass(reason==null ? QueueClass.NORMAL : QueueClass.PRIORITY);
        entry.setPriorityLevel(reason==null ? (entry.getAppointmentId()==null ? PriorityLevel.WALK_IN : PriorityLevel.APPOINTMENT) : PriorityLevel.PRIORITY);
        entry.setPriorityReasonCode(reason);
        entries.save(entry);
        jdbc.update("insert into queue.priority_verification_audit(id,entry_id,actor_id,old_reason,new_reason) values (?,?,?,?,?)",UUID.randomUUID(),id,actor,previous,reason);
    }
}
