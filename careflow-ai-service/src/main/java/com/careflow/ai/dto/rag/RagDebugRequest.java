package com.careflow.ai.dto.rag;

import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.util.List;

/**
 * Request payload for internal RAG v2 telemetry and ablation evaluation (/api/ai/internal/rag-debug).
 */
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class RagDebugRequest {
    private String consultationId;
    private String question;
    private String message;
    private String specialty;
    private String pageRoute;
    private String pageTitle;
    private String pageData;
    private List<String> prescribedDrugs;
    private List<String> allergies;
    private List<String> icd10Codes;
    private Boolean generateAnswer;
    private RagAblationFlags ablation;

    public String resolvedQuestion() {
        if (question != null && !question.isBlank()) {
            return question.trim();
        }
        if (message != null && !message.isBlank()) {
            return message.trim();
        }
        return "";
    }

    public boolean shouldGenerateAnswer() {
        return generateAnswer == null || generateAnswer;
    }

    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    public static class RagAblationFlags {
        private Boolean useStructuredDecomposer;
        private Boolean useAbbreviationExpansion;
        private Boolean useDeterministicSafety;
        private Boolean useDenseVector;
        private Boolean useSparseOr;
        private Boolean useTrigramSparse;
        private Boolean useReranker;
        private Boolean useParentExpansion;
        private Boolean useAbstentionGate;
        private Boolean useInlineCitationVerification;
        private Boolean hnswIterativeScan;
        private Integer hnswEfSearch;
        private Integer rerankCandidateLimit;
        private Integer finalTopK;
        private Double abstentionThreshold;
    }
}
