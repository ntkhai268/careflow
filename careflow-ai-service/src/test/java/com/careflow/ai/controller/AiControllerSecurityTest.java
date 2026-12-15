package com.careflow.ai.controller;

import com.careflow.ai.clinical.AiAccess;
import com.careflow.ai.clinical.AiErrors;
import com.careflow.ai.dto.request.ClinicalSuggestionRequest;
import com.careflow.ai.dto.request.VoiceTextProcessingRequest;
import com.careflow.ai.dto.response.ClinicalSuggestionResponse;
import com.careflow.ai.dto.response.VoiceClinicalFieldsResponse;
import com.careflow.ai.service.AiClinicalAssistantService;
import com.careflow.ai.service.AiVoiceProcessingService;
import com.careflow.ai.service.ClinicalHybridSearchService;
import com.careflow.ai.service.DeepSeekClientService;
import com.careflow.ai.service.GeminiClientService;
import com.careflow.common.exception.BusinessException;
import com.careflow.common.exception.GlobalExceptionHandler;
import com.careflow.common.security.ActiveSessionClient;
import com.careflow.common.security.ActiveSessionFilter;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.http.MediaType;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.time.Instant;
import java.util.List;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.when;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

class AiControllerSecurityTest {

    private static ActiveSessionClient.Principal principal(UUID userId, String role) {
        return new ActiveSessionClient.Principal(true, userId, role, UUID.randomUUID(), Instant.now().plusSeconds(600));
    }

    @Test
    @DisplayName("AiVoiceController: chặn role PATIENT/STAFF với HTTP 403 và cho phép DOCTOR với HTTP 200")
    void voiceEndpointsRequireDoctorRole() throws Exception {
        AiVoiceProcessingService voiceService = mock(AiVoiceProcessingService.class);
        when(voiceService.processTextToFields(any())).thenReturn(VoiceClinicalFieldsResponse.builder().transcriptText("Sốt").build());
        AiAccess access = new AiAccess(new ObjectMapper(), mock(org.springframework.beans.factory.ObjectProvider.class),
                "http://127.0.0.1:0", "http://127.0.0.1:0", "ai-service", "k".repeat(32));

        MockMvc mvc = MockMvcBuilders.standaloneSetup(new AiVoiceController(voiceService, access))
                .setControllerAdvice(new GlobalExceptionHandler())
                .build();

        String body = "{\"transcriptText\":\"Sốt 38 độ\"}";

        mvc.perform(post("/api/ai/text-to-clinical-fields")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body)
                        .requestAttr(ActiveSessionFilter.VERIFIED_PRINCIPAL_ATTRIBUTE, principal(UUID.randomUUID(), "PATIENT")))
                .andExpect(status().isForbidden());

