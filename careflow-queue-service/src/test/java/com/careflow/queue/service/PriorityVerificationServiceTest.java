package com.careflow.queue.service;
import com.careflow.common.exception.BusinessException;
import com.careflow.queue.domain.*;
import com.careflow.queue.repository.*;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;
import java.util.*;
import static org.mockito.Mockito.*;
import static org.junit.jupiter.api.Assertions.*;
class PriorityVerificationServiceTest {
 @Test void staffAdminCanSetAndRemovePriorityWithAudit() {
   var entries=mock(QueueEntryRepository.class); var configs=mock(QueueConfigRepository.class); var jdbc=mock(JdbcTemplate.class);
   var service=new PriorityVerificationService(entries,configs,null,jdbc); var id=UUID.randomUUID(); var configId=UUID.randomUUID(); var actor=UUID.randomUUID();
   var config=new QueueConfig(); config.setRoomCode("ROOM-01"); var entry=new QueueEntry(); entry.setQueueConfigId(configId); entry.setQueueType(QueueType.CONSULTATION); entry.setConsultationPhase(ConsultationPhase.INITIAL); entry.setStatus(QueueStatus.CHECKED_IN); entry.setPriorityLevel(PriorityLevel.WALK_IN); entry.setQueueClass(QueueClass.NORMAL);
   when(entries.findConfigIdForCall(id)).thenReturn(Optional.of(configId)); when(configs.findById(configId)).thenReturn(Optional.of(config)); when(configs.findByIdForUpdate(configId)).thenReturn(Optional.of(config)); when(entries.findFirstById(id)).thenReturn(Optional.of(entry));
   service.change(id,actor,"ADMIN","PREGNANT"); assertEquals(QueueClass.PRIORITY,entry.getQueueClass()); assertEquals("PREGNANT",entry.getPriorityReasonCode());
   service.change(id,actor,"ADMIN",null); assertEquals(QueueClass.NORMAL,entry.getQueueClass()); assertEquals(PriorityLevel.WALK_IN,entry.getPriorityLevel()); verify(jdbc,times(2)).update(anyString(),any(),any(),any(),any(),any());
 }
 @Test void deniesPatientAndInvalidReasonBeforeAccess(){ var service=new PriorityVerificationService(mock(QueueEntryRepository.class),mock(QueueConfigRepository.class),null,mock(JdbcTemplate.class)); assertThrows(BusinessException.class,()->service.change(UUID.randomUUID(),UUID.randomUUID(),"PATIENT","PREGNANT")); assertThrows(BusinessException.class,()->service.change(UUID.randomUUID(),UUID.randomUUID(),"ADMIN","EMERGENCY")); }

 @Test void rejectsCalledAndEmergencyAndUnauthorizedStaff(){
   var entries=mock(QueueEntryRepository.class); var configs=mock(QueueConfigRepository.class); var jdbc=mock(JdbcTemplate.class); var service=new PriorityVerificationService(entries,configs,null,jdbc);
   var id=UUID.randomUUID(); var cid=UUID.randomUUID(); var actor=UUID.randomUUID(); var config=new QueueConfig(); config.setRoomCode("ROOM-01"); var entry=new QueueEntry(); entry.setQueueConfigId(cid); entry.setQueueType(QueueType.CONSULTATION); entry.setConsultationPhase(ConsultationPhase.INITIAL); entry.setStatus(QueueStatus.CALLED); entry.setPriorityLevel(PriorityLevel.APPOINTMENT);
   when(entries.findConfigIdForCall(id)).thenReturn(Optional.of(cid)); when(configs.findById(cid)).thenReturn(Optional.of(config)); when(configs.findByIdForUpdate(cid)).thenReturn(Optional.of(config)); when(entries.findFirstById(id)).thenReturn(Optional.of(entry));
   assertThrows(BusinessException.class,()->service.change(id,actor,"ADMIN","PREGNANT"));
   entry.setStatus(QueueStatus.CHECKED_IN); entry.setPriorityLevel(PriorityLevel.EMERGENCY);
   assertThrows(BusinessException.class,()->service.change(id,actor,"ADMIN","PREGNANT"));
   assertThrows(BusinessException.class,()->service.change(id,actor,"STAFF","PREGNANT"));
   verifyNoInteractions(jdbc); verify(entries,never()).save(any());
 }
}
