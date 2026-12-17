package com.careflow.lab.repository;

import com.careflow.lab.model.LabOrder;
import org.springframework.data.jpa.repository.JpaRepository;

import java.util.List;
import java.util.UUID;

public interface LabOrderRepository extends JpaRepository<LabOrder, UUID> {
    @org.springframework.data.jpa.repository.Lock(jakarta.persistence.LockModeType.PESSIMISTIC_WRITE)
    @org.springframework.data.jpa.repository.Query("""
            select o from LabOrder o where o.consultationId =
                (select target.consultationId from LabOrder target where target.id = :orderId)
            order by o.id
            """)
    List<LabOrder> lockConsultationOrders(@org.springframework.data.repository.query.Param("orderId") UUID orderId);

    List<LabOrder> findByConsultationIdOrderByCreatedAtDesc(UUID consultationId);
    List<LabOrder> findByPatientIdOrderByCreatedAtDesc(UUID patientId);
}
