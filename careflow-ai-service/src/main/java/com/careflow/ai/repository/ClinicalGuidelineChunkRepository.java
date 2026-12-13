package com.careflow.ai.repository;

import com.careflow.ai.entity.ClinicalGuidelineChunk;
import com.careflow.ai.repository.projection.ChunkSearchResultProjection;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

import java.util.List;
import java.util.UUID;

@Repository
public interface ClinicalGuidelineChunkRepository
        extends JpaRepository<ClinicalGuidelineChunk, UUID>, ClinicalGuidelineChunkRepositoryCustom {

    List<ClinicalGuidelineChunk> findByDocumentId(UUID documentId);

    long countByDocumentId(UUID documentId);

    /**
     * DENSE VECTOR COSINE SEARCH:
     * Sử dụng toán tử Cosine Distance (<=>) trên chỉ mục HNSW (idx_clinical_chunks_hnsw)
     * Điểm tương đồng: similarityScore = 1.0 - (embedding <=> cast(:embedding as vector))
     */
    @Query(value = """
        SELECT
            c.id                                                        AS id,
            c.document_id                                               AS documentId,
            c.parent_chunk_id                                           AS parentChunkId,
            d.code                                                      AS documentCode,
            d.title                                                     AS documentTitle,
            d.specialty                                                 AS specialty,
            c.section_title                                             AS sectionTitle,
            c.content                                                   AS content,
            c.parent_content                                            AS parentContent,
            c.embedding_content                                         AS embeddingContent,
            cast(c.metadata as text)                                    AS metadata,
            (1.0 - (c.embedding <=> cast(:embedding as vector)))        AS similarityScore
        FROM clinical_guideline_chunks c
        JOIN clinical_guideline_documents d ON c.document_id = d.id
        WHERE d.is_active = true
          AND (cast(:specialty as varchar) IS NULL OR d.specialty = cast(:specialty as varchar))
        ORDER BY c.embedding <=> cast(:embedding as vector) ASC
        LIMIT :limitVal
        """, nativeQuery = true)
    List<ChunkSearchResultProjection> searchByVector(
            @Param("embedding") String embeddingString,
            @Param("specialty") String specialty,
            @Param("limitVal") int limit);

    /**
     * SPARSE BM25 FULLTEXT SEARCH (Legacy plainto_tsquery for V0 ablation compatibility):
     */
    @Query(value = """
        SELECT
            c.id                                                                        AS id,
            c.document_id                                                               AS documentId,
            c.parent_chunk_id                                                           AS parentChunkId,
            d.code                                                                      AS documentCode,
            d.title                                                                     AS documentTitle,
            d.specialty                                                                 AS specialty,
            c.section_title                                                             AS sectionTitle,
            c.content                                                                   AS content,
            c.parent_content                                                            AS parentContent,
            c.embedding_content                                                         AS embeddingContent,
            cast(c.metadata as text)                                                    AS metadata,
            ts_rank_cd(c.tsv_content, plainto_tsquery('simple', :query))               AS similarityScore
        FROM clinical_guideline_chunks c
        JOIN clinical_guideline_documents d ON c.document_id = d.id
        WHERE d.is_active = true
          AND c.tsv_content @@ plainto_tsquery('simple', :query)
          AND (cast(:specialty as varchar) IS NULL OR d.specialty = cast(:specialty as varchar))
        ORDER BY similarityScore DESC
        LIMIT :limitVal
        """, nativeQuery = true)
    List<ChunkSearchResultProjection> searchByBm25(
            @Param("query") String query,
            @Param("specialty") String specialty,
            @Param("limitVal") int limit);

    /**
     * SPARSE BM25 OR-TSQUERY SEARCH (V2 weighted A/B/C tsvector + immutable_unaccent):
     */
    @Query(value = """
        SELECT
            c.id                                                                        AS id,
            c.document_id                                                               AS documentId,
            c.parent_chunk_id                                                           AS parentChunkId,
            d.code                                                                      AS documentCode,
            d.title                                                                     AS documentTitle,
            d.specialty                                                                 AS specialty,
            c.section_title                                                             AS sectionTitle,
            c.content                                                                   AS content,
            c.parent_content                                                            AS parentContent,
            c.embedding_content                                                         AS embeddingContent,
            cast(c.metadata as text)                                                    AS metadata,
            ts_rank_cd(c.tsv_content, to_tsquery('simple', :tsQuery))                   AS similarityScore
        FROM clinical_guideline_chunks c
        JOIN clinical_guideline_documents d ON c.document_id = d.id
        WHERE d.is_active = true
          AND c.tsv_content @@ to_tsquery('simple', :tsQuery)
          AND (cast(:specialty as varchar) IS NULL OR d.specialty = cast(:specialty as varchar))
        ORDER BY similarityScore DESC
        LIMIT :limitVal
        """, nativeQuery = true)
    List<ChunkSearchResultProjection> searchByBm25Or(
            @Param("tsQuery") String tsQuery,
            @Param("specialty") String specialty,
            @Param("limitVal") int limit);

    /**
     * TRIGRAM UNACCENTED DRUG/ENTITY SEARCH (GIN pg_trgm word_similarity on content_unaccent):
     */
    @Query(value = """
        SELECT
            c.id                                                        AS id,
            c.document_id                                               AS documentId,
            c.parent_chunk_id                                           AS parentChunkId,
            d.code                                                      AS documentCode,
            d.title                                                     AS documentTitle,
            d.specialty                                                 AS specialty,
            c.section_title                                             AS sectionTitle,
            c.content                                                   AS content,
            c.parent_content                                            AS parentContent,
            c.embedding_content                                         AS embeddingContent,
            cast(c.metadata as text)                                    AS metadata,
            word_similarity(:term, c.content_unaccent)                  AS similarityScore
        FROM clinical_guideline_chunks c
        JOIN clinical_guideline_documents d ON c.document_id = d.id
        WHERE d.is_active = true
          AND c.content_unaccent %> :term
          AND (cast(:specialty as varchar) IS NULL OR d.specialty = cast(:specialty as varchar))
        ORDER BY similarityScore DESC
        LIMIT :limitVal
        """, nativeQuery = true)
    List<ChunkSearchResultProjection> searchByTrigram(
            @Param("term") String unaccentTerm,
            @Param("specialty") String specialty,
            @Param("limitVal") int limit);

    /**
     * JSONB METADATA FILTER:
     * Lọc cứng các đoạn phác đồ gắn mã ICD-10 trong mảng JSONB metadata.icd10_codes
     */
    @Query(value = """
        SELECT
            c.id                                                        AS id,
            c.document_id                                               AS documentId,
            c.parent_chunk_id                                           AS parentChunkId,
            d.code                                                      AS documentCode,
            d.title                                                     AS documentTitle,
            d.specialty                                                 AS specialty,
            c.section_title                                             AS sectionTitle,
            c.content                                                   AS content,
            c.parent_content                                            AS parentContent,
            c.embedding_content                                         AS embeddingContent,
            cast(c.metadata as text)                                    AS metadata,
            1.0                                                         AS similarityScore
        FROM clinical_guideline_chunks c
        JOIN clinical_guideline_documents d ON c.document_id = d.id
        WHERE d.is_active = true
          AND c.metadata->'icd10_codes' @> cast(concat('["', :icd10Code, '"]') as jsonb)
        LIMIT :limitVal
        """, nativeQuery = true)
    List<ChunkSearchResultProjection> findByIcd10Code(
            @Param("icd10Code") String icd10Code,
            @Param("limitVal") int limit);
}
