package com.careflow.ai.rag;

import com.careflow.ai.rag.ClinicalContextDecomposer.DecomposedClinicalContext;
import com.careflow.ai.rag.DeterministicClinicalSafetyService.DeterministicSafetyResult;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest(properties = {
        "careflow.rag.enabled=true",
        "eureka.client.enabled=false",
        "spring.cloud.discovery.enabled=false"
})
@EnabledIfEnvironmentVariable(named = "R6_DB_TESTS", matches = "1")
class DeterministicClinicalSafetyIntegrationTest {

    @Autowired
    private DeterministicClinicalSafetyService safetyService;

    @Autowired
    private ClinicalContextDecomposer decomposer;

    @Test
    @DisplayName("PostgreSQL 5433 Layer-2 DDI: bắt chính xác Clarithromycin + Simvastatin và Acitretin + Doxycyclin")
    void testExactDdiRulesLookup() {
        DecomposedClinicalContext ctx1 = decomposer.decompose(
                "Kiểm tra tương tác thuốc",
                "Thuốc đang chỉ định: Clarithromycin (500mg ngày 2 lần); Simvastatin (20mg tối)"
        );
        DeterministicSafetyResult res1 = safetyService.evaluate(ctx1);
        assertThat(res1.ddiAlerts()).isNotEmpty();
        assertThat(res1.ddiAlerts()).anySatisfy(a -> {
            assertThat(a.severity()).isEqualTo("CONTRAINDICATED");
            assertThat(a.drug1() + " " + a.drug2()).containsIgnoringCase("clarithromycin");
            assertThat(a.drug1() + " " + a.drug2()).containsIgnoringCase("simvastatin");
        });

        DecomposedClinicalContext ctx2 = decomposer.decompose(
                "Kê Acitretin với Doxycyclin được không?",
                null,
                List.of("Acitretin", "Doxycyclin"),
                null,
                null
        );
        DeterministicSafetyResult res2 = safetyService.evaluate(ctx2);
        assertThat(res2.ddiAlerts()).isNotEmpty();
        assertThat(res2.ddiAlerts()).anySatisfy(a ->
                assertThat(a.consequence().toLowerCase()).contains("nội sọ")
        );
    }

    @Test
    @DisplayName("PostgreSQL 5433 Layer-2 Allergy: phân biệt DIRECT_CONTRAINDICATED và CROSS_REACTIVE_CAUTION")
    void testAllergyCrossReactivityLookup() {
        DecomposedClinicalContext directCtx = decomposer.decompose(
                "Kê Amoxicillin",
                "Dị ứng: Penicillin (CRITICAL) | Thuốc đang chỉ định: Amoxicillin 500mg"
        );
        DeterministicSafetyResult directRes = safetyService.evaluate(directCtx);
        assertThat(directRes.allergyAlerts())
                .anyMatch(a -> "DIRECT_CONTRAINDICATED".equals(a.relationType())
                        && "BETA_LACTAM_PENICILLIN".equals(a.groupCode()));

        DecomposedClinicalContext crossCtx = decomposer.decompose(
                "Kê Cefuroxim",
                "Dị ứng: Penicillin (CRITICAL) | Thuốc đang chỉ định: Cefuroxim 500mg"
        );
        DeterministicSafetyResult crossRes = safetyService.evaluate(crossCtx);
        assertThat(crossRes.allergyAlerts())
                .anySatisfy(a -> {
                    assertThat(a.relationType()).isEqualTo("CROSS_REACTIVE_CAUTION");
                    assertThat(a.safeAlternatives()).contains("azithromycin", "levofloxacin");
                });
    }

    @Test
    @DisplayName("PostgreSQL 5433 Layer-2 ICD-10: tra cứu exact code K21.9 và trigram tiếng Việt không dấu")
    void testIcd10DictionaryLookup() {
        DecomposedClinicalContext exactCtx = decomposer.decompose("Mã bệnh K21.9 là gì?", null);
        DeterministicSafetyResult exactRes = safetyService.evaluate(exactCtx);
        assertThat(exactRes.icd10Matches())
                .anyMatch(m -> "K21.9".equals(m.icd10Code()) && "EXACT_CODE".equals(m.matchType()));

        DecomposedClinicalContext trgmCtx = decomposer.decompose(
                "Tư vấn chẩn đoán",
                "Chẩn đoán: trào ngược dạ dày thực quản"
        );
        DeterministicSafetyResult trgmRes = safetyService.evaluate(trgmCtx);
        assertThat(trgmRes.icd10Matches())
                .anyMatch(m -> m.icd10Code().startsWith("K21") && "TRIGRAM_NAME".equals(m.matchType()));
    }
}
