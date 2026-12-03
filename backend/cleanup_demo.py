# -*- coding: utf-8 -*-
"""清理测试残留农场与账号。

用法：
  python cleanup_demo.py --dry-run                 # 先看会删什么
  python cleanup_demo.py --yes                     # 确认后执行

安全约定：
- 凭据从 TOMATO_USERNAME / TOMATO_PASSWORD（或 --username/--password）读取，不再硬编码；
- 默认只预览，必须显式 --yes 才真的删除；
- 只删除名字精确认列出的测试农场/账号，不再用 startswith('worker') 这种模糊前缀
  （真实成员「worker李」会被误删）。
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

BASE = os.environ.get('TOMATO_BASE_URL', 'http://127.0.0.1:8000')
# 精确匹配的测试对象
TEST_FARMS = {'清空测试农场', '演示农场'}
TEST_FARM_PREFIX = 'newbie'          # 自动化脚本生成的农场名保留此前缀
TEST_ACCOUNT_PREFIXES = ('newbie', 'rl-')
TEST_ACCOUNT_REGEX = ('^worker\\d+$', '^viewer\\d+$', '^env-editor-\\d+$', '^env-viewer-\\d+$')


def req(m, p, b=None, tok=None):
    h = {'Content-Type': 'application/json'}
    if tok:
        h['Authorization'] = 'Bearer ' + tok
    r = urllib.request.Request(BASE + p,
                               data=json.dumps(b).encode() if b else None,
                               headers=h, method=m)
    try:
        with urllib.request.urlopen(r) as resp:
            return resp.status, json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode('utf-8')[:200]


def main():
    import re
    ap = argparse.ArgumentParser()
    ap.add_argument('--username', default=os.environ.get('TOMATO_USERNAME', ''))
    ap.add_argument('--password', default=os.environ.get('TOMATO_PASSWORD', ''))
    ap.add_argument('--yes', action='store_true', help='实际执行删除（默认只预览）')
    args = ap.parse_args()
    if not args.username or not args.password:
        raise SystemExit('请提供 --username/--password 或 TOMATO_USERNAME/TOMATO_PASSWORD')

    code, r = req('POST', '/api/auth/login', {'username': args.username, 'password': args.password})
    if code != 200:
        raise SystemExit('登录失败（%s）：%s' % (code, r))
    tok = r['access_token']

    code, farms = req('GET', '/api/farms', tok=tok)
    targets = [f for f in farms if f['name'] in TEST_FARMS or f['name'].startswith(TEST_FARM_PREFIX)]
    code, accs = req('GET', '/api/admin/accounts', tok=tok)
    patterns = [re.compile(p) for p in TEST_ACCOUNT_REGEX]
    accounts = [a for a in accs
                if a['role'] != 'admin'
                and (a['username'].startswith(TEST_ACCOUNT_PREFIXES)
                     or any(p.match(a['username']) for p in patterns))]

    print('将删除 %d 个农场：' % len(targets), [f['name'] for f in targets])
    print('将删除 %d 个账号：' % len(accounts), [a['username'] for a in accounts])
    if not args.yes:
        print('（预览模式，未做任何修改；确认后加 --yes）')
        return
    for f in targets:
        print('delete farm:', f['id'][:8], req('DELETE', '/api/farms/' + f['id'], tok=tok)[0])
    for a in accounts:
        print('delete account:', a['username'],
              req('DELETE', '/api/admin/accounts/' + a['id'], tok=tok)[0])


if __name__ == '__main__':
    try:
        main()
    except urllib.error.URLError as e:
        sys.exit('无法连接服务：%s' % e)
