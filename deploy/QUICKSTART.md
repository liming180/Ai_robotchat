# 从零部署指南

拿到这个项目后，按顺序走完下面这些步骤就能跑起来。

> [!NOTE]
> 本项目**不包含任何 `.ps1` 启动脚本**（已被 `.gitignore` 排除）。
> 开发期所需的辅助脚本仅维护者本地保留，新环境一律用 `docker compose` + `java -jar` 启动。

## 一、前置依赖

| 组件 | 最低版本 | 说明 |
|---|---|---|
| Docker Desktop | 4.x | 含 docker compose v2；Windows 上需 WSL2 后端 |
| MySQL | 8.0 | 两个库：`ai_companion`、`rag_knowledge` |
| Redis | 6+ | 需要设置密码（`requirepass`） |
| JDK | 17+ | 跑 Spring Boot jar |
| Node.js | 18+ | 仅**自己改前端需要重新构建**时才需要；用现成 dist 则不需要 |
| Python | 3.12 | 仅**首次建 Milvus 账号**跑一个脚本时需要 |

硬件建议：

| 用途 | 内存 | 说明 |
|---|---|---|
| 纯向量检索（默认） | ≥ 8GB | TEI 不启，够用 |
| 带 Rerank 精排 | ≥ 16GB | TEI 稳态占 2.1GB，warmup 峰值更高 |

> 启动脚本会按内存自动决定是否开 TEI，详见根 README「可选：开启 Rerank 重排」。

## 二、建库

```bash
mysql -uroot -p < backend-java/src/main/resources/schema.sql
mysql -uroot -p < RAG-Knowledge-System/backend/sql/schema.sql
```

第一条会建出 `ai_companion` 库并写入 4 个内置伴侣（preset-1~4）。
第二条建出 `rag_knowledge` 库的空表（知识库初始为空）。

> 已有数据的库要升级：再跑 `backend-java/src/main/resources/migration.sql --force`。

## 三、配置密钥

项目里**没有任何密钥入库**，全部要现场填。

### 3.1 三处 .env

```bash
cp backend/.env.example backend/.env
cp RAG-Knowledge-System/backend/.env.example RAG-Knowledge-System/backend/.env
cp deploy/docker/.env.example deploy/docker/.env
```

必填项：

| 文件 | 键 | 说明 |
|---|---|---|
| `backend/.env` | `ZHIPU_API_KEY` | 智谱 GLM 的 key，从 https://open.bigmodel.cn 获取，**不填 AI 服务无法对话** |
| `backend/.env` | `SERVICE_TOKEN` | 随机串，与 RAG 的 `SERVICE_TOKEN` 同值 |
| `RAG-.../backend/.env` | `SERVICE_TOKEN` | 同上，两处必须一致 |
| `RAG-.../backend/.env` | `MILVUS_USER` / `MILVUS_PASSWORD` | 首次可先用 `root` + root 密码，见第五节 |
| `deploy/docker/.env` | `JWT_SECRET` | ≥64 字节随机串，HS512 |
| `deploy/docker/.env` | `MYSQL_PASSWORD` | MySQL root 密码 |
| `deploy/docker/.env` | `REDIS_PASSWORD` | Redis 密码 |

> `deploy/docker/.env` 会被 compose 自动读取（与 compose 文件同目录）。
> 也可以用 `setx` 设成用户级环境变量代替，效果一样。

### 3.2 Milvus 配置

```bash
cp deploy/milvus/milvus.yaml.example deploy/milvus/milvus.yaml
```

编辑 `milvus.yaml`，把 `sk-***` 换成智谱 key（与 `backend/.env` 的 `ZHIPU_API_KEY` 同一个）。

**注意**：挂载的 yaml 会**整体替换**镜像内置配置，不能只写几行覆盖。
必须用 example 里的完整配置再改凭证。详见 `deploy/milvus/README.md`。

## 四、启动服务（按顺序）

### 4.1 Milvus

```bash
docker compose -f deploy/milvus/docker-compose.yml up -d standalone
docker compose -f deploy/milvus/docker-compose.yml ps
```

等到 `milvus-standalone` 状态变成 `healthy`（首次约 60s）。

### 4.2 两个 Python 后端

```bash
# 从仓库根目录执行，compose 里的相对路径 ../../backend 是按这个算的
docker compose -f deploy/docker/docker-compose.yml up -d --build

# 首次构建约 3~5 分钟（pip 装依赖）
docker compose -f deploy/docker/docker-compose.yml ps
```

`ai-backend` 健康检查 40s 后开始，`rag-backend` 90s 后开始，耐心等。

