package com.careflow.ai.controller;

import com.careflow.ai.AiApplication;
import com.careflow.ai.dto.rag.RagDebugRequest;
import com.careflow.ai.dto.rag.RagDebugRequest.RagAblationFlags;
import com.careflow.ai.dto.rag.RagDebugResponse;
import com.careflow.ai.rag.DeterministicClinicalSafetyService.DeterministicSafetyResult;
import com.careflow.ai.service.AiClinicalAssistantService;
import com.careflow.common.security.ActiveSessionClient;
import com.fasterxml.jackson.databind.JsonNode;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.client.TestRestTemplate;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.mock.env.MockEnvironment;
import org.springframework.mock.web.MockFilterChain;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.mock.web.MockHttpServletResponse;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.bean.override.mockito.MockitoBean;

import java.time.Instant;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@SpringBootTest(
        classes = AiApplication.class,
        webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT,
        properties = {
                "careflow.rag.enabled=false",
                "careflow.voice.enabled=false",
                "careflow.clinical.enabled=false",
                "eureka.client.enabled=false",
                "spring.cloud.discovery.enabled=false",
                "security.caller.name=ai-service",
                "security.caller.key=rag-debug-test-only-caller-key-32chars"
        }
)
@ActiveProfiles("eval")
class RagDebugControllerTest {

    @Autowired
    private TestRestTemplate restTemplate;

    @MockitoBean
    private ActiveSessionClient activeSessionClient;

    @MockitoBean
    private AiClinicalAssistantService assistantService;

    @Test
    @DisplayName("eval profile: POST /api/ai/internal/rag-debug trả đầy đủ telemetry và chuyển tiếp cờ Ablation")
    void testRagDebugEndpointUnderEvalProfile() {
        when(activeSessionClient.verifyRequest(
                eq("Bearer eval-test-token"), any(), any(), any(), any(), any(), any()))
                .thenReturn(new ActiveSessionClient.Principal(
                        true, UUID.randomUUID(), "DOCTOR", UUID.randomUUID(), Instant.now().plusSeconds(600)));

        RagDebugResponse mockResponse = RagDebugResponse.builder()
                .interactionId("debug-123")
                .mode("RETRIEVAL_ONLY")
                .abstained(false)
                .top1RerankScore(0.94)
                .abstentionThreshold(0.35)
                .cleanQuestion("Điều trị VPCĐ ngoại trú")
                .expandedQuery("Điều trị VPCĐ ngoại trú viêm phổi mắc phải cộng đồng")
                .appliedAbbreviations(Map.of("VPCĐ", "viêm phổi mắc phải cộng đồng"))
                .deterministicSafety(DeterministicSafetyResult.empty(2L))
                .stage1Candidates(List.of())
                .retrievedChunks(List.of())
                .warnings(List.of())
                .build();
        when(assistantService.executeRagDebug(any(RagDebugRequest.class))).thenReturn(mockResponse);

        RagDebugRequest payload = RagDebugRequest.builder()
                .question("Điều trị VPCĐ ngoại trú")
                .specialty("HO_HAP")
                .generateAnswer(false)
                .ablation(RagAblationFlags.builder()
                        .useReranker(true)
                        .useParentExpansion(true)
                        .hnswIterativeScan(true)
                        .hnswEfSearch(100)
                        .build())
                .build();

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        headers.setBearerAuth("eval-test-token");

        var response = restTemplate.postForEntity(
                "/api/ai/internal/rag-debug",
                new HttpEntity<>(payload, headers),
                JsonNode.class
        );

        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.OK);
        assertThat(response.getBody()).isNotNull();
        assertThat(response.getBody().path("data").path("interactionId").asText()).isEqualTo("debug-123");
        assertThat(response.getBody().path("data").path("mode").asText()).isEqualTo("RETRIEVAL_ONLY");
        assertThat(response.getBody().path("data").path("top1RerankScore").asDouble()).isEqualTo(0.94);

        verify(assistantService).executeRagDebug(any(RagDebugRequest.class));
    }

    @Test
    @DisplayName("AiAvailabilityFilter: chặn /api/ai/internal/rag-debug ở secure/prod và chỉ mở ở eval/local/dev")
    void testAvailabilityFilterBlocksRagDebugInSecureAndProd() throws Exception {
        for (String profile : new String[]{"secure", "prod", "production"}) {
            MockEnvironment env = new MockEnvironment();
            env.setActiveProfiles(profile, "eval");
            AiAvailabilityFilter filter = new AiAvailabilityFilter(false, false, env);
            MockHttpServletResponse resp = new MockHttpServletResponse();
            MockFilterChain chain = new MockFilterChain();
            filter.doFilter(new MockHttpServletRequest("POST", "/api/ai/internal/rag-debug"), resp, chain);

            assertThat(resp.getStatus()).isEqualTo(503);
            assertThat(chain.getRequest()).isNull();
        }

        MockEnvironment evalEnv = new MockEnvironment();
        evalEnv.setActiveProfiles("eval");
        AiAvailabilityFilter evalFilter = new AiAvailabilityFilter(false, false, evalEnv);
        MockHttpServletResponse okResp = new MockHttpServletResponse();
        MockFilterChain okChain = new MockFilterChain();
        evalFilter.doFilter(new MockHttpServletRequest("POST", "/api/ai/internal/rag-debug"), okResp, okChain);
        assertThat(okChain.getRequest()).isNotNull();
    }
}
