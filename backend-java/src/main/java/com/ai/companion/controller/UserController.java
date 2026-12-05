package com.ai.companion.controller;

import com.ai.companion.common.Result;
import com.ai.companion.dto.response.AuthResponse;
import com.ai.companion.dto.response.UserActivitiesResponse;
import com.ai.companion.dto.response.UserStatsResponse;
import com.ai.companion.service.UserService;
import io.swagger.v3.oas.annotations.Operation;
import io.swagger.v3.oas.annotations.tags.Tag;
import lombok.RequiredArgsConstructor;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.*;

import java.util.Map;

@RestController
@RequestMapping("/api/v1/users")
@RequiredArgsConstructor
@Tag(name = "用户", description = "用户相关接口")
public class UserController {

    private final UserService userService;

    @GetMapping("/me")
    @Operation(summary = "获取当前用户信息")
    public Result<AuthResponse.UserInfo> getCurrentUser(Authentication authentication) {
        String userId = (String) authentication.getPrincipal();
        AuthResponse.UserInfo user = userService.getCurrentUser(userId);
        return Result.success("获取成功", user);
    }

    @PutMapping("/me")
    @Operation(summary = "更新当前用户信息")
    public Result<AuthResponse.UserInfo> updateCurrentUser(
            Authentication authentication,
            @RequestBody Map<String, String> request
    ) {
        String userId = (String) authentication.getPrincipal();
        String name = request.get("name");
        String avatar = request.get("avatar");
        AuthResponse.UserInfo user = userService.updateCurrentUser(userId, name, avatar);
        return Result.success("更新成功", user);
    }

    @GetMapping("/me/stats")
    @Operation(summary = "获取当前用户的会话、消息、伴侣和收藏统计")
    public Result<UserStatsResponse> getStats(Authentication authentication) {
        return Result.success("获取成功", userService.getStats((String) authentication.getPrincipal()));
    }

    @GetMapping("/me/activities")
    @Operation(summary = "获取当前用户最近的随笔动态")
    public Result<UserActivitiesResponse> getActivities(
            Authentication authentication,
            @RequestParam(defaultValue = "7") int days,
            @RequestParam(defaultValue = "10") int limit
    ) {
        if (days < 1 || days > 90) throw new IllegalArgumentException("days 必须在 1 到 90 之间");
        if (limit < 1 || limit > 50) throw new IllegalArgumentException("limit 必须在 1 到 50 之间");
        return Result.success("获取成功", userService.getActivities(
                (String) authentication.getPrincipal(), days, limit));
    }
}
