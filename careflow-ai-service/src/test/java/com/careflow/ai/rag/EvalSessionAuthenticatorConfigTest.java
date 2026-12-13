package com.careflow.ai.rag;

import com.careflow.ai.AiApplication;
import com.careflow.ai.dto.rag.RagDebugRequest;
import com.careflow.ai.dto.rag.RagDebugResponse;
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

import com.careflow.ai.controller.AiAvailabilityFilter;
import com.careflow.ai.rag.DeterministicClinicalSafetyService.DeterministicSafetyResult;

import java.util.List;
import java.util.Map;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.mockito.ArgumentMatchers.any;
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
                "security.caller.key=eval-authenticator-test-caller-key-32",
                "careflow.rag.eval-auth-token=" + EvalSessionAuthenticatorConfigTest.TEST_EVAL_TOKEN
        }
)
@ActiveProfiles("eval")
class EvalSessionAuthenticatorConfigTest {

    static final String TEST_EVAL_TOKEN = "careflow-rag-v2-eval-secret-token-32chars-minimum";

    @Autowired
    private TestRestTemplate restTemplate;

    @Autowired
    private ActiveSessionClient activeSessionClient;

    @MockitoBean
    private AiClinicalAssistantService assistantService;

    @Test
    @DisplayName("Eval token hợp lệ mở được POST /api/ai/internal/rag-debug không cần mock ActiveSessionClient")
    void validEvalBearerTokenPassesActiveSessionFilterForRagDebug() {
        RagDebugResponse mockResponse = RagDebugResponse.builder()
                .interactionId("eval-auth-ok")
                .mode("RETRIEVAL_ONLY")
                .abstained(false)
                .cleanQuestion("Test auth")
                .deterministicSafety(DeterministicSafetyResult.empty(1L))
                .stage1Candidates(List.of())
                .retrievedChunks(List.of())
                .warnings(List.of())
                .build();
        when(assistantService.executeRagDebug(any(RagDebugRequest.class))).thenReturn(mockResponse);

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        headers.setBearerAuth(TEST_EVAL_TOKEN);

        RagDebugRequest payload = RagDebugRequest.builder()
                .question("Test auth")
                .generateAnswer(false)
                .build();

        var response = restTemplate.postForEntity(
                "/api/ai/internal/rag-debug",
                new HttpEntity<>(payload, headers),
                JsonNode.class
        );

        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.OK);
        assertThat(response.getBody()).isNotNull();
        assertThat(response.getBody().path("data").path("interactionId").asText()).isEqualTo("eval-auth-ok");
    }

    @Test
    @DisplayName("Eval token bị từ chối ở endpoint khác và không dùng được khi thiếu/sai token")
    void evalTokenRejectedForOtherEndpointsAndMissingAuth() {
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);

        var missingAuthResp = restTemplate.postForEntity(
                "/api/ai/internal/rag-debug",
                new HttpEntity<>(Map.of("question", "no auth"), headers),
                JsonNode.class
        );
        assertThat(missingAuthResp.getStatusCode()).isEqualTo(HttpStatus.UNAUTHORIZED);

        assertThatThrownBy(() -> activeSessionClient.verifyRequest(
                "Bearer " + TEST_EVAL_TOKEN,
                "corr-1",
                null,
                "POST",
                "/api/ai/clinical-chat",
                null,
                null
        )).isInstanceOf(RuntimeException.class);
    }

    @Test
    @DisplayName("Secure/prod profile chặn /api/ai/internal/rag-debug dù eval profile đang bật")
    void secureProfileAlwaysBlocksRagDebug() throws Exception {
        MockEnvironment env = new MockEnvironment();
        env.setActiveProfiles("eval", "secure");
        AiAvailabilityFilter filter = new AiAvailabilityFilter(false, false, env);
        MockHttpServletResponse resp = new MockHttpServletResponse();
        MockFilterChain chain = new MockFilterChain();

        filter.doFilter(new MockHttpServletRequest("POST", "/api/ai/internal/rag-debug"), resp, chain);

        assertThat(resp.getStatus()).isEqualTo(503);
        assertThat(chain.getRequest()).isNull();
    }
}
