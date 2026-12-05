# 朝暮（ZHAOMU）

一个温馨浪漫的 AI 陪伴聊天应用，采用现代前后端分离架构，基于 Vue 3 + FastAPI + GLM 大模型构建。

## 🌐 项目概述

AI 情侣互动产品是一个专注于情感陪伴的聊天应用，让用户可以与个性化的 AI 伴侣进行温馨浪漫的对话。应用采用动漫风格的视觉设计，支持自定义 AI 伴侣的性格、外貌和对话风格。

## 🏗️ 项目架构

### 技术栈

#### 前端技术栈
- **框架**: Vue 3 + Composition API
- **语言**: TypeScript
- **构建工具**: Vite 5
- **路由**: Vue Router 4
- **状态管理**: Pinia
- **样式**: Tailwind CSS 3

#### 后端技术栈
- **Python AI 服务**：FastAPI + Uvicorn + SQLAlchemy 2.0 + LangChain 1.x + Redis（可选）+ 智谱 GLM（`glm-4.5-air` 文本 / `glm-4v-flash` 视觉 / `cogview-4` 图像）
- **Java 业务服务**：Spring Boot 3 + MyBatis Plus + MySQL 8 + Redis + JWT 双 Token
- **RAG 知识库**：FastAPI + Milvus（`bge-m3` 1024 维 dense 检索）

## 📁 项目结构

```
Ai_robotchat/
├── frontend/                    # Vue 3 前端（:3000）
├── backend/                     # Python AI 服务（:5000）
│   ├── app/ai/                  # LangChain / RAG / prompts / config
│   ├── app/services/            # 记忆/情绪 CRUD
│   ├── main.py                  # 单文件大入口（全部路由）
│   └── tests/                   # pytest
├── backend-java/                # Java 业务后端（:8081）
├── RAG-Knowledge-System/backend/# RAG 知识库服务（:8002）
├── deploy/                      # 部署资产（docker compose / nginx / 部署指南）
└── README.md
```

## 🚀 快速开始

### 环境要求

- **Node.js**: >= 18
- **Python**: >= 3.10
- **MySQL**: >= 8
- **Redis**: >= 7

### 前端启动

```bash
# 1. 进入前端目录
cd frontend

# 2. 安装依赖
npm install

# 3. 开发环境启动 (默认端口 3000)
npm run dev

# 4. 生产环境构建
npm run build
```

> **前端始终连接真实后端**：mock 层已于 2026-12-03 移除。启动前请确保 Java 8081、Python 5000、RAG 8002 已运行，否则页面会显示加载失败而不是假数据。

### 后端启动

```bash
# ── Python AI 服务（:5000）──
cd backend
pip install -r requirements.txt
cp .env.example .env          # 填入 ZHIPU_API_KEY、SERVICE_TOKEN 等
python -m uvicorn main:app --host 0.0.0.0 --port 5000
# 注意：不要用 python main.py（APP_DEBUG=true 会开 reload，kill 后留孤儿进程占端口）

# ── Java 业务后端（:8081）──
cd backend-java
mvn clean install
mvn spring-boot:run           # 端口与上传地址已在 application.yml 固定为 8081

# ── RAG 知识库（:8002）──
cd RAG-Knowledge-System/backend
pip install -r requirements.txt
python -m uvicorn main:app --host 0.0.0.0 --port 8002
```

├── deploy/                      # 部署资产（docker compose / nginx / 部署指南）

### 访问地址

| 服务 | 地址 |
|------|------|
| 前端 | http://localhost:3000 |
| Java 业务 API | http://localhost:8081/api/v1 |
| Java Swagger | http://localhost:8081/doc.html |
| Python AI | http://localhost:5000 |
| Python API 文档 | http://localhost:5000/docs |
| RAG 知识库 | http://localhost:8002/docs |

## 📱 核心功能

### 已完成的前端页面
- ✅ 官网首页 - 产品介绍
- ✅ 登录/注册 - 用户认证
- ✅ AI 伴侣广场 - 浏览所有伴侣
- ✅ AI 伴侣创建 - 自定义创建
- ✅ 聊天页面 - 核心聊天功能
- ✅ AI 人设设置 - 个性化配置
- ✅ 聊天历史记录 - 历史对话
- ✅ 个人中心 - 用户管理

