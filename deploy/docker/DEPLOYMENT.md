# 三种部署方式

按「你机器上已经装了什么」选，不用从头装一堆东西。

| 方式 | 包含 | 适合 | 内存 |
| --- | --- | --- | --- |
| **零依赖** | MySQL + Redis + 三个后端 | 第一次拿到项目、干净机器 | ~1.2 GB |
| **接已有库** | 只有三个后端 | 本机已装 MySQL / Redis | ~750 MB |
| **全功能** | 上面任一种 + Milvus + TEI | 需要完整向量检索与精排 | +2.5 GB 起 |

## 一、零依赖（推荐首次使用）

不需要安装 MySQL、Redis，不需要手动建库。所有数据都在 Docker 命名卷里，
和你机器上已有的数据库完全隔离。

```bash
cd deploy/docker
docker compose -f docker-compose.full.yml up -d --build
```

启动后：

| 服务 | 地址 |
| --- | --- |
| Java API | http://localhost:8081 |
| Python AI | http://localhost:5000 |
| RAG | http://localhost:8002 |
| MySQL（可选直连） | localhost:13306 |
| Redis（可选直连） | localhost:16379 |

> MySQL / Redis 故意映射到 13306 / 16379，避免和你本机已装的 3306 / 6379 冲突。
> 后端容器之间走的是内部网络，不受这个端口影响。

### 首次启动做了什么

1. MySQL 容器第一次启动时，自动执行挂载到 `initdb.d` 的两个 SQL：
   - `backend-java/src/main/resources/schema.sql` → 建 `ai_companion` 库 + 表 + 4 个预置伴侣
   - `RAG-Knowledge-System/backend/sql/schema.sql` → 建 `rag_knowledge` 库 + 表
2. Redis 起 AOF 持久化，密码从环境变量注入
3. 三个后端通过 `depends_on: service_healthy` 等数据库就绪后才启动

数据卷是 `mysql-data` 和 `redis-data`，删容器不丢数据：

```bash
docker compose -f docker-compose.full.yml down        # 停服务，保留数据
docker compose -f docker-compose.full.yml down -v     # 连数据一起删
```

### 需要向量检索时

Milvus 没有放进零依赖档，因为它单独就要 2.5 GB。想用的话另外起：

```bash
docker compose -f deploy/milvus/docker-compose.yml up -d standalone
```

它用的网络名是 `milvus_network`，零依赖档的 RAG 也接在这个网络上，
所以起完 Milvus 重启 RAG 就能连上：

```bash
docker compose -f deploy/docker/docker-compose.full.yml restart rag-backend
```

**不起 Milvus 也能用**：RAG 检测到 Milvus 不可达时会回退到本地 Chroma，
只是检索质量会差一些（Chroma 用本地哈希向量，Milvus 用 bge-m3 语义向量）。

## 二、接已有库

本机已经装了 MySQL 和 Redis，不想重复跑一份：

```bash
cd deploy/docker
docker compose up -d --build
```

这种情况要求：
- MySQL 监听 `127.0.0.1:3306`，已建好 `ai_companion` 和 `rag_knowledge` 两个库
- Redis 监听 `127.0.0.1:6379`，已设 `requirepass`
- 环境变量 `MYSQL_PASSWORD` / `REDIS_PASSWORD` / `JWT_SECRET` 已设置

容器里通过 `host.docker.internal` 访问宿主机的数据库。

## 三、环境变量

三种方式都需要这三个变量（Windows 用 `setx` 设为用户级，设完新开终端）：

```powershell
setx MYSQL_PASSWORD "你的数据库密码"
setx REDIS_PASSWORD "你的 Redis 密码"
setx JWT_SECRET "至少 64 字节的随机串"
```

生成随机密钥：

```powershell
-join ((1..64) | ForEach-Object { '{0:x2}' -f (Get-Random -Max 256) })
```

`JWT_SECRET` 必须是同一个值，Java 签发、Python 和 RAG 校验，不一致会全部 401。

## 四、内存不够时

每个服务都写了 `deploy.resources.limits`，避免单个容器把 Docker VM 吃满：

| 服务 | 上限 |
| --- | --- |
| java-backend | 768 MB |
| ai-backend | 512 MB |
| rag-backend | 768 MB |
| mysql | innodb buffer 限制 128 MB |
| redis | maxmemory 256 MB |

如果你的 Docker VM 只有 4 GB，不要同时开 TEI（Rerank），它单独要 2.1 GB。
需要精排的话，先把 Docker 内存调到 6 GB 以上：

```
# %USERPROFILE%\.wslconfig
[wsl2]
memory=6GB
```

改完要重启 WSL：`wsl --shutdown`，然后重新打开 Docker Desktop。

## 五、验证

```bash
# 三个后端自身健康
curl http://localhost:5000/health
curl http://localhost:8002/health
curl http://localhost:8081/doc.html      # 返回 Swagger 页面

# 容器状态
docker compose -f deploy/docker/docker-compose.full.yml ps

# 数据库初始化是否成功
docker exec zhaomu-mysql mysql -uroot -p -e "SHOW DATABASES;"
# 应能看到 ai_companion 和 rag_knowledge
```

## 六、常见问题

**MySQL 初始化脚本没执行**

只有数据卷为空时才会执行。如果你之前启动过一次又改错了 SQL，
要先清掉卷再重来：

```bash
docker compose -f deploy/docker/docker-compose.full.yml down -v
docker compose -f deploy/docker/docker-compose.full.yml up -d --build
```

注意这会删掉已产生的数据。

**端口被占用**

`docker compose up` 报端口冲突时，看具体是哪个端口。
零依赖档把 MySQL/Redis 映射到了 13306/16379 就是为了避开常见冲突，
但 8081/5000/8002 仍可能和你本机正在跑的服务撞车。

**改了 SQL 之后表结构没变化**

初始化脚本只在第一次跑。已有数据的库需要手动迁移：

```bash
docker exec -i zhaomu-mysql mysql -uroot -p < backend-java/src/main/resources/migration.sql
```
