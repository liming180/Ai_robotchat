package com.ai.companion.controller;

import com.ai.companion.service.RagClient;
import com.fasterxml.jackson.databind.JsonNode;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import jakarta.servlet.http.HttpServletRequest;
import lombok.RequiredArgsConstructor;
import org.springframework.http.HttpHeaders;
import org.springframework.http.ResponseEntity;
import org.springframework.util.StringUtils;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.multipart.MultipartFile;

import java.util.HashMap;
import java.util.Map;

/** 知识库纯代理：不包装为 Java Result，不重复判断资源归属。 */
@RestController
@RequestMapping("/api/v1/knowledge")
@RequiredArgsConstructor
@Tag(name = "知识库", description = "8002 知识库代理接口")
public class KnowledgeController {
    private final RagClient ragClient;

    @GetMapping("/collections")
    @Operation(summary = "查询当前用户可见知识库")
    public ResponseEntity<byte[]> listCollections(
            @RequestParam(required = false) String companionId,
            @RequestParam(required = false) String keyword,
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "20") int pageSize,
            HttpServletRequest request) {
        Map<String, Object> params = new HashMap<>();
        params.put("page", page);
        params.put("pageSize", pageSize);
        if (StringUtils.hasText(companionId)) params.put("companionId", companionId);
        if (StringUtils.hasText(keyword)) params.put("keyword", keyword);
        return ragClient.listCollections(authorization(request), params);
    }

    @PostMapping("/collections")
    public ResponseEntity<byte[]> createCollection(@RequestBody Map<String, Object> payload,
                                                    HttpServletRequest request) {
        return ragClient.createCollection(authorization(request), payload);
    }

    @DeleteMapping("/collections/{id}")
    public ResponseEntity<byte[]> deleteCollection(@PathVariable String id, HttpServletRequest request) {
        return ragClient.deleteUserCollection(authorization(request), id);
    }

    @GetMapping("/collections/{id}/documents")
    public ResponseEntity<byte[]> listDocuments(
            @PathVariable String id,
            @RequestParam(required = false) String status,
            @RequestParam(required = false) String keyword,
            @RequestParam(defaultValue = "1") int page,
            @RequestParam(defaultValue = "0") int pageSize,
            HttpServletRequest request) {
        Map<String, Object> params = new HashMap<>();
        params.put("page", page);
        params.put("pageSize", pageSize);
        if (StringUtils.hasText(status)) params.put("status", status);
        if (StringUtils.hasText(keyword)) params.put("keyword", keyword);
        return ragClient.listDocuments(authorization(request), id, params);
    }

    @PostMapping(value = "/collections/{id}/documents/upload", consumes = "multipart/form-data")
    public ResponseEntity<byte[]> uploadDocuments(@PathVariable String id,
                                                   @RequestParam("files") MultipartFile[] files,
                                                   HttpServletRequest request) {
        return ragClient.uploadDocuments(authorization(request), id, files);
    }

    @PostMapping("/collections/{id}/documents/manual")
    public ResponseEntity<byte[]> createManualDocument(@PathVariable String id,
                                                        @RequestBody Map<String, Object> payload,
                                                        HttpServletRequest request) {
        return ragClient.createManualDocument(authorization(request), id, payload);
    }

    @DeleteMapping("/documents/{id}")
    public ResponseEntity<byte[]> deleteDocument(@PathVariable String id, HttpServletRequest request) {
        return ragClient.deleteDocument(authorization(request), id);
    }

    @PostMapping("/retrieve")
    @Operation(summary = "检索知识库（首次检索可能较慢）")
    public ResponseEntity<byte[]> retrieve(@RequestBody JsonNode payload, HttpServletRequest request) {
        return ragClient.retrieve(authorization(request), payload);
    }

    @ExceptionHandler(MissingAuthorizationException.class)
    public ResponseEntity<byte[]> missingAuthorization() {
        return ResponseEntity.status(401).contentType(org.springframework.http.MediaType.APPLICATION_JSON)
                .body("{\"success\":false,\"message\":\"缺少 Authorization 令牌\",\"code\":\"HTTP_401\"}"
                        .getBytes(java.nio.charset.StandardCharsets.UTF_8));
    }

    private String authorization(HttpServletRequest request) {
        String authorization = request.getHeader(HttpHeaders.AUTHORIZATION);
        if (!StringUtils.hasText(authorization)) throw new MissingAuthorizationException();
        return authorization;
    }

    private static class MissingAuthorizationException extends RuntimeException {
    }
}
