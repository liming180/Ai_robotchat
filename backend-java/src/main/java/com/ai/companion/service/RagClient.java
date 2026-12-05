package com.ai.companion.service;


import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.extern.slf4j.Slf4j;
import org.springframework.beans.factory.annotation.Qualifier;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.http.*;
import org.springframework.stereotype.Service;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.util.MultiValueMap;
import org.springframework.util.StringUtils;
import org.springframework.web.client.HttpStatusCodeException;
import org.springframework.web.client.ResourceAccessException;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.RestTemplate;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.util.UriComponentsBuilder;

import java.io.IOException;
import java.net.SocketTimeoutException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/** 8002 知识库 HTTP 客户端；用户请求只做透传，归属判断由 8002 完成。 */
@Slf4j
@Service
public class RagClient {
    private static final String KB_PREFIX = "/api/v1/kb";
    private final RestTemplate ragRestTemplate;
    private final RestTemplate managementRestTemplate;
    private final RestTemplate retrieveRestTemplate;
    private final ObjectMapper objectMapper;

    @Value("${rag.service.url:http://localhost:8002}")
    private String ragServiceUrl;

    public RagClient(@Qualifier("ragRestTemplate") RestTemplate ragRestTemplate,
                     @Qualifier("ragManagementRestTemplate") RestTemplate managementRestTemplate,
                     @Qualifier("ragRetrieveRestTemplate") RestTemplate retrieveRestTemplate,
                     ObjectMapper objectMapper) {
        this.ragRestTemplate = ragRestTemplate;
        this.managementRestTemplate = managementRestTemplate;
        this.retrieveRestTemplate = retrieveRestTemplate;
        this.objectMapper = objectMapper;
    }

    public ResponseEntity<byte[]> listCollections(String authorization, Map<String, ?> params) {
        return proxy(managementRestTemplate, HttpMethod.GET, "/collections", authorization, null,
                MediaType.APPLICATION_JSON, params);
    }

    public ResponseEntity<byte[]> createCollection(String authorization, Map<String, Object> payload) {
        return proxy(managementRestTemplate, HttpMethod.POST, "/collections", authorization, payload,
                MediaType.APPLICATION_JSON, null);
    }

    public ResponseEntity<byte[]> deleteUserCollection(String authorization, String collectionId) {
        return proxy(managementRestTemplate, HttpMethod.DELETE, "/collections/{id}", authorization, null,
                MediaType.APPLICATION_JSON, null, collectionId);
    }

    public ResponseEntity<byte[]> listDocuments(String authorization, String collectionId, Map<String, ?> params) {
        return proxy(managementRestTemplate, HttpMethod.GET, "/collections/{id}/documents", authorization,
                null, MediaType.APPLICATION_JSON, params, collectionId);
    }

    public ResponseEntity<byte[]> createManualDocument(String authorization, String collectionId,
                                                        Map<String, Object> payload) {
        return proxy(managementRestTemplate, HttpMethod.POST, "/collections/{id}/documents/manual",
                authorization, payload, MediaType.APPLICATION_JSON, null, collectionId);
    }

    public ResponseEntity<byte[]> deleteDocument(String authorization, String documentId) {
        return proxy(managementRestTemplate, HttpMethod.DELETE, "/documents/{id}", authorization, null,
                MediaType.APPLICATION_JSON, null, documentId);
    }

    public ResponseEntity<byte[]> retrieve(String authorization, JsonNode payload) {
        return proxy(retrieveRestTemplate, HttpMethod.POST, "/retrieve", authorization, payload,
                MediaType.APPLICATION_JSON, null);
    }

