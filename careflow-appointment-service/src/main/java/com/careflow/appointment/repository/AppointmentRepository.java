package com.careflow.appointment.repository;

import com.careflow.appointment.model.Appointment;
import com.careflow.appointment.model.AppointmentStatus;
import com.careflow.appointment.model.Department;
import jakarta.persistence.LockModeType;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

import java.time.LocalDate;
import java.util.List;
import java.util.UUID;

@Repository
public interface AppointmentRepository extends JpaRepository<Appointment, UUID> {

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select a from Appointment a where a.id = :id")
    java.util.Optional<Appointment> findByIdForUpdate(@Param("id") UUID id);

    List<Appointment> findByPatientIdOrderByAppointmentDateDesc(UUID patientId);
    List<Appointment> findByPatientIdAndOwnerUserIdOrderByAppointmentDateDesc(
            UUID patientId, UUID ownerUserId);

    List<Appointment> findByDepartmentAndAppointmentDateOrderByTimeSlot(
            Department department, LocalDate appointmentDate);

    List<Appointment> findByStatusOrderByCreatedAtAsc(AppointmentStatus status);

    List<Appointment> findByAppointmentDateAndStatusOrderByTimeSlot(
            LocalDate appointmentDate, AppointmentStatus status);

    List<Appointment> findByRoomIdAndAppointmentDateAndStatusNot(
            String roomId, LocalDate appointmentDate, AppointmentStatus status);

    long countByRoomIdAndAppointmentDateAndTimeSlotAndStatusNot(
            String roomId, LocalDate appointmentDate, String timeSlot, AppointmentStatus status);

    boolean existsByPatientIdAndAppointmentDateAndTimeSlotAndStatusNot(
            UUID patientId, LocalDate appointmentDate, String timeSlot, AppointmentStatus status);
}