> **8GB 机器如果构建时 daemon 卡死**：先 `docker stop milvus-tei` 释放 2GB，
> 构建完再 `docker start milvus-tei`。这是内存不足，不是网络问题。

### 4.3 Java 后端

```bash
cd backend-java
java -jar target/companion-1.0.0.jar
```

> **必须在 `backend-java` 目录下启动**。`app.upload.dir=./uploads` 是相对路径，
> 按工作目录解析，否则图片会落到别处导致 403。

如果没有 jar，先构建：`mvn -DskipTests package`。

### 4.4 前端

两个前端是纯静态产物，用 nginx 托管。仓库自带 nginx 启动脚本：

```bat
:: 首次需先把 nginx.exe 放到 deploy\nginx\（步骤见 deploy\nginx\README.md）
:: 并先构建两个前端：cd frontend && npm run build
cd deploy\nginx
start-nginx.bat
```

启动后：

```
http://localhost:3000   主前端
http://localhost:3001   RAG 知识库管理台
```

端口与开发期的 `npm run dev` 一致，生产与开发访问同一个地址。
nginx 配置在 `deploy/nginx/conf/nginx.conf`，已包含四条反代：

```
3000 /java-api/  → 8081   Java 业务
3000 /ai-api/    → 5000   Python AI（SSE 关缓冲）
3000 /uploads/   → 8081   上传的图片
3001 /rag-api/   → 8002   RAG 知识库
```

> 不用 nginx 的话，前端会拿不到后端数据（构建产物里全是相对路径 `/java-api` 等）。
> 开发期可以用 `npm run dev`，vite proxy 已配好同样的路径，也是 3000 / 3001。

## 五、首次 Milvus 授权（可选但推荐）

`milvus_rag` 业务账号走最小权限，避免用 root 跑日常检索。

```bash
cd RAG-Knowledge-System/backend
python -I scripts/milvus_rbac_setup.py --apply   # 建号 + 授权（幂等）
python -I scripts/milvus_rbac_probe.py           # 16 项权限探针
```

> 首次建集合需要 root（`PrivilegeCreateCollection` 对非 root 拒绝）。
> 集合建好后改回 `milvus_rag` 即可。

## 六、验证

```bash
# 两个 Python 服务
curl http://localhost:5000/health
curl http://localhost:8002/health

# 经 nginx 反代（含 token 注入）
curl http://localhost:3000/ai-api/health
curl http://localhost:3001/rag-api/health

# 容器间互调
docker exec ai-backend python -c "import socket;s=socket.create_connection(('rag-backend',8002),5);print('OK')"
docker exec rag-backend python -c "import socket;s=socket.create_connection(('milvus-standalone',19530),5);print('OK')"
```

全部通过后访问 http://localhost:3000/（主前端）和 http://localhost:3001/（知识库管理）。

## 七、只发镜像不发给源码时

镜像没推 registry 的话，用 tar 传输：

```bash
# 导出（发送方）
docker save ai-robotchat/ai-backend:local ai-robotchat/rag-backend:local -o backends.tar

# 导入（接收方）
docker load -i backends.tar
# 然后跳过 --build，直接起
docker compose -f deploy/docker/docker-compose.yml up -d
```

**仍然需要**：compose 文件、两个 `.env`、Milvus yaml、MySQL/Redis/Milvus。
镜像里只有 Python 代码和依赖，不含配置与数据。

## 八、常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| 构建时 daemon 卡死 | Docker VM 内存不足（2.84GB 装不下 Milvus+TEI+构建） | `docker stop milvus-tei` 后重建 |
| `/health` 503 `MILVUS_UNAVAILABLE` | `MILVUS_HOST` 写成 localhost | compose 里应是 `milvus-standalone` |
| 图片 403 | Java 工作目录不是 `backend-java` | 进 `backend-java` 再启动 |
| 登录 401 | `JWT_SECRET` 三处不同源 | 检查 `deploy/docker/.env` 与 Java 侧一致 |
| AI 对话无响应 | `ZHIPU_API_KEY` 未填或失效 | 检查 `backend/.env` |
| 容器起不来 | `MYSQL_PASSWORD`/`REDIS_PASSWORD` 为空 | 见 3.1 节，compose 解析时会插值成空串 |

## 九、停止

```bash
docker compose -f deploy/docker/docker-compose.yml down    # 停两个 Python 服务
docker compose -f deploy/milvus/docker-compose.yml stop    # 停 Milvus（保卷保数据）
```

`down` 不会删数据卷，MySQL/Redis/上传文件都在宿主机上。
