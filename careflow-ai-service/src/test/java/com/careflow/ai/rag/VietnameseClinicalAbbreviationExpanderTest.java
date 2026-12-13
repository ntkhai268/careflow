package com.careflow.ai.rag;

import com.careflow.ai.rag.VietnameseClinicalAbbreviationExpander.ExpansionResult;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import static org.assertj.core.api.Assertions.assertThat;

class VietnameseClinicalAbbreviationExpanderTest {

    private final VietnameseClinicalAbbreviationExpander expander = new VietnameseClinicalAbbreviationExpander();

    @Test
    @DisplayName("Mở rộng chuẩn các viết tắt lâm sàng Việt Nam và giữ nguyên token gốc")
    void testExpandsClinicalAbbreviationsPreservingOriginals() {
        ExpansionResult res = expander.expand("BN bị VPCĐ kèm THA, ĐTĐ2 và CKD, cần chỉnh liều theo ClCr");

        assertThat(res.expandedQuery())
                .contains("VPCĐ")
                .contains("THA")
                .contains("ĐTĐ2")
                .contains("CKD")
                .contains("ClCr")
                .contains("viêm phổi mắc phải cộng đồng")
                .contains("tăng huyết áp")
                .contains("đái tháo đường típ 2")
                .contains("bệnh thận mạn")
                .contains("độ thanh thải creatinin eGFR");

        assertThat(res.appliedExpansions()).containsKeys("VPCĐ", "THA", "ĐTĐ2", "CKD", "ClCr");
    }

    @Test
    @DisplayName("Bảo vệ ranh giới từ và ngữ cảnh: không mở rộng nhầm từ thường tiếng Việt")
    void testRespectsWordBoundariesAndCase() {
        ExpansionResult normalSentence = expander.expand("Thành phần hạ sốt paracetamol cho thai kỳ");
        assertThat(normalSentence.appliedExpansions()).isEmpty();
        assertThat(normalSentence.expandedQuery()).isEqualTo("Thành phần hạ sốt paracetamol cho thai kỳ");

        ExpansionResult hpWithGastric = expander.expand("Viêm loét dạ dày tá tràng HP(+) và GERD");
        assertThat(hpWithGastric.appliedExpansions()).containsKeys("GERD", "HP");
        assertThat(hpWithGastric.expandedQuery()).contains("Helicobacter pylori");

        ExpansionResult hpWithoutGastric = expander.expand("Xử trí đau ngực HCMVM");
        assertThat(hpWithoutGastric.appliedExpansions()).containsKey("HCMVM").doesNotContainKey("HP");
    }
}
