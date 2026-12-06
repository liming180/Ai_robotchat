# AI 伴侣 · Java 业务服务（端口 8081）
# 构建上下文 = backend-java/
#
# 多阶段构建：
#   1. builder  用 Maven 打包 fat jar
#   2. runtime  只带 JRE 和 jar，镜像小、无构建工具
#
# 构建：
#   docker build -t ai-robotchat/java-backend:local .
# 或由 deploy/docker/docker-compose.yml 统一编排。

# ---------- 阶段 1：构建 ----------
FROM maven:3.9-eclipse-temurin-17 AS builder

WORKDIR /build

# 国内构建加速：Maven 中央仓库走阿里云镜像。
# 可在构建时覆盖，例如 --build-arg MAVEN_MIRROR=https://repo.maven.apache.org/maven2
ARG MAVEN_MIRROR=https://maven.aliyun.com/repository/public

RUN mkdir -p /root/.m2 && \
    printf '%s\n' \
      '<settings>' \
      '  <mirrors>' \
      '    <mirror>' \
      '      <id>mirror</id>' \
      "      <url>${MAVEN_MIRROR}</url>" \
      '      <mirrorOf>central</mirrorOf>' \
      '    </mirror>' \
      '  </mirrors>' \
      '</settings>' \
      > /root/.m2/settings.xml

# 先只拷 pom，拉依赖单独成层：改源码不会让这一层失效
COPY pom.xml .
RUN mvn -B -q dependency:go-offline

# 再拷源码打包。测试在 CI / 本机跑，镜像构建跳过以加快速度
COPY src ./src
RUN mvn -B -q clean package -DskipTests

# ---------- 阶段 2：运行 ----------
FROM eclipse-temurin:17-jre-jammy

ENV TZ=Asia/Shanghai
ENV JAVA_OPTS="-XX:MaxRAMPercentage=75 -Djava.security.egd=file:/dev/./urandom"

WORKDIR /app

# curl 用于 healthcheck；tini 做 PID 1 转发信号，保证 docker stop 能优雅退出
ARG APT_MIRROR=mirrors.aliyun.com

RUN set -eux; \
    if [ -f /etc/apt/sources.list ]; then \
        sed -i "s|archive.ubuntu.com|${APT_MIRROR}|g; s|security.ubuntu.com|${APT_MIRROR}|g" /etc/apt/sources.list; \
    fi; \
    apt-get update; \
    apt-get install -y --no-install-recommends curl tini; \
    rm -rf /var/lib/apt/lists/*

# Spring Boot repackage 会同时留下 xxx.jar 和 xxx.jar.original，
# 用 *.jar 通配会匹配到两个文件导致 COPY 失败。
# 这里显式排除 .original，并把唯一结果重命名为 app.jar。
COPY --from=builder /build/target /tmp/target
RUN JAR=$(find /tmp/target -maxdepth 1 -name '*.jar' ! -name '*.jar.original' -type f) && \
    test -n "$JAR" && \
    cp "$JAR" /app/app.jar && \
    test -s /app/app.jar && \
    rm -rf /tmp/target

# 上传目录。相对路径 ./uploads 按 WORKDIR 解析成 /app/uploads，
# compose 里挂卷覆盖以持久化用户上传的图片。
RUN mkdir -p /app/uploads

EXPOSE 8081

# 容器内探活。项目没有 actuator，用 Swagger UI 静态资源探测进程存活；
# 返回 200 说明 Spring 上下文已就绪、DispatcherServlet 在服务。
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
    CMD curl -fsS http://127.0.0.1:8081/doc.html > /dev/null || exit 1

ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["sh", "-c", "exec java $JAVA_OPTS -jar /app/app.jar"]
