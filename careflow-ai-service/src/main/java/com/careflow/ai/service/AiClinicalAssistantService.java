package com.careflow.ai.service;

import com.careflow.ai.clinical.ClinicalEngine;
import com.careflow.ai.dto.rag.RagDebugRequest;
import com.careflow.ai.dto.rag.RagDebugRequest.RagAblationFlags;
import com.careflow.ai.dto.rag.RagDebugResponse;
import com.careflow.ai.dto.rag.RagDebugResponse.DebugChunkDto;
import com.careflow.ai.dto.rag.RagDebugResponse.RagLatencyBreakdown;
import com.careflow.ai.dto.request.ClinicalChatRequest;
import com.careflow.ai.dto.request.ClinicalSuggestionRequest;
import com.careflow.ai.dto.response.AiModelInfo;
import com.careflow.ai.dto.response.ClinicalCitationDto;
import com.careflow.ai.dto.response.ClinicalSuggestionItem;
import com.careflow.ai.dto.response.ClinicalSuggestionResponse;
import com.careflow.ai.dto.response.EvidenceRef;
import com.careflow.ai.rag.CitationVerifier;
import com.careflow.ai.rag.CitationVerifier.VerificationResult;
import com.careflow.ai.rag.ClinicalContextDecomposer;
import com.careflow.ai.rag.ClinicalContextDecomposer.DecomposedClinicalContext;
import com.careflow.ai.rag.DeterministicClinicalSafetyService;
import com.careflow.ai.rag.DeterministicClinicalSafetyService.AllergyAlert;
import com.careflow.ai.rag.DeterministicClinicalSafetyService.DdiAlert;
import com.careflow.ai.rag.DeterministicClinicalSafetyService.DeterministicSafetyResult;
import com.careflow.ai.rag.DeterministicClinicalSafetyService.Icd10Match;
import com.careflow.ai.rag.PhiScrubber;
import com.careflow.ai.rag.RagProperties;
import com.careflow.ai.rag.VietnameseClinicalAbbreviationExpander;
import com.careflow.ai.rag.VietnameseClinicalAbbreviationExpander.ExpansionResult;
import com.careflow.ai.rag.VietnameseSparseQueryBuilder;
import com.careflow.ai.service.ClinicalHybridSearchService.HybridSearchResult;
import com.careflow.ai.service.ClinicalHybridSearchService.RagSearchOptions;
import com.careflow.ai.service.ClinicalHybridSearchService.RankedChunk;
import com.careflow.ai.service.ClinicalHybridSearchService.SearchLatencyBreakdown;
import com.careflow.common.exception.BusinessException;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;

import java.time.Instant;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Objects;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import java.util.stream.Collectors;

@Service
@Slf4j
public class AiClinicalAssistantService {

    private static final String MEDICAL_DISCLAIMER =
            "Gợi ý hỗ trợ lâm sàng từ CareFlow AI dựa trên Phác đồ điều trị Bộ Y Tế Việt Nam. Bác sĩ chịu trách nhiệm hoàn toàn đối với quyết định chẩn đoán và chỉ định điều trị.";

    private static final String ABSTENTION_MESSAGE =
            "Chưa đủ căn cứ trong phạm vi phác đồ Bộ Y Tế đã phê duyệt của CareFlow để khuyến nghị an toàn cho câu hỏi này. "
                    + "Kho tri thức hiện tại bao phủ 12 tài liệu chuyên khoa Nội tổng quát, Hô hấp, Tim mạch, Nội tiết, Cơ xương khớp, Tai Mũi Họng, Tiêu hóa và Xử trí phản vệ.";

    private static final String SYSTEM_INSTRUCTION =
            "Bạn là Trợ lý AI Lâm Sàng CareFlow (CareFlow Clinical Assistant) - hệ thống tra cứu phác đồ điều trị Bộ Y Tế và kiểm tra an toàn kê đơn tại điểm khám.\n\n" +
            "QUY TẮC BẮT BUỘC:\n" +
            "1. TÁC PHONG CHUYÊN MÔN NGHIÊM TÚC: Trả lời ngắn gọn, chuẩn xác y khoa, khách quan, trung thực. TUYỆT ĐỐI KHÔNG kể chuyện đùa, không dùng emoji hay nhân cách hóa.\n" +
            "2. STRICT GROUNDING & INLINE CITATIONS [1], [2]:\n" +
            "   - CHỈ đưa ra khuyến nghị dựa trên nội dung trong mục TRI THỨC PHÁC ĐỒ ĐIỀU TRỊ BỘ Y TẾ (Lớp 1) và KẾT QUẢ KIỂM TRA AN TOÀN DƯỢC LÝ XÁC ĐỊNH 100% (Lớp 2).\n" +
            "   - BẮT BUỘC gắn trích dẫn dạng [1], [2]... tương ứng đúng số thứ tự nguồn tài liệu trong ngữ cảnh ngay sau từng luận điểm lâm sàng sử dụng nguồn đó.\n" +
            "   - TUYỆT ĐỐI KHÔNG tự bịa số trích dẫn ngoài phạm vi danh sách nguồn đã cung cấp và không suy diễn liều dùng/chống chỉ định không có trong ngữ cảnh.\n" +
            "3. KIỂM TRA TƯƠNG TÁC THUỐC (DDI) & DỊ ỨNG:\n" +
            "   - NẾU CA KHÁM CHƯA CÓ THUỐC ĐƯỢC CHỈ ĐỊNH: Báo rõ ràng ca khám chưa có thuốc trong đơn để đối chiếu tương tác DDI; không liệt kê cặp DDI không liên quan.\n" +
            "   - NẾU ĐÃ CÓ CẢNH BÁO DDI / DỊ ỨNG TỪ LỚP 2 SQL: Ưu tiên nêu rõ cảnh báo chống chỉ định, hậu quả và hướng xử trí/thay thế an toàn.\n" +
            "4. ĐỊNH DẠNG RÕ RÀNG: Dùng gạch đầu dòng súc tích, **in đậm** hoạt chất, liều dùng, ngưỡng sinh hiệu.\n" +
            "5. AN TOÀN LÂM SÀNG ĐẶC BIỆT (ƯU TIÊN TUYỆT ĐỐI):\n" +
            "   - DỊ ỨNG NSAID/ASPIRIN: Nếu bệnh nhân dị ứng Aspirin hoặc NSAID, CHỐNG CHỈ ĐỊNH TẤT CẢ NSAID kinh điển ở MỌI ĐƯỜNG DÙNG, KỂ CẢ CHẾ PHẨM BÔI NGOÀI DA (diclofenac gel, Voltaren Emugel, ketoprofen gel, piroxicam gel); KHÔNG gợi ý NSAID dạng bôi làm phương án thay thế.\n" +
            "   - GIỚI HẠN KHÁNG SINH NHI KHOA: Nếu bệnh nhân là trẻ em (< 18 tuổi), KHÔNG gợi ý nhóm Fluoroquinolon (levofloxacin, moxifloxacin, ciprofloxacin); nếu trẻ < 8 tuổi, KHÔNG gợi ý nhóm Tetracyclin (doxycyclin).\n" +
            "   - THAY THẾ BETA-LACTAM KHI DỊ ỨNG (4815/QĐ-BYT): Khi thay thế Beta-lactam do dị ứng trong điều trị hô hấp, ưu tiên đơn trị Macrolid hoặc đơn trị Fluoroquinolon hô hấp ở người lớn theo đúng phác đồ; KHÔNG tự ý đề xuất phối hợp đồng thời Macrolid + Fluoroquinolon (azithromycin/clarithromycin + levofloxacin/moxifloxacin) do làm tăng nguy cơ kéo dài khoảng QT/xoắn đỉnh.";

