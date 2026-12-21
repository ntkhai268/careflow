package com.careflow.ai.rag;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.web.reactive.function.client.WebClient;

import java.time.Duration;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/**
 * HTTP client for careflow-rag-inference worker (BAAI/bge-m3 1024d embed & bge-reranker-v2-m3 rerank).
 */
@Service
@Slf4j
public class RagInferenceClient {

    public static final int EXPECTED_EMBED_DIM = 1024;

    public record EmbedResult(String vectorLiteral, int dimension, long latencyMs, boolean succeeded) {
        public static EmbedResult failed(long latencyMs) {
            return new EmbedResult(null, 0, latencyMs, false);
        }
    }

    public record RerankScore(int index, double score) {
    }

    public record RerankResult(List<RerankScore> results, long latencyMs, boolean succeeded) {
        public static RerankResult failed(long latencyMs) {
            return new RerankResult(List.of(), latencyMs, false);
        }
    }

    private final WebClient webClient;
    private final ObjectMapper objectMapper;
    private final RagProperties properties;

    @Autowired
    public RagInferenceClient(WebClient.Builder webClientBuilder, ObjectMapper objectMapper, RagProperties properties) {
        this.properties = properties != null ? properties : new RagProperties();
        this.objectMapper = objectMapper;
        this.webClient = webClientBuilder.baseUrl(this.properties.getInferenceBaseUrl()).build();
    }

    public EmbedResult embed1024(String text) {
        if (text == null || text.isBlank()) {
            return EmbedResult.failed(0L);
        }

        if ("huggingface".equalsIgnoreCase(properties.getInferenceProvider())) {
            return huggingFaceEmbed(text.trim());
        }
        long t0 = System.nanoTime();
        try {
            Map<String, Object> payload = Map.of(
                    "texts", List.of(text.trim()),
                    "batch_size", 1,
                    "max_length", 1024,
                    "return_sparse", false
            );

            WebClient.RequestBodySpec req = webClient.post()
                    .uri("/embed")
                    .contentType(MediaType.APPLICATION_JSON);
            if (properties.getInferenceApiKey() != null && !properties.getInferenceApiKey().isBlank()) {
                req = req.header("X-API-Key", properties.getInferenceApiKey().trim());
            }

            String responseBody = req.bodyValue(payload)
                    .retrieve()
                    .bodyToMono(String.class)
                    .timeout(Duration.ofMillis(Math.max(1000, properties.getInferenceTimeoutMs())))
                    .block();

            long elapsedMs = (System.nanoTime() - t0) / 1_000_000L;
            if (responseBody == null || responseBody.isBlank()) {
                log.warn("Inference worker /embed returned empty body.");
                return EmbedResult.failed(elapsedMs);
            }

            JsonNode root = objectMapper.readTree(responseBody);
            int dimension = root.path("dimension").asInt(0);
            JsonNode embeddingsNode = root.path("embeddings");
            if (dimension != EXPECTED_EMBED_DIM || !embeddingsNode.isArray() || embeddingsNode.isEmpty()) {
                log.warn("Invalid /embed response dimension={} (expected {}).", dimension, EXPECTED_EMBED_DIM);
                return EmbedResult.failed(elapsedMs);
            }

            JsonNode vectorNode = embeddingsNode.get(0);
            if (!vectorNode.isArray() || vectorNode.size() != EXPECTED_EMBED_DIM) {
                log.warn("Invalid vector length {} in /embed response (expected {}).", vectorNode.size(), EXPECTED_EMBED_DIM);
                return EmbedResult.failed(elapsedMs);
            }

            StringBuilder sb = new StringBuilder("[");
            for (int i = 0; i < vectorNode.size(); i++) {
                if (i > 0) {
                    sb.append(",");
                }
                sb.append(vectorNode.get(i).asDouble());
            }
            sb.append("]");
            return new EmbedResult(sb.toString(), EXPECTED_EMBED_DIM, elapsedMs, true);
        } catch (Exception e) {
            long elapsedMs = (System.nanoTime() - t0) / 1_000_000L;
            log.warn("Inference worker /embed unavailable ({}): skipping dense 1024d search.", e.getMessage());
            return EmbedResult.failed(elapsedMs);
        }
    }

