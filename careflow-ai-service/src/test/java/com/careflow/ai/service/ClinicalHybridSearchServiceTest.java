package com.careflow.ai.service;

import com.careflow.ai.dto.rag.RagDebugRequest.RagAblationFlags;
import com.careflow.ai.rag.RagInferenceClient;
import com.careflow.ai.rag.RagInferenceClient.EmbedResult;
import com.careflow.ai.rag.RagInferenceClient.RerankResult;
import com.careflow.ai.rag.RagInferenceClient.RerankScore;
import com.careflow.ai.rag.RagProperties;
import com.careflow.ai.rag.VietnameseSparseQueryBuilder;
import com.careflow.ai.repository.ClinicalGuidelineChunkRepository;
import com.careflow.ai.repository.projection.ChunkSearchResultProjection;
import com.careflow.ai.service.ClinicalHybridSearchService.HybridSearchResult;
import com.careflow.ai.service.ClinicalHybridSearchService.RagSearchOptions;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.Collections;
import java.util.List;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
class ClinicalHybridSearchServiceTest {

    @Mock
    private ClinicalGuidelineChunkRepository chunkRepository;

    @Mock
    private GeminiClientService geminiClientService;

    @InjectMocks
    private ClinicalHybridSearchService hybridSearchService;

    private UUID chunkIdA;
    private UUID chunkIdB;
    private UUID chunkIdC;

    @BeforeEach
    void setUp() {
        chunkIdA = UUID.randomUUID();
        chunkIdB = UUID.randomUUID();
        chunkIdC = UUID.randomUUID();
    }

    private ChunkSearchResultProjection createMockProjection(UUID id, String docCode, String title, String content) {
        return createMockProjection(id, id, docCode, title, content, content, 0.95);
    }

    private ChunkSearchResultProjection createMockProjection(
            UUID id,
            UUID parentId,
            String docCode,
            String title,
            String content,
            String parentContent,
            double score
    ) {
        return new ChunkSearchResultProjection() {
            @Override
            public UUID getId() {
                return id;
            }

            @Override
            public UUID getDocumentId() {
                return UUID.randomUUID();
            }

            @Override
            public UUID getParentChunkId() {
                return parentId;
            }

            @Override
            public String getDocumentCode() {
                return docCode;
            }

            @Override
            public String getDocumentTitle() {
                return title;
            }

            @Override
            public String getSpecialty() {
                return "HO_HAP";
            }

            @Override
            public String getSectionTitle() {
                return "Phác đồ điều trị";
            }

            @Override
            public String getContent() {
                return content;
            }

            @Override
            public String getParentContent() {
                return parentContent;
            }

            @Override
            public String getMetadata() {
                return "{}";
            }

            @Override
            public Double getSimilarityScore() {
                return score;
            }
        };
    }

    @Test
    @DisplayName("TDD Red/Green: RRF (k=60) cộng dồn điểm cho tài liệu xuất hiện ở CẢ HAI bên và đưa lên Hạng 1")
    void testRrfScoringAndRanking() {
        ChunkSearchResultProjection projA = createMockProjection(chunkIdA, "BYT-QD-4800", "Phác đồ viêm phổi", "Liều Amoxicillin...");
        ChunkSearchResultProjection projB = createMockProjection(chunkIdB, "BYT-QD-4800", "Phác đồ viêm phổi", "Chẩn đoán hình ảnh...");
        ChunkSearchResultProjection projC = createMockProjection(chunkIdC, "BYT-QD-5948", "Dược thư DDI", "Tương tác thuốc...");

        when(geminiClientService.generateEmbedding(anyString())).thenReturn("[0.01,0.02]");
        when(chunkRepository.searchByVector(anyString(), isNull(), anyInt())).thenReturn(List.of(projA, projB));
        when(chunkRepository.searchByBm25(anyString(), isNull(), anyInt())).thenReturn(List.of(projC, projA));

        List<ClinicalHybridSearchService.RankedChunk> results = hybridSearchService.search("viêm phổi", null);

        assertNotNull(results);
        assertEquals(3, results.size(), "Phải hợp nhất thành 3 chunks phân biệt (A, C, B)");

        ClinicalHybridSearchService.RankedChunk topChunk = results.getFirst();
        assertEquals(chunkIdA, topChunk.chunkId(), "Chunk A phải xếp Hạng 1 vì được cả 2 thuật toán đồng thuận");
        assertTrue(topChunk.rrfScore() > 0.03, "Điểm RRF của Chunk A phải xấp xỉ 0.0325");

        assertEquals(chunkIdC, results.get(1).chunkId(), "Chunk C phải đứng Hạng 2 (1/61)");
        assertEquals(chunkIdB, results.get(2).chunkId(), "Chunk B phải đứng Hạng 3 (1/62)");
    }