    private final GeminiClientService geminiClientService;
    private final DeepSeekClientService deepSeekClientService;
    private final ClinicalHybridSearchService clinicalHybridSearchService;
    private final ObjectProvider<ClinicalEngine> engines;
    private final ClinicalContextDecomposer contextDecomposer;
    private final VietnameseClinicalAbbreviationExpander abbreviationExpander;
    private final DeterministicClinicalSafetyService deterministicSafetyService;
    private final CitationVerifier citationVerifier;
    private final RagProperties ragProperties;
    private final VietnameseSparseQueryBuilder sparseQueryBuilder;

    private static final int MAX_INTERACTION_STORE_SIZE = 500;

    @Value("${ai.primary-provider:deepseek}")
    private String primaryProvider = "deepseek";

    private record StoredInteraction(UUID actorId, String consultationId, ClinicalSuggestionResponse response) {
    }

    private final Map<String, StoredInteraction> interactionStore = Collections.synchronizedMap(
            new LinkedHashMap<>(64, 0.75f, true) {
                @Override
                protected boolean removeEldestEntry(Map.Entry<String, StoredInteraction> eldest) {
                    return size() > MAX_INTERACTION_STORE_SIZE;
                }
            });

    @Autowired
    public AiClinicalAssistantService(
            GeminiClientService geminiClientService,
            DeepSeekClientService deepSeekClientService,
            ClinicalHybridSearchService clinicalHybridSearchService,
            ObjectProvider<ClinicalEngine> engines,
            @Autowired(required = false) ClinicalContextDecomposer contextDecomposer,
            @Autowired(required = false) VietnameseClinicalAbbreviationExpander abbreviationExpander,
            @Autowired(required = false) DeterministicClinicalSafetyService deterministicSafetyService,
            @Autowired(required = false) CitationVerifier citationVerifier,
            @Autowired(required = false) RagProperties ragProperties,
            @Autowired(required = false) VietnameseSparseQueryBuilder sparseQueryBuilder
    ) {
        this.geminiClientService = geminiClientService;
        this.deepSeekClientService = deepSeekClientService;
        this.clinicalHybridSearchService = clinicalHybridSearchService;
        this.engines = engines;
        this.contextDecomposer = contextDecomposer != null ? contextDecomposer : new ClinicalContextDecomposer();
        this.abbreviationExpander = abbreviationExpander != null ? abbreviationExpander : new VietnameseClinicalAbbreviationExpander();
        this.deterministicSafetyService = deterministicSafetyService != null ? deterministicSafetyService : new DeterministicClinicalSafetyService();
        this.citationVerifier = citationVerifier != null ? citationVerifier : new CitationVerifier();
        this.ragProperties = ragProperties != null ? ragProperties : new RagProperties();
        this.sparseQueryBuilder = sparseQueryBuilder != null ? sparseQueryBuilder : new VietnameseSparseQueryBuilder();
    }

    public AiClinicalAssistantService(
            GeminiClientService geminiClientService,
            DeepSeekClientService deepSeekClientService,
            ClinicalHybridSearchService clinicalHybridSearchService,
            ObjectProvider<ClinicalEngine> engines
    ) {
        this(geminiClientService, deepSeekClientService, clinicalHybridSearchService, engines,
                null, null, null, null, null, null);
    }

    public AiClinicalAssistantService(
            GeminiClientService geminiClientService,
            DeepSeekClientService deepSeekClientService,
            ClinicalHybridSearchService clinicalHybridSearchService
    ) {
        this(geminiClientService, deepSeekClientService, clinicalHybridSearchService, null);
    }

    public AiClinicalAssistantService(ObjectProvider<ClinicalEngine> engines) {
        this(null, null, null, engines);
    }

    public ClinicalEngine engine() {
        var value = engines != null ? engines.getIfAvailable() : null;
        if (value == null) {
            throw new BusinessException(503, "Trợ lý có nguồn chuyên môn chưa được cấu hình");
        }
        return value;
    }

    public ClinicalSuggestionResponse getClinicalSuggestions(ClinicalSuggestionRequest request) {
        return getClinicalSuggestions(request, null);
    }

