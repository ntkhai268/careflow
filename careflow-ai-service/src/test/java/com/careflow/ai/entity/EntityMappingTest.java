package com.careflow.ai.entity;

import com.careflow.ai.repository.ClinicalGuidelineChunkRepository;
import com.careflow.ai.repository.ClinicalGuidelineDocumentRepository;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

@SpringBootTest(properties = {
        "careflow.rag.enabled=true",
        "eureka.client.enabled=false",
        "spring.cloud.discovery.enabled=false"
})
@EnabledIfEnvironmentVariable(named = "R6_DB_TESTS", matches = "1")
class EntityMappingTest {

    @Autowired
    private ClinicalGuidelineDocumentRepository documentRepository;

    @Autowired
    private ClinicalGuidelineChunkRepository chunkRepository;

    @Test
    @DisplayName("JPA Entity mapping V2: Truy vấn đủ 12 tài liệu phác đồ gốc từ clinical_guideline_documents")
    void testDocumentEntityMapping() {
        assertNotNull(documentRepository, "ClinicalGuidelineDocumentRepository phải được inject");
        long count = documentRepository.count();
        assertEquals(12, count, "Phải có đúng 12 tài liệu phác đồ cha trong DB V2");

        List<ClinicalGuidelineDocument> docs = documentRepository.findAll();
        assertEquals(12, docs.size());

        ClinicalGuidelineDocument doc = docs.getFirst();
        assertNotNull(doc.getId());
        assertNotNull(doc.getCode());
        assertNotNull(doc.getTitle());
        assertNotNull(doc.getSpecialty());
    }

    @Test
    @DisplayName("JPA Entity mapping V2: Truy vấn 1.882 phân đoạn tri thức kèm parentChunkId, parentContent, embeddingContent")
    void testChunkEntityMapping() {
        assertNotNull(chunkRepository, "ClinicalGuidelineChunkRepository phải được inject");
        long count = chunkRepository.count();
        assertEquals(1882, count, "Bảng clinical_guideline_chunks V2 phải có đúng 1.882 child chunks");

        List<ClinicalGuidelineChunk> chunks = chunkRepository.findAll();
        assertEquals(1882, chunks.size());

        ClinicalGuidelineChunk chunk = chunks.getFirst();
        assertNotNull(chunk.getId());
        assertNotNull(chunk.getDocumentId());
        assertNotNull(chunk.getParentChunkId());
        assertNotNull(chunk.getContent());
        assertNotNull(chunk.getParentContent());
        assertNotNull(chunk.getEmbeddingContent());
    }
}
