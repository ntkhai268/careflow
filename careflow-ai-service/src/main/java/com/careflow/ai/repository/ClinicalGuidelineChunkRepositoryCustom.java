package com.careflow.ai.repository;

import com.careflow.ai.repository.projection.ChunkSearchResultProjection;

import java.util.List;

/**
 * Custom JPA repository operations requiring session/transaction-local PostgreSQL pgvector GUC settings.
 */
public interface ClinicalGuidelineChunkRepositoryCustom {
    List<ChunkSearchResultProjection> searchByVectorWithHnsw(
            String embeddingString,
            String specialty,
            int limit,
            int efSearch,
            boolean iterativeScan
    );
}