    public ClinicalSuggestionResponse getClinicalSuggestions(ClinicalSuggestionRequest request, UUID actorId) {
        log.info("Processing AI clinical suggestion for consultationId: {}", request.getConsultationId());
        String question = request.getQuestion() != null && !request.getQuestion().isBlank()
                ? request.getQuestion()
                : "Gợi ý chẩn đoán phân biệt, cận lâm sàng và phác đồ điều trị";

        PipelineOutcome outcome = executePipeline(
                request.getConsultationId(),
                actorId,
                question,
                request.getPageTitle(),
                request.getPageRoute(),
                request.getPageData(),
                null,
                null,
                null,
                null,
                true,
                false,
                null
        );
        return outcome.response();
    }

    public ClinicalSuggestionResponse processClinicalChat(ClinicalChatRequest request) {
        return processClinicalChat(request, null);
    }

    public ClinicalSuggestionResponse processClinicalChat(ClinicalChatRequest request, UUID actorId) {
        log.info("Processing AI clinical chat message for consultationId: {}", request.getConsultationId());
        PipelineOutcome outcome = executePipeline(
                request.getConsultationId(),
                actorId,
                request.getMessage(),
                request.getPageTitle(),
                request.getPageRoute(),
                request.getPageData(),
                null,
                null,
                null,
                null,
                true,
                true,
                null
        );
        return outcome.response();
    }

    public RagDebugResponse executeRagDebug(RagDebugRequest request) {
        String consultationId = (request.getConsultationId() != null && !request.getConsultationId().isBlank())
                ? request.getConsultationId().trim()
                : UUID.randomUUID().toString();
        String question = request.resolvedQuestion();
        if (question.isBlank()) {
            question = "Gợi ý chẩn đoán phân biệt, cận lâm sàng và phác đồ điều trị";
        }

        PipelineOutcome outcome = executePipeline(
                consultationId,
                null,
                question,
                request.getPageTitle(),
                request.getPageRoute(),
                request.getPageData(),
                request.getSpecialty(),
                request.getPrescribedDrugs(),
                request.getAllergies(),
                request.getIcd10Codes(),
                request.shouldGenerateAnswer(),
                false,
                request.getAblation()
        );
        return outcome.debug();
    }

    public ClinicalSuggestionResponse getInteractionById(String interactionId) {
        StoredInteraction stored = interactionStore.get(interactionId);
        return stored != null ? stored.response() : null;
    }

    public ClinicalSuggestionResponse getInteractionById(String interactionId, UUID actorId) {
        StoredInteraction stored = interactionStore.get(interactionId);
        if (stored == null) {
            return null;
        }
        if (stored.actorId() != null && !Objects.equals(stored.actorId(), actorId)) {
            throw new BusinessException(403, "Không có quyền truy cập lịch sử trợ lý của bác sĩ khác");
        }
        return stored.response();
    }

    private void saveInteraction(String interactionId, UUID actorId, String consultationId, ClinicalSuggestionResponse response) {
        if (interactionId != null && response != null) {
            interactionStore.put(interactionId, new StoredInteraction(actorId, consultationId, response));
        }
    }

    private record PipelineOutcome(ClinicalSuggestionResponse response, RagDebugResponse debug) {
    }

    private record LlmCallResult(String text, AiModelInfo model, long latencyMs) {
    }

