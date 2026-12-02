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
    @DisplayName("Trích xuất thực thể thuốc/tiếng Latin cho pg_trgm")
    void testExtractDrugOrEntityTerms() {
        List<String> terms = builder.extractDrugOrEntityTerms(
                "Điều trị viêm phổi với Levofloxacin và kiểm tra Clarithromycin",
                List.of("Cefuroxim", "Amoxicillin")
        );

        assertThat(terms)
                .contains("cefuroxim", "amoxicillin", "levofloxacin", "clarithromycin")
                .hasSizeLessThanOrEqualTo(5);
    }
}
