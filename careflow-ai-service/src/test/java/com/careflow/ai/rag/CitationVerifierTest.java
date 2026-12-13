package com.careflow.ai.rag;

import com.careflow.ai.rag.CitationVerifier.VerificationResult;
import com.careflow.ai.service.ClinicalHybridSearchService.RankedChunk;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;

class CitationVerifierTest {

    private final CitationVerifier verifier = new CitationVerifier();

    private RankedChunk chunk(String code, String section) {
        return new RankedChunk(UUID.randomUUID(), code, "Title " + code, "HO_HAP", section, "Content " + code, 0.03);
    }

    @Test
    @DisplayName("Lọc chính xác chỉ số [1], [2, 3] hợp lệ và loại bỏ chỉ số ngoài biên [9]")
    void testVerifyFiltersCitedAndInvalidIndices() {
        List<RankedChunk> promptChunks = List.of(
                chunk("4815/QĐ-BYT", "Mục 1"),
                chunk("1851/QĐ-BYT", "Mục 2"),
                chunk("51/2017/TT-BYT", "Mục 3")
        );

        String answer = "Khuyến nghị dùng Amoxicillin-Clavulanic [1] và tránh Beta-lactam nếu phản vệ độ III [3, 1]. "
                + "Tham khảo thêm nguồn ngoài [9].";

        VerificationResult result = verifier.verify(answer, promptChunks);

        assertThat(result.citedIndices()).containsExactly(1, 3);
        assertThat(result.invalidIndices()).containsExactly(9);
        assertThat(result.verifiedChunks())
                .extracting(RankedChunk::documentCode)
                .containsExactly("4815/QĐ-BYT", "51/2017/TT-BYT");
    }

    @Test
    @DisplayName("Khi LLM không gắn bất kỳ [n] nào: verifiedChunks trả về rỗng")
    void testVerifyReturnsEmptyWhenNoBracketsPresent() {
        List<RankedChunk> promptChunks = List.of(chunk("4815/QĐ-BYT", "Mục 1"));
        VerificationResult result = verifier.verify("Câu trả lời không trích dẫn nguồn.", promptChunks);

        assertThat(result.citedIndices()).isEmpty();
        assertThat(result.invalidIndices()).isEmpty();
        assertThat(result.verifiedChunks()).isEmpty();
    }
}