    private PipelineOutcome executePipeline(
            String consultationId,
            UUID actorId,
            String rawQuestion,
            String pageTitle,
            String pageRoute,
            String pageData,
            String specialty,
            List<String> explicitDrugs,
            List<String> explicitAllergies,
            List<String> explicitIcd10Codes,
            boolean generateAnswer,
            boolean isChatMode,
            RagAblationFlags flags
    ) {
        long totalStart = System.nanoTime();
        String interactionId = UUID.randomUUID().toString();

        boolean useDecomposer = flagOr(flags != null ? flags.getUseStructuredDecomposer() : null, true);
        boolean useAbbrev = flagOr(flags != null ? flags.getUseAbbreviationExpansion() : null, ragProperties.isUseAbbreviationExpansion());
        boolean useSafety = flagOr(flags != null ? flags.getUseDeterministicSafety() : null, ragProperties.isUseDeterministicSafety());
        boolean useParentExp = flagOr(flags != null ? flags.getUseParentExpansion() : null, ragProperties.isUseParentExpansion());
        boolean useCitationVerify = flagOr(flags != null ? flags.getUseInlineCitationVerification() : null, ragProperties.isUseInlineCitationVerification());
        boolean useAbstention = flagOr(flags != null ? flags.getUseAbstentionGate() : null, ragProperties.isUseAbstentionGate());

        long t0 = System.nanoTime();
        DecomposedClinicalContext ctx = useDecomposer
                ? contextDecomposer.decompose(rawQuestion, pageData, explicitDrugs, explicitAllergies, explicitIcd10Codes)
                : new DecomposedClinicalContext(
                rawQuestion != null ? rawQuestion.trim() : "",
                explicitDrugs != null ? explicitDrugs : List.of(),
                explicitAllergies != null ? explicitAllergies : List.of(),
                explicitIcd10Codes != null ? explicitIcd10Codes : List.of(),
                "", "", "", "", "",
                ((rawQuestion != null ? rawQuestion.trim() : "") + " " + (pageData != null ? pageData.trim() : "")).trim()
        );

        ExpansionResult expansion = useAbbrev
                ? abbreviationExpander.expand(ctx.retrievalQuery())
                : new ExpansionResult(ctx.retrievalQuery(), ctx.retrievalQuery(), Map.of());
        String searchQuery = expansion.expandedQuery();
        List<String> drugTerms = sparseQueryBuilder.extractDrugOrEntityTerms(searchQuery, ctx.prescribedDrugs());
        long decomposeAndExpandMs = (System.nanoTime() - t0) / 1_000_000L;

        RagSearchOptions searchOptions = RagSearchOptions.from(ragProperties, flags);

        // PARALLEL DUAL-TRACK EXECUTION: Track 1 (Deterministic SQL) || Track 2 (Two-Stage Hybrid RAG)
        CompletableFuture<DeterministicSafetyResult> track1Future = CompletableFuture.supplyAsync(() -> {
            if (!useSafety) {
                return DeterministicSafetyResult.empty(0L);
            }
            try {
                return deterministicSafetyService.evaluate(ctx);
            } catch (Exception e) {
                log.warn("Track-1 Deterministic Safety evaluation error: {}", e.getMessage());
                return DeterministicSafetyResult.empty(0L);
            }
        });

        CompletableFuture<HybridSearchResult> track2Future = CompletableFuture.supplyAsync(() ->
                runTrack2Search(searchQuery, specialty, drugTerms, searchOptions));

        CompletableFuture.allOf(track1Future, track2Future).join();
        DeterministicSafetyResult safetyResult = track1Future.join();
        HybridSearchResult ragResult = track2Future.join();
        List<RankedChunk> finalChunks = ragResult.finalChunks();

        log.info("Dual-Track RAG finished for consultation {}: DDI={}, Allergy={}, ICD10={}, Stage1={}, Final={}, Abstained={}",
                consultationId, safetyResult.ddiAlerts().size(), safetyResult.allergyAlerts().size(),
                safetyResult.icd10Matches().size(), ragResult.stage1Candidates().size(),
                finalChunks.size(), ragResult.abstained());

        List<String> mergedWarnings = collectWarnings(safetyResult, finalChunks, ctx, pageData);

        // ABSTENTION GATE
        if (useAbstention && ragResult.abstained() && !safetyResult.shouldOverrideAbstention(ctx)) {
            long totalMs = (System.nanoTime() - totalStart) / 1_000_000L;
            ClinicalSuggestionResponse abstainedResponse = ClinicalSuggestionResponse.builder()
                    .interactionId(interactionId)
                    .mode("OUT_OF_SCOPE_ABSTENTION")
                    .summary(ABSTENTION_MESSAGE)
                    .suggestions(List.of())
                    .citations(List.of())
                    .missingInformation(List.of())
                    .warnings(mergedWarnings)
                    .disclaimer(MEDICAL_DISCLAIMER)
                    .model(AiModelInfo.builder()
                            .provider("CareFlow Abstention Gate")
                            .name("bge-reranker-v2-m3")
                            .version("tau=" + searchOptions.abstentionThreshold())
                            .build())
                    .generatedAt(Instant.now().toString())
                    .build();
            saveInteraction(interactionId, actorId, consultationId, abstainedResponse);

            RagDebugResponse debug = buildDebugResponse(
                    interactionId, "OUT_OF_SCOPE_ABSTENTION", true, searchOptions, ctx, expansion,
                    safetyResult, ragResult, ABSTENTION_MESSAGE, List.of(), List.of(), List.of(),
                    mergedWarnings, abstainedResponse.getModel(), decomposeAndExpandMs, 0L, totalMs
            );
            return new PipelineOutcome(abstainedResponse, debug);
        }

        // RETRIEVAL-ONLY MODE (Fast Eval Benchmark)
        if (!generateAnswer) {
            long totalMs = (System.nanoTime() - totalStart) / 1_000_000L;
            List<ClinicalSuggestionItem> items = buildSuggestions(finalChunks, safetyResult, consultationId);
            List<ClinicalCitationDto> citations = buildCitationsFromChunks(finalChunks, 5);
            AiModelInfo modelInfo = AiModelInfo.builder().provider("CareFlow RAG v2").name("retrieval-only").version("2.0").build();

            ClinicalSuggestionResponse retrievalResp = ClinicalSuggestionResponse.builder()
                    .interactionId(interactionId)
                    .mode("RETRIEVAL_ONLY")
                    .summary("")
                    .suggestions(items)
                    .citations(citations)
                    .missingInformation(List.of())
                    .warnings(mergedWarnings)
                    .disclaimer(MEDICAL_DISCLAIMER)
                    .model(modelInfo)
                    .generatedAt(Instant.now().toString())
                    .build();
            saveInteraction(interactionId, actorId, consultationId, retrievalResp);

            RagDebugResponse debug = buildDebugResponse(
                    interactionId, "RETRIEVAL_ONLY", false, searchOptions, ctx, expansion,
                    safetyResult, ragResult, "", List.of(), List.of(), citations,
                    mergedWarnings, modelInfo, decomposeAndExpandMs, 0L, totalMs
            );
            return new PipelineOutcome(retrievalResp, debug);
        }

        // BUILD 3-PART PROMPT & CALL LLM
        String prompt = buildStructuredPrompt(
                consultationId, ctx, pageTitle, pageRoute, pageData, safetyResult, finalChunks, useParentExp
        );

        LlmCallResult llmResult = callLlmProviders(prompt);
        if (llmResult == null || llmResult.text() == null) {
            long totalMs = (System.nanoTime() - totalStart) / 1_000_000L;
            ClinicalSuggestionResponse fallbackResp = isChatMode
                    ? buildRuleBasedChat(interactionId, actorId, consultationId, rawQuestion, mergedWarnings, safetyResult)
                    : buildRuleBasedSuggestions(interactionId, actorId, consultationId, finalChunks, mergedWarnings, safetyResult);

            RagDebugResponse debug = buildDebugResponse(
                    interactionId, "SERVICE_UNAVAILABLE", false, searchOptions, ctx, expansion,
                    safetyResult, ragResult, fallbackResp.getSummary(), List.of(), List.of(),
                    fallbackResp.getCitations(), mergedWarnings, fallbackResp.getModel(),
                    decomposeAndExpandMs, 0L, totalMs
            );
            return new PipelineOutcome(fallbackResp, debug);
        }

        // INLINE CITATION VERIFICATION
        VerificationResult verification = citationVerifier.verify(llmResult.text(), finalChunks);
        List<RankedChunk> effectiveCitedChunks = useCitationVerify
                ? verification.verifiedChunks()
                : finalChunks;

        List<ClinicalSuggestionItem> suggestions = buildSuggestions(effectiveCitedChunks, safetyResult, consultationId);
        List<ClinicalCitationDto> citations = buildCitationsFromChunks(effectiveCitedChunks, 5);
        List<String> missingInfo = isChatMode
                ? List.of()
                : List.of("Tiền sử dị ứng chi tiết", "Thời gian khởi phát triệu chứng chính xác", "Kết quả cận lâm sàng gần nhất");

        ClinicalSuggestionResponse response = ClinicalSuggestionResponse.builder()
                .interactionId(interactionId)
                .mode("LLM_PROVIDER")
                .summary(llmResult.text())
                .suggestions(suggestions)
                .citations(citations)
                .missingInformation(missingInfo)
                .warnings(mergedWarnings)
                .disclaimer(MEDICAL_DISCLAIMER)
                .model(llmResult.model())
                .generatedAt(Instant.now().toString())
                .build();
        saveInteraction(interactionId, actorId, consultationId, response);

        long totalMs = (System.nanoTime() - totalStart) / 1_000_000L;
        RagDebugResponse debug = buildDebugResponse(
                interactionId, "LLM_PROVIDER", false, searchOptions, ctx, expansion,
                safetyResult, ragResult, llmResult.text(),
                verification.citedIndices(), verification.invalidIndices(),
                citations, mergedWarnings, llmResult.model(),
                decomposeAndExpandMs, llmResult.latencyMs(), totalMs
        );
        return new PipelineOutcome(response, debug);
    }

