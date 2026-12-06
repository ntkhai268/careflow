package com.careflow.ai.rag;

import com.careflow.ai.rag.ClinicalContextDecomposer.DecomposedClinicalContext;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

class ClinicalContextDecomposerTest {

    private final ClinicalContextDecomposer decomposer = new ClinicalContextDecomposer();

    @Test
    @DisplayName("Pipe-delimited pageData: tách sạch triệu chứng, chẩn đoán, thuốc, dị ứng, ICD-10 và bỏ boilerplate bệnh nhân")
    void testDecomposePipeDelimitedPageData() {
        String pageData = "Triệu chứng: Ho khạc đờm xanh, sốt 38.8 độ | "
                + "Chẩn đoán: Viêm phổi cộng đồng (J18.9) | "
                + "Bệnh nhân: Nguyễn Văn A (Nam, 62 tuổi) | "
                + "Dị ứng: Penicillin (CRITICAL); Không rõ | "
                + "Tiền sử bệnh: Tăng huyết áp, suy thận mạn N18.3 | "
                + "Sinh hiệu: Huyết áp: 150/90, Mạch: 92 lần/phút, Nhiệt độ: 38.8°C | "
                + "Thuốc đang chỉ định: Amoxicillin + Acid clavulanic (1000mg/62.5mg uống ngày 2 lần); Clarithromycin (500mg uống sáng tối); Simvastatin (20mg tối)";

        DecomposedClinicalContext ctx = decomposer.decompose(
                "Bệnh nhân này chọn kháng sinh gì an toàn?",
                pageData
        );

        assertThat(ctx.cleanQuestion()).isEqualTo("Bệnh nhân này chọn kháng sinh gì an toàn?");
        assertThat(ctx.patientAgeYears()).isEqualTo(62);
        assertThat(ctx.isPediatric()).isFalse();
        assertThat(ctx.symptoms()).contains("Ho khạc đờm xanh");
        assertThat(ctx.diagnosis()).contains("Viêm phổi cộng đồng");
        assertThat(ctx.allergies()).containsExactly("Penicillin");
        assertThat(ctx.icd10Codes()).containsExactlyInAnyOrder("J18.9", "N18.3");
        assertThat(ctx.prescribedDrugs()).contains(
                "Amoxicillin + Acid clavulanic",
                "Amoxicillin",
                "Acid clavulanic",
                "Clarithromycin",
                "Simvastatin"
        );
        assertThat(ctx.retrievalQuery())
                .contains("kháng sinh gì an toàn")
                .contains("Viêm phổi cộng đồng")
                .contains("Ho khạc đờm xanh")
                .doesNotContain("Nguyễn Văn A")
                .doesNotContain("Thuốc đang chỉ định")
                .doesNotContain("Sinh hiệu");
    }

    @Test
    @DisplayName("JSON pageData: parse đúng cấu trúc từ AiClinicalController fallback")
    void testDecomposeJsonPageData() {
        String jsonPageData = "Dữ liệu ca khám: {\"symptoms\":\"Đau thượng vị, ợ chua\",\"diagnosis\":\"Trào ngược dạ dày\",\"icd10Code\":\"K21.9\",\"allergyNotes\":\"Aspirin (HIGH)\",\"prescribedDrugs\":\"Omeprazol 20mg ngày 1 lần\",\"bloodPressure\":\"120/80\"}";

        DecomposedClinicalContext ctx = decomposer.decompose("Tư vấn phác đồ điều trị GERD", jsonPageData);

        assertThat(ctx.symptoms()).isEqualTo("Đau thượng vị, ợ chua");
        assertThat(ctx.diagnosis()).isEqualTo("Trào ngược dạ dày");
        assertThat(ctx.icd10Codes()).containsExactly("K21.9");
        assertThat(ctx.allergies()).containsExactly("Aspirin");
        assertThat(ctx.prescribedDrugs()).containsExactly("Omeprazol");
        assertThat(ctx.vitals()).contains("Huyết áp: 120/80");
        assertThat(ctx.retrievalQuery())
                .doesNotContain("{")
                .doesNotContain("bloodPressure");
    }

    @Test
    @DisplayName("Explicit overrides: hợp nhất thuốc, dị ứng, ICD-10 truyền trực tiếp")
    void testDecomposeWithExplicitOverrides() {
        DecomposedClinicalContext ctx = decomposer.decompose(
                "Kiểm tra an toàn kê đơn",
                null,
                List.of("Clarithromycin 500mg", "Simvastatin 40mg"),
                List.of("Penicillin (Phản vệ độ III)"),
                List.of("j18.0")
        );

        assertThat(ctx.prescribedDrugs()).containsExactly("Clarithromycin", "Simvastatin");
        assertThat(ctx.allergies()).containsExactly("Penicillin");
        assertThat(ctx.icd10Codes()).containsExactly("J18.0");
    }

    @Test
    void standaloneSpecificQuestionDoesNotInheritUnrelatedEncounterDiagnosis() {
        DecomposedClinicalContext ctx = decomposer.decompose(
                "Phác đồ điều trị ung thư phổi di căn não là gì?",
                "Triệu chứng: Ho khan và đau họng | Chẩn đoán: Viêm mũi họng cấp | Mã ICD: J00"
        );

        assertThat(ctx.retrievalQuery()).isEqualTo(ctx.cleanQuestion());
        assertThat(ctx.retrievalQuery()).doesNotContain("Viêm mũi họng", "J00", "Ho khan");
    }

    @Test
    void underspecifiedFollowUpQuestionUsesCurrentEncounterContext() {
        DecomposedClinicalContext ctx = decomposer.decompose(
                "Nên làm gì tiếp theo?",
                "Triệu chứng: Ho sốt | Chẩn đoán: Viêm phổi cộng đồng"
        );

        assertThat(ctx.retrievalQuery()).contains("Viêm phổi cộng đồng", "Ho sốt");
    }

    @Test
    @DisplayName("Trích xuất tuổi bệnh nhi từ pageData và câu hỏi để áp dụng giới hạn kháng sinh nhi khoa")
    void extractsPediatricAgeFromPageDataAndQuestion() {
        DecomposedClinicalContext pipePediatric = decomposer.decompose(
                "Nguyên tắc chọn kháng sinh cho trẻ là gì?",
                "Bệnh nhân: Phạm Đức Anh, Nam, 7 tuổi, 22 kg | Chẩn đoán: Viêm amiđan cấp | Dị ứng: Penicillin"
        );
        assertThat(pipePediatric.patientAgeYears()).isEqualTo(7);
        assertThat(pipePediatric.isPediatric()).isTrue();
        assertThat(pipePediatric.retrievalQuery()).doesNotContain("Phạm Đức Anh");

        DecomposedClinicalContext questionPediatric = decomposer.decompose(
                "Bệnh nhi 6 tháng tuổi sốt cao dùng thuốc gì?",
                null
        );
        assertThat(questionPediatric.patientAgeYears()).isEqualTo(0);
        assertThat(questionPediatric.isPediatric()).isTrue();

        DecomposedClinicalContext thresholdNotPatientAge = decomposer.decompose(
                "Người bệnh >= 65 tuổi chưa có tiền sử loét dạ dày dùng NSAID sao?",
                null
        );
        assertThat(thresholdNotPatientAge.patientAgeYears()).isNull();
        assertThat(thresholdNotPatientAge.isPediatric()).isFalse();
    }
}
