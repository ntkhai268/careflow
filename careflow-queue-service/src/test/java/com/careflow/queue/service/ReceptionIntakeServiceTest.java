package com.careflow.queue.service;

import com.careflow.common.dto.ApiResponse;
import com.careflow.common.exception.BusinessException;
import com.careflow.queue.client.*;
import com.careflow.queue.domain.*;
import com.careflow.queue.dto.ManualIntakeRequest;
import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import java.time.Instant;
import java.time.LocalDate;
import java.time.ZoneId;
import java.util.List;
import java.util.UUID;
import static org.assertj.core.api.Assertions.*;
import static org.mockito.Mockito.*;
import static org.mockito.ArgumentMatchers.*;

class ReceptionIntakeServiceTest {
    final QueueManagementService queues = mock(QueueManagementService.class);
    final DirectoryClient directory = mock(DirectoryClient.class);
    final PatientIntakeClient patients = mock(PatientIntakeClient.class);
    final ReceptionRoomClient rooms = mock(ReceptionRoomClient.class);
    final AppointmentCapacityClient capacity = mock(AppointmentCapacityClient.class);
    final ReceptionIntakeService service = new ReceptionIntakeService(queues, directory, patients, rooms, capacity);
    final UUID actor = UUID.randomUUID(), patient = UUID.randomUUID(), department = UUID.randomUUID();

    void room() {
        var config = new QueueConfig(); config.setRoomCode("ROOM-01");
        when(queues.requireLockedRoomConfig("ROOM-01", department)).thenReturn(config);
        when(queues.activeRoomCodes(department)).thenReturn(List.of("ROOM-01"));
        when(rooms.departments()).thenReturn(ApiResponse.success(List.of(
                new ReceptionRoomClient.Department(department, "NOI_TONG_QUAT", "Nội tổng quát", true))));
        when(rooms.service("GENERAL_CONSULTATION"))
                .thenReturn(ApiResponse.success(new ReceptionRoomClient.Service("GENERAL_CONSULTATION", true)));
        when(rooms.rooms()).thenReturn(ApiResponse.success(List.of(
                new ReceptionRoomClient.ReceptionRoom("ROOM-01", "CONSULTATION", true, "NOI_TONG_QUAT"))));
    }

    @Test void unassignedStaffCannotLoadPatientProfileOrCreateEntry() {
        room(); when(directory.hasStaffRoomAccess(actor, "ROOM-01")).thenReturn(ApiResponse.success(false));
        assertThatThrownBy(() -> service.intake(new ManualIntakeRequest(patient, null, department, PriorityLevel.WALK_IN), actor, "STAFF", "key", null))
                .isInstanceOf(BusinessException.class);
        verify(patients).owner(patient);
        verify(patients, never()).minimum(any(), any());
        verify(queues, never()).manualIntake(any(), any(), any(), any(), any(), any(), any(), any());
    }

