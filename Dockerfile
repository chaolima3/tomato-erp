# ---------- 基础镜像 ----------
# 审计 2026-11-29 P3-7：镜像 tag 会随上游滚动，同一份 Dockerfile 今天和下个月
# 构建出来的镜像不是一回事，出问题无法复现。这里把镜像做成构建参数，
# 生产环境在 .env 里锁到 digest 即可，不用改本文件：
#
#   NODE_IMAGE=node:20-alpine@sha256:<digest>
#   PYTHON_IMAGE=python:3.12-slim@sha256:<digest>
#   CADDY_IMAGE=caddy:2-alpine@sha256:<digest>
#
# 取 digest：docker pull <image> && docker image inspect --format='{{index .RepoDigests 0}}' <image>
ARG NODE_IMAGE=node:20-alpine
ARG PYTHON_IMAGE=python:3.12-slim

# ---------- 阶段1：构建前端 ----------
FROM ${NODE_IMAGE} AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# ---------- 阶段2：运行时 ----------
FROM ${PYTHON_IMAGE}
# TZ 必须设置：茬期日期/积温统计都按本地日期计算
ENV TZ=Asia/Shanghai \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1
RUN apt-get update && apt-get install -y --no-install-recommends tzdata sqlite3 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY backend/requirements.txt backend/requirements.lock /app/backend/
# 生产依赖使用带传递依赖与哈希的锁文件，构建可复现且校验下载完整性
RUN pip install --require-hashes -r /app/backend/requirements.lock
COPY backend/ /app/backend/
# 前端构建产物 → config.STATIC_DIR 默认路径（backend 的上一级 /frontend/dist）
COPY --from=frontend /build/dist /app/frontend/dist
# 演示库模板：首次启动若数据卷为空，自动装载到 /app/backend/data/tomato.db
COPY demo/ /app/demo/

# 非 root 运行：应用进程不应持有容器内 root 权限
RUN useradd --system --create-home --uid 10001 app \
    && mkdir -p /app/backend/data \
    && chown -R app:app /app
USER app

WORKDIR /app/backend
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=3)" || exit 1
# 容器内监听 0.0.0.0 供 Caddy 访问；对外暴露由 compose 的端口绑定控制。
# --proxy-headers + FORWARDED_ALLOW_IPS：反代后仍能拿到真实客户端 IP（限流与审计依赖它）。
# 只信任 compose 自建 tomato-net 的固定网段，不再覆盖整个 172.16.0.0/12，
# 避免同宿主机其他容器伪造 X-Forwarded-For 绕过登录限速。
ENV FORWARDED_ALLOW_IPS=172.30.0.0/24
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", \
     "--proxy-headers", "--no-access-log"]
