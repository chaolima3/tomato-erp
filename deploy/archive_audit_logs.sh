#!/usr/bin/env bash
# 审计日志归档（手动执行，不进 cron）
#
# 审计 2026-11-29 P3-5：审计日志**故意不自动清理**——任何低权账号都能用大量
# 无害写把早期证据挤出窗口，等于给越权者提供擦除手段（见 backend/app/audit.py）。
# 但"只增不减"也意味着表会一直变大，所以提供一条**手动**归档路径：
#
#   1) 默认只导出 CSV（把证据落到磁盘上，安全可查）
#   2) 想真正从库里删，必须显式加 --prune-days N，并要求 --yes 二次确认
#
# 用法：
#   deploy/archive_audit_logs.sh                          # 导出 180 天前的记录，不删库
#   deploy/archive_audit_logs.sh --prune-days 365 --yes  # 导出并从库里删除
#
# 环境变量：
#   TOMATO_DB_PATH       数据库路径（默认 backend/data/tomato.db）
#   TOMATO_ARCHIVE_DIR   归档输出目录（默认 backend/data/audit_archive）
#
# 只依赖 Python 标准库（sqlite3 模块），不要求系统装 sqlite3 命令行。
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DB="${TOMATO_DB_PATH:-$DIR/backend/data/tomato.db}"
OUT_DIR="${TOMATO_ARCHIVE_DIR:-$DIR/backend/data/audit_archive}"
PY="${TOMATO_PYTHON:-python3}"

PRUNE_DAYS=""
ASSUME_YES=0
while [ $# -gt 0 ]; do
  case "$1" in
    --prune-days) PRUNE_DAYS="${2:-}"; shift 2 ;;
    --prune-days=*) PRUNE_DAYS="${1#*=}"; shift ;;
    --yes|-y) ASSUME_YES=1; shift ;;
    --help|-h)
      sed -n '2,22p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
      exit 0 ;;
    *) echo "未知参数：$1" >&2; exit 2 ;;
  esac
done

if [ ! -f "$DB" ]; then
  echo "找不到数据库：$DB" >&2
  exit 1
fi
if ! command -v "$PY" >/dev/null 2>&1; then
  echo "找不到 $PY，请用 TOMATO_PYTHON 指定解释器" >&2
  exit 1
fi

mkdir -p "$OUT_DIR"
chmod 700 "$OUT_DIR"

export TOMATO_AUDIT_DB="$DB"
export TOMATO_AUDIT_OUT="$OUT_DIR"
export TOMATO_AUDIT_PRUNE_DAYS="$PRUNE_DAYS"
export TOMATO_AUDIT_ASSUME_YES="$ASSUME_YES"

"$PY" - <<'PYCODE'
import csv
import datetime
import os
import sqlite3
import sys

db_path = os.environ['TOMATO_AUDIT_DB']
out_dir = os.environ['TOMATO_AUDIT_OUT']
prune_raw = (os.environ.get('TOMATO_AUDIT_PRUNE_DAYS') or '').strip()
assume_yes = os.environ.get('TOMATO_AUDIT_ASSUME_YES') == '1'

COLS = ['id', 'farm_id', 'user_id', 'username', 'action', 'resource', 'resource_id',
        'status', 'detail', 'ip', 'scope', 'created_at']


def csv_safe(v):
    # 审计 2026-12-02 P3-38：username/detail 等字段用户可控，以 = + - @ 开头的
    # 单元格会被 Excel/LibreOffice 当公式执行（DDE 下载、数据外带钓鱼）。
    # 前置单引号使其按纯文本显示。
    s = str(v) if v is not None else ''
    return "'" + s if s[:1] in ('=', '+', '-', '@', '\t', '\r') else s


def cutoff(days):
    return (datetime.datetime.now() - datetime.timedelta(days=days)).isoformat(timespec='seconds')


conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
try:
    if not prune_raw:
        cut = cutoff(180)
        rows = conn.execute(
            'SELECT * FROM audit_logs WHERE created_at < ? ORDER BY rowid', (cut,)).fetchall()
        name = 'audit_logs_before_%s.csv' % datetime.datetime.now().strftime('%Y-%m-%d_%H%M')
        path = os.path.join(out_dir, name)
        with open(path, 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f)
            w.writerow(COLS)
            for r in rows:
                w.writerow([csv_safe(r[c]) for c in COLS])
        os.chmod(path, 0o600)
        print('已导出 %d 行到：%s' % (len(rows), path))
        print('（未从库里删除。需要删除请加 --prune-days <天数> --yes）')
        sys.exit(0)

    days = int(prune_raw)
    cut = cutoff(days)
    rows = conn.execute(
        'SELECT * FROM audit_logs WHERE created_at < ? ORDER BY rowid', (cut,)).fetchall()
    if not assume_yes:
        print('将把 %d 条早于 %s 的审计记录从库里删除（先归档成 CSV）。' % (len(rows), cut))
        print('这会永久销毁证据。确认请加 --yes 重新执行。')
        sys.exit(1)

    name = 'audit_logs_pruned_%s.csv' % datetime.datetime.now().strftime('%Y-%m-%d_%H%M')
    path = os.path.join(out_dir, name)
    with open(path, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.writer(f)
        w.writerow(COLS)
        for r in rows:
            w.writerow([csv_safe(r[c]) for c in COLS])
    os.chmod(path, 0o600)

    conn.execute('DELETE FROM audit_logs WHERE created_at < ?', (cut,))
    conn.commit()
    conn.execute('VACUUM')
    print('已归档并删除 %d 条记录。' % len(rows))
    print('归档文件：%s' % path)
finally:
    conn.close()
PYCODE