    private HybridSearchResult runTrack2Search(
            String searchQuery,
            String specialty,
            List<String> drugTerms,
            RagSearchOptions searchOptions
    ) {
        if (clinicalHybridSearchService == null || searchQuery == null || searchQuery.isBlank()) {
            return HybridSearchResult.empty(false);
        }
        try {
            HybridSearchResult detailed = clinicalHybridSearchService.searchDetailed(
                    searchQuery, specialty, drugTerms, searchOptions
            );
            if (detailed != null) {
                return detailed;
            }
            // Fallback for Mockito mocks that only stubbed legacy search(query, specialty)
            List<RankedChunk> legacyChunks = clinicalHybridSearchService.search(searchQuery, specialty);
            List<RankedChunk> safeChunks = legacyChunks != null ? legacyChunks : List.of();
            return new HybridSearchResult(safeChunks, safeChunks, false, false, null, SearchLatencyBreakdown.empty());
        } catch (Exception e) {
            log.warn("Track-2 Hybrid RAG search failed: {}", e.getMessage());
            return HybridSearchResult.empty(false);
        }
    }

    private LlmCallResult callLlmProviders(String prompt) {
        long t0 = System.nanoTime();
        if ("deepseek".equalsIgnoreCase(primaryProvider)
                && deepSeekClientService != null && deepSeekClientService.isDeepSeekConfigured()) {
            log.info("Calling primary provider DeepSeek AI for clinical suggestions...");
            String dsText = deepSeekClientService.generateClinicalContent(SYSTEM_INSTRUCTION, prompt);
            if (dsText != null) {
                return new LlmCallResult(
                        dsText,
                        AiModelInfo.builder().provider("DeepSeek AI").name("deepseek-chat").version("V3").build(),
                        (System.nanoTime() - t0) / 1_000_000L
                );
            }
            log.warn("DeepSeek primary provider returned null. Falling back to Gemini...");
        }

        if (geminiClientService != null && geminiClientService.isGeminiConfigured()) {
            long g0 = System.nanoTime();
            String aiText = geminiClientService.generateClinicalContent(SYSTEM_INSTRUCTION, prompt);
            if (aiText != null) {
                return new LlmCallResult(
                        aiText,
                        AiModelInfo.builder().provider("Google AI Studio (Gemini)").name("gemini-2.5-flash").version("2.5").build(),
                        (System.nanoTime() - g0) / 1_000_000L
                );
            }
        }

        if (!"deepseek".equalsIgnoreCase(primaryProvider)
                && deepSeekClientService != null && deepSeekClientService.isDeepSeekConfigured()) {
            long d0 = System.nanoTime();
            log.info("Gemini unavailable. Falling back to DeepSeek AI...");
            String dsText = deepSeekClientService.generateClinicalContent(SYSTEM_INSTRUCTION, prompt);
            if (dsText != null) {
                return new LlmCallResult(
                        dsText,
                        AiModelInfo.builder().provider("DeepSeek AI").name("deepseek-chat").version("V3").build(),
                        (System.nanoTime() - d0) / 1_000_000L
                );
            }
        }
        return null;
    }

