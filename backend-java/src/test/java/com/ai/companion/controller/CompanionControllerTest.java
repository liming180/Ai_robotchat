package com.ai.companion.controller;

import com.ai.companion.service.CompanionService;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.http.HttpHeaders;
import org.springframework.mock.web.MockHttpServletRequest;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.Authentication;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.mockito.Mockito.verify;

@ExtendWith(MockitoExtension.class)
class CompanionControllerTest {
    @Mock private CompanionService companionService;

    @Test
    void deleteEndpointPassesCurrentAuthorizationHeader() {
        CompanionController controller = new CompanionController(companionService);
        Authentication authentication = new UsernamePasswordAuthenticationToken("u1", null, List.of());
        MockHttpServletRequest request = new MockHttpServletRequest();
        request.addHeader(HttpHeaders.AUTHORIZATION, "Bearer current-request-token");

        var result = controller.deleteCompanion(authentication, "p1", request);

        assertEquals(200, result.getCode());
        verify(companionService).deleteCompanion("u1", "p1", "Bearer current-request-token");
    }
}
