# 番茄拱棚种植管理系统 —— 公网部署

两种方式任选：
- **方案 A：Docker 一键部署（推荐）** —— 服务器只需装 Docker，构建、运行、升级都是一条命令
- **方案 B：裸机部署（Caddy + systemd）** —— 见文末

架构：Caddy 负责 HTTPS，FastAPI 单进程同时提供 API 与前端静态页（frontend/dist）。

---

## 方案 A：Docker 部署

前提：Ubuntu VPS + 域名已解析（国内服务器需备案）；镜像构建在服务器上自动完成（多阶段：node 构建前端 → python 运行时），本机无需装 Node。

```bash
# 1. 装 Docker
curl -fsSL https://get.docker.com | sh

# 2. 上传代码到 /opt/tomato（含 Dockerfile / docker-compose.yml）
# 本地凭据（.env）不随代码上服务器
rsync -av --exclude node_modules --exclude backend/data --exclude .git \
      --exclude .env \
      ./ user@server:/opt/tomato/

# 3. 配置
cd /opt/tomato
cp .env.example .env
vim .env            # 改 TOMATO_JWT_SECRET（openssl rand -hex 32）和 DOMAIN

# 4. 启动（首次自动构建镜像，含前端构建）
docker compose up -d --build

# 5. 创建管理员账号（交互输入密码，避免进入 shell 历史）
docker compose exec -it tomato python create_admin.py admin
# 本机验证：curl http://127.0.0.1:8000/api/health

# 6. 上 HTTPS（有域名时；Caddy 自动申请/续期证书）
docker compose -f docker-compose.yml -f docker-compose.caddy.yml up -d
# 之后访问 https://你的域名
```

> **端口说明**：基础 compose 只把 8000 绑到宿主 `127.0.0.1`，叠加 Caddy 覆盖层后完全不再发布 8000。
> 公网只开放 80/443，避免绕过 TLS 直连明文后端。若确实需要从其他机器直连 8000（不推荐、无 TLS），
> 把 `docker-compose.yml` 的绑定改成具体内网 IP，不要写 `0.0.0.0`。
>
> **容器权限**：镜像以非 root 用户（uid 10001）运行；`./data` 目录需可写，首次启动后如遇权限错误执行
> `sudo chown -R 10001:10001 ./data`。

**数据持久化**：`/opt/tomato/data/`（tomato.db + uploads/ + JWT 密钥）挂载到容器 `/app/backend/data`，升级/重建容器数据不丢。迁移服务器时整个 `data/` 目录拷走。

**Docker 下备份**（替换第 6 步的裸机备份，cron 同样每天一次）：
```bash
# 先建好容器内与宿主机上的备份目录；备份目录 0700、文件 0600
docker compose exec -T tomato sh -c 'mkdir -p /app/backend/data/backup && chmod 700 /app/backend/data/backup'
install -d -m 700 /opt/tomato/backups

# 审计 2026-11-30 L1：cron 行带 root 用户字段，只在 /etc/cron.d/* 与 /etc/crontab 中合法；
# 写进 crontab -e 会被当成命令执行，备份静默失效。这里安装为独立文件并保留最近 14 份。
sudo tee /etc/cron.d/tomato-backup > /dev/null <<'CRON'
0 3 * * * root cd /opt/tomato && umask 077 && docker compose exec -T tomato sqlite3 /app/backend/data/tomato.db ".backup '/app/backend/data/backup/db.sqlite'" && install -m 600 data/backup/db.sqlite /opt/tomato/backups/db_$(date +\%F).sqlite && tar -czf /opt/tomato/backups/uploads_$(date +\%F).tar.gz -C data uploads && chmod 600 /opt/tomato/backups/uploads_$(date +\%F).tar.gz && install -m 600 data/secret.key /opt/tomato/backups/secret_$(date +\%F).key && ls -1t /opt/tomato/backups/db_*.sqlite | tail -n +15 | xargs -r rm -f && ls -1t /opt/tomato/backups/uploads_*.tar.gz | tail -n +15 | xargs -r rm -f && ls -1t /opt/tomato/backups/secret_*.key | tail -n +15 | xargs -r rm -f
CRON
sudo chmod 644 /etc/cron.d/tomato-backup
```

> **验证备份真的生成了**（务必做一次）：
> ```bash
> ls -lh /opt/tomato/backups/ | tail -5
> sqlite3 /opt/tomato/backups/db_$(date +%F).sqlite 'select count(*) from users;'
> ```
> 恢复：停服务 → 把 `db_*.sqlite` 放回 `data/tomato.db`、`uploads_*.tar.gz` 解压到 `data/`、
> `secret_*.key` 放回 `data/secret.key` → 启动。**漏了 secret.key 会让所有登录态失效。**

**常用命令**：
```bash
docker compose logs -f tomato        # 看日志
docker compose up -d --build         # 更新代码后重建
docker compose down                  # 停止（数据在 ./data，不受影响）
```

