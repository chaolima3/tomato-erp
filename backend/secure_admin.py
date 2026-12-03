# -*- coding: utf-8 -*-
"""安全收口：创建新管理员、接管农场、禁用 demo、清理测试账号、脱敏审计日志。

用法：
  cd backend
  python secure_admin.py --username farmadmin --purge-tests
  # 交互输入新密码（不再支持 --password，避免进入 shell 历史/进程列表）

注意：会修改 backend/data/tomato.db。执行前建议先备份数据目录。
"""
import argparse
import datetime
import getpass
import os
import re
import secrets
import sys
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app import db, security  # noqa: E402

WEAK = {'12345678', '123456789', 'password', 'password123', 'demo123', 'admin123',
        'qwerty123', '11111111', 'tomato123'}
TEST_PATTERNS = [
    re.compile(r'^viewer\d+$'),
    re.compile(r'^env-editor-\d+$'),
    re.compile(r'^env-viewer-\d+$'),
    re.compile(r'^worker\d+$'),
    re.compile(r'^fieldtest_\d+$'),
]
# 保留账号但禁用登录/农场权限（保留 created_by 历史），例如疑似测试 owner
DISABLE_NAMES = {'farmer2'}
SENSITIVE = re.compile(
    r'("(?:password|old_password|new_password|refresh_token|access_token|media_token|token)"\s*:\s*")[^"]*(")',
    re.I,
)


def redact_audit(conn):
    n = 0
    for row in conn.execute('SELECT id, detail FROM audit_logs').fetchall():
        new = SENSITIVE.sub(r'\1***\2', row['detail'] or '')
        if new != (row['detail'] or ''):
            conn.execute('UPDATE audit_logs SET detail=? WHERE id=?', (new, row['id']))
            n += 1
    return n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--username', default='farmadmin', help='新管理员用户名')
    ap.add_argument('--purge-tests', action='store_true', help='删除已知测试账号（非农场 owner）')
    ap.add_argument('--promote-existing', action='store_true',
                    help='允许把已存在的普通账号提升为站点管理员（默认拒绝，防止误提权）')
    ap.add_argument('--no-redact', action='store_true', help='不脱敏历史审计日志')
    args = ap.parse_args()

    username = args.username.strip()
    if len(username) < 2:
        raise SystemExit('用户名至少 2 个字符')
    password = getpass.getpass('新管理员密码（至少 8 位）: ')
    confirm = getpass.getpass('再次输入新管理员密码: ')
    if password != confirm:
        raise SystemExit('两次输入的密码不一致')
    if len(password) < 8:
        raise SystemExit('密码至少 8 位')
    if password.lower() in WEAK or password.lower() == username.lower():
        raise SystemExit('密码过弱，请换一个')

    db.init_db()
    conn = db.get_conn()
    try:
        now = datetime.datetime.now().isoformat(timespec='seconds')
        row = conn.execute('SELECT id, role FROM users WHERE lower(username)=lower(?)', (username,)).fetchone()
        if row and row['role'] != 'admin' and not args.promote_existing:
            # 以前这里静默把普通成员提升为站点管理员，并接管全部农场
            raise SystemExit('账号 %s 已存在且不是管理员。确认要提升请加 --promote-existing'
                             % username)
        if row:
            uid = row['id']
            conn.execute('UPDATE users SET password_hash=?, role=?, token_version=COALESCE(token_version,0)+1 '
                         'WHERE id=?', (security.hash_password(password), 'admin', uid))
        else:
            uid = uuid.uuid4().hex
            conn.execute('INSERT INTO users(id,username,password_hash,created_at,role,token_version) '
                         'VALUES(?,?,?,?,?,0)',
                         (uid, username, security.hash_password(password), now, 'admin'))

        # 新管理员接管全部农场（站点管理员本来也能跨农场，但需要出现在农场切换器里）
        farms = conn.execute('SELECT id, name FROM farms').fetchall()
        for f in farms:
            conn.execute('INSERT INTO farm_members(user_id,farm_id,role) VALUES(?,?,?) '
                         'ON CONFLICT(user_id,farm_id) DO UPDATE SET role=excluded.role',
                         (uid, f['id'], 'owner'))

        # 禁用 demo：随机密码 + 降为普通成员 + 移出所有农场 + 旧 token 失效
        demo = conn.execute("SELECT id FROM users WHERE lower(username)='demo'").fetchone()
        if demo:
            conn.execute('UPDATE users SET password_hash=?, role=?, token_version=COALESCE(token_version,0)+1 '
                         'WHERE id=?', (security.hash_password(secrets.token_urlsafe(32)), 'worker', demo['id']))
            conn.execute('DELETE FROM farm_members WHERE user_id=?', (demo['id'],))

        purged, skipped, disabled = [], [], []
        if args.purge_tests:
            users = conn.execute('SELECT id, username FROM users WHERE id NOT IN (?, ?)',
                                 (uid, demo['id'] if demo else '')).fetchall()
            for u in users:
                if (u['username'] or '') in DISABLE_NAMES:
                    conn.execute('UPDATE users SET password_hash=?, role=?, '
                                 'token_version=COALESCE(token_version,0)+1 WHERE id=?',
                                 (security.hash_password(secrets.token_urlsafe(32)), 'worker', u['id']))
                    conn.execute('DELETE FROM farm_members WHERE user_id=?', (u['id'],))
                    disabled.append(u['username'])
                    continue
                if not any(p.match(u['username'] or '') for p in TEST_PATTERNS):
                    continue
                owner = conn.execute("SELECT 1 FROM farm_members WHERE user_id=? AND role='owner' LIMIT 1",
                                     (u['id'],)).fetchone()
                if owner:
                    skipped.append(u['username'])
                    continue
                conn.execute('DELETE FROM farm_members WHERE user_id=?', (u['id'],))
                conn.execute('DELETE FROM users WHERE id=?', (u['id'],))
                purged.append(u['username'])

        redacted = 0 if args.no_redact else redact_audit(conn)
        conn.commit()

        print('新管理员：%s' % username)
        print('已接管农场：%d 个' % len(farms))
        print('demo：%s' % ('已禁用并移出农场' if demo else '不存在'))
        if args.purge_tests:
            print('已清理测试账号：%s' % (', '.join(purged) if purged else '无'))
            if disabled:
                print('已禁用并移出农场（保留历史）：%s' % ', '.join(disabled))
            if skipped:
                print('因仍为农场 owner 而跳过：%s' % ', '.join(skipped))
        print('审计日志脱敏：%d 条' % redacted)
        print('请用新管理员登录，并在账号菜单里修改密码。')
    finally:
        conn.close()


if __name__ == '__main__':
    main()