    @Test void noAccountStaysNullAndCreatorIsSeparate() {
        room(); when(directory.hasStaffRoomAccess(actor, "ROOM-01")).thenReturn(ApiResponse.success(true));
        when(patients.owner(patient)).thenReturn(ApiResponse.success((UUID) null));
        when(patients.minimum(patient, "ROOM-01")).thenReturn(ApiResponse.success(
                new PatientIntakeClient.ReceptionPatient(patient, null, "Bệnh nhân demo")));
        LocalDate serviceDate = LocalDate.now(ZoneId.of("Asia/Ho_Chi_Minh"));
        Instant scheduledStart = Instant.now().plusSeconds(600);
        String timeSlot = "15:00 - 15:30";
        var option = new AppointmentCapacityClient.CapacityOption(
                "ROOM-01", "Phòng 01", timeSlot, scheduledStart, scheduledStart.plusSeconds(1800), 1, 3);
        when(capacity.options(any())).thenReturn(ApiResponse.success(List.of(option)));
        when(queues.estimateWalkInStartTimes(any())).thenReturn(List.of(
                new QueueManagementService.WalkInStartEstimate("ROOM-01", timeSlot, scheduledStart)));
        UUID reservationId = UUID.randomUUID();
        var held = new AppointmentCapacityClient.Reservation(
                reservationId, department, "NOI_TONG_QUAT", patient, "GENERAL_CONSULTATION",
                "ROOM-01", "Phòng 01", serviceDate, timeSlot, scheduledStart,
                serviceDate.plusDays(1).atStartOfDay(ZoneId.of("Asia/Ho_Chi_Minh")).toInstant(), "HELD");
        when(capacity.reserve(any(), eq("key"))).thenReturn(ApiResponse.success(held));
        when(queues.manualIntake(any(), any(), any(), any(), any(), any(), any(), any()))
                .thenThrow(new BusinessException(409, "stop after intake request"));
        assertThatThrownBy(() -> service.intake(
                new ManualIntakeRequest(patient, null, department, PriorityLevel.WALK_IN),
                actor, "STAFF", "key", null))
                .isInstanceOf(BusinessException.class)
                .hasMessage("stop after intake request");
        var request = ArgumentCaptor.forClass(ManualIntakeRequest.class);
        verify(queues).manualIntake(request.capture(), eq(actor), eq("key"), isNull(),
                eq("Bệnh nhân demo"), eq(timeSlot), eq(scheduledStart), eq(reservationId));
        assertThat(request.getValue().userId()).isNull();
    }

    @Test void clientCannotAssignAnUnrelatedOwner() {
        room(); when(patients.owner(patient)).thenReturn(ApiResponse.success(UUID.randomUUID()));
        assertThatThrownBy(() -> service.intake(new ManualIntakeRequest(patient, actor, department, PriorityLevel.WALK_IN), actor, "ADMIN", "key", null))
                .isInstanceOf(BusinessException.class);
        verify(queues, never()).manualIntake(any(), any(), any(), any(),any());
    }

    @Test void nonReceptionRoleCannotCreateEntry() {
        assertThatThrownBy(() -> service.intake(new ManualIntakeRequest(patient, null, department, PriorityLevel.WALK_IN), actor, "PATIENT", "key", null))
                .isInstanceOf(BusinessException.class);
        verifyNoInteractions(queues, patients, rooms);
    }

    @Test void emptyCapacityOptionsStillRetryTheIdempotentReservation() {
        room();
        when(directory.hasStaffRoomAccess(actor, "ROOM-01")).thenReturn(ApiResponse.success(true));
        ReceptionIntakeService retryService = new ReceptionIntakeService(queues, directory, patients, rooms, capacity);
        UUID owner = UUID.randomUUID();
        when(patients.owner(patient)).thenReturn(ApiResponse.success(owner));
        when(rooms.departments()).thenReturn(ApiResponse.success(List.of(
                new ReceptionRoomClient.Department(department, "NOI_TONG_QUAT", "Nội tổng quát", true))));
        when(rooms.service("GENERAL_CONSULTATION"))
                .thenReturn(ApiResponse.success(new ReceptionRoomClient.Service("GENERAL_CONSULTATION", true)));
        when(queues.activeRoomCodes(department)).thenReturn(List.of("ROOM-01"));
        when(rooms.rooms()).thenReturn(ApiResponse.success(List.of(
                new ReceptionRoomClient.ReceptionRoom("ROOM-01", "CONSULTATION", true, "NOI_TONG_QUAT"))));
        when(directory.hasStaffRoomAccess(actor, "ROOM-01")).thenReturn(ApiResponse.success(true));
        when(capacity.options(any())).thenReturn(ApiResponse.success(List.of()));
        when(capacity.reserve(any(), eq("retry-key"))).thenThrow(new BusinessException(409, "No capacity"));

        assertThatThrownBy(() -> retryService.intake(
                new ManualIntakeRequest(patient, null, department, PriorityLevel.WALK_IN),
                actor, "STAFF", "retry-key", null))
                .isInstanceOf(BusinessException.class)
                .hasMessage("No capacity");

        verify(capacity).reserve(any(), eq("retry-key"));
        verify(queues, never()).manualIntake(any(), any(), any(), any(), any(), any(), any(), any());
    }
}
