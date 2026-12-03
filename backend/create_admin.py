# -*- coding: utf-8 -*-
"""在服务器本地创建管理员账号（公网部署推荐方式，避免首账号被抢注）

用法：cd backend && python create_admin.py <用户名>
密码通过 getpass 交互输入，避免出现在 shell 历史、进程列表和终端记录里。
"""
import datetime
import getpass
import sys
import uuid


def create_admin(username: str, password: str) -> dict:
    from app import db, security
    username = username.strip()
    if len(username) < 2:
        raise SystemExit('用户名至少 2 个字符')
    if len(password) < 8:
        raise SystemExit('密码至少 8 位')
    conn = db.get_conn()
    try:
        if conn.execute('SELECT id FROM users WHERE lower(username)=lower(?)',
                        (username,)).fetchone():
            raise SystemExit('用户名已存在')
        n_admin = conn.execute("SELECT COUNT(*) FROM users WHERE role='admin'").fetchone()[0]
        if n_admin:
            raise SystemExit('系统已存在管理员（仅支持一个管理员账号）')
        uid = uuid.uuid4().hex
        conn.execute('INSERT INTO users(id,username,password_hash,created_at,role) VALUES(?,?,?,?,?)',
                     (uid, username, security.hash_password(password),
                      datetime.datetime.now().isoformat(timespec='seconds'), 'admin'))
        conn.commit()
    finally:
        conn.close()
    return {'id': uid, 'username': username, 'role': 'admin'}


if __name__ == '__main__':
    if len(sys.argv) != 2:
        print('用法: python create_admin.py <用户名>')
        sys.exit(1)
    password = getpass.getpass('管理员密码（至少 8 位）: ')
    confirm = getpass.getpass('再次输入密码: ')
    if password != confirm:
        print('两次输入的密码不一致')
        sys.exit(1)
    u = create_admin(sys.argv[1], password)
    print('管理员已创建:', u['username'])
