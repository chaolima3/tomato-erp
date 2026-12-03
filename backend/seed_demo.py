# -*- coding: utf-8 -*-
"""演示数据播种（仅用于空库/本地体验）。

用法：
  python seed_demo.py --farm <农场ID> [--username demo --password 强密码]
                      [--farm-name 演示农场] [--area 1] [--lat 39.9] [--lon 116.4]

安全约定（以前这里写死了 demo/demo123，并会无条件改名/重置农场面积）：
- 凭据从命令行/环境变量读取，不再硬编码；
- 不修改农场名称、面积与经纬度 —— 这些是真实核算参数（面积直接影响亩均/亩产）；
- 仅当目标农场业务数据为空时才播种。
"""
import argparse
import json
import os
import sys
import urllib.error
import urllib.request

BASE = os.environ.get('TOMATO_BASE_URL', 'http://127.0.0.1:8000')


def req(method, path, body=None, token=None, farm=None, expect=None):
    h = {'Content-Type': 'application/json'}
    if token:
        h['Authorization'] = 'Bearer ' + token
    if farm:
        h['X-Farm-Id'] = farm
    data = json.dumps(body).encode('utf-8') if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(r) as resp:
            code, payload = resp.status, json.loads(resp.read().decode('utf-8'))
    except urllib.error.HTTPError as e:
        code = e.code
        try:
            payload = json.loads(e.read().decode('utf-8'))
        except Exception:
            payload = {}
    if expect is not None and code != expect:
        raise AssertionError('%s %s -> %s: %s' % (method, path, code, payload))
    return code, payload


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--farm', required=True, help='目标农场 ID（必须显式指定，避免误写生产农场）')
    ap.add_argument('--username', default=os.environ.get('TOMATO_USERNAME', ''))
    ap.add_argument('--password', default=os.environ.get('TOMATO_PASSWORD', ''))
    args = ap.parse_args()

    if not args.username or not args.password:
        raise SystemExit('请通过 --username/--password 或 TOMATO_USERNAME/TOMATO_PASSWORD 提供管理员凭据')

    _, r = req('POST', '/api/auth/login', {'username': args.username, 'password': args.password},
               expect=200)
    tok = r['access_token']
    farm = args.farm
    h = dict(token=tok, farm=farm)

    # 只对空农场播种，绝不覆盖已有业务数据
    # 审计 M12：以前直接取 batches[0]，第一茬已结束时会被「已结束茬只读」拦成 400。
    # 优先用进行中的茬，没有再进行中茬时再退回第一条。
    _, batches = req('GET', '/api/batches', expect=200, **h)
    if not batches:
        raise SystemExit('目标农场没有茬期，请先在界面里创建一茬')
    target = next((b for b in batches if b.get('status') == 'active'), batches[0])
    if target.get('status') != 'active':
        raise SystemExit('目标农场的茬期都已结束，请先新建一个进行中的茬期再播种')
    bid = target['id']
    _, exp = req('GET', '/api/expenses?batch=' + bid, expect=200, **h)
    _, inc = req('GET', '/api/incomes?batch=' + bid, expect=200, **h)
    if exp or inc:
        print('目标农场已有收支数据，跳过播种（避免污染真实账目）')
        return

    _, inv = req('GET', '/api/inventory', expect=200, **h)
    have = {i['name'] for i in inv}
    if '复合肥' not in have:
        req('POST', '/api/inventory', {'name': '复合肥', 'category': '肥料', 'unit': 'kg',
                                       'stock': 100, 'min': 10, 'price': 3.5}, expect=200, **h)
    if '多菌灵' not in have:
        req('POST', '/api/inventory', {'name': '多菌灵', 'category': '农药', 'unit': '瓶',
                                       'stock': 2, 'min': 5, 'price': 12}, expect=200, **h)

    req('POST', '/api/expenses', {'date': '2026-11-01', 'category': '化肥', 'item': '复合肥 100kg',
                                  'amount': 350, 'note': '演示', 'batch_id': bid}, expect=200, **h)
    req('POST', '/api/expenses', {'date': '2026-11-03', 'category': '工具耗材', 'item': '竹竿支架',
                                  'amount': 128.5, 'note': '演示', 'batch_id': bid}, expect=200, **h)
    req('POST', '/api/incomes', {'date': '2026-11-02', 'variety': '大红番茄', 'variety_id': '',
                                 'weight': 25, 'price': 6, 'amount': 150,
                                 'channel': '熟人零售', 'batch_id': bid}, expect=200, **h)
    req('POST', '/api/logs', {'date': '2026-11-03', 'type': '浇水', 'detail': '滴灌 2 小时',
                              'dosage': '', 'note': '', 'batch_id': bid}, expect=200, **h)
    print('seed done: farm=%s batch=%s' % (farm, target['name']))


if __name__ == '__main__':
    try:
        main()
    except urllib.error.URLError as e:
        sys.exit('无法连接服务：%s' % e)
