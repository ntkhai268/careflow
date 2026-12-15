package com.careflow.prescription.service;

import com.careflow.common.exception.BusinessException;
import com.careflow.prescription.model.Prescription;
import com.careflow.prescription.model.PrescriptionItem;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;

import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThatCode;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.Mockito.mock;

class PrescriptionAiReleaseGuardTest {

    private final PrescriptionAiReleaseGuard guard = new PrescriptionAiReleaseGuard(mock(JdbcTemplate.class));

    @Test
    void codedNonAiPrescriptionStillRequiresValidInstructionsAndPositiveQuantity() {
        Prescription invalid = Prescription.builder()
                .consultationId(UUID.randomUUID())
                .patientId(UUID.randomUUID())
                .doctorId(UUID.randomUUID())
                .build();
        invalid.setId(UUID.randomUUID());
        invalid.addItem(PrescriptionItem.builder()
                .medicineCode("MED001")
                .medicineName("Paracetamol 500mg")
                .unit("viên")
                .quantity(0)
                .build());

        assertThatThrownBy(() -> guard.validate(invalid))
                .isInstanceOf(BusinessException.class)
                .extracting("status").isEqualTo(422);

        Prescription valid = Prescription.builder()
                .consultationId(UUID.randomUUID())
                .patientId(UUID.randomUUID())
                .doctorId(UUID.randomUUID())
                .build();
        valid.setId(UUID.randomUUID());
        valid.addItem(PrescriptionItem.builder()
                .medicineCode("MED001")
                .medicineName("Paracetamol 500mg")
                .unit("viên")
                .dosage("1 viên / lần")
                .frequency("3 lần / ngày")
                .timing("Sau khi ăn")
                .duration(5)
                .quantity(15)
                .build());

        assertThatCode(() -> guard.validate(valid)).doesNotThrowAnyException();
    }
}
