# 三个后端的容器化部署

容器化 **Java 业务服务（8081）**、**Python AI 服务（5000）** 和 **RAG 知识库服务（8002）**。
MySQL、Redis、Milvus、TEI 仍复用宿主机或已有容器，不动它们。

## 目录

```
backend/
  Dockerfile             AI 服务镜像
  .dockerignore          排除 .env / chroma_db / *.db / tests
backend-java/
  Dockerfile             Java 业务服务镜像（Maven 多阶段构建）
  .dockerignore          排除 target / uploads / .env
RAG-Knowledge-System/backend/
  Dockerfile             RAG 服务镜像
  .dockerignore          排除 .env / storage / tests / scripts
deploy/docker/
  docker-compose.yml     三个服务的编排
```

## 镜像里不放密钥

三层保障，任何一层单独生效都不会把密钥打进镜像：

1. `.dockerignore` 排除 `.env` / `.env.*`，构建上下文里根本没有这两个文件
2. `Dockerfile` 只 `COPY app ./app` 和 `COPY main.py ./`，不 `COPY .`
3. 密钥在 `docker-compose.yml` 里用 `env_file` + `${VAR}` 插值，运行时才注入

验证方法（构建后执行，应无输出）：

```powershell
docker run --rm --entrypoint sh ai-robotchat/ai-backend:local -c "ls -la /app | grep -i env || echo 'no .env in image'"
docker run --rm --entrypoint sh ai-robotchat/ai-backend:local -c "grep -rl 'ZHIPU_API_KEY=' /app 2>/dev/null || echo 'no key in image'"
```

## 依赖的外部服务

| 服务 | 地址（容器视角） | 来源 |
|---|---|---|
| MySQL | `host.docker.internal:3306` | 宿主机进程 |
| Redis | `host.docker.internal:6379` | 宿主机进程 |
| Milvus | `milvus-standalone:19530` | 已有容器，`milvus_network` |
| TEI rerank | `milvus-tei:80` | 已有容器，`milvus_network` |

Java / AI / RAG 三个后端在 `app-net` 里互相用服务名通信：
`java-backend` / `ai-backend` / `rag-backend`，不绕宿主机回环。

`host.docker.internal` 在 Windows/macOS 原生可用；Linux 上由 compose 里的
`extra_hosts: host.docker.internal:host-gateway` 补上。

## 前置检查

```powershell
# 1. 三个密钥必须是用户级环境变量（compose 从这里插值）
foreach ($k in 'JWT_SECRET','MYSQL_PASSWORD','REDIS_PASSWORD') {
    $v = [Environment]::GetEnvironmentVariable($k, 'User')
    "$k = " + $(if ($v) { '已设置（' + $v.Length + ' 字符）' } else { '缺失！' })
}

# 2. Milvus 网络必须存在
docker network inspect milvus_network --format '{{.Name}}'

# 3. Milvus / TEI 必须在跑
docker ps --filter name=milvus --format '{{.Names}} {{.Status}}'

# 4. 宿主机 MySQL / Redis / Java 必须在监听
Get-NetTCPConnection -State Listen | Where-Object { $_.LocalPort -in 3306,6379,8081 }
```

## 构建与启动

```powershell
# 在项目根目录
cd deploy\docker

# 构建并后台启动三个服务
docker compose up -d --build

# 只看 Java
 docker compose up -d --build java-backend
```

> [!NOTE]
> 首次构建需要拉 `maven:3.9-eclipse-temurin-17`（约 300 MB）与
> `eclipse-temurin:17-jre-jammy`，国内网络可能较慢。
> Java 镜像多阶段构建：builder 里 `mvn package` 约 35 s，
> 最终镜像约 196 MB（含 53 MB fat jar）。

```powershell
cd d:\Ai_robotchat

# 构建并后台启动
docker compose -f deploy/docker/docker-compose.yml up -d --build

# 看状态（ai-backend 的 start-period 40s，rag-backend 90s，首次启动要等）
docker compose -f deploy/docker/docker-compose.yml ps

# 跟日志
docker compose -f deploy/docker/docker-compose.yml logs -f ai-backend
docker compose -f deploy/docker/docker-compose.yml logs -f rag-backend
```

## 验证调用链

```powershell
# 1. 两个服务自身健康
docker inspect --format '{{.State.Health.Status}}' ai-backend
docker inspect --format '{{.State.Health.Status}}' rag-backend

# 2. 宿主机直连（验证端口映射）
(Invoke-WebRequest http://localhost:5000/health -UseBasicParsing).Content
(Invoke-WebRequest http://localhost:8002/health -UseBasicParsing).Content

# 3. 经 nginx（验证反代 + token 注入）
(Invoke-WebRequest http://localhost:3000/ai-api/health -UseBasicParsing).Content
(Invoke-WebRequest http://localhost:3001/rag-api/health -UseBasicParsing).Content

# 4. 容器间调用（AI -> RAG）
docker exec ai-backend python -c "import urllib.request,json; print(json.load(urllib.request.urlopen('http://rag-backend:8002/health'))['message'])"

# 5. 容器 -> 宿主机 MySQL
docker exec rag-backend python -c "from app.core.config import settings; from sqlalchemy import create_engine,text; e=create_engine(settings.database_url); print(e.connect().execute(text('select 1')).scalar())"
```

## 常见问题

### `/health` 返回 503 `MILVUS_UNAVAILABLE`

RAG 容器的 `/health` 会真实探活 Milvus。检查：

```powershell
docker exec rag-backend python -c "from app.core.config import settings; print(settings.milvus_host, settings.milvus_port)"
docker exec rag-backend getent hosts milvus-standalone
```

`MILVUS_HOST` 必须是 `milvus-standalone`（容器名），不能是 `localhost`。
compose 里已经覆盖，但如果宿主机 `.env` 里写了 `MILVUS_HOST=localhost` 且
`environment` 段漏了，就会退回错误值。

### RAG 登录转发 502

`JAVA_AUTH_URL` 指向 `host.docker.internal:8081`。确认 Java 在宿主机监听且
`SecurityConfig` 允许来自容器网段的请求（当前 `allowedOriginPatterns("*")`，无需改）。

### 记忆库是空的

AI 服务的 SQLite 挂在 `backend/data/ai_companion.db`。首次启动前把宿主机原有的
`backend/ai_companion.db` 复制过去：

```powershell
New-Item -ItemType Directory -Force backend\data | Out-Null
Copy-Item backend\ai_companion.db backend\data\ai_companion.db
```

### 上传的文档 / 向量索引不见了

RAG 的上传文件与回退向量库挂在 `RAG-Knowledge-System/backend/storage`，直接复用
宿主机已有数据，不重建索引。

### 容器时区不对

两个 Dockerfile 和 compose 都设了 `TZ=Asia/Shanghai`。如果还差 8 小时，检查
镜像里是否装了 tzdata（`python:3.12-slim` 自带 `/usr/share/zoneinfo`）。

## 停止

```powershell
# 停两个容器，保留数据卷
docker compose -f deploy/docker/docker-compose.yml down

# 同时删除本地镜像
docker compose -f deploy/docker/docker-compose.yml down --rmi local
```

`down` 不会影响 Milvus / TEI，它们在 `deploy/milvus/docker-compose.yml` 里，
`deploy/milvus/docker-compose.yml` 独立管理。