    private String buildStructuredPrompt(
            String consultationId,
            DecomposedClinicalContext ctx,
            String pageTitle,
            String pageRoute,
            String pageData,
            DeterministicSafetyResult safety,
            List<RankedChunk> chunks,
            boolean useParentExpansion
    ) {
        StringBuilder sb = new StringBuilder();
        if (pageTitle != null || pageRoute != null) {
            String sanitizedRoute = pageRoute != null ? PhiScrubber.maskIdentifiers(pageRoute) : "";
            sb.append(String.format("Màn hình: %s (%s)\n",
                    pageTitle != null ? pageTitle : "Khám bệnh",
                    sanitizedRoute));
        }

        sb.append("\n=== PHẦN 1: HỒ SƠ CA KHÁM ĐÃ CHUẨN HÓA ===\n");
        if (ctx.patientAgeYears() != null) {
            sb.append("- Tuổi bệnh nhân: ").append(ctx.patientAgeYears()).append(" tuổi")
                    .append(ctx.isPediatric() ? " (Bệnh nhi < 18 tuổi — áp dụng giới hạn kháng sinh nhi khoa)\n" : "\n");
        }
        if (!ctx.symptoms().isBlank()) sb.append("- Triệu chứng: ").append(PhiScrubber.maskIdentifiers(ctx.symptoms())).append("\n");
        if (!ctx.diagnosis().isBlank()) sb.append("- Chẩn đoán: ").append(PhiScrubber.maskIdentifiers(ctx.diagnosis())).append("\n");
        if (!ctx.icd10Codes().isEmpty()) sb.append("- Mã ICD-10: ").append(String.join(", ", ctx.icd10Codes())).append("\n");
        if (!ctx.clinicalNotes().isBlank()) sb.append("- Diễn tiến / Bệnh sử: ").append(PhiScrubber.maskIdentifiers(ctx.clinicalNotes())).append("\n");
        if (!ctx.medicalHistory().isBlank()) sb.append("- Tiền sử bệnh: ").append(PhiScrubber.maskIdentifiers(ctx.medicalHistory())).append("\n");
        if (!ctx.vitals().isBlank()) sb.append("- Sinh hiệu: ").append(PhiScrubber.maskIdentifiers(ctx.vitals())).append("\n");
        sb.append("- Tiền sử dị ứng: ").append(ctx.allergies().isEmpty() ? "Chưa ghi nhận" : PhiScrubber.maskIdentifiers(String.join(", ", ctx.allergies()))).append("\n");
        sb.append("- Thuốc đang chỉ định: ").append(ctx.prescribedDrugs().isEmpty() ? "Chưa có thuốc trong đơn" : PhiScrubber.maskIdentifiers(String.join(", ", ctx.prescribedDrugs()))).append("\n");
        if (ctx.symptoms().isBlank() && ctx.diagnosis().isBlank() && pageData != null && !pageData.isBlank()) {
            String scrubbedFallback = PhiScrubber.scrubPageData(pageData);
            if (!scrubbedFallback.isBlank()) {
                sb.append("- Dữ liệu ca khám bổ sung: ").append(scrubbedFallback).append("\n");
            }
        }

        sb.append("\n=== PHẦN 2: KẾT QUẢ KIỂM TRA AN TOÀN DƯỢC LÝ XÁC ĐỊNH 100% (LỚP 2 SQL) ===\n");
        if (!safety.ddiAlerts().isEmpty()) {
            sb.append("[CẢNH BÁO TƯƠNG TÁC THUỐC CHỐNG CHỈ ĐỊNH - QĐ 5948/QĐ-BYT]:\n");
            for (DdiAlert ddi : safety.ddiAlerts()) {
                sb.append(String.format("- %s + %s (%s): %s | Cơ chế: %s | Xử trí: %s\n",
                        ddi.drug1(), ddi.drug2(), ddi.severity(), ddi.consequence(),
                        ddi.mechanism(), ddi.management()));
            }
        }
        if (!safety.allergyAlerts().isEmpty()) {
            sb.append("[CẢNH BÁO DỊ ỨNG & PHẢN ỨNG CHÉO - TT 51/2017 & 361/QĐ-BYT]:\n");
            for (AllergyAlert a : safety.allergyAlerts()) {
                sb.append(String.format("- [%s] Nhóm %s | Dị ứng: %s | Thuốc đối chiếu: %s | Thay thế an toàn: %s | Hướng dẫn: %s\n",
                        a.relationType(), a.groupName(), a.matchedAllergy(),
                        a.matchedDrug().isBlank() ? "(chưa kê)" : a.matchedDrug(),
                        String.join(", ", a.safeAlternatives()), a.clinicalGuidance()));
            }
        }
        if (!safety.icd10Matches().isEmpty()) {
            sb.append("[ĐỐI CHIẾU TỪ ĐIỂN ICD-10 BỘ Y TẾ]:\n");
            for (Icd10Match m : safety.icd10Matches()) {
                sb.append(String.format("- %s: %s (%s)\n", m.icd10Code(), m.diseaseNameVi(), m.matchType()));
            }
        }
        if (safety.ddiAlerts().isEmpty() && safety.allergyAlerts().isEmpty() && safety.icd10Matches().isEmpty()) {
            sb.append("- Không ghi nhận xung đột DDI hoặc dị ứng chéo trong dữ liệu Lớp 2 hiện có.\n");
        }

        sb.append("\n=== PHẦN 3: TRI THỨC PHÁC ĐỒ ĐIỀU TRỊ BỘ Y TẾ (CLINICAL RAG CONTEXT) ===\n");
        if (chunks != null && !chunks.isEmpty()) {
            for (int i = 0; i < chunks.size(); i++) {
                RankedChunk chunk = chunks.get(i);
                sb.append(String.format("[%d] Phác đồ: %s (%s) | Chuyên khoa: %s | Mục: %s\n",
                        i + 1, chunk.documentTitle(), chunk.documentCode(), chunk.specialty(), chunk.sectionTitle()));
                sb.append("Nội dung:\n").append(chunk.effectiveContentForLlm(useParentExpansion)).append("\n\n");
            }
            sb.append("YÊU CẦU TRÍCH DẪN: Gắn [1], [2]... ngay sau mỗi ý sử dụng nội dung từ nguồn tương ứng ở Phần 3. Không dùng chỉ số ngoài [1..").append(chunks.size()).append("].\n\n");
        } else {
            sb.append("- Không tìm thấy đoạn phác đồ Lớp 1 phù hợp.\n\n");
        }

        sb.append("CÂU HỎI / YÊU CẦU CỦA BÁC SĨ: ").append(PhiScrubber.maskIdentifiers(ctx.cleanQuestion()));
        return sb.toString();
    }

    private List<String> collectWarnings(
            DeterministicSafetyResult safety,
            List<RankedChunk> chunks,
            DecomposedClinicalContext ctx,
            String pageData
    ) {
        LinkedHashSet<String> warnings = new LinkedHashSet<>();

        for (DdiAlert ddi : safety.ddiAlerts()) {
            warnings.add(String.format(
                    "CHỐNG CHỈ ĐỊNH DDI (%s): %s + %s — %s. Xử trí: %s",
                    ddi.sourceCode(), ddi.drug1(), ddi.drug2(), ddi.consequence(), ddi.management()
            ));
        }

        for (AllergyAlert allergy : safety.allergyAlerts()) {
            if ("DIRECT_CONTRAINDICATED".equals(allergy.relationType())) {
                warnings.add(String.format(
                        "CHỐNG CHỈ ĐỊNH DỊ ỨNG TRỰC TIẾP (%s): %s khớp tiền sử dị ứng '%s'. Thay thế an toàn: %s",
                        allergy.groupName(), allergy.matchedDrug(), allergy.matchedAllergy(),
                        String.join(", ", allergy.safeAlternatives())
                ));
            } else if ("CROSS_REACTIVE_CAUTION".equals(allergy.relationType())) {
                warnings.add(String.format(
                        "CẢNH BÁO DỊ ỨNG CHÉO (%s): %s có nguy cơ phản ứng chéo với '%s'. Thay thế an toàn: %s",
                        allergy.groupName(), allergy.matchedDrug(), allergy.matchedAllergy(),
                        String.join(", ", allergy.safeAlternatives())
                ));
            }
        }

        // Legacy fallback only when deterministic DDI SQL produced nothing and unit test passed raw DDI chunk
        if (safety.ddiAlerts().isEmpty() && !ctx.prescribedDrugs().isEmpty() && pageData != null && pageData.contains("Thuốc đang chỉ định:")) {
            warnings.addAll(extractLegacyChunkDdiWarnings(chunks, pageData));
        }

        return new ArrayList<>(warnings);
    }

