package com.careflow.consultation.config;

import org.junit.jupiter.api.Test;
import org.mockito.ArgumentCaptor;
import org.springframework.jdbc.core.JdbcTemplate;

import java.util.List;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

class DataInitializerTest {
    @Test
    void historicalConsultationsAreNotLinkedToTodaysAppointments() {
        var jdbc = mock(JdbcTemplate.class);
        when(jdbc.queryForObject(anyString(), eq(Integer.class), any(Object[].class))).thenReturn(0);

        new DataInitializer(jdbc).run();

        var sql = ArgumentCaptor.forClass(String.class);
        var parameters = ArgumentCaptor.forClass(Object[].class);
        verify(jdbc, times(3)).update(sql.capture(), parameters.capture());
        List<String> statements = sql.getAllValues();
        List<Object[]> values = parameters.getAllValues();

        int historicalAnh = indexOfId(values, "c0000001-0000-0000-0000-000000000001");
        int historicalMai = indexOfId(values, "c0000001-0000-0000-0000-000000000002");
        int activeConsultation = indexOfId(values, "c0000001-0000-0000-0000-000000000099");
        assertThat(statements.get(historicalAnh)).contains("NULL, 38.2");
        assertThat(statements.get(historicalMai)).contains("NULL, 36.6");
        assertThat(values.get(activeConsultation))
                .contains(UUID.fromString("a0000001-0000-0000-0000-000000000001"));
    }

    private int indexOfId(List<Object[]> rows, String id) {
        UUID expected = UUID.fromString(id);
        for (int index = 0; index < rows.size(); index++) {
            if (expected.equals(rows.get(index)[0])) {
                return index;
            }
        }
        throw new AssertionError("Missing consultation fixture " + id);
    }
}
