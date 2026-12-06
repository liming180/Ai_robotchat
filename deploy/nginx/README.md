# nginx 前端托管

用一份自带的 nginx 同时托管两个前端：

| 地址 | 内容 | 源目录 |
| --- | --- | --- |
| http://localhost:3000 | 主应用（朝暮） | `frontend/dist` |
| http://localhost:3001 | RAG 知识库管理台 | `RAG-Knowledge-System/frontend/dist` |

端口与开发期的 vite 一致，生产、开发访问的地址完全相同。

## 一、准备

### 1. 下载 nginx（仅首次，约 2 MB）

`nginx.exe` 是二进制，不入库。在 `deploy/nginx/` 目录下执行：

```powershell
# 1. 下载
Invoke-WebRequest -Uri https://nginx.org/download/nginx-1.27.4.zip -OutFile nginx.zip

# 2. 解压，只取 exe 和 conf 辅助文件
Expand-Archive nginx.zip -DestinationPath .\_tmp -Force
Copy-Item .\_tmp\nginx-1.27.4\nginx.exe .
Copy-Item .\_tmp\nginx-1.27.4\conf\*.`* conf\ -Force   # mime.types 等
Remove-Item .\_tmp, nginx.zip -Recurse -Force
```

确认目录结构：

```
deploy/nginx/
├── nginx.exe          ← 下载得到，不入库
├── start-nginx.bat    ← 一键启动脚本
├── conf/
│   ├── nginx.conf     ← 路由与反代配置（入库）
│   ├── mime.types     ← 从压缩包复制（入库）
│   └── *-service-token.conf  ← 自动生成，不入库（含密钥）
├── logs/              ← 运行时产生，不入库
└── temp/              ← 运行时产生，不入库
```

### 2. 构建两个前端

nginx 只负责托管，不会替你打包。没有 `dist` 就会 404。

```bash
cd frontend
npm install && npm run build

cd ../RAG-Knowledge-System/frontend
npm install && npm run build
```

### 3. 启动三个后端

| 服务 | 端口 |
| --- | --- |
| Java 业务服务 | 8081 |
| Python AI 服务 | 5000 |
| RAG 知识库服务 | 8002 |

## 二、启动

```bat
cd deploy\nginx
start-nginx.bat
```

脚本会自动完成：

1. 检查两个 `dist` 是否存在，缺失时给出构建命令提示
2. 从 `backend/.env`、`RAG-Knowledge-System/backend/.env` 读取 `SERVICE_TOKEN`，生成 `conf/ai-service-token.conf`、`conf/rag-service-token.conf`
3. 停掉已在运行的旧实例
4. 检查 3000 / 3001 端口是否被占用
5. `nginx -t` 校验配置
6. 启动并回报两个端口的状态

### 其它命令

```bat
start-nginx.bat stop      :: 停止
start-nginx.bat reload    :: 改完 nginx.conf 后重载，不断连接
start-nginx.bat status    :: 只看端口是否在听
```

## 三、反向代理

前端打包产物里只有相对路径，真实后端地址只在这个 nginx 里出现一次：

| 前缀 | 转发到 | 说明 |
| --- | --- | --- |
| `/java-api/` | `127.0.0.1:8081` | 认证、伴侣、会话、笔记、上传 |
| `/ai-api/` | `127.0.0.1:5000` | 流式聊天（SSE，已关缓冲） |
| `/uploads/` | `127.0.0.1:8081` | 用户上传的图片 |
| `/rag-api/` | `127.0.0.1:8002` | 知识库接口（仅 3001 启用） |

换机器、换 IP、上公网都不需要重新打包前端，只改这一处即可。

## 四、常见问题

**端口 3000/3001 起不来**

```bat
netstat -ano | findstr :3000
```

如果不是 nginx 占着，先 `start-nginx.bat stop`，或结束占用进程。

**页面 500 / 502**

后端没起。逐个确认 8081、5000、8002 是否在监听。`/ai-api/` 返回 502 说明 5000 没跑。

**页面能开但接口 404**

`dist` 是旧的，或者 nginx.conf 改了没 `reload`。

**改了 `.env` 的 SERVICE_TOKEN 后流式接口 401**

重新执行 `start-nginx.bat`（会重新生成 `*-service-token.conf`），不要只 `reload`。

**注意：Windows 上必须用 `daemon off`**

nginx 在 Windows 上以 `daemon on`（默认）启动时，父进程退出会把 worker 一并带走，表现为「端口短暂 LISTENING 后消失、error.log 无报错」。`start-nginx.bat` 已固定使用 `-g "daemon off;"` 并把进程放到独立窗口，请勿去掉这个参数。
