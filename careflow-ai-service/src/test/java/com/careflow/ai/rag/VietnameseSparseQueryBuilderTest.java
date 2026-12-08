package com.careflow.ai.rag;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class VietnameseSparseQueryBuilderTest {

    private final VietnameseSparseQueryBuilder builder = new VietnameseSparseQueryBuilder();

    @Test
    @DisplayName("Xây dựng OR tsquery sạch: lọc stopword tiếng Việt, thêm dạng không dấu và loại ký tự đặc biệt")
    void testBuildOrTsQueryRemovesStopwordsAndSpecialChars() {
        String tsQuery = builder.buildOrTsQuery("Bệnh nhân bị viêm phổi (J18.9) dùng Levofloxacin/Cefuroxim?");

        assertThat(tsQuery)
                .contains(" | ")
                .contains("viêm")
                .contains("viem")
                .contains("phổi")
                .contains("phoi")
                .contains("levofloxacin")
                .contains("cefuroxim")
                .doesNotContain("bệnh")
                .doesNotContain("nhân")
                .doesNotContain("?")
                .doesNotContain("(")
                .doesNotContain("/");
    }

    @Test
    @DisplayName("Trích xuất thực thể thuốc/tiếng Latin cho pg_trgm (tối đa 2 term, ưu tiên prescribedDrugs)")
    void testExtractDrugOrEntityTerms() {
        List<String> terms = builder.extractDrugOrEntityTerms(
                "Điều trị viêm phổi với Levofloxacin và kiểm tra Clarithromycin",
                List.of("Cefuroxim", "Amoxicillin")
        );

        assertThat(terms)
                .containsExactly("cefuroxim", "amoxicillin")
                .hasSizeLessThanOrEqualTo(2);
    }

    @Test
    @DisplayName("Loại bỏ đơn vị đo, chỉ số xét nghiệm, năm và viết tắt không phải thuốc khỏi trigram terms")
    void testExtractDrugOrEntityTermsFiltersClinicalUnitsAndNumbers() {
        List<String> terms = builder.extractDrugOrEntityTerms(
                "Bệnh nhân HbA1c 8.5 mmol/L, HA 150/90 mmHg, SpO2 94%, CURB-65 2020 kê Metformin và Clarithromycin",
                List.of()
        );

        assertThat(terms)
                .containsExactly("metformin", "clarithromycin")
                .doesNotContain("hba1c", "mmol", "mmhg", "spo2", "curb", "2020")
                .hasSizeLessThanOrEqualTo(2);
    }
}
