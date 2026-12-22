package com.careflow.consultation.mapper;

import com.careflow.consultation.dto.request.UpdateConsultationRequest;
import com.careflow.consultation.model.Consultation;
import org.junit.jupiter.api.Test;
import java.math.BigDecimal;
import java.util.Set;
import static com.careflow.consultation.dto.request.UpdateConsultationRequest.VitalField.*;
import static org.assertj.core.api.Assertions.assertThat;

class ConsultationVitalClearTest {
    @Test void clearsOnlyExplicitVitalsAndPreservesOmittedValues() {
        var entity = Consultation.builder().temperature(new BigDecimal("37.2")).bloodPressure("120/80").heartRate(75).spo2(98).height(new BigDecimal("170")).weight(new BigDecimal("60")).build();
        var req = UpdateConsultationRequest.builder().clearVitals(Set.of(TEMPERATURE, BLOOD_PRESSURE, SPO2)).build();
        new ConsultationMapper().updateEntityFromRequest(req, entity);
        assertThat(entity.getTemperature()).isNull();
        assertThat(entity.getBloodPressure()).isNull();
        assertThat(entity.getSpo2()).isNull();
        assertThat(entity.getHeartRate()).isEqualTo(75);
        assertThat(entity.getHeight()).isEqualByComparingTo("170");
        assertThat(entity.getWeight()).isEqualByComparingTo("60");
    }
    @Test void jsonExplicitlyIdentifiesFieldsToClear() throws Exception {
        var mapper = new com.fasterxml.jackson.databind.ObjectMapper();
        var request = mapper.readValue("{\"clearVitals\":[\"TEMPERATURE\",\"SPO2\"]}", UpdateConsultationRequest.class);
        assertThat(request.getClearVitals()).containsExactlyInAnyOrder(TEMPERATURE, SPO2);
    }
    @Test void existingPartialUpdatesRemainUnchanged() {
        var entity = Consultation.builder().heartRate(75).build();
        new ConsultationMapper().updateEntityFromRequest(UpdateConsultationRequest.builder().diagnosis("test").build(), entity);
        assertThat(entity.getHeartRate()).isEqualTo(75);
    }
}
