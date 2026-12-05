# AI 伴侣 · Python AI 服务（端口 5000）
# 构建上下文 = backend/；.env 由 .dockerignore 排除，只在运行时注入。
FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    TZ=Asia/Shanghai

WORKDIR /app

# 国内构建加速：apt 换阿里云源（debian trixie/bookworm 通用），pip 换阿里云源。
# 这两个 ARG 可在构建时覆盖，例如 --build-arg APT_MIRROR=mirrors.tuna.tsinghua.edu.cn
ARG APT_MIRROR=mirrors.aliyun.com
ARG PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple/

RUN set -eux; \
    if [ -f /etc/apt/sources.list.d/debian.sources ]; then \
        sed -i "s|deb.debian.org|${APT_MIRROR}|g; s|security.debian.org|${APT_MIRROR}|g" /etc/apt/sources.list.d/debian.sources; \
    fi; \
    if [ -f /etc/apt/sources.list ]; then \
        sed -i "s|deb.debian.org|${APT_MIRROR}|g; s|security.debian.org|${APT_MIRROR}|g" /etc/apt/sources.list; \
    fi

# curl 用于 healthcheck；tini 做 PID 1 转发信号，保证 docker stop 能优雅退出
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl tini \
    && rm -rf /var/lib/apt/lists/*

# 先装依赖再拷源码：改代码不会让 pip 层失效
COPY requirements.txt ./
RUN pip install --no-cache-dir -i "$PIP_INDEX_URL" -r requirements.txt

# 只拷运行必需的文件（其余由 .dockerignore 排除）
COPY app ./app
COPY main.py ./

# 运行时数据目录（compose 里挂卷覆盖）
RUN mkdir -p /app/data /app/chroma_db

EXPOSE 5000

# 容器内探活；/health 不依赖外部服务即可返回 200
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s --retries=3 \
    CMD curl -fsS http://127.0.0.1:5000/health || exit 1

ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "5000"]
