# 朝暮 ZHAOMU

> 一个会记住你每一句话的 AI 伴侣。

不是问答机器人，也不是通用聊天助手。朝暮给你一个**有固定性格、会记住你、会记录你情绪变化**的对话对象。它今天记得你昨天说过怕冷，明天会问你那件事后来怎么样了。

![官网首页](assets/screenshots/01-home.png)

---

## 它能做什么

### 一、和一个"有性格"的伴侣聊天

选定伴侣后进入持续对话。回复由大模型带人设生成，逐字流式吐出，不是等整段返回。

![聊天页面](assets/screenshots/04-chat.png)

| 能力 | 说明 |
| --- | --- |
| 流式回复 | SSE 逐字输出，首字快，长回复不卡界面 |
| 多轮上下文 | 同一会话保留完整上下文，刷新页面历史还在 |
| 图片理解 | 可以直接发图片，走视觉链路识别画面内容 |
| 人设稳定 | 每个伴侣有独立的性格设定与说话风格，不会聊着聊着变回通用客服腔 |
| 知识库增强 | 聊天页右下可开启，让伴侣按你上传的资料回答 |

### 二、广场挑一个，或者自己捏一个

内置多个预置伴侣，覆盖不同性格；也可以从零创建完全属于你的那一个。

| 伴侣广场 | 创建专属伴侣 |
| :---: | :---: |
| ![伴侣广场](assets/screenshots/02-square.png) | ![创建伴侣](assets/screenshots/03-create.png) |

**广场**支持按分类筛选（日常聊天 / 知识问答 / 情感陪伴 / 趣味探索）、关键词搜索、收藏。每个卡片展示封面、性格关键词与一句话简介，点开即聊。

**创建**采用五段式表单：头像 → 基本信息 → 性格基调 → 系统提示词 → 知识库。右侧实时预览卡片，改一个字就能看到最终效果。

- 头像可从预设里选，也可以上传，或者让 AI 生成（生成失败自动回落本地 SVG，不会留白）
- 性格基调 6 选 1，直接决定对话语气
- 系统提示词可自定义，写多细就多细

### 三、它真的记得你

这是朝暮与普通聊天机器人最本质的区别。

![记忆管理](assets/screenshots/05-memory.png)

- **自动抽取**：聊天中提到的偏好、事实、重要日子、里程碑，会被自动整理成记忆条目
- **跨会话生效**：下次打开应用，它仍然知道
- **按伴侣隔离**：不同伴侣的记忆互不可见，不会张冠李戴
- **可编辑可删除**：记错了能改，不想留就删，删了就真的忘了
- **语义召回**：记忆写入向量库，对话时按相关性检索，不是把所有记忆一股脑塞进 prompt

### 四、把情绪沉淀下来

![情绪日历](assets/screenshots/06-calendar.png)

记录每天的心情，按月回顾情绪分布，看得出自己的起伏节奏。五种情绪（轻快 / 平静 / 烦躁 / 疲惫 / 低落）对应不同颜色，日历上一眼分辨。

### 五、随笔与聊天记录

随时写下想法，或翻回任何一段对话。

| 随笔 | 聊天记录 |
| :---: | :---: |
| ![随笔](assets/screenshots/08-notes.png) | ![聊天记录](assets/screenshots/09-history.png) |

### 六、个人中心

![个人中心](assets/screenshots/07-profile.png)

汇总你的使用数据：伴侣数、会话数、归档记忆数、累计对话条数；最近动态把记忆、情绪、随笔按时间线聚合；还有收藏的伴侣与快捷入口。

---

## 技术实现

### 架构

```
浏览器 (Vue 3)
    │
    ├── /java-api  ──►  Java 业务服务 (:8081)  ── MySQL / Redis
    │                     ├── 认证、伴侣、会话消息、笔记、上传
    │                     └── 知识库代理 ──► RAG 服务
    │
    └── /ai-api    ──►  Python AI 服务 (:5000) ── SQLite / Redis
                          ├── LangChain Agent、流式对话
                          ├── 记忆抽取与召回
                          └── 知识库强约束预检索 ──► RAG 服务 (:8002) ── Milvus
```

四个服务各自独立部署，前端只认相对路径，真实地址由 nginx 或 vite proxy 决定——本机、局域网、公网部署都不需要改代码重新打包。