    private List<String> extractLegacyChunkDdiWarnings(List<RankedChunk> chunks, String pageData) {
        List<String> warnings = new ArrayList<>();
        int medIdx = pageData.indexOf("Thuốc đang chỉ định:");
        String medsPart = medIdx != -1 ? pageData.substring(medIdx).toLowerCase() : "";
        if (chunks != null) {
            for (RankedChunk chunk : chunks) {
                if ("BYT-QD-5948-DDI".equals(chunk.documentCode())
                        || (chunk.sectionTitle() != null && chunk.sectionTitle().toLowerCase().contains("tương tác"))) {
                    String titleLower = chunk.sectionTitle() != null ? chunk.sectionTitle().toLowerCase() : "";
                    String contentLower = chunk.content() != null ? chunk.content().toLowerCase() : "";
                    for (String med : medsPart.split("[;,()]")) {
                        String cleanMed = med.trim().replaceAll("(?i)(thuốc đang chỉ định:|\\d+mg|\\d+ml|viên|lần|ngày|sau|khi|ăn)", "").trim();
                        if (cleanMed.length() >= 3 && (titleLower.contains(cleanMed) || contentLower.contains(cleanMed))) {
                            warnings.add("Cảnh báo tương tác thuốc DDI từ Dược thư Quốc gia: " + chunk.sectionTitle());
                            break;
                        }
                    }
                }
            }
        }
        return warnings.stream().distinct().collect(Collectors.toList());
    }

    private List<ClinicalSuggestionItem> buildSuggestions(
            List<RankedChunk> guidelineChunks,
            DeterministicSafetyResult safety,
            String consultationId
    ) {
        List<ClinicalSuggestionItem> items = new ArrayList<>();

        for (DdiAlert ddi : safety.ddiAlerts()) {
            items.add(ClinicalSuggestionItem.builder()
                    .type("WARNING")
                    .text(String.format("[%s] Chống chỉ định %s + %s: %s",
                            ddi.sourceCode(), ddi.drug1(), ddi.drug2(), ddi.consequence()))
                    .evidenceRefs(List.of(EvidenceRef.builder()
                            .sourceType("DETERMINISTIC_DDI")
                            .sourceId(ddi.sourceCode())
                            .field(ddi.drug1() + " + " + ddi.drug2())
                            .build()))
                    .build());
        }

        for (AllergyAlert a : safety.allergyAlerts()) {
            if ("DIRECT_CONTRAINDICATED".equals(a.relationType()) || "CROSS_REACTIVE_CAUTION".equals(a.relationType())) {
                items.add(ClinicalSuggestionItem.builder()
                        .type("WARNING")
                        .text(String.format("[%s] %s (%s): %s", a.groupCode(), a.matchedDrug(), a.relationType(), a.clinicalGuidance()))
                        .evidenceRefs(List.of(EvidenceRef.builder()
                                .sourceType("DETERMINISTIC_ALLERGY")
                                .sourceId(a.groupCode())
                                .field(a.matchedDrug())
                                .build()))
                        .build());
            }
        }

        if (guidelineChunks != null) {
            for (RankedChunk chunk : guidelineChunks) {
                String snippet = chunk.content() != null ? chunk.content() : "";
                if (snippet.length() > 200) {
                    snippet = snippet.substring(0, 200) + "...";
                }
                items.add(ClinicalSuggestionItem.builder()
                        .type("CLINICAL_GUIDELINE_RECOMMENDATION")
                        .text(String.format("[%s] %s: %s", chunk.documentCode(), chunk.sectionTitle(), snippet))
                        .evidenceRefs(List.of(EvidenceRef.builder()
                                .sourceType("CLINICAL_GUIDELINE")
                                .sourceId(chunk.documentCode())
                                .field(chunk.sectionTitle())
                                .build()))
                        .build());
            }
        }

        if (items.isEmpty()) {
            items.add(ClinicalSuggestionItem.builder()
                    .type("DIFFERENTIAL_DIAGNOSIS")
                    .text("Gợi ý phân tích lâm sàng")
                    .evidenceRefs(List.of(EvidenceRef.builder()
                            .sourceType("CONSULTATION")
                            .sourceId(consultationId)
                            .field("symptoms")
                            .build()))
                    .build());
        }
        return items;
    }

    private ClinicalSuggestionResponse buildRuleBasedSuggestions(
            String interactionId,
            UUID actorId,
            String consultationId,
            List<RankedChunk> chunks,
            List<String> warnings,
            DeterministicSafetyResult safety
    ) {
        List<ClinicalSuggestionItem> suggestions = buildSuggestions(chunks, safety, consultationId);
        List<ClinicalCitationDto> citations = buildCitationsFromChunks(chunks, 3);
        String summary = "Trợ lý AI Lâm Sàng: Hiện tại cổng LLM tạm thời chưa phản hồi, nhưng hệ thống đã tìm kiếm được các mục phác đồ Bộ Y Tế liên quan trong kho tri thức của bệnh viện để Bác sĩ tham khảo nhanh bên dưới.";

        ClinicalSuggestionResponse response = ClinicalSuggestionResponse.builder()
                .interactionId(interactionId)
                .mode("SERVICE_UNAVAILABLE")
                .summary(summary)
                .suggestions(suggestions)
                .citations(citations)
                .missingInformation(List.of())
                .warnings(warnings != null ? warnings : List.of())
                .disclaimer(MEDICAL_DISCLAIMER)
                .model(AiModelInfo.builder().provider("CareFlow AI").name("careflow-clinical-assistant").version("2.0.0").build())
                .generatedAt(Instant.now().toString())
                .build();
        saveInteraction(interactionId, actorId, consultationId, response);
        return response;
    }

