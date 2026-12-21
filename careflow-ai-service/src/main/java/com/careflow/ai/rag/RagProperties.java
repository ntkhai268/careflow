package com.careflow.ai.rag;

import lombok.Data;
import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * Configuration properties for CareFlow Clinical RAG v2 pipeline and ablation flags.
 */
@Data
@ConfigurationProperties(prefix = "careflow.rag")
public class RagProperties {
    private boolean enabled = false;
    private String inferenceProvider = "local";
    private String huggingfaceEmbedUrl = "";
    private String huggingfaceRerankUrl = "";
    private String huggingfaceToken = "";
    private String inferenceBaseUrl = "http://127.0.0.1:8096";
    private String inferenceApiKey = "";
    private int inferenceTimeoutMs = 15000;
    private int vectorCandidateLimit = 25;
    private int sparseCandidateLimit = 25;
    private int trigramCandidateLimit = 10;
    private int rerankCandidateLimit = 25;
    private int finalTopK = 5;
    private int rrfK = 60;
    private int hnswEfSearch = 100;
    private boolean hnswIterativeScan = true;
    private boolean useReranker = true;
    private boolean useParentExpansion = true;
    private boolean useAbbreviationExpansion = true;
    private boolean useDeterministicSafety = true;
    private boolean useTrigramSparse = true;
    private boolean useInlineCitationVerification = true;
    private boolean useAbstentionGate = true;
    private double abstentionThreshold = 0.35;
    private Datasource datasource = new Datasource();

    @Data
    public static class Datasource {
        private String url = "jdbc:postgresql://localhost:5433/careflow_ai";
        private String username = "careflow";
        private String password = "careflow";
        private int maxPoolSize = 8;
    }
}
