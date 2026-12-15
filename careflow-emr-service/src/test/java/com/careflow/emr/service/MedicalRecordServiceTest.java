package com.careflow.emr.service;

import com.careflow.emr.client.ConsultationClient;
import com.careflow.emr.client.LabClient;
import com.careflow.emr.client.PatientClient;
import com.careflow.emr.client.PrescriptionClient;
import com.careflow.emr.dto.request.CreateMedicalRecordRequest;
import com.careflow.emr.mapper.MedicalRecordMapper;
import com.careflow.emr.model.MedicalRecord;
import com.careflow.emr.repository.MedicalRecordRepository;
import org.junit.jupiter.api.Test;

import java.time.Year;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class MedicalRecordServiceTest {

    @Test
    void createMedicalRecordUsesSequenceInsteadOfTableCount() {
        MedicalRecordRepository repo = mock(MedicalRecordRepository.class);
        UUID patientId = UUID.randomUUID();
        when(repo.existsByPatientId(patientId)).thenReturn(false);
        when(repo.nextRecordNumberSequence()).thenReturn(42L);
        when(repo.save(any(MedicalRecord.class))).thenAnswer(inv -> inv.getArgument(0));

        MedicalRecordService service = new MedicalRecordService(
                repo, new MedicalRecordMapper(),
                mock(PatientClient.class), mock(ConsultationClient.class),
                mock(PrescriptionClient.class), mock(LabClient.class));

        var req = CreateMedicalRecordRequest.builder()
                .patientId(patientId)
                .bloodType("O Rh+")
                .medicalHistory("Không")
                .build();

        var response = service.createMedicalRecord(req);

        assertThat(response.getRecordNumber()).isEqualTo("EMR-" + Year.now().getValue() + "-000042");
        verify(repo).nextRecordNumberSequence();
        verify(repo, never()).count();
    }
}
