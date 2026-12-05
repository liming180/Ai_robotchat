package com.ai.companion.config;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.web.client.DefaultResponseErrorHandler;
import org.springframework.web.client.RestTemplate;

import java.time.Duration;

@Configuration
public class RestTemplateConfig {

    @Bean
    public RestTemplate restTemplate() {
        return new RestTemplate();
    }

    @Bean("avatarRestTemplate")
    public RestTemplate avatarRestTemplate() {
        SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(30_000);
        factory.setReadTimeout(60_000);
        return new RestTemplate(factory);
    }

    /** 伴侣删除清理仍使用原短超时，避免改变既有 fail-fast 行为。 */
    @Bean("ragRestTemplate")
    public RestTemplate ragRestTemplate() {
        SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(2_000);
        factory.setReadTimeout(3_000);
        return new RestTemplate(factory);
    }

    @Bean("ragManagementRestTemplate")
    public RestTemplate ragManagementRestTemplate(
            @Value("${rag.service.management-read-timeout:10s}") Duration readTimeout,
            @Value("${rag.service.connect-timeout:5s}") Duration connectTimeout) {
        return proxyRestTemplate(readTimeout, connectTimeout);
    }

    @Bean("ragRetrieveRestTemplate")
    public RestTemplate ragRetrieveRestTemplate(
            @Value("${rag.service.retrieve-read-timeout:20s}") Duration readTimeout,
            @Value("${rag.service.connect-timeout:5s}") Duration connectTimeout) {
        return proxyRestTemplate(readTimeout, connectTimeout);
    }

    private RestTemplate proxyRestTemplate(Duration readTimeout, Duration connectTimeout) {
        SimpleClientHttpRequestFactory factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(Math.toIntExact(connectTimeout.toMillis()));
        factory.setReadTimeout(Math.toIntExact(readTimeout.toMillis()));
        RestTemplate restTemplate = new RestTemplate(factory);
        restTemplate.setErrorHandler(new DefaultResponseErrorHandler() {
            @Override
            public boolean hasError(org.springframework.http.client.ClientHttpResponse response) {
                return false;
            }
        });
        return restTemplate;
    }
}
