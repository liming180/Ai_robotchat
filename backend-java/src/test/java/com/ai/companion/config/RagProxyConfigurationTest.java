package com.ai.companion.config;

import org.junit.jupiter.api.Test;
import org.springframework.boot.autoconfigure.web.servlet.MultipartProperties;
import org.springframework.boot.context.properties.bind.Binder;
import org.springframework.boot.convert.ApplicationConversionService;
import org.springframework.boot.env.YamlPropertySourceLoader;
import org.springframework.core.env.PropertySource;
import org.springframework.core.env.StandardEnvironment;
import org.springframework.core.io.ClassPathResource;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.web.client.RestTemplate;

import java.io.IOException;
import java.time.Duration;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;

/** 不启动 Spring、MySQL 或 Redis，直接验证提交的 YAML 及代理超时。 */
class RagProxyConfigurationTest {
    private StandardEnvironment environment() throws IOException {
        StandardEnvironment environment = new StandardEnvironment();
        environment.setConversionService(new ApplicationConversionService());
        List<PropertySource<?>> sources = new YamlPropertySourceLoader()
                .load("application", new ClassPathResource("application.yml"));
        sources.forEach(source -> environment.getPropertySources().addLast(source));
        return environment;
    }

    @Test
    void multipartAndTimeoutValuesAreBoundFromSubmittedYaml() throws IOException {
        StandardEnvironment environment = environment();
        MultipartProperties multipart = Binder.get(environment)
                .bind("spring.servlet.multipart", MultipartProperties.class)
                .orElseThrow(() -> new AssertionError("缺少 spring.servlet.multipart 配置"));
        assertEquals(20L * 1024 * 1024, multipart.getMaxFileSize().toBytes());
        assertEquals(100L * 1024 * 1024, multipart.getMaxRequestSize().toBytes());
        assertEquals(Duration.ofSeconds(10), environment.getProperty(
                "rag.service.management-read-timeout", Duration.class));
        assertEquals(Duration.ofSeconds(20), environment.getProperty(
                "rag.service.retrieve-read-timeout", Duration.class));
        assertNull(environment.getProperty("app.servlet.multipart.max-file-size"));
    }

    @Test
    void managementAndRetrieveFactoriesUseConfiguredTimeouts() throws Exception {
        RestTemplateConfig config = new RestTemplateConfig();
        SimpleClientHttpRequestFactory management = (SimpleClientHttpRequestFactory)
                config.ragManagementRestTemplate(Duration.ofSeconds(10), Duration.ofSeconds(5))
                        .getRequestFactory();
        SimpleClientHttpRequestFactory retrieve = (SimpleClientHttpRequestFactory)
                config.ragRetrieveRestTemplate(Duration.ofSeconds(20), Duration.ofSeconds(5))
                        .getRequestFactory();
        assertTimeout(management, 10_000);
        assertTimeout(retrieve, 20_000);
    }

    private void assertTimeout(SimpleClientHttpRequestFactory factory, int expected) throws Exception {
        var field = SimpleClientHttpRequestFactory.class.getDeclaredField("readTimeout");
        field.setAccessible(true);
        assertEquals(expected, field.get(factory));
    }
}
