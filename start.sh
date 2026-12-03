#!/usr/bin/env bash
# 番茄拱棚种植管理系统 —— Linux / macOS 一键启动（开发或单机运行）
# 用法：./start.sh           启动（缺什么装什么，只监听 127.0.0.1）
#       ./start.sh --rebuild  强制重建前端
#       ./start.sh --lan      监听 0.0.0.0，供同网段手机访问（明文 HTTP，慎用）
set -euo pipefail

cd "$(dirname "$0")"

PORT="${TOMATO_PORT:-8000}"
REBUILD=0
LAN=0
for arg in "$@"; do
  case "$arg" in
    --rebuild) REBUILD=1 ;;
    --lan) LAN=1 ;;
  esac
done

echo "============================================"
echo "  番茄拱棚种植管理系统（FastAPI + Vue3）"
echo "============================================"

PY="${PYTHON:-python3}"
if ! command -v "$PY" >/dev/null 2>&1; then
  echo "[错误] 未找到 $PY，请安装 Python 3.10+ 后重试。"
  exit 1
fi

# 始终优先使用项目专用 venv，避免污染系统 Python（PEP 668 / 全局包）。
VENV_DIR="backend/.venv"
if [ ! -x "$VENV_DIR/bin/python" ]; then
  echo "[1/3] 创建项目虚拟环境 backend/.venv..."
  if ! "$PY" -m venv "$VENV_DIR"; then
    echo "[错误] 创建虚拟环境失败。请安装 python3-venv 后重试。"
    exit 1
  fi
fi
PY="$(cd backend && pwd)/.venv/bin/python"

if "$PY" -c "import fastapi, uvicorn, jwt, bcrypt" >/dev/null 2>&1; then
  echo "[1/3] 后端依赖已就绪"
else
  echo "[1/3] 安装后端依赖到 backend/.venv..."
  "$PY" -m pip install -r backend/requirements.txt
fi

if [[ $REBUILD -eq 1 || ! -f frontend/dist/index.html ]]; then
  if ! command -v npm >/dev/null 2>&1; then
    echo "[错误] 缺少 frontend/dist，且未找到 npm，无法构建前端。"
    exit 1
  fi
  echo "[2/3] 构建前端..."
  cd frontend
  [[ -d node_modules ]] || npm install
  npm run build
  cd ..
else
  echo "[2/3] 前端构建产物已存在"
fi

if "$PY" -c "import socket,sys; s=socket.socket(); s.settimeout(0.5); sys.exit(0 if s.connect_ex(('127.0.0.1',$PORT))==0 else 1)"; then
  echo
  echo "[错误] 端口 $PORT 已被占用，可能是上一次启动的服务还在运行。"
  echo "      查看占用进程：ss -lptn 'sport = :$PORT'"
  exit 1
fi

echo "[3/3] 启动服务：http://127.0.0.1:$PORT"
echo "    按 Ctrl+C 停止服务"
echo "    手机/局域网访问：./start.sh --lan（监听 0.0.0.0，仅内网使用）"
echo "============================================"

cd backend
# 默认只绑回环地址；明文 HTTP 监听 0.0.0.0 会把管理接口暴露给同网段所有人
if [[ "${LAN:-0}" == "1" ]]; then
  echo "[警告] 正在监听 0.0.0.0：同网段设备可访问，请勿在公共 WiFi 使用"
  exec "$PY" -m uvicorn app.main:app --host 0.0.0.0 --port "$PORT" --no-access-log
else
  exec "$PY" -m uvicorn app.main:app --host 127.0.0.1 --port "$PORT" --no-access-log
fi
