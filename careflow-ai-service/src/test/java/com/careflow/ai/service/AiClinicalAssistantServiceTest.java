package com.careflow.ai.service;

import com.careflow.ai.dto.request.ClinicalChatRequest;
import com.careflow.ai.dto.request.ClinicalSuggestionRequest;
import com.careflow.ai.dto.response.ClinicalSuggestionResponse;
import com.careflow.ai.rag.CitationVerifier;
import com.careflow.ai.rag.ClinicalContextDecomposer;
import com.careflow.ai.rag.DeterministicClinicalSafetyService;
import com.careflow.ai.rag.DeterministicClinicalSafetyService.AllergyAlert;
import com.careflow.ai.rag.DeterministicClinicalSafetyService.DdiAlert;
import com.careflow.ai.rag.DeterministicClinicalSafetyService.DeterministicSafetyResult;
import com.careflow.ai.rag.RagProperties;
import com.careflow.ai.rag.VietnameseClinicalAbbreviationExpander;
import com.careflow.ai.rag.VietnameseSparseQueryBuilder;
import com.careflow.ai.service.ClinicalHybridSearchService.HybridSearchResult;
import com.careflow.ai.service.ClinicalHybridSearchService.RankedChunk;
import com.careflow.ai.service.ClinicalHybridSearchService.SearchLatencyBreakdown;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;

