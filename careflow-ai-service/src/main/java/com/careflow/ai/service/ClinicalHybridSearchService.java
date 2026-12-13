package com.careflow.ai.service;

import com.careflow.ai.dto.rag.RagDebugRequest.RagAblationFlags;
import com.careflow.ai.rag.RagInferenceClient;
import com.careflow.ai.rag.RagProperties;
import com.careflow.ai.rag.VietnameseSparseQueryBuilder;
import com.careflow.ai.repository.ClinicalGuidelineChunkRepository;
import com.careflow.ai.repository.projection.ChunkSearchResultProjection;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

/**
 * Two-Stage Hybrid Clinical RAG Search:
 * Stage 1: Dense 1024d HNSW (iterative_scan) + Sparse OR BM25 (unaccent) + Trigram (pg_trgm) merged via RRF (k=60).
 * Stage 2: Cross-Encoder Reranker (bge-reranker-v2-m3) + Parent Chunk deduplication/expansion + Abstention Gate.
 */
@Service
@Slf4j
public class ClinicalHybridSearchService {

    public static final int RRF_K = 60;
    public static final int CANDIDATES_PER_SOURCE = 25;
    public static final int FINAL_TOP_K = 5;

    private final ClinicalGuidelineChunkRepository chunkRepository;
    private final GeminiClientService geminiClientService;
    private final RagInferenceClient ragInferenceClient;
    private final VietnameseSparseQueryBuilder sparseQueryBuilder;
    private final RagProperties ragProperties;

    @Autowired
    public ClinicalHybridSearchService(
            @Autowired(required = false) ClinicalGuidelineChunkRepository chunkRepository,
            GeminiClientService geminiClientService,
            @Autowired(required = false) RagInferenceClient ragInferenceClient,
            @Autowired(required = false) VietnameseSparseQueryBuilder sparseQueryBuilder,
            @Autowired(required = false) RagProperties ragProperties
    ) {
        this.chunkRepository = chunkRepository;
        this.geminiClientService = geminiClientService;
        this.ragInferenceClient = ragInferenceClient;
        this.sparseQueryBuilder = sparseQueryBuilder;
        this.ragProperties = ragProperties;
    }

    public ClinicalHybridSearchService(
            ClinicalGuidelineChunkRepository chunkRepository,
            GeminiClientService geminiClientService
    ) {
        this(chunkRepository, geminiClientService, null, null, null);
    }

    public record RankedChunk(
            UUID chunkId,
            UUID parentChunkId,
            String documentCode,
            String documentTitle,
            String specialty,
            String sectionTitle,
            String content,
            String parentContent,
            double rrfScore,
            Double rerankScore,
            Double vectorScore,
            Double sparseScore,
            Double trigramScore
    ) {
        public RankedChunk(
                UUID chunkId,
                String documentCode,
                String documentTitle,
                String specialty,
                String sectionTitle,
                String content,
                double rrfScore
        ) {
            this(chunkId, chunkId, documentCode, documentTitle, specialty, sectionTitle,
                    content, content, rrfScore, null, null, null, null);
        }

        public String effectiveContentForLlm(boolean useParentExpansion) {
            if (useParentExpansion && parentContent != null && !parentContent.isBlank()) {
                return parentContent;
            }
            return content;
        }
    }

