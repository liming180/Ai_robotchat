package com.ai.companion.service.impl;

import com.ai.companion.dto.response.ActivityItemResponse;
import com.ai.companion.dto.response.AuthResponse;
import com.ai.companion.dto.response.UserStatsResponse;
import com.ai.companion.entity.*;
import com.ai.companion.mapper.*;
import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import com.baomidou.mybatisplus.core.MybatisConfiguration;
import com.baomidou.mybatisplus.core.metadata.TableInfoHelper;
import org.apache.ibatis.builder.MapperBuilderAssistant;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.apache.ibatis.builder.MapperBuilderAssistant;
import com.baomidou.mybatisplus.core.MybatisConfiguration;
import com.baomidou.mybatisplus.core.metadata.TableInfoHelper;

import java.time.LocalDateTime;
import java.util.List;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class UserServiceImplTest {
    @Mock private UserMapper userMapper;
    @Mock private CompanionMapper companionMapper;
    @Mock private UserCompanionMapper userCompanionMapper;
    @Mock private ConversationMapper conversationMapper;
    @Mock private MessageMapper messageMapper;
    @Mock private NoteMapper noteMapper;
    private UserServiceImpl service;

    @BeforeEach
    void setUp() {
        MybatisConfiguration configuration = new MybatisConfiguration();
        MapperBuilderAssistant assistant = new MapperBuilderAssistant(configuration, "test");
        for (Class<?> type : List.of(Conversation.class, Companion.class, UserCompanion.class, Note.class)) {
            TableInfoHelper.initTableInfo(assistant, type);
        }
        service = new UserServiceImpl(userMapper, companionMapper, userCompanionMapper,
                conversationMapper, messageMapper, noteMapper);
    }

    @Test
    void currentUserAndUpdateReturnCreatedAt() {
        LocalDateTime createdAt = LocalDateTime.of(2025, 6, 1, 10, 30);
        User user = new User();
        user.setId("u1"); user.setEmail("user@example.com"); user.setName("旧昵称");
        user.setAvatar("old.png"); user.setCreatedAt(createdAt);
        when(userMapper.selectById("u1")).thenReturn(user);

        AuthResponse.UserInfo before = service.getCurrentUser("u1");
        AuthResponse.UserInfo after = service.updateCurrentUser("u1", "新昵称", "new.png");

        assertEquals(createdAt, before.getCreatedAt());
        assertEquals(createdAt, after.getCreatedAt());
        assertEquals("新昵称", after.getName());
        assertEquals("new.png", after.getAvatar());
        verify(userMapper).updateById(user);
    }

    @Test
    void statsUseOnlyCurrentUserAndAggregateAllMessages() {
        when(conversationMapper.selectCount(any())).thenReturn(4L);
        when(messageMapper.countByUserId("u1")).thenReturn(123L);
        when(companionMapper.selectCount(any())).thenReturn(6L);
        when(userCompanionMapper.selectCount(any())).thenReturn(2L);

        UserStatsResponse result = service.getStats("u1");

        assertEquals(4L, result.getConversationCount());
        assertEquals(123L, result.getMessageCount());
        assertEquals(6L, result.getCompanionCount());
        assertEquals(2L, result.getFavoriteCount());
        verify(messageMapper).countByUserId("u1");
        assertOwned(conversationMapper, Conversation.class);
        assertOwned(companionMapper, Companion.class);
        assertOwned(userCompanionMapper, UserCompanion.class);
        verifyNoInteractions(noteMapper);
    }

    private <T> void assertOwned(com.baomidou.mybatisplus.core.mapper.BaseMapper<T> mapper, Class<T> type) {
        ArgumentCaptor<LambdaQueryWrapper<T>> captor = ArgumentCaptor.forClass(LambdaQueryWrapper.class);
        verify(mapper).selectCount(captor.capture());
        LambdaQueryWrapper<T> wrapper = captor.getValue();
        String sql = wrapper.getSqlSegment();
        assertTrue(sql.contains("user_id") || sql.contains("created_by"), type.getSimpleName());
    }

    @Test
    void activitiesReturnOnlyOwnedNotesInObjectEnvelope() {
        LocalDateTime createdAt = LocalDateTime.now().minusHours(2);
        Note note = new Note();
        note.setContent("今天整理了旅行计划"); note.setCreatedAt(createdAt); note.setUserId("u1");
        when(noteMapper.selectPage(any(Page.class), any())).thenReturn(new Page<Note>(1, 10).setRecords(List.of(note)));

        var response = service.getActivities("u1", 7, 10);

        assertEquals(1, response.getItems().size());
        ActivityItemResponse item = response.getItems().get(0);
        assertEquals("随笔", item.getKind());
        assertEquals("今天整理了旅行计划", item.getText());
        assertEquals(createdAt, item.getCreatedAt());
        ArgumentCaptor<Page<Note>> pageCaptor = ArgumentCaptor.forClass(Page.class);
        ArgumentCaptor<LambdaQueryWrapper<Note>> wrapperCaptor = ArgumentCaptor.forClass(LambdaQueryWrapper.class);
        verify(noteMapper).selectPage(pageCaptor.capture(), wrapperCaptor.capture());
        assertEquals(10, pageCaptor.getValue().getSize());
        assertTrue(wrapperCaptor.getValue().getSqlSegment().contains("user_id"));
    }
}
