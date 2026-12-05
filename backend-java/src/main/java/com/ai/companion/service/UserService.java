package com.ai.companion.service;

import com.ai.companion.dto.response.AuthResponse;
import com.ai.companion.dto.response.UserActivitiesResponse;
import com.ai.companion.dto.response.UserStatsResponse;

public interface UserService {
    AuthResponse.UserInfo getCurrentUser(String userId);
    AuthResponse.UserInfo updateCurrentUser(String userId, String name, String avatar);
    UserStatsResponse getStats(String userId);
    UserActivitiesResponse getActivities(String userId, int days, int limit);
}