    private ClinicalSuggestionResponse buildRuleBasedChat(
            String interactionId,
            UUID actorId,
            String consultationId,
            String message,
            List<String> warnings,
            DeterministicSafetyResult safety
    ) {
        String replySummary = "Trợ lý AI Lâm Sàng: Hiện tại dịch vụ AI đang tạm thời chưa khả dụng. Rất mong Bác sĩ thông cảm và vui lòng sử dụng lại sau.";
        List<ClinicalSuggestionItem> suggestions = buildSuggestions(List.of(), safety, consultationId);
        if (safety.ddiAlerts().isEmpty() && safety.allergyAlerts().isEmpty()) {
            suggestions = List.of();
        }

        ClinicalSuggestionResponse response = ClinicalSuggestionResponse.builder()
                .interactionId(interactionId)
                .mode("SERVICE_UNAVAILABLE")
                .summary(replySummary)
                .suggestions(suggestions)
                .citations(List.of())
                .missingInformation(List.of())
                .warnings(warnings != null ? warnings : List.of())
                .disclaimer(MEDICAL_DISCLAIMER)
                .model(AiModelInfo.builder().provider("CareFlow AI").name("careflow-clinical-assistant").version("2.0.0").build())
                .generatedAt(Instant.now().toString())
                .build();
        saveInteraction(interactionId, actorId, consultationId, response);
        return response;
    }

    private List<ClinicalCitationDto> buildCitationsFromChunks(List<RankedChunk> chunks, int limit) {
        if (chunks == null || chunks.isEmpty()) {
            return List.of();
        }
        return chunks.stream()
                .limit(Math.max(1, limit))
                .map(chunk -> ClinicalCitationDto.builder()
                        .sourceId((chunk.documentCode() != null ? chunk.documentCode() : "BYT-GUIDELINE") + "-" + chunk.chunkId())
                        .title(chunk.documentTitle() != null ? chunk.documentTitle() : "Phác đồ điều trị Bộ Y Tế")
                        .revision(chunk.sectionTitle() != null ? chunk.sectionTitle() : "Hướng dẫn chuẩn")
                        .url("https://kcb.vn")
                        .contentHash(Integer.toHexString(chunk.content() != null ? chunk.content().hashCode() : 0))
                        .reviewedAt(Instant.now().toString())
                        .quote(chunk.content() != null && chunk.content().length() > 300
                                ? chunk.content().substring(0, 300) + "..."
                                : (chunk.content() != null ? chunk.content() : ""))
                        .synthetic(false)
                        .build())
                .toList();
    }

    private RagDebugResponse buildDebugResponse(
            String interactionId,
            String mode,
            boolean abstained,
            RagSearchOptions searchOptions,
            DecomposedClinicalContext ctx,
            ExpansionResult expansion,
            DeterministicSafetyResult safety,
            HybridSearchResult ragResult,
            String answer,
            List<Integer> citedIndices,
            List<Integer> invalidIndices,
            List<ClinicalCitationDto> verifiedCitations,
            List<String> warnings,
            AiModelInfo model,
            long decomposeMs,
            long llmMs,
            long totalMs
    ) {
        SearchLatencyBreakdown sLat = ragResult.latency() != null ? ragResult.latency() : SearchLatencyBreakdown.empty();
        return RagDebugResponse.builder()
                .interactionId(interactionId)
                .mode(mode)
                .abstained(abstained)
                .top1RerankScore(ragResult.top1RerankScore())
                .abstentionThreshold(searchOptions.abstentionThreshold())
                .cleanQuestion(ctx.cleanQuestion())
                .retrievalQuery(ctx.retrievalQuery())
                .expandedQuery(expansion.expandedQuery())
                .appliedAbbreviations(expansion.appliedExpansions())
                .extractedDrugs(ctx.prescribedDrugs())
                .extractedAllergies(ctx.allergies())
                .extractedIcd10Codes(ctx.icd10Codes())
                .deterministicSafety(safety)
                .stage1Candidates(toDebugChunks(ragResult.stage1Candidates()))
                .retrievedChunks(toDebugChunks(ragResult.finalChunks()))
                .generatedAnswer(answer)
                .citedIndices(citedIndices)
                .invalidCitationIndices(invalidIndices)
                .verifiedCitations(verifiedCitations)
                .warnings(warnings)
                .model(model)
                .latencyBreakdown(RagLatencyBreakdown.builder()
                        .decomposeAndExpandMs(decomposeMs)
                        .track1SafetyMs(safety.latencyMs())
                        .embedMs(sLat.embedMs())
                        .vectorSqlMs(sLat.vectorSqlMs())
                        .sparseSqlMs(sLat.sparseSqlMs())
                        .trigramSqlMs(sLat.trigramSqlMs())
                        .rerankMs(sLat.rerankMs())
                        .track2TotalMs(sLat.totalSearchMs())
                        .llmMs(llmMs)
                        .totalMs(totalMs)
                        .build())
                .build();
    }

    private List<DebugChunkDto> toDebugChunks(List<RankedChunk> chunks) {
        if (chunks == null) {
            return List.of();
        }
        return chunks.stream()
                .map(c -> DebugChunkDto.builder()
                        .chunkId(c.chunkId())
                        .parentChunkId(c.parentChunkId())
                        .documentCode(c.documentCode())
                        .documentTitle(c.documentTitle())
                        .specialty(c.specialty())
                        .sectionTitle(c.sectionTitle())
                        .childContent(c.content())
                        .parentContent(c.parentContent())
                        .rrfScore(c.rrfScore())
                        .rerankScore(c.rerankScore())
                        .vectorScore(c.vectorScore())
                        .sparseScore(c.sparseScore())
                        .trigramScore(c.trigramScore())
                        .build())
                .toList();
    }

    private static boolean flagOr(Boolean override, boolean defaultVal) {
        return override != null ? override : defaultVal;
    }
}