    public RerankResult rerank(String query, List<String> documents, int topK) {
        if (query == null || query.isBlank() || documents == null || documents.isEmpty()) {
            return RerankResult.failed(0L);
        }

        if ("huggingface".equalsIgnoreCase(properties.getInferenceProvider())) {
            return huggingFaceRerank(query.trim(), documents, topK);
        }
        long t0 = System.nanoTime();
        try {
            int clampedTopK = Math.max(1, Math.min(topK, documents.size()));
            Map<String, Object> payload = Map.of(
                    "query", query.trim(),
                    "documents", documents,
                    "top_k", clampedTopK,
                    "normalize", true
            );

            WebClient.RequestBodySpec req = webClient.post()
                    .uri("/rerank")
                    .contentType(MediaType.APPLICATION_JSON);
            if (properties.getInferenceApiKey() != null && !properties.getInferenceApiKey().isBlank()) {
                req = req.header("X-API-Key", properties.getInferenceApiKey().trim());
            }

            String responseBody = req.bodyValue(payload)
                    .retrieve()
                    .bodyToMono(String.class)
                    .timeout(Duration.ofMillis(Math.max(1000, properties.getInferenceTimeoutMs())))
                    .block();

            long elapsedMs = (System.nanoTime() - t0) / 1_000_000L;
            if (responseBody == null || responseBody.isBlank()) {
                log.warn("Inference worker /rerank returned empty body.");
                return RerankResult.failed(elapsedMs);
            }

            JsonNode root = objectMapper.readTree(responseBody);
            JsonNode resultsNode = root.path("results");
            if (!resultsNode.isArray()) {
                log.warn("Invalid /rerank response: missing results array.");
                return RerankResult.failed(elapsedMs);
            }

            List<RerankScore> parsed = new ArrayList<>();
            for (JsonNode item : resultsNode) {
                int idx = item.path("index").asInt(-1);
                double score = item.path("score").asDouble(0.0);
                if (idx >= 0 && idx < documents.size()) {
                    parsed.add(new RerankScore(idx, score));
                }
            }
            if (parsed.isEmpty()) {
                return RerankResult.failed(elapsedMs);
            }
            return new RerankResult(parsed, elapsedMs, true);
        } catch (Exception e) {
            long elapsedMs = (System.nanoTime() - t0) / 1_000_000L;
            log.warn("Inference worker /rerank unavailable ({}): falling back to Stage-1 RRF order.", e.getMessage());
            return RerankResult.failed(elapsedMs);
        }
    }

    private String huggingFaceRequest(String url, Map<String, Object> payload) {
        if (url == null || !url.startsWith("https://") || properties.getHuggingfaceToken() == null
                || properties.getHuggingfaceToken().isBlank()) {
            throw new IllegalStateException("Hugging Face HTTPS endpoint and token are required");
        }
        return webClient.post().uri(java.net.URI.create(url))
                .headers(headers -> headers.setBearerAuth(properties.getHuggingfaceToken().trim()))
                .contentType(MediaType.APPLICATION_JSON).bodyValue(payload).retrieve()
                .bodyToMono(String.class)
                .timeout(Duration.ofMillis(Math.max(1000, properties.getInferenceTimeoutMs())))
                .block();
    }

    private EmbedResult huggingFaceEmbed(String text) {
        long start = System.nanoTime();
        try {
            JsonNode root = objectMapper.readTree(huggingFaceRequest(properties.getHuggingfaceEmbedUrl(),
                    Map.of("inputs", List.of(text), "normalize", true, "truncate", true)));
            JsonNode vector = root.isArray() && !root.isEmpty() ? root.get(0) : null;
            if (vector == null || !vector.isArray() || vector.size() != EXPECTED_EMBED_DIM) {
                throw new IllegalArgumentException("Expected a 1024-dimensional embedding");
            }
            for (JsonNode value : vector) {
                if (!value.isNumber() || !Double.isFinite(value.asDouble())) {
                    throw new IllegalArgumentException("Invalid embedding value");
                }
            }
            return new EmbedResult(vector.toString(), EXPECTED_EMBED_DIM, (System.nanoTime() - start) / 1_000_000L, true);
        } catch (Exception e) {
            log.warn("Hugging Face embedding unavailable: skipping dense search ({}).", e.getClass().getSimpleName());
            return EmbedResult.failed((System.nanoTime() - start) / 1_000_000L);
        }
    }

    private RerankResult huggingFaceRerank(String query, List<String> documents, int topK) {
        long start = System.nanoTime();
        try {
            JsonNode root = objectMapper.readTree(huggingFaceRequest(properties.getHuggingfaceRerankUrl(),
                    Map.of("query", query, "texts", documents, "raw_scores", false, "truncate", true)));
            if (!root.isArray()) throw new IllegalArgumentException("Expected a ranked array");
            List<RerankScore> parsed = new ArrayList<>();
            java.util.Set<Integer> seen = new java.util.HashSet<>();
            for (JsonNode item : root) {
                int index = item.path("index").asInt(-1);
                JsonNode score = item.path("score");
                if (index < 0 || index >= documents.size() || !score.isNumber()
                        || !Double.isFinite(score.asDouble()) || !seen.add(index)) {
                    throw new IllegalArgumentException("Invalid rerank result");
                }
                parsed.add(new RerankScore(index, score.asDouble()));
            }
            if (parsed.size() != documents.size()) throw new IllegalArgumentException("Incomplete rerank result");
            parsed.sort(java.util.Comparator.comparingDouble(RerankScore::score).reversed());
            return new RerankResult(List.copyOf(parsed.subList(0, Math.max(1, Math.min(topK, parsed.size())))),
                    (System.nanoTime() - start) / 1_000_000L, true);
        } catch (Exception e) {
            log.warn("Hugging Face reranking unavailable: retaining original order ({}).", e.getClass().getSimpleName());
            return RerankResult.failed((System.nanoTime() - start) / 1_000_000L);
        }
    }

}