    @Test
    @DisplayName("TDD Red/Green: Khi Gemini Embedding trả về null (mất mạng/hết quota), hệ thống tự động Fallback sang BM25-only")
    void testFallbackToBm25WhenEmbeddingNull() {
        ChunkSearchResultProjection projC = createMockProjection(chunkIdC, "BYT-QD-5948", "Dược thư DDI", "Tương tác thuốc...");

        when(geminiClientService.generateEmbedding(anyString())).thenReturn(null);
        when(chunkRepository.searchByBm25(anyString(), isNull(), anyInt())).thenReturn(List.of(projC));

        List<ClinicalHybridSearchService.RankedChunk> results = hybridSearchService.search("kháng sinh", null);

        assertNotNull(results);
        assertEquals(1, results.size());
        assertEquals(chunkIdC, results.getFirst().chunkId());
        assertEquals(1.0 / 61.0, results.getFirst().rrfScore(), 0.0001, "Điểm RRF của rank 1 duy nhất là 1/61");
    }

    @Test
    @DisplayName("V2 Stage-2 Reranker + Parent Deduplication: chấm lại Top-25, khử trùng theo parentChunkId và giữ parentContent")
    void testV2RerankerAndParentDeduplication() {
        RagInferenceClient inferenceClient = mock(RagInferenceClient.class);
        RagProperties props = new RagProperties();
        props.setAbstentionThreshold(0.20);
        ClinicalHybridSearchService v2Service = new ClinicalHybridSearchService(
                chunkRepository, geminiClientService, inferenceClient, new VietnameseSparseQueryBuilder(), props
        );

        UUID sharedParent = UUID.randomUUID();
        UUID otherParent = UUID.randomUUID();
        ChunkSearchResultProjection child1 = createMockProjection(
                chunkIdA, sharedParent, "4815/QĐ-BYT", "Viêm phổi", "Child 1", "Full Parent Content A", 0.90);
        ChunkSearchResultProjection child2SameParent = createMockProjection(
                chunkIdB, sharedParent, "4815/QĐ-BYT", "Viêm phổi", "Child 2", "Full Parent Content A", 0.85);
        ChunkSearchResultProjection child3Other = createMockProjection(
                chunkIdC, otherParent, "51/2017/TT-BYT", "Phản vệ", "Child 3", "Full Parent Content C", 0.80);

        String vec1024 = "[" + String.join(",", Collections.nCopies(1024, "0.01")) + "]";
        when(inferenceClient.embed1024(anyString())).thenReturn(new EmbedResult(vec1024, 1024, 12L, true));
        when(chunkRepository.searchByVectorWithHnsw(eq(vec1024), eq("HO_HAP"), eq(25), eq(100), eq(true)))
                .thenReturn(List.of(child1, child2SameParent, child3Other));
        when(chunkRepository.searchByBm25Or(anyString(), eq("HO_HAP"), eq(25)))
                .thenReturn(List.of(child1, child3Other));
        // Stage 1 RRF order: idx 0 = child1 (1/61 + 1/61), idx 1 = child3Other (1/63 + 1/62), idx 2 = child2SameParent (1/62)
        when(inferenceClient.rerank(anyString(), anyList(), anyInt()))
                .thenReturn(new RerankResult(
                        List.of(new RerankScore(1, 0.96), new RerankScore(2, 0.72), new RerankScore(0, 0.65)),
                        18L,
                        true
                ));

        HybridSearchResult result = v2Service.searchDetailed(
                "Viêm phổi cộng đồng dị ứng penicillin", "HO_HAP", List.of(), RagSearchOptions.from(props)
        );

        assertThat(result.rerankerApplied()).isTrue();
        assertThat(result.abstained()).isFalse();
        assertThat(result.top1RerankScore()).isEqualTo(0.96);
        assertThat(result.stage1Candidates()).hasSize(3);
        assertThat(result.finalChunks()).hasSize(2);
        assertThat(result.finalChunks().get(0).chunkId()).isEqualTo(chunkIdC);
        assertThat(result.finalChunks().get(0).effectiveContentForLlm(true)).isEqualTo("Full Parent Content C");
        assertThat(result.finalChunks().get(1).chunkId()).isEqualTo(chunkIdB);
        assertThat(result.finalChunks().get(1).parentChunkId()).isEqualTo(sharedParent);
    }

