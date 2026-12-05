package com.ai.companion.service;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.http.*;
import org.springframework.mock.web.MockMultipartFile;
import org.springframework.test.util.ReflectionTestUtils;
import org.springframework.util.MultiValueMap;
import org.springframework.web.client.HttpClientErrorException;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestTemplate;

import java.net.SocketTimeoutException;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class RagClientTest {
    @Mock private RestTemplate deletionTemplate;
    @Mock private RestTemplate managementTemplate;
    @Mock private RestTemplate retrieveTemplate;
    private RagClient client;

    @BeforeEach
    void setUp() {
        client = new RagClient(deletionTemplate, managementTemplate, retrieveTemplate, new ObjectMapper());
        ReflectionTestUtils.setField(client, "ragServiceUrl", "http://localhost:8002");
    }

    @Test
    void proxyForwardsRawAuthorizationAndBodyToManagementUpstream() throws Exception {
        when(managementTemplate.exchange(anyString(), eq(HttpMethod.POST), any(HttpEntity.class), eq(byte[].class)))
                .thenReturn(ResponseEntity.status(HttpStatus.CREATED)
                        .contentType(MediaType.APPLICATION_JSON).body("{\"data\":{\"id\":\"c1\"}}".getBytes()));

        ResponseEntity<byte[]> response = client.createCollection("Bearer user-token", Map.of("name", "旅行知识"));

        assertEquals(HttpStatus.CREATED, response.getStatusCode());
        var json = new ObjectMapper().readTree(response.getBody());
        assertEquals(200, json.path("code").asInt());
        assertEquals("c1", json.path("data").path("id").asText());
        verify(managementTemplate).exchange(eq("http://localhost:8002/api/v1/kb/collections"),
                eq(HttpMethod.POST), argThat(entity ->
                        "Bearer user-token".equals(entity.getHeaders().getFirst(HttpHeaders.AUTHORIZATION))
                                && entity.getBody() instanceof Map), eq(byte[].class));
    }

    @Test
    void non2xxResponseEntityAlsoKeepsOriginalBodyAndStatus() {
        byte[] body = "{\"detail\":\"bad request\"}".getBytes(StandardCharsets.UTF_8);
        when(managementTemplate.exchange(anyString(), eq(HttpMethod.POST), any(), eq(byte[].class)))
                .thenReturn(ResponseEntity.badRequest().contentType(MediaType.APPLICATION_JSON).body(body));
        ResponseEntity<byte[]> response = client.createCollection("Bearer token", Map.of());
        assertEquals(400, response.getStatusCode().value());
        assertArrayEquals(body, response.getBody());
    }

    @Test
    void upstreamErrorStatusAndBodyRemainUnchanged() {
        byte[] body = "{\"detail\":\"无权访问该资源\"}".getBytes(StandardCharsets.UTF_8);
        when(managementTemplate.exchange(anyString(), eq(HttpMethod.DELETE), any(), eq(byte[].class)))
                .thenThrow(HttpClientErrorException.create(HttpStatus.FORBIDDEN, "Forbidden",
                        HttpHeaders.EMPTY, body, StandardCharsets.UTF_8));

        ResponseEntity<byte[]> response = client.deleteUserCollection("Bearer user-token", "c1");

        assertEquals(HttpStatus.FORBIDDEN, response.getStatusCode());
        assertArrayEquals(body, response.getBody());
    }

    @Test
    void readTimeoutReturns504AndConnectionFailureReturns502() {
        when(retrieveTemplate.exchange(anyString(), eq(HttpMethod.POST), any(), eq(byte[].class)))
                .thenThrow(new ResourceAccessException("Read timed out", new SocketTimeoutException()));
        ResponseEntity<byte[]> timeout = client.retrieve("Bearer user-token", new ObjectMapper().createObjectNode());
        assertEquals(HttpStatus.GATEWAY_TIMEOUT, timeout.getStatusCode());

        when(managementTemplate.exchange(anyString(), eq(HttpMethod.GET), any(), eq(byte[].class)))
                .thenThrow(new ResourceAccessException("Connection refused"));
        ResponseEntity<byte[]> unavailable = client.listCollections("Bearer user-token", Map.of("companionId", "p1"));
        assertEquals(HttpStatus.BAD_GATEWAY, unavailable.getStatusCode());
    }

    @Test
    void multipartKeepsFilesFieldFilenameContentTypeAndBytes() throws Exception {
        when(managementTemplate.exchange(anyString(), eq(HttpMethod.POST), any(), eq(byte[].class)))
                .thenReturn(ResponseEntity.ok("{\"success\":true,\"message\":\"已接收\",\"data\":[]}".getBytes()));
        MockMultipartFile file = new MockMultipartFile("files", "旅行.md", "text/markdown; charset=UTF-8",
                "春日出行".getBytes(StandardCharsets.UTF_8));

        ResponseEntity<byte[]> response = client.uploadDocuments("Bearer user-token", "c1",
                new MockMultipartFile[]{file});

        assertTrue(response.getStatusCode().is2xxSuccessful());
        assertEquals(200, new ObjectMapper().readTree(response.getBody()).path("code").asInt());
        verify(managementTemplate).exchange(contains("/collections/c1/documents/upload"), eq(HttpMethod.POST),
                argThat(entity -> {
                    MultiValueMap<String, Object> body = (MultiValueMap<String, Object>) entity.getBody();
                    List<Object> files = body.get("files");
                    if (files == null || files.size() != 1 || !(files.get(0) instanceof HttpEntity<?> part)) return false;
                    String disposition = part.getHeaders().getFirst("Content-Disposition");
                    return disposition != null
                            && disposition.contains("filename=\"旅行.md\"")
                            && !disposition.contains("=?")
                            && "text".equals(part.getHeaders().getContentType().getType())
                            && "markdown".equals(part.getHeaders().getContentType().getSubtype());
                }), eq(byte[].class));
    }

    @Test
    void invalidSuccessfulBodyReturns502() {
        when(managementTemplate.exchange(anyString(), eq(HttpMethod.GET), any(), eq(byte[].class)))
                .thenReturn(ResponseEntity.ok(new byte[0]));
        ResponseEntity<byte[]> response = client.listCollections("Bearer user-token", Map.of());
        assertEquals(HttpStatus.BAD_GATEWAY, response.getStatusCode());
        assertTrue(new String(response.getBody(), StandardCharsets.UTF_8).contains("成功响应格式无效"));
    }

    @Test
    void companionCleanupForwardsBearerAndRejectsMissingToken() {
        when(deletionTemplate.exchange(anyString(), eq(HttpMethod.GET), any(), eq(String.class)))
                .thenReturn(ResponseEntity.ok("{\"data\":{\"items\":[{\"id\":\"c1\"}]}}"));

        assertEquals(List.of("c1"), client.listCollectionIdsByCompanion("p1", "Bearer user-token"));
        verify(deletionTemplate).exchange(contains("companionId=p1"), eq(HttpMethod.GET),
                argThat(entity -> "Bearer user-token".equals(entity.getHeaders().getFirst(HttpHeaders.AUTHORIZATION))),
                eq(String.class));
        assertThrows(IllegalArgumentException.class,
                () -> client.listCollectionIdsByCompanion("p1", null));
        assertThrows(IllegalArgumentException.class,
                () -> client.deleteCollection("c1", null));
    }
}