    public record RagSearchOptions(
            boolean useDenseVector,
            boolean useSparseOr,
            boolean useTrigram,
            boolean useReranker,
            boolean useParentExpansion,
            boolean useAbstentionGate,
            boolean hnswIterativeScan,
            int hnswEfSearch,
            int vectorLimit,
            int sparseLimit,
            int trigramLimit,
            int rerankTopN,
            int topK,
            int rrfK,
            double abstentionThreshold
    ) {
        public static RagSearchOptions from(RagProperties props) {
            return from(props, null);
        }

        public static RagSearchOptions from(RagProperties props, RagAblationFlags flags) {
            boolean hasProps = props != null;
            boolean dense = true;
            boolean sparseOr = hasProps;
            boolean trigram = hasProps && props.isUseTrigramSparse();
            boolean reranker = hasProps && props.isUseReranker();
            boolean parentExp = hasProps && props.isUseParentExpansion();
            boolean abstention = hasProps && props.isUseAbstentionGate();
            boolean iterScan = !hasProps || props.isHnswIterativeScan();
            int efSearch = hasProps ? props.getHnswEfSearch() : 100;
            int vecLimit = hasProps ? props.getVectorCandidateLimit() : CANDIDATES_PER_SOURCE;
            int spLimit = hasProps ? props.getSparseCandidateLimit() : CANDIDATES_PER_SOURCE;
            int trLimit = hasProps ? props.getTrigramCandidateLimit() : 10;
            int rerankN = hasProps ? props.getRerankCandidateLimit() : CANDIDATES_PER_SOURCE;
            int finalK = hasProps ? props.getFinalTopK() : FINAL_TOP_K;
            int rrfK = hasProps ? props.getRrfK() : RRF_K;
            double threshold = hasProps ? props.getAbstentionThreshold() : 0.35;

            if (flags != null) {
                if (flags.getUseDenseVector() != null) dense = flags.getUseDenseVector();
                if (flags.getUseSparseOr() != null) sparseOr = flags.getUseSparseOr();
                if (flags.getUseTrigramSparse() != null) trigram = flags.getUseTrigramSparse();
                if (flags.getUseReranker() != null) reranker = flags.getUseReranker();
                if (flags.getUseParentExpansion() != null) parentExp = flags.getUseParentExpansion();
                if (flags.getUseAbstentionGate() != null) abstention = flags.getUseAbstentionGate();
                if (flags.getHnswIterativeScan() != null) iterScan = flags.getHnswIterativeScan();
                if (flags.getHnswEfSearch() != null) efSearch = flags.getHnswEfSearch();
                if (flags.getRerankCandidateLimit() != null) rerankN = flags.getRerankCandidateLimit();
                if (flags.getFinalTopK() != null) finalK = flags.getFinalTopK();
                if (flags.getAbstentionThreshold() != null) threshold = flags.getAbstentionThreshold();
            }

            return new RagSearchOptions(
                    dense, sparseOr, trigram, reranker, parentExp, abstention,
                    iterScan, efSearch, vecLimit, spLimit, trLimit,
                    Math.max(1, rerankN), Math.max(1, finalK), Math.max(1, rrfK), threshold
            );
        }
    }

    public record SearchLatencyBreakdown(
            long embedMs,
            long vectorSqlMs,
            long sparseSqlMs,
            long trigramSqlMs,
            long rerankMs,
            long totalSearchMs
    ) {
        public static SearchLatencyBreakdown empty() {
            return new SearchLatencyBreakdown(0L, 0L, 0L, 0L, 0L, 0L);
        }
    }

    public record HybridSearchResult(
            List<RankedChunk> stage1Candidates,
            List<RankedChunk> finalChunks,
            boolean rerankerApplied,
            boolean abstained,
            Double top1RerankScore,
            SearchLatencyBreakdown latency
    ) {
        public static HybridSearchResult empty(boolean abstained) {
            return new HybridSearchResult(List.of(), List.of(), false, abstained, null, SearchLatencyBreakdown.empty());
        }
    }

    public List<RankedChunk> search(String queryText, String specialty) {
        RagSearchOptions options = RagSearchOptions.from(ragProperties);
        return searchDetailed(queryText, specialty, List.of(), options).finalChunks();
    }