**注意**：
- 时区已在镜像内固定为 Asia/Shanghai（茬期/积温按本地日期计算）
- 限速器为进程内存实现，`--workers` 保持单进程即可支撑农场场景
- 镜像首次构建需在服务器联网拉取 node/python 基础镜像（约 1~2 分钟）

---

## 方案 B：裸机部署（Caddy + systemd）

## 1. 上传代码
```bash
# 本地构建前端（或直接把 dist 一起上传）
cd frontend && npm ci && npm run build
# 上传项目到服务器 /opt/tomato
rsync -av --exclude node_modules --exclude backend/data --exclude .git \
      --exclude .env \
      ./ user@server:/opt/tomato/
```

## 2. 服务器环境
```bash
sudo apt update && sudo apt install -y python3-venv python3-pip sqlite3
# 时区必须与业务一致：茬期天数、积温统计、菜价「当日」缓存都按本地日期算
# （tomato.service 里已设 TZ=Asia/Shanghai，这里同步系统时区，方便看日志）
sudo timedatectl set-timezone Asia/Shanghai
cd /opt/tomato/backend
python3 -m venv .venv
.venv/bin/pip install --require-hashes -r requirements.lock
```

## 3. systemd 服务
```bash
# 首次部署先创建专用无登录账号并预置目录权限
sudo groupadd --system tomato
sudo useradd --system --gid tomato --home-dir /opt/tomato --shell /usr/sbin/nologin tomato
sudo install -d -m 750 -o tomato -g tomato /opt/tomato/backend/data
sudo install -d -m 750 /etc/tomato
sudo install -m 600 /dev/null /etc/tomato/tomato.env
# 写入 TOMATO_JWT_SECRET=<openssl rand -hex 32> 后再启动
sudo chmod 600 /etc/tomato/tomato.env

sudo cp /opt/tomato/deploy/tomato.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now tomato
sudo systemctl status tomato
```

## 4. 首次初始化（专用账号就绪后执行）
```bash
# 创建管理员账号（服务器本地执行，避免首账号被公网抢注）。
# 审计 2026-11-30 L2：以前本步骤排在 systemd 之前——data 目录尚不存在，
# 生成的 tomato.db / secret.key 属主是执行命令的登录用户，install -d 不递归
# chown，之后 tomato 用户无写权限 → 启动失败。现在以 tomato 用户执行。
cd /opt/tomato/backend
sudo -u tomato .venv/bin/python create_admin.py admin
```

## 5. Caddy（自动 HTTPS）
```bash
sudo apt install -y debian-keyring debian-archive-keyring apt-transport-https curl
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/gpg.key' | sudo gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
curl -1sLf 'https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt' | sudo tee /etc/apt/sources.list.d/caddy-stable.list
sudo apt update && sudo apt install caddy
sudo cp /opt/tomato/deploy/Caddyfile /etc/caddy/Caddyfile   # 改成你的域名
sudo systemctl reload caddy
```

## 6. 每日备份（cron）
```bash
sudo chmod +x /opt/tomato/deploy/backup.sh
crontab -e
# 每天凌晨 3 点备份，保留 14 份
0 3 * * * /opt/tomato/deploy/backup.sh >> /var/log/tomato-backup.log 2>&1
```

## 安全加固清单（公网必做）
- ✅ JWT 密钥固定为强随机值（弱密钥启动时会打印告警）
- ✅ 首账号引导默认关闭（TOMATO_BOOTSTRAP_OPEN=0），用 create_admin.py 建号
- ✅ 登录限速（10 分钟 5 次）+ bcrypt 密码哈希 + 账号删除后 token 立即失效
- ✅ /docs 接口文档生产环境默认关闭（TOMATO_DEBUG=1 才开启）
- ✅ 安全响应头（nosniff / DENY frame / no-referrer）+ 媒体访问需 token
- ✅ uvicorn 加 --no-access-log，避免媒体链接中的 token 进入日志
- 建议补充：Caddy 层对 /api/auth/* 再加 IP 级限速；系统自动更新；SSH 密钥登录

## 环境变量（tomato.service 中配置）
| 变量 | 说明 |
|---|---|
| TOMATO_JWT_SECRET | JWT 签名密钥，务必设置固定随机值（多进程/重启不掉线） |
| TOMATO_BOOTSTRAP_OPEN | 置 1 允许匿名注册首个管理员（默认 0，生产保持关闭） |
| TOMATO_DEBUG | 置 1 开放 /docs（默认关闭） |
| TOMATO_CORS_ORIGINS | 同源部署留空（不注册 CORS）；仅分域部署时显式配置 |
| TOMATO_STATIC_DIR | 前端 dist 目录（默认 ../frontend/dist） |

## 注意
- 浏览器定位功能要求 HTTPS（Caddy 已自动满足）
- 数据都在 /opt/tomato/backend/data/（tomato.db + uploads/），迁移服务器时整目录拷走
- 升级：本地重新 npm run build → rsync → sudo systemctl restart tomato