        mvc.perform(post("/api/ai/text-to-clinical-fields")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(body)
                        .header("Authorization", "Bearer doctor-token")
                        .requestAttr(ActiveSessionFilter.VERIFIED_PRINCIPAL_ATTRIBUTE, principal(UUID.randomUUID(), "DOCTOR")))
                .andExpect(status().isOk());
    }

    @Test
    @DisplayName("AiClinicalController: ép kiểm tra quyền ca khám ngay cả khi truyền pageData, và chống IDOR đọc interaction")
    void clinicalEndpointsEnforceConsultationAccessAndInteractionOwnership() throws Exception {
        GeminiClientService gemini = mock(GeminiClientService.class);
        DeepSeekClientService deepSeek = mock(DeepSeekClientService.class);
        ClinicalHybridSearchService hybrid = mock(ClinicalHybridSearchService.class);
        when(hybrid.search(anyString(), any())).thenReturn(List.of());
        when(deepSeek.isDeepSeekConfigured()).thenReturn(true);
        when(deepSeek.generateClinicalContent(anyString(), anyString())).thenReturn("Phân tích lâm sàng an toàn.");

        AiClinicalAssistantService assistant = new AiClinicalAssistantService(gemini, deepSeek, hybrid);
        AiAccess access = mock(AiAccess.class);
        UUID ownerDoctor = UUID.randomUUID();
        UUID otherDoctor = UUID.randomUUID();
        UUID consultationId = UUID.randomUUID();

        when(access.doctor(any())).thenAnswer(inv -> {
            MockHttpServletRequest req = inv.getArgument(0);
            var p = (ActiveSessionClient.Principal) req.getAttribute(ActiveSessionFilter.VERIFIED_PRINCIPAL_ATTRIBUTE);
            return new AiAccess.Actor(p.userId(), "Bearer token");
        });
        when(access.context(any(), any())).thenAnswer(inv -> {
            AiAccess.Actor actor = inv.getArgument(1);
            if (!ownerDoctor.equals(actor.id())) {
                throw new BusinessException(403, "Bác sĩ không còn phụ trách ca khám");
            }
            return new AiAccess.Context("NOI_TONG_QUAT", new ObjectMapper().createObjectNode());
        });

        MockMvc mvc = MockMvcBuilders.standaloneSetup(new AiClinicalController(assistant, access))
                .setControllerAdvice(new AiErrors())
                .build();

        String reqJson = "{\"consultationId\":\"" + consultationId + "\",\"question\":\"Gợi ý kháng sinh\",\"pageData\":\"Triệu chứng: Ho sốt\"}";

        // Other doctor supplying pageData MUST still receive 403
        mvc.perform(post("/api/ai/clinical-suggestions")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(reqJson)
                        .requestAttr(ActiveSessionFilter.VERIFIED_PRINCIPAL_ATTRIBUTE, principal(otherDoctor, "DOCTOR")))
                .andExpect(status().isForbidden());

        // Owning doctor succeeds, and interaction is stored with ownerDoctor
        String respBody = mvc.perform(post("/api/ai/clinical-suggestions")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(reqJson)
                        .requestAttr(ActiveSessionFilter.VERIFIED_PRINCIPAL_ATTRIBUTE, principal(ownerDoctor, "DOCTOR")))
                .andExpect(status().isOk())
                .andReturn().getResponse().getContentAsString();

        String interactionId = new ObjectMapper().readTree(respBody).path("data").path("interactionId").asText();
        assertThat(interactionId).isNotBlank();

        // Other doctor reading stored interaction receives 403 (anti-IDOR)
        mvc.perform(get("/api/ai/interactions/" + interactionId)
                        .requestAttr(ActiveSessionFilter.VERIFIED_PRINCIPAL_ATTRIBUTE, principal(otherDoctor, "DOCTOR")))
                .andExpect(status().isForbidden());

        // Owning doctor reads interaction successfully
        mvc.perform(get("/api/ai/interactions/" + interactionId)
                        .requestAttr(ActiveSessionFilter.VERIFIED_PRINCIPAL_ATTRIBUTE, principal(ownerDoctor, "DOCTOR")))
                .andExpect(status().isOk());
    }

    @Test
    @DisplayName("interactionStore: giới hạn kích thước tối đa 500 bản ghi tránh rò rỉ bộ nhớ")
    void interactionStoreEvictsOldestEntriesBeyondLimit() {
        GeminiClientService gemini = mock(GeminiClientService.class);
        DeepSeekClientService deepSeek = mock(DeepSeekClientService.class);
        ClinicalHybridSearchService hybrid = mock(ClinicalHybridSearchService.class);
        when(hybrid.search(anyString(), any())).thenReturn(List.of());

        AiClinicalAssistantService assistant = new AiClinicalAssistantService(gemini, deepSeek, hybrid);
        UUID doctorId = UUID.randomUUID();
        String firstId = null;
        String lastId = null;
        for (int i = 0; i < 510; i++) {
            ClinicalSuggestionResponse r = assistant.getClinicalSuggestions(
                    ClinicalSuggestionRequest.builder()
                            .consultationId(UUID.randomUUID().toString())
                            .question("Câu hỏi thứ " + i)
                            .build(),
                    doctorId);
            if (i == 0) {
                firstId = r.getInteractionId();
            }
            lastId = r.getInteractionId();
        }
        assertThat(assistant.getInteractionById(firstId, doctorId)).isNull();
        assertThat(assistant.getInteractionById(lastId, doctorId)).isNotNull();
    }
}