    public HybridSearchResult searchDetailed(
            String queryText,
            String specialty,
            List<String> drugTerms,
            RagSearchOptions options
    ) {
        if (queryText == null || queryText.trim().isEmpty() || chunkRepository == null) {
            boolean abstain = options != null && options.useAbstentionGate();
            return HybridSearchResult.empty(abstain);
        }

        RagSearchOptions opts = options != null ? options : RagSearchOptions.from(ragProperties);
        String cleanSpecialty = (specialty == null || specialty.isBlank()) ? null : specialty.trim();
        long totalStart = System.nanoTime();

        Map<UUID, Double> rrfScores = new HashMap<>();
        Map<UUID, Double> vectorScores = new HashMap<>();
        Map<UUID, Double> sparseScores = new HashMap<>();
        Map<UUID, Double> trigramScores = new HashMap<>();
        Map<UUID, ChunkSearchResultProjection> chunkCache = new HashMap<>();

        long embedMs = 0L;
        long vectorSqlMs = 0L;
        long sparseSqlMs = 0L;
        long trigramSqlMs = 0L;
        long rerankMs = 0L;

        // 1A. DENSE VECTOR SEARCH (BGE-M3 1024d via Inference Worker + HNSW iterative_scan, or legacy fallback if worker bean absent)
        if (opts.useDenseVector()) {
            try {
                if (ragInferenceClient != null) {
                    var embedRes = ragInferenceClient.embed1024(queryText);
                    embedMs = embedRes.latencyMs();
                    if (embedRes.succeeded() && embedRes.vectorLiteral() != null) {
                        long sqlT0 = System.nanoTime();
                        List<ChunkSearchResultProjection> vectorResults = chunkRepository.searchByVectorWithHnsw(
                                embedRes.vectorLiteral(),
                                cleanSpecialty,
                                opts.vectorLimit(),
                                opts.hnswEfSearch(),
                                opts.hnswIterativeScan()
                        );
                        vectorSqlMs = (System.nanoTime() - sqlT0) / 1_000_000L;
                        mergeCandidateList(vectorResults, 1.0, opts.rrfK(), rrfScores, vectorScores, chunkCache);
                    }
                } else if (geminiClientService != null) {
                    long embT0 = System.nanoTime();
                    String embeddingString = geminiClientService.generateEmbedding(queryText);
                    embedMs = (System.nanoTime() - embT0) / 1_000_000L;
                    if (embeddingString != null) {
                        long sqlT0 = System.nanoTime();
                        List<ChunkSearchResultProjection> vectorResults =
                                chunkRepository.searchByVector(embeddingString, cleanSpecialty, opts.vectorLimit());
                        vectorSqlMs = (System.nanoTime() - sqlT0) / 1_000_000L;
                        mergeCandidateList(vectorResults, 1.0, opts.rrfK(), rrfScores, vectorScores, chunkCache);
                    } else {
                        log.info("Embedding unavailable. Falling back to BM25 search.");
                    }
                }
            } catch (Exception e) {
                log.warn("Dense Vector search encountered error: {}. Continuing with sparse search.", e.getMessage());
            }
        }

        // 1B. SPARSE BM25 FULLTEXT SEARCH (OR tsquery + immutable_unaccent, or legacy plainto_tsquery)
        try {
            long spT0 = System.nanoTime();
            List<ChunkSearchResultProjection> bm25Results = null;
            if (opts.useSparseOr() && sparseQueryBuilder != null) {
                String orTsQuery = sparseQueryBuilder.buildOrTsQuery(queryText);
                if (!orTsQuery.isBlank()) {
                    bm25Results = chunkRepository.searchByBm25Or(orTsQuery, cleanSpecialty, opts.sparseLimit());
                }
            } else {
                bm25Results = chunkRepository.searchByBm25(queryText.trim(), cleanSpecialty, opts.sparseLimit());
            }
            sparseSqlMs = (System.nanoTime() - spT0) / 1_000_000L;
            double sparseWeight = opts.useSparseOr() ? 0.55 : 1.0;
            mergeCandidateList(bm25Results, sparseWeight, opts.rrfK(), rrfScores, sparseScores, chunkCache);
        } catch (Exception e) {
            log.warn("Sparse BM25 search encountered error: {}.", e.getMessage());
        }

        // 1C. TRIGRAM DRUG/ENTITY SEARCH (GIN pg_trgm on content_unaccent)
        if (opts.useTrigram() && drugTerms != null && !drugTerms.isEmpty()) {
            long trT0 = System.nanoTime();
            for (String rawTerm : drugTerms) {
                String normTerm = VietnameseSparseQueryBuilder.unaccentLower(rawTerm);
                if (normTerm.length() < 3) {
                    continue;
                }
                try {
                    List<ChunkSearchResultProjection> trgmResults =
                            chunkRepository.searchByTrigram(normTerm, cleanSpecialty, opts.trigramLimit());
                    mergeCandidateList(trgmResults, 0.25, opts.rrfK(), rrfScores, trigramScores, chunkCache);
                } catch (Exception e) {
                    log.debug("Trigram search failed for term '{}': {}", normTerm, e.getMessage());
                }
            }
            trigramSqlMs = (System.nanoTime() - trT0) / 1_000_000L;
        }

        List<RankedChunk> stage1Candidates = rrfScores.entrySet().stream()
                .sorted(Map.Entry.<UUID, Double>comparingByValue().reversed())
                .limit(opts.rerankTopN())
                .map(entry -> toRankedChunk(
                        chunkCache.get(entry.getKey()),
                        entry.getValue(),
                        null,
                        vectorScores.get(entry.getKey()),
                        sparseScores.get(entry.getKey()),
                        trigramScores.get(entry.getKey())
                ))
                .toList();

        // 2. STAGE-2 CROSS-ENCODER RERANKING (BAAI/bge-reranker-v2-m3)
        boolean rerankerApplied = false;
        List<RankedChunk> stage2List = stage1Candidates;
        if (opts.useReranker() && ragInferenceClient != null && !stage1Candidates.isEmpty()) {
            List<String> docTexts = stage1Candidates.stream()
                    .map(c -> (c.sectionTitle() != null && !c.sectionTitle().isBlank())
                            ? c.sectionTitle() + "\n" + c.content()
                            : c.content())
                    .toList();

            var rerankRes = ragInferenceClient.rerank(queryText, docTexts, stage1Candidates.size());
            rerankMs = rerankRes.latencyMs();
            if (rerankRes.succeeded() && !rerankRes.results().isEmpty()) {
                rerankerApplied = true;
                Map<Integer, Double> scoreByIdx = new HashMap<>();
                for (var item : rerankRes.results()) {
                    scoreByIdx.put(item.index(), item.score());
                }
                List<RankedChunk> rescored = new ArrayList<>(stage1Candidates.size());
                for (int i = 0; i < stage1Candidates.size(); i++) {
                    RankedChunk c = stage1Candidates.get(i);
                    Double rrScore = scoreByIdx.get(i);
                    rescored.add(new RankedChunk(
                            c.chunkId(), c.parentChunkId(), c.documentCode(), c.documentTitle(),
                            c.specialty(), c.sectionTitle(), c.content(), c.parentContent(),
                            c.rrfScore(), rrScore, c.vectorScore(), c.sparseScore(), c.trigramScore()
                    ));
                }
                rescored.sort(Comparator
                        .comparing((RankedChunk c) -> c.rerankScore() != null ? c.rerankScore() : Double.NEGATIVE_INFINITY)
                        .reversed()
                        .thenComparing(Comparator.comparingDouble(RankedChunk::rrfScore).reversed()));
                stage2List = rescored;
            }
        }

        // 3. PARENT CHUNK DEDUPLICATION & FINAL TOP-K
        List<RankedChunk> finalChunks;
        if (opts.useParentExpansion()) {
            Map<UUID, RankedChunk> dedupByParent = new LinkedHashMap<>();
            for (RankedChunk chunk : stage2List) {
                UUID key = chunk.parentChunkId() != null ? chunk.parentChunkId() : chunk.chunkId();
                dedupByParent.putIfAbsent(key, chunk);
                if (dedupByParent.size() >= opts.topK()) {
                    break;
                }
            }
            finalChunks = List.copyOf(dedupByParent.values());
        } else {
            finalChunks = stage2List.stream().limit(opts.topK()).toList();
        }

        // 4. ABSTENTION GATE
        Double top1RerankScore = (!finalChunks.isEmpty() && finalChunks.getFirst().rerankScore() != null)
                ? finalChunks.getFirst().rerankScore()
                : null;
        boolean abstained = opts.useAbstentionGate()
                && (finalChunks.isEmpty()
                || (rerankerApplied && (top1RerankScore == null || top1RerankScore < opts.abstentionThreshold())));

        long totalSearchMs = (System.nanoTime() - totalStart) / 1_000_000L;
        SearchLatencyBreakdown latency = new SearchLatencyBreakdown(
                embedMs, vectorSqlMs, sparseSqlMs, trigramSqlMs, rerankMs, totalSearchMs
        );

        return new HybridSearchResult(stage1Candidates, finalChunks, rerankerApplied, abstained, top1RerankScore, latency);
    }

