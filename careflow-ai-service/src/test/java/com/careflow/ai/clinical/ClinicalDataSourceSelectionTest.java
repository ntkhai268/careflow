package com.careflow.ai.clinical;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.careflow.ai.rag.ClinicalRagConfiguration;
import org.junit.jupiter.api.Test;
import org.springframework.boot.test.context.runner.ApplicationContextRunner;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.util.ReflectionTestUtils;

import javax.sql.DataSource;

import static org.assertj.core.api.Assertions.assertThat;
import static org.mockito.Mockito.mock;

class ClinicalDataSourceSelectionTest {
    @Configuration(proxyBeanMethods = false)
    static class Sources {
        @Bean DataSource voiceDataSource() { return mock(DataSource.class); }
        @Bean DataSource ragDataSource() { return mock(DataSource.class); }
        @Bean ObjectMapper objectMapper() { return new ObjectMapper(); }
        @Bean AiAccess aiAccess() { return mock(AiAccess.class); }
    }

    @Test
    void clinicalStoreUsesPersistenceDatabaseWhenRagDatabaseAlsoExists() {
        new ApplicationContextRunner()
                .withUserConfiguration(Sources.class, ClinicalConfiguration.class)
                .withPropertyValues("careflow.clinical.enabled=true",
                        "careflow.clinical.content-key=AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=")
                .run(context -> {
                    assertThat(context).hasNotFailed();
                    var store = context.getBean(ClinicalStore.class);
                    var jdbc = (JdbcTemplate) ReflectionTestUtils.getField(store, "jdbc");
                    assertThat(jdbc.getDataSource()).isSameAs(context.getBean("voiceDataSource"));
                });
    }

    @Test
    void ragTemplateUsesRagDatabaseWhenClinicalDatabaseAlsoExists() {
        new ApplicationContextRunner()
                .withUserConfiguration(Sources.class, ClinicalRagConfiguration.class)
                .withPropertyValues("careflow.rag.enabled=true")
                .run(context -> {
                    assertThat(context).hasNotFailed();
                    assertThat(context.getBean(JdbcTemplate.class).getDataSource())
                            .isSameAs(context.getBean("ragDataSource"));
                });
    }

    @Test
    void demoInitializerUsesTheClinicalDatabaseWhenRagIsEnabled() {
        new ApplicationContextRunner()
                .withInitializer(context -> context.getEnvironment().setActiveProfiles("demo"))
                .withUserConfiguration(Sources.class, ClinicalConfiguration.class, ClinicalDemoDataInitializer.class)
                .withPropertyValues("careflow.clinical.enabled=true",
                        "careflow.clinical.content-key=AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA=")
                .run(context -> {
                    assertThat(context).hasNotFailed();
                    var initializer = context.getBean(ClinicalDemoDataInitializer.class);
                    var jdbc = (JdbcTemplate) ReflectionTestUtils.getField(initializer, "jdbc");
                    assertThat(jdbc.getDataSource()).isSameAs(context.getBean("voiceDataSource"));
                });
    }
}
