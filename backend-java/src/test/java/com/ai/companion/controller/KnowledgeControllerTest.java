package com.ai.companion.controller;

import com.ai.companion.service.RagClient;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@ExtendWith(MockitoExtension.class)
class KnowledgeControllerTest {
    @Mock private RagClient ragClient;
    private KnowledgeController controller;

    @BeforeEach
    void setUp() {
        controller = new KnowledgeController(ragClient);
    }

    @Test
    void rawAuthorizationIsTakenFromCurrentRequest() {
        MockHttpServletRequest request = new MockHttpServletRequest();
        request.addHeader(HttpHeaders.AUTHORIZATION, "Bearer original-user-token");
        when(ragClient.createCollection(anyString(), anyMap())).thenReturn(ResponseEntity.status(201)
                .contentType(MediaType.APPLICATION_JSON).body("{\"id\":\"c1\"}".getBytes()));

        ResponseEntity<byte[]> response = controller.createCollection(Map.of("companionId", "p1"), request);

        assertEquals(201, response.getStatusCode().value());
        verify(ragClient).createCollection("Bearer original-user-token", Map.of("companionId", "p1"));
    }

    @Test
    void missingAuthorizationReturns401WithoutCallingUpstream() throws Exception {
        MockMvc mockMvc = MockMvcBuilders.standaloneSetup(controller).build();
        mockMvc.perform(get("/api/v1/knowledge/collections"))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.code").value("HTTP_401"));
        verifyNoInteractions(ragClient);
    }

    @Test
    void retrieveUsesJsonNodeAndSameRawToken() {
        MockHttpServletRequest request = new MockHttpServletRequest();
        request.addHeader(HttpHeaders.AUTHORIZATION, "Bearer original-user-token");
        var payload = new ObjectMapper().createObjectNode().put("query", "旅行");
        when(ragClient.retrieve(anyString(), any())).thenReturn(ResponseEntity.ok("{\"data\":{}}".getBytes()));

        ResponseEntity<byte[]> response = controller.retrieve(payload, request);

        assertEquals(200, response.getStatusCode().value());
        verify(ragClient).retrieve("Bearer original-user-token", payload);
    }
}
