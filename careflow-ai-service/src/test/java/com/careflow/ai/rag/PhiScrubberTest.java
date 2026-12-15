package com.careflow.ai.rag;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;

class PhiScrubberTest {

    @Test
    @DisplayName("PhiScrubber: loại bỏ họ tên, SĐT, CCCD, địa chỉ, BHYT, UUID nhưng giữ tuổi/giới tính và thông tin lâm sàng")
    void scrubsIdentifyingSegmentsAndNumbersFromPipePageData() {
        UUID consultationId = UUID.randomUUID();
        String rawPageData = "Bệnh nhân: Nguyễn Văn An (Nam, 62 tuổi) | "
                + "Họ tên: Nguyễn Văn An | "
                + "SĐT: 0912345678 | "
                + "CCCD: 079064001234 | "
                + "Địa chỉ: 123 Nguyễn Trãi, Q1 | "
                + "BHYT: HS4791234567890 | "
                + "Triệu chứng: Sốt cao, ho đờm vàng, mã cũ " + consultationId + " | "
                + "Sinh hiệu: Huyết áp 140/90, Mạch 92 lần/phút";

        String scrubbed = PhiScrubber.scrubPageData(rawPageData);

        assertThat(scrubbed)
                .doesNotContain("Nguyễn Văn An")
                .doesNotContain("0912345678")
                .doesNotContain("079064001234")
                .doesNotContain("123 Nguyễn Trãi")
                .doesNotContain("HS4791234567890")
                .doesNotContain(consultationId.toString())
                .contains("Bệnh nhân: Nam, 62 tuổi")
                .contains("Triệu chứng: Sốt cao, ho đờm vàng, mã cũ [ID]")
                .contains("Sinh hiệu: Huyết áp 140/90, Mạch 92 lần/phút");
    }

    @Test
    @DisplayName("PhiScrubber: làm sạch JSON pageData fallback và giữ nguyên liều thuốc / mã ICD-10")
    void scrubsJsonPageDataAndPreservesClinicalDosages() {
        String rawJson = "Dữ liệu ca khám: {\"fullName\":\"Trần Thị Bình\",\"phone\":\"0987654321\",\"symptoms\":\"Ho khan 3 ngày, dùng Paracetamol 500mg ngày 3 lần\",\"icd10Code\":\"J06.9\"}";

        String scrubbed = PhiScrubber.scrubPageData(rawJson);

        assertThat(scrubbed)
                .doesNotContain("Trần Thị Bình")
                .doesNotContain("0987654321")
                .contains("Paracetamol 500mg")
                .contains("J06.9");
    }

    @Test
    @DisplayName("PhiScrubber: che SĐT, CCCD, UUID trong câu hỏi nhưng không làm hỏng liều thuốc và số quyết định BYT")
    void masksIdentifiersInQuestionWithoutCorruptingClinicalNumbers() {
        String question = "Bệnh nhân SĐT 0909123456 CCCD 079199001122 dùng Levofloxacin 750mg theo 4815/QĐ-BYT được không?";

        String masked = PhiScrubber.maskIdentifiers(question);

        assertThat(masked)
                .doesNotContain("0909123456")
                .doesNotContain("079199001122")
                .contains("[PHONE]")
                .contains("[ID_NUMBER]")
                .contains("750mg")
                .contains("4815/QĐ-BYT");
    }
}