    private void mergeCandidateList(
            List<ChunkSearchResultProjection> results,
            double rrfWeight,
            int rrfK,
            Map<UUID, Double> rrfScores,
            Map<UUID, Double> channelScores,
            Map<UUID, ChunkSearchResultProjection> chunkCache
    ) {
        if (results == null || results.isEmpty()) {
            return;
        }
        Set<UUID> seenInChannel = new LinkedHashSet<>();
        int rank = 0;
        for (ChunkSearchResultProjection chunk : results) {
            if (chunk == null || chunk.getId() == null || !seenInChannel.add(chunk.getId())) {
                continue;
            }
            rank++;
            UUID id = chunk.getId();
            double delta = rrfWeight / (rrfK + rank);
            rrfScores.merge(id, delta, Double::sum);
            if (chunk.getSimilarityScore() != null) {
                channelScores.merge(id, chunk.getSimilarityScore(), Math::max);
            }
            chunkCache.putIfAbsent(id, chunk);
        }
    }

    private RankedChunk toRankedChunk(
            ChunkSearchResultProjection c,
            double rrfScore,
            Double rerankScore,
            Double vectorScore,
            Double sparseScore,
            Double trigramScore
    ) {
        UUID parentId = c.getParentChunkId() != null ? c.getParentChunkId() : c.getId();
        String parentText = (c.getParentContent() != null && !c.getParentContent().isBlank())
                ? c.getParentContent()
                : c.getContent();
        return new RankedChunk(
                c.getId(),
                parentId,
                c.getDocumentCode(),
                c.getDocumentTitle(),
                c.getSpecialty(),
                c.getSectionTitle(),
                c.getContent(),
                parentText,
                rrfScore,
                rerankScore,
                vectorScore,
                sparseScore,
                trigramScore
        );
    }
}
