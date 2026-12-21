package com.careflow.ai.rag;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.web.reactive.function.client.ClientResponse;
import org.springframework.web.reactive.function.client.ExchangeFunction;
import org.springframework.web.reactive.function.client.WebClient;
import reactor.core.publisher.Mono;

import java.util.List;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.stream.Collectors;
import java.util.stream.IntStream;

import static org.junit.jupiter.api.Assertions.*;

class RagInferenceClientHuggingFaceTest {
    private final ObjectMapper mapper = new ObjectMapper();

    private RagProperties properties() {
        RagProperties p = new RagProperties();
        p.setInferenceProvider("huggingface");
        p.setHuggingfaceEmbedUrl("https://embed.example/embed");
        p.setHuggingfaceRerankUrl("https://rerank.example/rerank");
        p.setHuggingfaceToken("secret");
        return p;
    }

    private RagInferenceClient client(RagProperties p, ExchangeFunction exchange) {
        return new RagInferenceClient(WebClient.builder().exchangeFunction(exchange), mapper, p);
    }

    @Test
    void embeddingUsesAuthenticatedEndpointAndRequires1024Values() {
        String vector = IntStream.range(0, 1024).mapToObj(i -> "0.001").collect(Collectors.joining(","));
        ExchangeFunction exchange = request -> {
            assertEquals("https://embed.example/embed", request.url().toString());
            assertEquals("Bearer secret", request.headers().getFirst(HttpHeaders.AUTHORIZATION));
            return Mono.just(ClientResponse.create(org.springframework.http.HttpStatus.OK)
                    .header(HttpHeaders.CONTENT_TYPE, MediaType.APPLICATION_JSON_VALUE)
                    .body("[[" + vector + "]]").build());
        };
        var result = client(properties(), exchange).embed1024("huyet ap");
        assertTrue(result.succeeded());
        assertEquals(1024, result.dimension());
    }

    @Test
    void rerankParsesSortsAndLimitsResults() {
        ExchangeFunction exchange = request -> {
            assertEquals("https://rerank.example/rerank", request.url().toString());
            return Mono.just(ClientResponse.create(org.springframework.http.HttpStatus.OK)
                    .header(HttpHeaders.CONTENT_TYPE, MediaType.APPLICATION_JSON_VALUE)
                    .body("[{\"index\":0,\"score\":0.2},{\"index\":1,\"score\":0.9}]").build());
        };
        var result = client(properties(), exchange).rerank("query", List.of("a", "b"), 1);
        assertTrue(result.succeeded());
        assertEquals(1, result.results().size());
        assertEquals(1, result.results().get(0).index());
    }

    @Test
    void incompleteRerankAndInvalidVectorFallBack() {
        ExchangeFunction exchange = request -> Mono.just(ClientResponse.create(org.springframework.http.HttpStatus.OK)
                .header(HttpHeaders.CONTENT_TYPE, MediaType.APPLICATION_JSON_VALUE)
                .body(request.url().getPath().equals("/embed") ? "[[0.1]]" : "[{\"index\":0,\"score\":0.9}]").build());
        var client = client(properties(), exchange);
        assertFalse(client.embed1024("query").succeeded());
        assertFalse(client.rerank("query", List.of("a", "b"), 2).succeeded());
    }

    @Test
    void refusesNonHttpsAndMissingTokenBeforeSending() {
        AtomicInteger calls = new AtomicInteger();
        ExchangeFunction exchange = request -> { calls.incrementAndGet(); return Mono.empty(); };
        RagProperties p = properties();
        p.setHuggingfaceEmbedUrl("http://example.com/embed");
        assertFalse(client(p, exchange).embed1024("query").succeeded());
        p.setHuggingfaceToken("");
        assertFalse(client(p, exchange).rerank("query", List.of("a"), 1).succeeded());
        assertEquals(0, calls.get());
    }
}
