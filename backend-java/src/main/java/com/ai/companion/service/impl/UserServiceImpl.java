package com.ai.companion.service.impl;

import com.ai.companion.dto.response.ActivityItemResponse;
import com.ai.companion.dto.response.AuthResponse;
import com.ai.companion.dto.response.UserActivitiesResponse;
import com.ai.companion.dto.response.UserStatsResponse;
import com.ai.companion.entity.Companion;
import com.ai.companion.entity.Conversation;
import com.ai.companion.entity.Note;
import com.ai.companion.entity.User;
import com.ai.companion.entity.UserCompanion;
import com.ai.companion.mapper.CompanionMapper;
import com.ai.companion.mapper.ConversationMapper;
import com.ai.companion.mapper.MessageMapper;
import com.ai.companion.mapper.NoteMapper;
import com.ai.companion.mapper.UserCompanionMapper;
import com.ai.companion.mapper.UserMapper;
import com.ai.companion.service.UserService;
import com.baomidou.mybatisplus.core.conditions.query.LambdaQueryWrapper;
import com.baomidou.mybatisplus.extension.plugins.pagination.Page;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;

import java.time.LocalDateTime;
import java.util.List;

@Service
@RequiredArgsConstructor
public class UserServiceImpl implements UserService {

    private final UserMapper userMapper;
    private final CompanionMapper companionMapper;
    private final UserCompanionMapper userCompanionMapper;
    private final ConversationMapper conversationMapper;
    private final MessageMapper messageMapper;
    private final NoteMapper noteMapper;

    @Override
    public AuthResponse.UserInfo getCurrentUser(String userId) {
        return toUserInfo(requireUser(userId));
    }

    @Override
    public AuthResponse.UserInfo updateCurrentUser(String userId, String name, String avatar) {
        User user = requireUser(userId);
        if (name != null) user.setName(name);
        if (avatar != null) user.setAvatar(avatar);
        userMapper.updateById(user);
        return toUserInfo(user);
    }

    @Override
    public UserStatsResponse getStats(String userId) {
        LambdaQueryWrapper<Conversation> conversations = new LambdaQueryWrapper<>();
        conversations.eq(Conversation::getUserId, userId);
        LambdaQueryWrapper<Companion> companions = new LambdaQueryWrapper<>();
        companions.and(w -> w.eq(Companion::getIsPreset, true).or().eq(Companion::getCreatedBy, userId));
        LambdaQueryWrapper<UserCompanion> favorites = new LambdaQueryWrapper<>();
        favorites.eq(UserCompanion::getUserId, userId).eq(UserCompanion::getIsFavorite, true);
        return new UserStatsResponse(
                conversationMapper.selectCount(conversations),
                messageMapper.countByUserId(userId),
                companionMapper.selectCount(companions),
                userCompanionMapper.selectCount(favorites)
        );
    }

    @Override
    public UserActivitiesResponse getActivities(String userId, int days, int limit) {
        LambdaQueryWrapper<Note> wrapper = new LambdaQueryWrapper<>();
        wrapper.eq(Note::getUserId, userId)
                .ge(Note::getCreatedAt, LocalDateTime.now().minusDays(days))
                .orderByDesc(Note::getCreatedAt);
        List<ActivityItemResponse> items = noteMapper.selectPage(new Page<>(1, limit), wrapper)
                .getRecords().stream()
                .map(note -> new ActivityItemResponse("随笔", note.getContent(), note.getCreatedAt()))
                .toList();
        return new UserActivitiesResponse(items);
    }

    private User requireUser(String userId) {
        User user = userMapper.selectById(userId);
        if (user == null) throw new IllegalArgumentException("用户不存在");
        return user;
    }

    private AuthResponse.UserInfo toUserInfo(User user) {
        return new AuthResponse.UserInfo(user.getId(), user.getEmail(), user.getName(),
                user.getAvatar(), user.getCreatedAt());
    }
}
