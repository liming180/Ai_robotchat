# 前端本地 Mock 说明

> 受 `VITE_USE_MOCK` 控制：开发环境默认开启，生产构建（`npm run build`）不启用。
> 后端就绪并核销 `docs/05-补齐接口设计.md` 后，删除本目录与 `.env.development` 中的 `VITE_USE_MOCK=true` 即可。

## Fixture 清单与对应缺口

| 文件 | 数据内容 | 对应接口 / 缺口 | 删除条件 |
|---|---|---|---|
| `fixtures/companions.ts` | 8 位伙伴示例数据 | `GET /api/v1/companions` | 后端启动并完成联调 |
| `fixtures/conversations.ts` | 13 段跨天会话 | `GET /api/v1/chat/conversations` | 后端启动并完成联调 |
| `fixtures/messages.ts` | 会话历史消息 | `GET /api/v1/chat/conversations/:id` | 后端启动并完成联调 |
| `fixtures/memories.ts` | 8 条记忆（含可选 `companionId`） | `GET /api/v1/memory/:userId` + `docs/05` `MemoryDto.companionId` | Python 侧返回 `companionId` |
| `fixtures/moods.ts` | 近 13 天心情轨迹 | `GET /api/v1/mood/:userId` | Python 侧联调通过 |
| `fixtures/notes.ts` | 5 篇随笔示例 | `GET /api/v1/notes` | Java 笔记接口联调通过 |
| `fixtures/history.ts` | 试聊回复池与建议词 | Python 流式与建议端点 | Python AI 服务启动 |
| `fixtures/profile.ts` | 用户 `createdAt` 与近期动态 | `docs/05` `User.createdAt` 与动态时间线 | Java 返回对应字段 |