    public ResponseEntity<byte[]> uploadDocuments(String authorization, String collectionId,
                                                   MultipartFile[] files) {
        MultiValueMap<String, Object> body = new LinkedMultiValueMap<>();
        try {
            for (MultipartFile file : files) {
                ByteArrayResource resource = new ByteArrayResource(file.getBytes()) {
                    @Override
                    public String getFilename() {
                        return file.getOriginalFilename();
                    }
                };
                HttpHeaders partHeaders = new HttpHeaders();
                MediaType contentType = parseMediaType(file.getContentType());
                partHeaders.setContentType(contentType);
                // 用 ASCII/UTF-8 原始字节文件名，避免 Spring 按 RFC 2047 生成
                // "=?UTF-8?Q?...?=" 形式，FastAPI 会把 "?=" 误当扩展名。
                String filename = file.getOriginalFilename();
                if (!StringUtils.hasText(filename)) filename = "upload";
                // Spring 的 ContentDisposition.filename(String, Charset) 会按 RFC 2047
                // 编码成 "=?UTF-8?Q?...?="，FastAPI 会把末尾 "?=" 误当扩展名。
                // 这里手动写原始 UTF-8 字节：filename="<原始名>"。
                partHeaders.set("Content-Disposition",
                        "form-data; name=\"files\"; filename=\"" + filename.replace("\"", "") + "\"");
                body.add("files", new HttpEntity<>(resource, partHeaders));
            }
        } catch (IOException e) {
            throw new IllegalStateException("读取上传文件失败", e);
        }
        return proxy(managementRestTemplate, HttpMethod.POST, "/collections/{id}/documents/upload",
                authorization, body, MediaType.MULTIPART_FORM_DATA, null, collectionId);
    }

    private ResponseEntity<byte[]> proxy(RestTemplate client, HttpMethod method, String path,
                                         String authorization, Object body, MediaType contentType,
                                         Map<String, ?> params, Object... pathVariables) {
        UriComponentsBuilder uri = UriComponentsBuilder.fromHttpUrl(ragServiceUrl).path(KB_PREFIX).path(path);
        if (params != null) {
            params.forEach((key, value) -> {
                if (value != null) uri.queryParam(key, value);
            });
        }
        String url = uri.buildAndExpand(pathVariables).encode().toUriString();
        HttpHeaders headers = new HttpHeaders();
        if (StringUtils.hasText(authorization)) headers.set(HttpHeaders.AUTHORIZATION, authorization);
        headers.setAccept(List.of(MediaType.APPLICATION_JSON));
        headers.setContentType(contentType);
        try {
            return adaptSuccess(client.exchange(url, method, new HttpEntity<>(body, headers), byte[].class));
        } catch (HttpStatusCodeException e) {
            return ResponseEntity.status(e.getStatusCode()).headers(copyHeaders(e.getResponseHeaders()))
                    .body(e.getResponseBodyAsByteArray());
        } catch (ResourceAccessException e) {
            boolean timeout = hasCause(e, SocketTimeoutException.class);
            log.warn("[RagClient] 8002 {} url={} err={}", timeout ? "读取超时" : "连接失败", url, e.getMessage());
            return errorResponse(timeout ? HttpStatus.GATEWAY_TIMEOUT : HttpStatus.BAD_GATEWAY,
                    timeout ? "知识库服务响应超时" : "知识库服务连接失败");
        } catch (RestClientException e) {
            log.warn("[RagClient] 8002 请求失败 url={} err={}", url, e.getMessage());
            return errorResponse(HttpStatus.BAD_GATEWAY, "知识库服务请求失败");
        }
    }

    /** 成功响应适配 javaFetch；错误响应不经过此方法，始终原样返回。 */
    private ResponseEntity<byte[]> adaptSuccess(ResponseEntity<byte[]> response) {
        if (!response.getStatusCode().is2xxSuccessful()) return copyResponse(response);
        try {
            JsonNode root = objectMapper.readTree(response.getBody());
            if (!root.isObject() || !root.has("data")) throw new IOException("成功响应缺少 data");
            String message = root.path("message").asText("操作成功");
            byte[] body = objectMapper.writeValueAsBytes(Map.of(
                    "code", 200, "message", message, "data", root.get("data")));
            return ResponseEntity.status(response.getStatusCode()).contentType(MediaType.APPLICATION_JSON).body(body);
        } catch (Exception e) {
            log.warn("[RagClient] 8002 成功响应无法适配: {}", e.getMessage());
            return errorResponse(HttpStatus.BAD_GATEWAY, "知识库服务成功响应格式无效");
        }
    }

