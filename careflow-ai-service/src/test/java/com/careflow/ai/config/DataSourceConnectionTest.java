package com.careflow.ai.config;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.condition.EnabledIfEnvironmentVariable;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

import javax.sql.DataSource;
import java.sql.Connection;
import java.sql.ResultSet;
import java.sql.Statement;

import static org.junit.jupiter.api.Assertions.*;

@SpringBootTest(properties = {
        "careflow.rag.enabled=true",
        "eureka.client.enabled=false",
        "spring.cloud.discovery.enabled=false"
})
@EnabledIfEnvironmentVariable(named = "R6_DB_TESTS", matches = "1")
class DataSourceConnectionTest {

    @Autowired(required = false)
    private DataSource dataSource;

    @Test
    @DisplayName("DataSource RAG v2 phải được cấu hình và kết nối thành công tới CSDL careflow_ai (1.882 child chunks)")
    void testDataSourceConnection() throws Exception {
        assertNotNull(dataSource, "DataSource bean không được null khi careflow.rag.enabled=true");

        try (Connection connection = dataSource.getConnection()) {
            assertNotNull(connection, "Kết nối CSDL không được null");
            assertFalse(connection.isClosed(), "Kết nối CSDL phải đang mở");

            try (Statement statement = connection.createStatement();
                 ResultSet rs = statement.executeQuery("SELECT count(*) FROM clinical_guideline_chunks")) {
                assertTrue(rs.next(), "Query count phải trả về kết quả");
                long count = rs.getLong(1);
                assertEquals(1882, count, "Bảng clinical_guideline_chunks V2 phải có đúng 1.882 child chunks");
            }
        }
    }
}
