package com.careflow.ai.repository;

import com.careflow.ai.repository.projection.ChunkSearchResultProjection;
import jakarta.persistence.EntityManager;
import jakarta.persistence.EntityManagerFactory;
import jakarta.persistence.Query;
import org.springframework.beans.factory.ObjectProvider;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.orm.jpa.EntityManagerFactoryUtils;
import org.springframework.stereotype.Repository;
import org.springframework.transaction.annotation.Transactional;

import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

@Repository
public class ClinicalGuidelineChunkRepositoryImpl implements ClinicalGuidelineChunkRepositoryCustom {

    private final ObjectProvider<EntityManagerFactory> emfProvider;

    @Autowired
    public ClinicalGuidelineChunkRepositoryImpl(ObjectProvider<EntityManagerFactory> emfProvider) {
        this.emfProvider = emfProvider;
    }

    @Override
    @Transactional(readOnly = true)
    public List<ChunkSearchResultProjection> searchByVectorWithHnsw(
            String embeddingString,
            String specialty,
            int limit,
            int efSearch,
            boolean iterativeScan
    ) {
        EntityManagerFactory emf = emfProvider != null ? emfProvider.getIfAvailable() : null;
        if (emf == null) {
            return List.of();
        }
        EntityManager entityManager = EntityManagerFactoryUtils.getTransactionalEntityManager(emf);
        if (entityManager == null) {
            throw new IllegalStateException("searchByVectorWithHnsw requires an active JPA transaction for SET LOCAL");
        }

        int safeEf = Math.max(10, Math.min(1000, efSearch));
        int safeLimit = Math.max(1, Math.min(200, limit));
        String cleanSpecialty = (specialty == null || specialty.isBlank()) ? null : specialty.trim();

        entityManager.createNativeQuery("SET LOCAL hnsw.ef_search = " + safeEf).executeUpdate();
        if (iterativeScan) {
            entityManager.createNativeQuery("SET LOCAL hnsw.iterative_scan = relaxed_order").executeUpdate();
        }

        StringBuilder sql = new StringBuilder("""
                SELECT
                    c.id                                                 AS id,
                    c.document_id                                        AS documentId,
                    c.parent_chunk_id                                    AS parentChunkId,
                    d.code                                               AS documentCode,
                    d.title                                              AS documentTitle,
                    d.specialty                                          AS specialty,
                    c.section_title                                      AS sectionTitle,
                    c.content                                            AS content,
                    c.parent_content                                     AS parentContent,
                    c.embedding_content                                  AS embeddingContent,
                    cast(c.metadata as text)                             AS metadata,
                    (1.0 - (c.embedding <=> cast(:embedding as vector))) AS similarityScore
                FROM clinical_guideline_chunks c
                JOIN clinical_guideline_documents d ON c.document_id = d.id
                WHERE d.is_active = true
                """);

        if (cleanSpecialty != null) {
            sql.append("  AND d.specialty = :specialty\n");
        }
        sql.append("""
                ORDER BY c.embedding <=> cast(:embedding as vector) ASC
                LIMIT :limitVal
                """);

        Query query = entityManager.createNativeQuery(sql.toString());
        query.setParameter("embedding", embeddingString);
        if (cleanSpecialty != null) {
            query.setParameter("specialty", cleanSpecialty);
        }
        query.setParameter("limitVal", safeLimit);

        @SuppressWarnings("unchecked")
        List<Object[]> rows = query.getResultList();
        List<ChunkSearchResultProjection> mapped = new ArrayList<>(rows.size());
        for (Object[] row : rows) {
            mapped.add(mapRow(row));
        }
        return mapped;
    }

    private ChunkSearchResultProjection mapRow(Object[] row) {
        UUID id = toUuid(row[0]);
        UUID documentId = toUuid(row[1]);
        UUID parentChunkId = toUuid(row[2]);
        String documentCode = toStr(row[3]);
        String documentTitle = toStr(row[4]);
        String specialty = toStr(row[5]);
        String sectionTitle = toStr(row[6]);
        String content = toStr(row[7]);
        String parentContent = toStr(row[8]);
        String embeddingContent = toStr(row[9]);
        String metadata = toStr(row[10]);
        Double similarityScore = toDouble(row[11]);

        return new ChunkSearchResultProjection() {
            @Override
            public UUID getId() {
                return id;
            }

            @Override
            public UUID getDocumentId() {
                return documentId;
            }

            @Override
            public UUID getParentChunkId() {
                return parentChunkId != null ? parentChunkId : id;
            }

            @Override
            public String getDocumentCode() {
                return documentCode;
            }

            @Override
            public String getDocumentTitle() {
                return documentTitle;
            }

            @Override
            public String getSpecialty() {
                return specialty;
            }

            @Override
            public String getSectionTitle() {
                return sectionTitle;
            }

            @Override
            public String getContent() {
                return content;
            }

            @Override
            public String getParentContent() {
                return parentContent != null ? parentContent : content;
            }

            @Override
            public String getEmbeddingContent() {
                return embeddingContent != null ? embeddingContent : content;
            }

            @Override
            public String getMetadata() {
                return metadata;
            }

            @Override
            public Double getSimilarityScore() {
                return similarityScore;
            }
        };
    }

    private static UUID toUuid(Object value) {
        if (value == null) {
            return null;
        }
        if (value instanceof UUID u) {
            return u;
        }
        return UUID.fromString(value.toString());
    }

    private static String toStr(Object value) {
        return value != null ? value.toString() : null;
    }

    private static Double toDouble(Object value) {
        if (value == null) {
            return 0.0;
        }
        if (value instanceof Number n) {
            return n.doubleValue();
        }
        return Double.parseDouble(value.toString());
    }
}
