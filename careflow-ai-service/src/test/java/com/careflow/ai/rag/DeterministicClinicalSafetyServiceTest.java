package com.careflow.ai.rag;

import com.careflow.ai.rag.ClinicalContextDecomposer.DecomposedClinicalContext;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.jdbc.core.JdbcTemplate;

import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;

class DeterministicClinicalSafetyServiceTest {

    @Test
    @DisplayName("Chuẩn hóa alias thuốc tiếng Việt gồm Sulfasalazin và Sulfadiazin")
    void testCanonicalizeSulfonamideAliases() {
        assertThat(DeterministicClinicalSafetyService.canonicalizeDrug("Sulfasalazin")).isEqualTo("sulfasalazine");
        assertThat(DeterministicClinicalSafetyService.canonicalizeDrug("Sulfadiazin")).isEqualTo("sulfadiazine");
        assertThat(DeterministicClinicalSafetyService.canonicalizeDrug("Cotrimoxazol")).isEqualTo("cotrimoxazole");
    }

    @Test
    @DisplayName("Chỉ kiểm tra dị ứng trên prescribedDrugs khi danh sách thuốc chỉ định không rỗng")
    void testResolveDrugsForAllergyCheckingPrefersPrescribedDrugs() {
        DeterministicClinicalSafetyService service = new DeterministicClinicalSafetyService(null, new ObjectMapper());
        DecomposedClinicalContext ctx = new DecomposedClinicalContext(
                "Bệnh nhân dị ứng nặng Aspirin/NSAID, có thể kê Meloxicam 15 mg hoặc Celecoxib?",
                List.of("Meloxicam", "Omeprazol"),
                List.of("Aspirin", "NSAID"),
                List.of("K29.7"),
                "", "", "", "", "", ""
        );

        List<String> drugsForAllergy = service.resolveDrugsForAllergyChecking(ctx, List.of("aspirin", "nsaid"));

        assertThat(drugsForAllergy)
                .containsExactly("meloxicam", "omeprazole")
                .doesNotContain("aspirin", "celecoxib");
    }

    @Test
    @DisplayName("Khi prescribedDrugs rỗng, loại bỏ cụm dị ứng inline và token dị ứng khỏi câu hỏi")
    void testResolveDrugsForAllergyCheckingExcludesInlineAllergyWhenPrescribedEmpty() {
        JdbcTemplate jdbcTemplate = mock(JdbcTemplate.class);
        when(jdbcTemplate.queryForList(anyString())).thenReturn(List.of(
                Map.of(
                        "drug_1_norm", "aspirin",
                        "drug_2_norm", "ibuprofen",
                        "a1", "[\"aspirin\"]",
                        "a2", "[\"ibuprofen\", \"ketorolac\"]"
                ),
                Map.of(
                        "drug_1_norm", "penicillin",
                        "drug_2_norm", "amoxicillin",
                        "a1", "[\"penicillin\"]",
                        "a2", "[\"amoxicillin\"]"
                )
        ));

        DeterministicClinicalSafetyService service = new DeterministicClinicalSafetyService(jdbcTemplate, new ObjectMapper());

        DecomposedClinicalContext noDrugPrescribedCtx = new DecomposedClinicalContext(
                "Bệnh nhân đau thượng vị tái diễn, dị ứng Aspirin/NSAID, có chỉ định nội soi không?",
                List.of(),
                List.of("Aspirin", "NSAID"),
                List.of("K29.7"),
                "", "", "", "", "", ""
        );
        assertThat(service.resolveDrugsForAllergyChecking(noDrugPrescribedCtx, List.of("aspirin", "nsaid")))
                .isEmpty();

        DecomposedClinicalContext freeTextRxCtx = new DecomposedClinicalContext(
                "Bệnh nhân dị ứng Penicillin thì có kê Amoxicillin được không?",
                List.of(),
                List.of("Penicillin"),
                List.of(),
                "", "", "", "", "", ""
        );
        assertThat(service.resolveDrugsForAllergyChecking(freeTextRxCtx, List.of("penicillin")))
                .containsExactly("amoxicillin");
    }

    @Test
    @DisplayName("Lọc bỏ Fluoroquinolon (<18 tuổi) và Doxycyclin (<8 tuổi) khỏi safeAlternatives ở bệnh nhi")
    void testPediatricAgeSafetyFilterStripsFluoroquinoloneAndDoxycycline() {
        DeterministicClinicalSafetyService service = new DeterministicClinicalSafetyService(null, new ObjectMapper());
        DeterministicClinicalSafetyService.AllergyAlert rawAlert = new DeterministicClinicalSafetyService.AllergyAlert(
                "BETA_LACTAM_PENICILLIN",
                "Kháng sinh nhóm Penicillin",
                "penicillin",
                "",
                "ACTIVE_ALLERGY_PROFILE",
                "CRITICAL_DIRECT_HIGH_CROSS",
                List.of("azithromycin", "clarithromycin", "levofloxacin", "moxifloxacin", "doxycycline"),
                "Ưu tiên Macrolid (Azithromycin, Clarithromycin) hoặc Fluoroquinolon hô hấp (Levofloxacin, Moxifloxacin) theo 4815/QĐ-BYT.",
                "51/2017/TT-BYT"
        );

        List<DeterministicClinicalSafetyService.AllergyAlert> child7 = service.applyPatientAgeSafetyFilter(List.of(rawAlert), 7);
        assertThat(child7).hasSize(1);
        assertThat(child7.getFirst().safeAlternatives())
                .containsExactly("azithromycin", "clarithromycin")
                .doesNotContain("levofloxacin", "moxifloxacin", "doxycycline");
        assertThat(child7.getFirst().clinicalGuidance())
                .contains("LƯU Ý NHI KHOA — Bệnh nhi 7 tuổi")
                .doesNotContain("hoặc Fluoroquinolon");

        List<DeterministicClinicalSafetyService.AllergyAlert> teen14 = service.applyPatientAgeSafetyFilter(List.of(rawAlert), 14);
        assertThat(teen14.getFirst().safeAlternatives())
                .containsExactly("azithromycin", "clarithromycin", "doxycycline")
                .doesNotContain("levofloxacin", "moxifloxacin");

        List<DeterministicClinicalSafetyService.AllergyAlert> adult = service.applyPatientAgeSafetyFilter(List.of(rawAlert), 45);
        assertThat(adult.getFirst().safeAlternatives()).contains("levofloxacin", "moxifloxacin", "doxycycline");
    }
}
