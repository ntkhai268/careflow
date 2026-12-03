package com.careflow.ai.rag;

import com.careflow.common.security.ActiveSessionClient;
import com.careflow.common.security.InternalTlsMaterial;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.boot.autoconfigure.condition.ConditionalOnExpression;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Profile;

import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.time.Duration;
import java.time.Instant;
import java.util.UUID;

/**
 * Eval-only scoped session authenticator for POST /api/ai/internal/rag-debug.
 * Strictly disabled in secure/prod/production profiles and activates only when
 * careflow.rag.eval-auth-token (>= 32 chars) is explicitly configured.
 * Other endpoints and invalid/JWT tokens continue delegating to Identity Service.
 */
@Configuration
@Profile("eval & !secure & !prod & !production")
@ConditionalOnExpression("T(org.springframework.util.StringUtils).hasText('${careflow.rag.eval-auth-token:}')")
public class EvalSessionAuthenticatorConfig {

    private static final String RAG_DEBUG_PATH = "/api/ai/internal/rag-debug";
    private static final UUID EVAL_ACTOR_ID = UUID.fromString("e0000001-0000-0000-0000-000000000001");
    private static final UUID EVAL_SESSION_ID = UUID.fromString("e0000001-0000-0000-0000-000000000002");

    @Bean
    public ActiveSessionClient activeSessionClient(
            @Value("${app.identity-service.url:http://careflow-identity-service:8081}") String identityUrl,
            @Value("${security.caller.name:${spring.application.name:ai-service}}") String callerName,
            @Value("${security.caller.key:}") String callerKey,
            @Value("${careflow.rag.eval-auth-token}") String evalAuthToken,
            ObjectProvider<InternalTlsMaterial> tls,
            ObjectMapper mapper
    ) {
        String trimmedToken = evalAuthToken == null ? "" : evalAuthToken.trim();
        if (trimmedToken.length() < 32) {
            throw new IllegalArgumentException("careflow.rag.eval-auth-token must be at least 32 characters");
        }
        if (callerName.isBlank() || callerKey.length() < 32) {
            throw new IllegalArgumentException("Configure independent SECURITY_CALLER_NAME and SECURITY_CALLER_KEY");
        }
        InternalTlsMaterial material = tls.getIfAvailable();
        byte[] expectedTokenBytes = trimmedToken.getBytes(StandardCharsets.UTF_8);

        return new ActiveSessionClient(
                identityUrl,
                mapper,
                Duration.ofSeconds(3),
                callerName,
                callerKey,
                material == null ? null : material.context()
        ) {
            @Override
            public Principal verifyRequest(
                    String authorization,
                    String correlationId,
                    String proof,
                    String method,
                    String path,
                    String delegatedCaller,
                    String delegatedKey
            ) {
                if ("POST".equalsIgnoreCase(method)
                        && RAG_DEBUG_PATH.equals(path)
                        && authorization != null
                        && authorization.startsWith("Bearer ")
                        && authorization.length() > 7) {
                    byte[] providedBytes = authorization.substring(7).trim().getBytes(StandardCharsets.UTF_8);
                    if (MessageDigest.isEqual(providedBytes, expectedTokenBytes)) {
                        return new Principal(
                                true,
                                EVAL_ACTOR_ID,
                                "DOCTOR",
                                EVAL_SESSION_ID,
                                Instant.now().plusSeconds(3600)
                        );
                    }
                }
                return super.verifyRequest(authorization, correlationId, proof, method, path, delegatedCaller, delegatedKey);
            }
        };
    }
}