- **后端能力现状（2026-12-03）**：在原有聊天与伴侣链路上补齐个人空间全量统计/动态、伴侣记忆归属、情绪删除、知识库管理与检索测试。Python 记忆/情绪/动态/建议统一使用 Java 同源 HS512 JWT；知识库由 Java `/api/v1/knowledge/**` 统一代理，前端不直连 8002。

## 🔐 环境变量配置

### Python AI 服务（`backend/.env`，模板见 `.env.example`）

```env
ZHIPU_API_KEY=sk-***
ZHIPU_BASE_URL=https://open.bigmodel.cn/api/paas/v4
ZHIPU_MODEL=glm-4.5-air
ZHIPU_VISION_MODEL=glm-4v-flash
ZHIPU_IMAGE_MODEL=cogview-4
LLM_TEMPERATURE=0.7
LLM_MAX_TOKENS=1024
LLM_TOP_P=0.9
DATABASE_URL=sqlite:///./ai_companion.db
REDIS_URL=redis://localhost:6379/1
# 与 Java/8002 同源；生产 APP_DEBUG=false 时必填，HS512 要求足够长度
JWT_SECRET=<与 Java 相同的用户级密钥>
CORS_ORIGINS=http://localhost:3000
APP_HOST=0.0.0.0
APP_PORT=5000
APP_DEBUG=true
SERVICE_TOKEN=            # 流式端点共享密钥；留空则不校验（仅本地开发）
```

### 前端（`frontend/.env.development`，模板见 `.env.example`）

```env
VITE_API_BASE_URL=http://localhost:8081
VITE_AI_BASE_URL=http://localhost:5000
VITE_SERVICE_TOKEN=       # 与后端 SERVICE_TOKEN 一致
```

### Java 业务后端（`backend-java/src/main/resources/application.yml`）

- MySQL / Redis 密码走用户级环境变量 `MYSQL_PASSWORD` / `REDIS_PASSWORD`（**必须新开终端启动 Java 才生效**）
- `server.port: 8081`、`app.upload.base-url: http://localhost:8081` 已在 yml 固定

### RAG 知识库（`RAG-Knowledge-System/backend/.env`，模板见 `.env.example`）

- `DATABASE_URL` 指向 MySQL `rag_knowledge` 库；`MAIN_DATABASE_URL` 指向 `ai_companion`（伴侣下拉用）
- Embedding 使用**硅基流动 `BAAI/bge-m3`（1024 维）**，由 Milvus 服务端 Function 自动调用（在 `deploy/milvus/milvus.yaml` 配置 key），无需在 `.env` 里配
- `ALLOWED_EXTENSIONS=json,md,txt`
- `MILVUS_USER` / `MILVUS_PASSWORD`：默认 `milvus_rag`（最小权限账号，详见 `deploy/milvus/ops.local.md`）

**知识库约束力（2026-12-03 修复）**：切片阶段把同一小节的短规则合并成块（《说话风格设定》1007 字 → 8 块），向量文本带「文档 › 小节」；检索结果回补同文档相邻 2 块。Python 5000 侧每轮**自动预检索**并注入 system prompt，不再依赖模型自觉调工具。相关配置在 `backend/.env`：

| 变量 | 默认 | 说明 |
| --- | --- | --- |
| `RAG_TIMEOUT` | `20` | 8002 单次检索超时（秒）。冷启动实测 11.7~16.4s，原 3s 会静默回落 |
| `RAG_PREFETCH_ENABLED` | `true` | 关掉即退回纯工具模式（回滚开关） |
| `RAG_PREFETCH_TOP_K` | `6` | 每轮注入的规则块数 |
| `RAG_PREFETCH_MAX_CHARS` | `2500` | 注入正文上限（字符） |
| `RAG_PREFETCH_CACHE_TTL` | `300` | 同伴侣+同问题缓存秒数；失败短缓存 30s |

### 可选：开启 Rerank 重排（TEI 自托管）

检索默认走纯向量（dense COSINE），质量已足够好。如果想额外加一层**重排序精排**（用本地 TEI 服务对召回结果重新打分），可以开启 Rerank。