### 技术栈

| 层 | 选型 |
| --- | --- |
| 前端 | Vue 3 + TypeScript + Vite 5 + Pinia + Tailwind CSS |
| Java 业务 | Spring Boot 3 + MyBatis Plus + MySQL 8 + Redis + JWT |
| Python AI | FastAPI + SQLAlchemy 2.0 + LangChain 1.x + 智谱 GLM |
| 向量检索 | Milvus + `bge-m3`（1024 维 dense） |
| 部署 | Docker Compose + nginx |

### 几个关键设计

**三段降级，不让用户看到白屏**
大模型不可用时，依次回落到预设话术库、本地检索兜底。即使上游全挂，对话界面仍然有回复。

**知识库强约束预检索**
普通做法是让模型自己决定要不要查知识库，结果经常不查。朝暮改成每轮对话前由服务端**确定性检索一次**，把命中规则作为硬性约束拼进 system prompt。检索失败也不会阻断对话，只是在 prompt 里明确标注"未命中"，避免模型用通用知识冒充人设。

**统一鉴权，路径不传身份**
Java 签发 HS512 JWT，Python 与 RAG 侧同源校验。所有资源归属由 JWT 判定，接口路径里不出现 `userId`，从结构上消除越权面。

**路径契约统一**
开发用 vite proxy，生产用 nginx 反代，两边都是 `/java-api`、`/ai-api`、`/uploads`、`/rag-api` 同一套前缀。这解决了一个很常见的坑：本地开发正常，打包上线后跨域。

### 知识库管理台（运维工具，非必启）

主应用里已经有一个轻量知识库面板，能完成“给当前伴侣建库、传文档、删文档”。
但想跨伴侣查看全部知识库、调试检索效果时，需要独立的 RAG 管理台。

```bash
cd RAG-Knowledge-System/frontend
npm install
npm run dev          # http://localhost:3001
```

前置条件：`8002` 与 `8081` 已在运行，账号与主应用同一套。

![RAG 知识库管理台](assets/screenshots/10-rag-overview.png)

| 页面 | 用途 |
| --- | --- |
| `/overview` | 知识库 / 文档 / 切片总量，按角色分布 |
| `/collections` | 跨伴侣浏览、关键词与角色筛选、启停 |
| `/collections/:id` | 文档上传、切片预览、库内检索测试 |
| `/retrieve` | 检索调试：召回分数、切片原文、耗时 |

| 知识库列表 | 检索调试 |
| :---: | :---: |
| ![知识库列表](assets/screenshots/11-rag-collections.png) | ![检索调试](assets/screenshots/12-rag-retrieve.png) |

> 它服务于运维与调优，普通用户不需要打开。只是日常聊天时，主应用聊天页右下角的「知识库增强」开关更直接。
>
> 截图左下角的「向量库不可用」是因为本机截图时 Milvus 未启动（Docker 未开）。知识库元数据存在 MySQL，所以列表与统计仍可正常展示，但检索需要 Milvus 在线。

---

## 快速开始

### 环境要求

- Node.js ≥ 18
- Python ≥ 3.10
- MySQL ≥ 8
- Redis ≥ 7
- Docker（Milvus 与可选的 TEI 重排）

### 一键部署

完整步骤见 [从零部署指南](deploy/QUICKSTART.md)，包含建库、密钥配置、四个服务的启动顺序与验证方法。

### 分服务启动

```bash
# ── 前端（:3000）──
cd frontend
npm install
npm run dev

# ── Python AI 服务（:5000）──
cd backend
pip install -r requirements.txt
cp .env.example .env          # 填入 ZHIPU_API_KEY、SERVICE_TOKEN、JWT_SECRET
python -m uvicorn main:app --host 0.0.0.0 --port 5000

# ── Java 业务后端（:8081）──
cd backend-java
mvn clean install
mvn spring-boot:run

# ── RAG 知识库（:8002）──
cd RAG-Knowledge-System/backend
pip install -r requirements.txt
python -m uvicorn main:app --host 0.0.0.0 --port 8002
```

> 前端不包含任何 mock 数据，启动前请确保三个后端都已运行，否则页面会显示加载失败。

### 访问地址

