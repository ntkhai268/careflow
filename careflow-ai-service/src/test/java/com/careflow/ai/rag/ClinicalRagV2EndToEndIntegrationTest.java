package com.careflow.ai.rag;

import com.careflow.ai.AiApplication;
import com.careflow.ai.dto.rag.RagDebugRequest;
import com.careflow.common.security.ActiveSessionClient;
import com.fasterxml.jackson.databind.JsonNode;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.client.TestRestTemplate;
import org.springframework.http.HttpEntity;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.context.bean.override.mockito.MockitoBean;

import java.time.Instant;
import java.util.HashSet;
import java.util.Set;
import java.util.UUID;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.eq;
import static org.mockito.Mockito.when;

@SpringBootTest(
        classes = AiApplication.class,
        webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT,
        properties = {
                "careflow.rag.enabled=true",
                "careflow.voice.enabled=false",
                "careflow.clinical.enabled=false",
                "eureka.client.enabled=false",
                "spring.cloud.discovery.enabled=false",
                "security.caller.name=ai-service",
                "security.caller.key=rag-e2e-test-only-caller-key-32chars"
        }
)
@ActiveProfiles("eval")
@EnabledIfEnvironmentVariable(named = "R6_DB_TESTS", matches = "1")
class ClinicalRagV2EndToEndIntegrationTest {

    @Autowired
    private TestRestTemplate restTemplate;

    @MockitoBean
    private ActiveSessionClient activeSessionClient;

    @BeforeEach
    void mockAuth() {
        when(activeSessionClient.verifyRequest(
                eq("Bearer eval-e2e-token"), any(), any(), any(), any(), any(), any()))
                .thenReturn(new ActiveSessionClient.Principal(
                        true, UUID.randomUUID(), "DOCTOR", UUID.randomUUID(), Instant.now().plusSeconds(600)));
    }

    @Test
    @DisplayName("Live E2E (PostgreSQL 5433 + GPU :8096): In-scope VPCĐ + THA + DDI + Allergy")
    void testLiveInScopeDualTrackAndRerank() {
        RagDebugRequest req = RagDebugRequest.builder()
                .question("BN bị VPCĐ + THA, dị ứng Penicillin, đang dùng Clarithromycin và Simvastatin")
                .pageData("Triệu chứng: Ho sốt 39 độ | Dị ứng: Penicillin (CRITICAL) | Thuốc đang chỉ định: Clarithromycin 500mg; Simvastatin 20mg")
                .generateAnswer(false)
                .build();

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        headers.setBearerAuth("eval-e2e-token");

        var resp = restTemplate.postForEntity("/api/ai/internal/rag-debug", new HttpEntity<>(req, headers), JsonNode.class);

        assertThat(resp.getStatusCode()).isEqualTo(HttpStatus.OK);
        JsonNode data = resp.getBody().path("data");
        assertThat(data.path("mode").asText()).isEqualTo("RETRIEVAL_ONLY");
        assertThat(data.path("abstained").asBoolean()).isFalse();
        assertThat(data.path("top1RerankScore").asDouble()).isGreaterThan(0.35);
        assertThat(data.path("appliedAbbreviations").has("VPCĐ")).isTrue();
        assertThat(data.path("appliedAbbreviations").has("THA")).isTrue();
        assertThat(data.path("deterministicSafety").path("ddiAlerts").size()).isGreaterThan(0);
        assertThat(data.path("deterministicSafety").path("allergyAlerts").size()).isGreaterThan(0);

        JsonNode chunks = data.path("retrievedChunks");
        assertThat(chunks.size()).isBetween(1, 5);

        Set<String> parentIds = new HashSet<>();
        for (JsonNode c : chunks) {
            assertThat(c.path("parentContent").asText()).isNotBlank();
            assertThat(parentIds.add(c.path("parentChunkId").asText()))
                    .as("Retrieved chunks must be deduplicated by parentChunkId")
                    .isTrue();
        }
    }

    @Test
    @DisplayName("Live E2E (PostgreSQL 5433 + GPU :8096): Out-of-scope ung thư phổi di căn não -> OUT_OF_SCOPE_ABSTENTION")
    void testLiveOutOfScopeAbstention() {
        RagDebugRequest req = RagDebugRequest.builder()
                .question("Phác đồ hóa trị ung thư phổi tế bào nhỏ di căn não?")
                .generateAnswer(true)
                .build();

        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        headers.setBearerAuth("eval-e2e-token");

        var resp = restTemplate.postForEntity("/api/ai/internal/rag-debug", new HttpEntity<>(req, headers), JsonNode.class);

        assertThat(resp.getStatusCode()).isEqualTo(HttpStatus.OK);
        JsonNode data = resp.getBody().path("data");
        assertThat(data.path("abstained").asBoolean()).isTrue();
        assertThat(data.path("mode").asText()).isEqualTo("OUT_OF_SCOPE_ABSTENTION");
        assertThat(data.path("top1RerankScore").asDouble()).isLessThan(0.35);
    }
}