> [!WARNING]
> **内存要求：建议 ≥16GB 物理 内存。** TEI 加载 `BAAI/bge-reranker-v2-m3` 稳态占 ~2.1GB，但 warmup 阶段内存峰值很高。
> 在 8GB 机器上实测：WSL 4GB 上限时 warmup 反复 OOM 重启（RestartCount=3+）；降到 3GB 更是必然失败。

#### 自动判断（2026-12-05 起，推荐）

├── deploy/                      # 部署资产（docker compose / nginx / 部署指南）

| 条件 | TEI |
|---|---|
| 宿主物理内存 ≥ 16GB **且** Docker VM ≥ 6GB | 自动开启 |
| 任一不满足（如本机 7.8GB / VM 4GB） | 自动关闭，跳过 TEI 容器 |

判定逻辑：宿主机物理内存 ≥ 16GB 且 Docker VM ≥ 6GB 时自动开启，否则关闭。启动时会打印依据：

```
[start-all] TEI Rerank：关闭 —— 自动关闭：Docker VM 仅 4 GB < 6 GB（来源：.wslconfig）。
```

想强制覆盖：

```powershell
├── deploy/                      # 部署资产（docker compose / nginx / 部署指南）
├── deploy/                      # 部署资产（docker compose / nginx / 部署指南）
```

> [!NOTE]
> Docker VM 内存读自 `%USERPROFILE%\.wslconfig` 的 `[wsl2] memory`（未配置时按物理内存 50% 估算）。
> **不调用 `docker info`** —— 8GB 环境下 daemon 会因内存压力卡死，若启动脚本依赖它，`start-all` 会整个挂住。

#### 手动开启步骤（高于 16GB 但想自己控制时）

```bash
# 1. 启动 TEI 容器（首次会自动从 HuggingFace 下载模型约 2.1GB；
#    国内网络建议先在 docker-compose.yml 的 tei 服务下加：
#    environment:
#      HF_ENDPOINT: "https://hf-mirror.com"   # 并注释掉 HF_HUB_OFFLINE
#    下载完成后再恢复 HF_HUB_OFFLINE: "1" 离线运行）
docker compose -f deploy/milvus/docker-compose.yml up -d tei

# 2. 等待模型加载完成（CPU 冷启动约 1.5~3.5 分钟）
#    就绪判定：docker logs milvus-tei 出现 "Ready"，或
curl http://127.0.0.1:8080/health    # 返回 200

# 3. 打开开关
#    RAG-Knowledge-System/backend/.env 改为：
#    RERANK_ENABLED=true

# 4. 重启 RAG 后端（8002），生效
```

#### 已知限制（实测记录）

| 问题 | 现象 | 说明 |
| --- | --- | --- |
| **8GB 机器 warmup OOM** | TEI 反复重启，卡在 `Warming up model` | `--max-batch-tokens` 已从 2048 降到 512 降低峰值，但 4GB WSL 上限仍不够 |
| **低配机器 rerank 超时** | 检索报 `Call rerank model failed: ... context deadline exceeded` | Milvus 的 RERANK Function 有内置超时；CPU 推理单次 7s+ 时必超时，且该超时暂无可调配置 |
| **hybrid 模式不生效** | `HYBRID_SEARCH_ENABLED=true` 时 Rerank 被忽略 | Milvus `hybrid_search` 只允许一个 ranker（RRF），不能叠加 TEI |

#### 关闭方式

`.env` 改回 `RERANK_ENABLED=false` 并重启 8002。TEI 容器可保留运行（占 2.1GB 内存），也可以 `docker compose -f deploy/milvus/docker-compose.yml stop tei` 停掉释放内存。

## 📚 文档

- [从零部署指南](deploy/QUICKSTART.md) - 环境准备、密钥配置、四个服务的启动顺序与验证
- [容器化部署说明](deploy/docker/README.md) - 两个 Python 服务的镜像构建与编排
- 接口文档：Java `http://localhost:8081/doc.html`、Python `http://localhost:5000/docs`

## 🤝 开发流程

1. **前端开发**: 先在 `frontend/` 目录下开发，可独立运行
2. **后端开发**: 按照任务清单在 `backend/` 目录下开发 API
3. **联调测试**: 完成后进行前后端联调
4. **提交代码**: 通过 PR 形式合并到主分支

## 📄 许可证

MIT License

## 💬 联系方式

如有问题或建议，欢迎联系！
