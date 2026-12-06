package com.careflow.ai.rag;

import com.zaxxer.hikari.HikariConfig;
import com.zaxxer.hikari.HikariDataSource;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.boot.autoconfigure.condition.ConditionalOnBean;
import org.springframework.boot.autoconfigure.condition.ConditionalOnMissingBean;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.boot.context.properties.EnableConfigurationProperties;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.context.annotation.Primary;
import org.springframework.jdbc.core.JdbcTemplate;

import javax.sql.DataSource;

/**
 * Conditional DataSource and JdbcTemplate configuration for Clinical RAG v2.
 * Leaves DataSource disabled when careflow.rag.enabled=false (preserving secure profile invariants).
 */
@Configuration
@EnableConfigurationProperties(RagProperties.class)
public class ClinicalRagConfiguration {

    @Bean(destroyMethod = "close")
    @Primary
    @ConditionalOnProperty(name = "careflow.rag.enabled", havingValue = "true")
    @ConditionalOnMissingBean(name = "ragDataSource")
    public HikariDataSource ragDataSource(RagProperties props) {
        RagProperties.Datasource ds = props.getDatasource();
        HikariConfig config = new HikariConfig();
        config.setJdbcUrl(ds.getUrl());
        config.setUsername(ds.getUsername());
        config.setPassword(ds.getPassword());
        config.setDriverClassName("org.postgresql.Driver");
        config.setMaximumPoolSize(Math.max(1, ds.getMaxPoolSize()));
        config.setConnectionTimeout(5000);
        config.setPoolName("clinical-rag");
        return new HikariDataSource(config);
    }

    @Bean
    @ConditionalOnBean(name = "ragDataSource")
    @ConditionalOnMissingBean(JdbcTemplate.class)
    public JdbcTemplate ragJdbcTemplate(@Qualifier("ragDataSource") DataSource dataSource) {
        return new JdbcTemplate(dataSource);
    }
}
