package com.careflow.ai.repository;

import com.careflow.ai.repository.projection.ChunkSearchResultProjection;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

import java.util.Collections;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

@SpringBootTest(properties = {
        "careflow.rag.enabled=true",
        "eureka.client.enabled=false",
        "spring.cloud.discovery.enabled=false"
})
@EnabledIfEnvironmentVariable(named = "R6_DB_TESTS", matches = "1")
class ClinicalGuidelineChunkRepositoryTest {

    @Autowired
    private ClinicalGuidelineChunkRepository chunkRepository;

    private String createDummy1024dVectorString() {
        return "[" + String.join(",", Collections.nCopies(1024, "0.01")) + "]";
    }

    @Test
    @DisplayName("Vector Cosine Search 1024d với SET LOCAL hnsw.ef_search=100 & iterative_scan=relaxed_order lọc specialty HO_HAP")
    void testSearchByVectorWithHnswAndIterativeScan() {
        String dummyVector = createDummy1024dVectorString();
        List<ChunkSearchResultProjection> results = chunkRepository.searchByVectorWithHnsw(
                dummyVector, "HO_HAP", 5, 100, true
        );

        assertNotNull(results);
        assertEquals(5, results.size(), "Phải trả về đủ 5 chunks HO_HAP khi bật hnsw.iterative_scan=relaxed_order");

        for (ChunkSearchResultProjection chunk : results) {
            assertEquals("HO_HAP", chunk.getSpecialty());
            assertNotNull(chunk.getParentChunkId());
            assertNotNull(chunk.getParentContent());
            assertNotNull(chunk.getSimilarityScore());
        }
    }

    @Test
    @DisplayName("Sparse BM25 OR Search (to_tsquery + immutable_unaccent) bắt chuẩn từ khóa không dấu")
    void testSearchByBm25Or() {
        List<ChunkSearchResultProjection> results = chunkRepository.searchByBm25Or(
                "viem | phoi | levofloxacin", null, 5
        );

        assertNotNull(results);
        assertFalse(results.isEmpty(), "Kho tri thức V2 phải bắt được các chunk viêm phổi / levofloxacin");

        ChunkSearchResultProjection topChunk = results.getFirst();
        assertNotNull(topChunk.getId());
        assertNotNull(topChunk.getParentContent());
        assertTrue(topChunk.getSimilarityScore() > 0);
    }

    @Test
    @DisplayName("Trigram Search (pg_trgm word_similarity trên content_unaccent) chịu lỗi chính tả tên thuốc")
    void testSearchByTrigram() {
        List<ChunkSearchResultProjection> exact = chunkRepository.searchByTrigram("levofloxacin", null, 5);
        assertNotNull(exact);
        assertFalse(exact.isEmpty(), "pg_trgm phải tìm thấy ít nhất 1 chunk nhắc tới levofloxacin");
        assertTrue(exact.getFirst().getSimilarityScore() >= 0.99);

        List<ChunkSearchResultProjection> typo = chunkRepository.searchByTrigram("cefuroxm", null, 5);
        assertNotNull(typo);
        assertFalse(typo.isEmpty(), "pg_trgm phải chịu được lỗi thiếu chữ cái 'cefuroxm' -> cefuroxim/cefuroxime");
        assertTrue(typo.getFirst().getSimilarityScore() > 0.6);
    }

    @Test
    @DisplayName("JSONB Metadata Filter tìm kiếm theo mã ICD-10 'J18'")
    void testFindByIcd10Code() {
        List<ChunkSearchResultProjection> results = chunkRepository.findByIcd10Code("J18", 5);

        assertNotNull(results);
        assertFalse(results.isEmpty(), "Kho tri thức phải có các chunks gắn mã ICD-10 J18");

        ChunkSearchResultProjection chunk = results.getFirst();
        assertNotNull(chunk.getMetadata());
        assertTrue(chunk.getMetadata().contains("J18"));
    }
}