import java.util.List;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class AiClinicalAssistantServiceTest {

    @Mock
    private GeminiClientService geminiClientService;

    @Mock
    private DeepSeekClientService deepSeekClientService;

    @Mock
    private ClinicalHybridSearchService clinicalHybridSearchService;

    private AiClinicalAssistantService assistantService;

    @BeforeEach
    void setUp() {
        assistantService = new AiClinicalAssistantService(
                geminiClientService,
                deepSeekClientService,
                clinicalHybridSearchService
        );
    }

    @Test
    @DisplayName("Gợi ý lâm sàng: Bổ sung ngữ cảnh phác đồ Bộ Y Tế vào Prompt và trích xuất EvidenceRefs qua CitationVerifier")
    void testGetClinicalSuggestions_WithRagContext_InjectsGuidelinesAndEvidence() {
        UUID chunkId = UUID.randomUUID();
        RankedChunk mockChunk = new RankedChunk(
                chunkId,
                "BYT-QD-4800-HOHAP",
                "Hướng dẫn chẩn đoán và điều trị viêm phổi mắc phải tại cộng đồng",
                "HÔ HẤP",
                "4.1. Điều trị kháng sinh ban đầu",
                "Lựa chọn Amoxicillin/Clavulanic hoặc Cephalosporin thế hệ 3 kết hợp Macrolide.",
                0.032
        );

        when(clinicalHybridSearchService.search(anyString(), any()))
                .thenReturn(List.of(mockChunk));
        when(geminiClientService.isGeminiConfigured()).thenReturn(true);

        ArgumentCaptor<String> promptCaptor = ArgumentCaptor.forClass(String.class);
        when(geminiClientService.generateClinicalContent(anyString(), promptCaptor.capture()))
                .thenReturn("Phân tích ca bệnh: Cần ưu tiên dùng Amoxicillin-Clavulanic theo phác đồ BYT [1].");

        ClinicalSuggestionRequest request = ClinicalSuggestionRequest.builder()
                .consultationId(UUID.randomUUID().toString())
                .question("Bệnh nhân ho sốt, nghi viêm phổi, xin gợi ý phác đồ kháng sinh")
                .pageData("Triệu chứng: Ho đờm xanh, sốt 38.5 độ")
                .build();

        ClinicalSuggestionResponse response = assistantService.getClinicalSuggestions(request);

        assertThat(response).isNotNull();
        assertThat(response.getMode()).isEqualTo("LLM_PROVIDER");
        assertThat(response.getSummary()).contains("Amoxicillin-Clavulanic");

        String capturedPrompt = promptCaptor.getValue();
        assertThat(capturedPrompt).contains("BYT-QD-4800-HOHAP");
        assertThat(capturedPrompt).contains("4.1. Điều trị kháng sinh ban đầu");
        assertThat(capturedPrompt).contains("Lựa chọn Amoxicillin/Clavulanic");

        assertThat(response.getSuggestions()).isNotEmpty();
        assertThat(response.getSuggestions().stream().anyMatch(s ->
                s.getEvidenceRefs() != null && s.getEvidenceRefs().stream().anyMatch(e ->
                        "CLINICAL_GUIDELINE".equals(e.getSourceType()) &&
                        "BYT-QD-4800-HOHAP".equals(e.getSourceId())
                )
        )).isTrue();
    }

    @Test
    @DisplayName("Chat lâm sàng: Nhúng ngữ cảnh tra cứu DDI tương tác thuốc vào LLM Prompt")
    void testProcessClinicalChat_WithDdiRagContext_AugmentsPrompt() {
        UUID chunkId = UUID.randomUUID();
        RankedChunk ddiChunk = new RankedChunk(
                chunkId,
                "BYT-QD-5948-DDI",
                "Dược thư Quốc gia & Hướng dẫn Tương tác thuốc",
                "DƯỢC LÂM SÀNG",
                "Tương tác Clopidogrel - Omeprazole",
                "Omeprazole ức chế CYP2C19 làm giảm hoạt hóa Clopidogrel, tăng nguy cơ biến cố tim mạch. Khuyến cáo thay bằng Pantoprazole.",
                0.031
        );

        when(clinicalHybridSearchService.search(anyString(), any()))
                .thenReturn(List.of(ddiChunk));
        when(geminiClientService.isGeminiConfigured()).thenReturn(true);

        ArgumentCaptor<String> promptCaptor = ArgumentCaptor.forClass(String.class);
        when(geminiClientService.generateClinicalContent(anyString(), promptCaptor.capture()))
                .thenReturn("Cảnh báo DDI: Tránh kê chung Clopidogrel với Omeprazole [1].");

        ClinicalChatRequest chatRequest = ClinicalChatRequest.builder()
                .consultationId(UUID.randomUUID().toString())
                .message("Có thể kê Clopidogrel kèm Omeprazole cho bệnh nhân không?")
                .build();

        ClinicalSuggestionResponse response = assistantService.processClinicalChat(chatRequest);

        assertThat(response).isNotNull();
        assertThat(response.getMode()).isEqualTo("LLM_PROVIDER");

        String capturedPrompt = promptCaptor.getValue();
        assertThat(capturedPrompt).contains("BYT-QD-5948-DDI");
        assertThat(capturedPrompt).contains("Tương tác Clopidogrel - Omeprazole");
        assertThat(capturedPrompt).contains("CYP2C19");
        assertThat(response.getCitations()).hasSize(1);
    }

    @Test
    @DisplayName("Fallback: Trả về trạng thái an toàn khi tất cả AI Providers không phản hồi")
    void testGetClinicalSuggestions_WhenAiFails_GracefulFallback() {
        when(clinicalHybridSearchService.search(anyString(), any())).thenReturn(List.of());
        when(geminiClientService.isGeminiConfigured()).thenReturn(false);
        when(deepSeekClientService.isDeepSeekConfigured()).thenReturn(false);

        ClinicalSuggestionRequest request = ClinicalSuggestionRequest.builder()
                .consultationId(UUID.randomUUID().toString())
                .question("Tư vấn liều thuốc")
                .build();

        ClinicalSuggestionResponse response = assistantService.getClinicalSuggestions(request);

        assertThat(response).isNotNull();
        assertThat(response.getMode()).isEqualTo("SERVICE_UNAVAILABLE");
        assertThat(response.getSummary()).contains("Trợ lý AI Lâm Sàng");
    }

    @Test
    @DisplayName("V2 Citation Verification: chỉ giữ nguồn [1] thực sự trích dẫn, loại bỏ [2] chưa trích và [9] ngoài biên")
    void testInlineCitationVerification_FiltersUncitedAndInvalid() {
        RankedChunk c1 = new RankedChunk(
                UUID.randomUUID(), UUID.randomUUID(), "4815/QĐ-BYT", "Phác đồ Viêm phổi",
                "HO_HAP", "Kháng sinh ngoại trú", "Child 1", "Parent 1 đầy đủ", 0.03, 0.92, 0.88, 0.5, null);
        RankedChunk c2 = new RankedChunk(
                UUID.randomUUID(), UUID.randomUUID(), "1851/QĐ-BYT", "Phác đồ Hen",
                "HO_HAP", "Hen phế quản", "Child 2", "Parent 2", 0.02, 0.45, 0.50, null, null);

        when(clinicalHybridSearchService.searchDetailed(anyString(), any(), anyList(), any()))
                .thenReturn(new HybridSearchResult(List.of(c1, c2), List.of(c1, c2), true, false, 0.92, SearchLatencyBreakdown.empty()));
        when(deepSeekClientService.isDeepSeekConfigured()).thenReturn(true);
        when(deepSeekClientService.generateClinicalContent(anyString(), anyString()))
                .thenReturn("Khuyến nghị dùng Amoxicillin theo [1]. Không dùng nguồn [9].");

        ClinicalSuggestionRequest req = ClinicalSuggestionRequest.builder()
                .consultationId(UUID.randomUUID().toString())
                .question("Điều trị VPCĐ")
                .build();

        ClinicalSuggestionResponse response = assistantService.getClinicalSuggestions(req);

        assertThat(response.getMode()).isEqualTo("LLM_PROVIDER");
        assertThat(response.getCitations()).hasSize(1);
        assertThat(response.getCitations().getFirst().getSourceId()).startsWith("4815/QĐ-BYT");
    }

    @Test
    @DisplayName("V2 Abstention Gate: trả OUT_OF_SCOPE_ABSTENTION khi ngoài phạm vi và không gọi LLM bịa đặt")
    void testAbstentionGate_OutOfScopeSkipsLlm() {
        when(clinicalHybridSearchService.searchDetailed(anyString(), any(), anyList(), any()))
                .thenReturn(new HybridSearchResult(List.of(), List.of(), true, true, 0.03, SearchLatencyBreakdown.empty()));

        ClinicalSuggestionRequest req = ClinicalSuggestionRequest.builder()
                .consultationId(UUID.randomUUID().toString())
                .question("Phác đồ hóa trị ung thư phổi di căn não?")
                .build();

        ClinicalSuggestionResponse response = assistantService.getClinicalSuggestions(req);

        assertThat(response.getMode()).isEqualTo("OUT_OF_SCOPE_ABSTENTION");
        assertThat(response.getSummary()).contains("Chưa đủ căn cứ trong phạm vi phác đồ Bộ Y Tế");
        assertThat(response.getCitations()).isEmpty();
        verifyNoInteractions(deepSeekClientService, geminiClientService);
    }

    @Test
    @DisplayName("V2 Track 1 Deterministic Safety: cảnh báo DDI & Dị ứng chéo vượt qua Abstention Gate và gắn WARNING")
    void testDeterministicSafetyOverridesAbstentionAndAddsWarnings() {
        DeterministicClinicalSafetyService safetyMock = mock(DeterministicClinicalSafetyService.class);
        AiClinicalAssistantService v2Assistant = new AiClinicalAssistantService(
                geminiClientService,
                deepSeekClientService,
                clinicalHybridSearchService,
                null,
                new ClinicalContextDecomposer(),
                new VietnameseClinicalAbbreviationExpander(),
                safetyMock,
                new CitationVerifier(),
                new RagProperties(),
                new VietnameseSparseQueryBuilder()
        );

        DeterministicSafetyResult safetyHits = new DeterministicSafetyResult(
                List.of(new DdiAlert(42, "Clarithromycin", "Simvastatin", "CONTRAINDICATED",
                        "Ức chế CYP3A4", "Tăng nguy cơ tiêu cơ vân cấp", "Ngừng statin", "5948/QĐ-BYT")),
                List.of(new AllergyAlert("BETA_LACTAM_PENICILLIN", "Nhóm Penicillin", "penicillin", "cefuroxime",
                        "CROSS_REACTIVE_CAUTION", "CRITICAL_DIRECT_HIGH_CROSS",
                        List.of("azithromycin", "levofloxacin"), "Tránh Beta-lactam", "51/2017/TT-BYT")),
                List.of(),
                3L
        );

        when(safetyMock.evaluate(any())).thenReturn(safetyHits);
        when(clinicalHybridSearchService.searchDetailed(anyString(), any(), anyList(), any()))
                .thenReturn(new HybridSearchResult(List.of(), List.of(), true, true, 0.05, SearchLatencyBreakdown.empty()));
        when(deepSeekClientService.isDeepSeekConfigured()).thenReturn(true);
        ArgumentCaptor<String> promptCaptor = ArgumentCaptor.forClass(String.class);
        when(deepSeekClientService.generateClinicalContent(anyString(), promptCaptor.capture()))
                .thenReturn("Cảnh báo chống chỉ định Clarithromycin + Simvastatin và dị ứng chéo Cefuroxime.");

        ClinicalSuggestionRequest req = ClinicalSuggestionRequest.builder()
                .consultationId(UUID.randomUUID().toString())
                .question("Kiểm tra đơn thuốc hiện tại")
                .pageData("Dị ứng: Penicillin (CRITICAL) | Thuốc đang chỉ định: Clarithromycin 500mg; Simvastatin 20mg; Cefuroxime 500mg")
                .build();

        ClinicalSuggestionResponse response = v2Assistant.getClinicalSuggestions(req);

        assertThat(response.getMode()).isEqualTo("LLM_PROVIDER");
        assertThat(response.getWarnings())
                .anyMatch(w -> w.contains("Clarithromycin + Simvastatin"))
                .anyMatch(w -> w.contains("DỊ ỨNG CHÉO"));
        assertThat(promptCaptor.getValue())
                .contains("tiêu cơ vân cấp")
                .contains("CROSS_REACTIVE_CAUTION");
    }

    // Không gửi ConsultationId thô và loại bỏ PHI khỏi prompt gửi ra LLM bên ngoài
    @Test
    @DisplayName("Prompt bảo mật PHI: không chứa ConsultationId, tên bệnh nhân, SĐT, CCCD khi gửi LLM")
    void testPromptStripsPatientNameConsultationIdAndIdentifiers() {
        AiClinicalAssistantService v2Assistant = new AiClinicalAssistantService(
                geminiClientService,
                deepSeekClientService,
                clinicalHybridSearchService
        );
        UUID consultationUuid = UUID.randomUUID();
        when(deepSeekClientService.isDeepSeekConfigured()).thenReturn(true);
        ArgumentCaptor<String> promptCaptor = ArgumentCaptor.forClass(String.class);
        when(deepSeekClientService.generateClinicalContent(anyString(), promptCaptor.capture()))
                .thenReturn("Khuyến nghị lâm sàng an toàn.");

        ClinicalSuggestionRequest req = ClinicalSuggestionRequest.builder()
                .consultationId(consultationUuid.toString())
                .question("Bệnh nhân SĐT 0912345678 dùng thuốc gì?")
                .pageRoute("/consultation/" + consultationUuid)
                .pageData("Bệnh nhân: Nguyễn Văn An (Nam, 62 tuổi) | SĐT: 0912345678 | CCCD: 079064001234")
                .build();

        v2Assistant.getClinicalSuggestions(req);

        assertThat(promptCaptor.getValue())
                .doesNotContain(consultationUuid.toString())
                .doesNotContain("Mã ca khám")
                .doesNotContain("Nguyễn Văn An")
                .doesNotContain("0912345678")
                .doesNotContain("079064001234")
                .contains("Bệnh nhân: Nam, 62 tuổi");
    }

    @Test
    @DisplayName("Prompt bảo vệ nhi khoa & quy tắc an toàn đặc biệt: đính kèm tuổi bệnh nhi và quy tắc cấm gel NSAID / phối hợp QT")
    void testPediatricAgeAndClinicalSafetyRulesInjectedInPrompt() {
        AiClinicalAssistantService v2Assistant = new AiClinicalAssistantService(
                geminiClientService,
                deepSeekClientService,
                clinicalHybridSearchService
        );
        when(deepSeekClientService.isDeepSeekConfigured()).thenReturn(true);
        ArgumentCaptor<String> sysCaptor = ArgumentCaptor.forClass(String.class);
        ArgumentCaptor<String> promptCaptor = ArgumentCaptor.forClass(String.class);
        when(deepSeekClientService.generateClinicalContent(sysCaptor.capture(), promptCaptor.capture()))
                .thenReturn("Khuyến nghị dùng Azithromycin và Paracetamol cho bệnh nhi.");

        ClinicalSuggestionRequest req = ClinicalSuggestionRequest.builder()
                .consultationId(UUID.randomUUID().toString())
                .question("Bệnh nhi nam 7 tuổi dị ứng Penicillin chọn kháng sinh gì?")
                .pageData("Bệnh nhân: Phạm Đức Anh, Nam, 7 tuổi | Chẩn đoán: Viêm amiđan cấp | Dị ứng: Penicillin")
                .build();

        v2Assistant.getClinicalSuggestions(req);

        assertThat(sysCaptor.getValue())
                .contains("DỊ ỨNG NSAID/ASPIRIN")
                .contains("diclofenac gel")
                .contains("GIỚI HẠN KHÁNG SINH NHI KHOA")
                .contains("Macrolid + Fluoroquinolon");
        assertThat(promptCaptor.getValue())
                .contains("Tuổi bệnh nhân: 7 tuổi")
                .contains("Bệnh nhi < 18 tuổi");
    }
}