    private ResponseEntity<byte[]> errorResponse(HttpStatus status, String message) {
        try {
            return ResponseEntity.status(status).contentType(MediaType.APPLICATION_JSON)
                    .body(objectMapper.writeValueAsBytes(Map.of(
                            "success", false, "message", message, "code", "HTTP_" + status.value())));
        } catch (IOException e) {
            throw new IllegalStateException("生成网关错误响应失败", e);
        }
    }

    private static ResponseEntity<byte[]> copyResponse(ResponseEntity<byte[]> response) {
        return ResponseEntity.status(response.getStatusCode()).headers(copyHeaders(response.getHeaders()))
                .body(response.getBody());
    }

    private static HttpHeaders copyHeaders(HttpHeaders source) {
        HttpHeaders headers = new HttpHeaders();
        if (source != null && source.getContentType() != null) headers.setContentType(source.getContentType());
        return headers;
    }

    private static MediaType parseMediaType(String value) {
        if (!StringUtils.hasText(value)) return MediaType.APPLICATION_OCTET_STREAM;
        try {
            return MediaType.parseMediaType(value);
        } catch (InvalidMediaTypeException e) {
            return MediaType.APPLICATION_OCTET_STREAM;
        }
    }

    private static <T extends Throwable> boolean hasCause(Throwable error, Class<T> type) {
        for (Throwable current = error; current != null; current = current.getCause()) {
            if (type.isInstance(current)) return true;
        }
        return false;
    }

    /** 伴侣删除：沿用短超时客户端，但携带当前请求的原始 JWT。 */
    public List<String> listCollectionIdsByCompanion(String companionId, String authorization) {
        if (!StringUtils.hasText(authorization)) throw new IllegalArgumentException("删除伴侣需要 Authorization 令牌");
        String url = ragServiceUrl + KB_PREFIX + "/collections?companionId=" + companionId + "&page=1&pageSize=100";
        HttpHeaders headers = new HttpHeaders();
        headers.set(HttpHeaders.AUTHORIZATION, authorization);
        ResponseEntity<String> resp = ragRestTemplate.exchange(url, HttpMethod.GET,
                new HttpEntity<>(headers), String.class);
        if (!resp.getStatusCode().is2xxSuccessful() || resp.getBody() == null) {
            throw new RuntimeException("8002 list_collections 非 2xx：" + resp.getStatusCode());
        }
        try {
            JsonNode items = objectMapper.readTree(resp.getBody()).path("data").path("items");
            List<String> ids = new ArrayList<>();
            if (items.isArray()) {
                for (JsonNode item : items) {
                    String id = item.path("id").asText(null);
                    if (StringUtils.hasText(id)) ids.add(id);
                }
            }
            return ids;
        } catch (Exception e) {
            throw new RuntimeException("8002 list_collections 响应解析失败: " + e.getMessage(), e);
        }
    }

    public void deleteCollection(String collectionId, String authorization) {
        if (!StringUtils.hasText(authorization)) throw new IllegalArgumentException("删除知识库需要 Authorization 令牌");
        String url = ragServiceUrl + KB_PREFIX + "/collections/" + collectionId;
        HttpHeaders headers = new HttpHeaders();
        headers.setContentType(MediaType.APPLICATION_JSON);
        headers.set(HttpHeaders.AUTHORIZATION, authorization);
        ResponseEntity<String> resp = ragRestTemplate.exchange(url, HttpMethod.DELETE,
                new HttpEntity<>(headers), String.class);
        if (!resp.getStatusCode().is2xxSuccessful()) {
            throw new RuntimeException("8002 delete_collection 非 2xx：" + resp.getStatusCode());
        }
        log.info("[RagClient] 已删除知识库 {}", collectionId);
    }

}