    @Test
    @DisplayName("V2 Abstention Gate & Ablation: từ chối khi top1RerankScore < tau và tôn trọng cờ tắt reranker")
    void testAbstentionGateAndAblationFlags() {
        RagInferenceClient inferenceClient = mock(RagInferenceClient.class);
        RagProperties props = new RagProperties();
        props.setAbstentionThreshold(0.20);
        ClinicalHybridSearchService v2Service = new ClinicalHybridSearchService(
                chunkRepository, geminiClientService, inferenceClient, new VietnameseSparseQueryBuilder(), props
        );

        ChunkSearchResultProjection lowChunk = createMockProjection(
                chunkIdA, UUID.randomUUID(), "4815/QĐ-BYT", "Viêm phổi", "Child A", "Parent A", 0.40);

        String vec1024 = "[" + String.join(",", Collections.nCopies(1024, "0.01")) + "]";
        when(inferenceClient.embed1024(anyString())).thenReturn(new EmbedResult(vec1024, 1024, 10L, true));
        when(chunkRepository.searchByVectorWithHnsw(anyString(), isNull(), anyInt(), anyInt(), anyBoolean()))
                .thenReturn(List.of(lowChunk));
        when(chunkRepository.searchByBm25Or(anyString(), isNull(), anyInt())).thenReturn(List.of());
        when(inferenceClient.rerank(anyString(), anyList(), anyInt()))
                .thenReturn(new RerankResult(List.of(new RerankScore(0, 0.04)), 15L, true));

        HybridSearchResult abstainedRes = v2Service.searchDetailed(
                "Hóa trị ung thư phổi di căn não", null, List.of(), RagSearchOptions.from(props)
        );
        assertThat(abstainedRes.abstained()).isTrue();
        assertThat(abstainedRes.top1RerankScore()).isEqualTo(0.04);

        // Ablation: turn off reranker & use legacy plainto_tsquery
        when(chunkRepository.searchByBm25(anyString(), isNull(), anyInt())).thenReturn(List.of(lowChunk));
        RagSearchOptions noRerankOpts = RagSearchOptions.from(props, RagAblationFlags.builder()
                .useReranker(false)
                .useSparseOr(false)
                .useParentExpansion(false)
                .build());
        HybridSearchResult ablationRes = v2Service.searchDetailed("viêm phổi", null, List.of(), noRerankOpts);
        assertThat(ablationRes.rerankerApplied()).isFalse();
        assertThat(ablationRes.abstained()).isFalse();
        assertThat(ablationRes.finalChunks().getFirst().effectiveContentForLlm(false)).isEqualTo("Child A");
        verify(inferenceClient, never()).rerank(anyString(), eq(List.of("Phác đồ điều trị\nChild A")), eq(2));
    }
}
