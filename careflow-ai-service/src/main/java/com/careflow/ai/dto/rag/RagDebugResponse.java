package com.careflow.ai.dto.rag;

import com.careflow.ai.dto.response.AiModelInfo;
import com.careflow.ai.dto.response.ClinicalCitationDto;
import com.careflow.ai.rag.DeterministicClinicalSafetyService.DeterministicSafetyResult;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Data;
import lombok.NoArgsConstructor;

import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Full diagnostic payload for CareFlow Clinical RAG v2 evaluation and V0-V6 ablation benchmarking.
 */
@Data
@Builder
@NoArgsConstructor
@AllArgsConstructor
public class RagDebugResponse {
    private String interactionId;
    private String mode;
    private boolean abstained;
    private Double top1RerankScore;
    private Double abstentionThreshold;
    private String cleanQuestion;
    private String retrievalQuery;
    private String expandedQuery;
    private Map<String, String> appliedAbbreviations;
    private List<String> extractedDrugs;
    private List<String> extractedAllergies;
    private List<String> extractedIcd10Codes;
    private DeterministicSafetyResult deterministicSafety;
    private List<DebugChunkDto> stage1Candidates;
    private List<DebugChunkDto> retrievedChunks;
    private String generatedAnswer;
    private List<Integer> citedIndices;
    private List<Integer> invalidCitationIndices;
    private List<ClinicalCitationDto> verifiedCitations;
    private List<String> warnings;
    private AiModelInfo model;
    private RagLatencyBreakdown latencyBreakdown;

    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    public static class DebugChunkDto {
        private UUID chunkId;
        private UUID parentChunkId;
        private String documentCode;
        private String documentTitle;
        private String specialty;
        private String sectionTitle;
        private String childContent;
        private String parentContent;
        private double rrfScore;
        private Double rerankScore;
        private Double vectorScore;
        private Double sparseScore;
        private Double trigramScore;
    }

    @Data
    @Builder
    @NoArgsConstructor
    @AllArgsConstructor
    public static class RagLatencyBreakdown {
        private long decomposeAndExpandMs;
        private long track1SafetyMs;
        private long embedMs;
        private long vectorSqlMs;
        private long sparseSqlMs;
        private long trigramSqlMs;
        private long rerankMs;
        private long track2TotalMs;
        private long llmMs;
        private long totalMs;
    }
}
