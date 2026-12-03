#!/usr/bin/env bash
# 每日备份：SQLite 热备份 + 媒体目录 + JWT 密钥，保留最近 14 份
# crontab（root）：0 3 * * * /opt/tomato/deploy/backup.sh >> /var/log/tomato-backup.log 2>&1
set -euo pipefail
umask 077

DIR="${TOMATO_BACKUP_DIR:-/opt/tomato/backups}"
DATA="${TOMATO_DATA_DIR:-/opt/tomato/backend/data}"
DB="$DATA/tomato.db"
UPLOADS="$DATA/uploads"
SECRET="$DATA/secret.key"
KEEP=14

# 审计 M13：以前 /opt/tomato/backups 与日志目录都没创建，cron 首跑就失败且无提示
install -d -m 700 "$DIR"

# 审计 M14：备份期间有人上传会让 tar 非 0 退出（set -e 留下半截包）；用 flock 串行，失败重试一次
exec 9>"$DIR/.backup.lock"
if ! flock -n 9; then
  echo "$(date '+%F %T') 上一次备份还在跑，跳过"
  exit 0
fi

TS=$(date +%F_%H%M)

sqlite3 "$DB" ".backup '$DIR/db_$TS.sqlite'"

if [ -d "$UPLOADS" ]; then
  tar -czf "$DIR/uploads_$TS.tar.gz" -C "$(dirname "$UPLOADS")" "$(basename "$UPLOADS")" \
    || tar -czf "$DIR/uploads_$TS.tar.gz" -C "$(dirname "$UPLOADS")" "$(basename "$UPLOADS")"
fi

# 审计 H15：漏了 secret.key，恢复到新机后全部登录态与媒体 token 立即失效
if [ -f "$SECRET" ]; then
  cp -p "$SECRET" "$DIR/secret_$TS.key"
  chmod 600 "$DIR/secret_$TS.key"
fi

ls -1t "$DIR"/db_*.sqlite 2>/dev/null | tail -n +$((KEEP + 1)) | xargs -r rm -f
ls -1t "$DIR"/uploads_*.tar.gz 2>/dev/null | tail -n +$((KEEP + 1)) | xargs -r rm -f
ls -1t "$DIR"/secret_*.key 2>/dev/null | tail -n +$((KEEP + 1)) | xargs -r rm -f
echo "$(date '+%F %T') backup ok: db_$TS.sqlite + uploads + secret.key"
