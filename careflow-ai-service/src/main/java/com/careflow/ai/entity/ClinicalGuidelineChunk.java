package com.careflow.ai.entity;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.Id;
import jakarta.persistence.Table;
import lombok.AllArgsConstructor;
import lombok.Builder;
import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;

import java.time.Instant;
import java.util.UUID;

@Entity
@Table(name = "clinical_guideline_chunks")
@Getter
@Setter
@NoArgsConstructor
@AllArgsConstructor
@Builder
public class ClinicalGuidelineChunk {

    @Id
    @Column(columnDefinition = "uuid")
    private UUID id;

    @Column(name = "document_id", nullable = false, columnDefinition = "uuid")
    private UUID documentId;

    @Column(name = "parent_chunk_id", columnDefinition = "uuid")
    private UUID parentChunkId;

    @Column(name = "section_title", length = 500)
    private String sectionTitle;

    @Column(name = "content", nullable = false, columnDefinition = "text")
    private String content;

    @Column(name = "parent_content", columnDefinition = "text")
    private String parentContent;

    @Column(name = "embedding_content", columnDefinition = "text")
    private String embeddingContent;

    @Column(name = "content_unaccent", columnDefinition = "text")
    private String contentUnaccent;

    @Column(name = "metadata", columnDefinition = "jsonb")
    private String metadata;

    @Column(name = "created_at", insertable = false, updatable = false)
    private Instant createdAt;
}
