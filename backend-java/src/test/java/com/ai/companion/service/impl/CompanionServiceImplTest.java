package com.ai.companion.service.impl;

import com.ai.companion.entity.Companion;
import com.ai.companion.exception.ServiceUnavailableException;
import com.ai.companion.mapper.*;
import com.ai.companion.service.RagClient;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.transaction.support.TransactionTemplate;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class CompanionServiceImplTest {
    @Mock private CompanionMapper companionMapper;
    @Mock private UserCompanionMapper userCompanionMapper;
    @Mock private ConversationMapper conversationMapper;
    @Mock private MessageMapper messageMapper;
    @Mock private NoteMapper noteMapper;
    @Mock private RagClient ragClient;
    @Mock private TransactionTemplate transactionTemplate;
    private CompanionServiceImpl service;

    @BeforeEach
    void setUp() {
        service = new CompanionServiceImpl(companionMapper, userCompanionMapper, conversationMapper,
                messageMapper, noteMapper, ragClient, transactionTemplate);
    }

    @Test
    void deleteCompanionPassesRawTokenThroughBothRagCalls() {
        Companion companion = new Companion();
        companion.setId("p1"); companion.setCreatedBy("u1"); companion.setIsPreset(false);
        when(companionMapper.selectById("p1")).thenReturn(companion);
        when(ragClient.listCollectionIdsByCompanion("p1", "Bearer raw-token")).thenReturn(List.of("c1"));

        service.deleteCompanion("u1", "p1", "Bearer raw-token");

        verify(ragClient).listCollectionIdsByCompanion("p1", "Bearer raw-token");
        verify(ragClient).deleteCollection("c1", "Bearer raw-token");
        verify(transactionTemplate).executeWithoutResult(any());
    }

    @Test
    void upstreamAuthFailureStopsBeforeLocalTransaction() {
        Companion companion = new Companion();
        companion.setId("p1"); companion.setCreatedBy("u1"); companion.setIsPreset(false);
        when(companionMapper.selectById("p1")).thenReturn(companion);
        when(ragClient.listCollectionIdsByCompanion("p1", "Bearer expired-token"))
                .thenThrow(new RuntimeException("8002 401"));

        assertThrows(ServiceUnavailableException.class,
                () -> service.deleteCompanion("u1", "p1", "Bearer expired-token"));

        verifyNoInteractions(transactionTemplate);
        verify(conversationMapper, never()).logicDeleteByCompanionId(anyString());
        verify(companionMapper, never()).deleteById(anyString());
    }

    @Test
    void missingTokenNeverCallsRagOrDeletesMysqlRows() {
        Companion companion = new Companion();
        companion.setId("p1"); companion.setCreatedBy("u1"); companion.setIsPreset(false);
        when(companionMapper.selectById("p1")).thenReturn(companion);
        doThrow(new IllegalArgumentException("删除伴侣需要 Authorization 令牌"))
                .when(ragClient).listCollectionIdsByCompanion("p1", null);

        assertThrows(ServiceUnavailableException.class,
                () -> service.deleteCompanion("u1", "p1", null));

        verify(ragClient).listCollectionIdsByCompanion("p1", null);
        verifyNoInteractions(transactionTemplate);
    }
}