| 服务 | 开发（`npm run dev`） | 生产（`start-nginx.bat`） |
| --- | --- | --- |
| 主前端 | http://localhost:3000 | http://localhost:3000 |
| RAG 管理台 | http://localhost:3001 | http://localhost:3001 |
| Java API | http://localhost:8081/api/v1 | 经 nginx：`/java-api` |
| Python API | http://localhost:5000/docs | 经 nginx：`/ai-api` |
| RAG API | http://localhost:8002/docs | 经 nginx：`/rag-api` |

### 生产部署（nginx）

前端构建产物用仓库自带的 nginx 托管，端口与开发期完全一致：

```bat
:: 1. 构建
cd frontend && npm install && npm run build
cd ../RAG-Knowledge-System/frontend && npm install && npm run build

:: 2. 启动（首次需先把 nginx.exe 放到 deploy\nginx\）
cd ../deploy\nginx
start-nginx.bat
```

| 命令 | 作用 |
| --- | --- |
| `start-nginx.bat` | 启动，自动生成服务间令牌、校验配置、检查端口 |
| `start-nginx.bat stop` | 停止 |
| `start-nginx.bat reload` | 改完配置后平滑重载 |
| `start-nginx.bat status` | 查看端口状态 |

详细步骤（含 `nginx.exe` 下载、常见问题）见 [deploy/nginx/README.md](deploy/nginx/README.md)。

---

## 环境变量

### Python AI 服务 `backend/.env`（模板见 `.env.example`）

```env
# 智谱 GLM 三条链路共用一个 key
ZHIPU_API_KEY=sk-***
ZHIPU_BASE_URL=https://open.bigmodel.cn/api/paas/v4
ZHIPU_MODEL=glm-4.5-air
ZHIPU_VISION_MODEL=glm-4v-flash
ZHIPU_IMAGE_MODEL=cogview-4

# 与 Java / RAG 同源，HS512 需要足够长度
JWT_SECRET=<与 Java 相同的密钥>
CORS_ORIGINS=http://localhost:3000

# 知识库预检索
RAG_TIMEOUT=20
RAG_PREFETCH_ENABLED=true
RAG_PREFETCH_TOP_K=6
RAG_PREFETCH_MAX_CHARS=2500
RAG_PREFETCH_CACHE_TTL=300
```

### 前端 `frontend/.env.development`（模板见 `.env.example`）

```env
VITE_API_BASE_URL=/java-api
VITE_AI_BASE_URL=/ai-api
VITE_SERVICE_TOKEN=
```

生产构建用 `.env.production`，同样全是相对路径、不含密钥，由 nginx 注入服务间令牌。

### Java 业务后端

密码走用户级环境变量 `MYSQL_PASSWORD` / `REDIS_PASSWORD` / `JWT_SECRET`，不写进配置文件。端口与上传地址已在 `application.yml` 固定为 8081。

### RAG 知识库 `RAG-Knowledge-System/backend/.env`

- `DATABASE_URL` 指向 MySQL `rag_knowledge` 库
- Embedding 由 Milvus 服务端 Function 调用 `BAAI/bge-m3`，在 `deploy/milvus/milvus.yaml` 配置 key
- `ALLOWED_EXTENSIONS=json,md,txt`
- `MILVUS_USER` / `MILVUS_PASSWORD`：默认 `milvus_rag` 最小权限账号

### 可选：Rerank 重排（TEI 自托管）

默认走纯向量检索，质量已够用。想加一层精排可以开启 TEI，但**需要 ≥ 16GB 物理内存**：模型稳态占 ~2.1GB，warmup 峰值更高，8GB 机器会反复 OOM。

```bash
docker compose -f deploy/milvus/docker-compose.yml up -d tei
# 冷启动约 1.5~3.5 分钟，就绪判定：
curl http://127.0.0.1:8080/health    # 返回 200

# 然后在 RAG 的 .env 里开开关，重启 8002
RERANK_ENABLED=true
```

已知限制：低配机器 CPU 推理单次 7s+ 会触发 Milvus 内置超时且不可调；`HYBRID_SEARCH_ENABLED=true` 时 Rerank 会被忽略（Milvus `hybrid_search` 只接受一个 ranker）。

---

## 部署文档

- [从零部署指南](deploy/QUICKSTART.md) — 环境准备、密钥配置、启动顺序、验证清单
- [容器化部署](deploy/docker/README.md) — 两个 Python 服务的镜像构建与编排

## 许可证

MIT License
