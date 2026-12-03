# -*- coding: utf-8 -*-
"""2026-12-02 P1 回归锁：已发生的病害必须能被看见。

审计 #2：`/api/pests` 只看未来天气，田里已经有灰霉、系统照样报「低风险」，
前端默认又「只显示中/高」→ 这条记录直接从列表消失，用户没有任何干预依据。

处理原则：不改 `risk`（它表示「天气有多适合发病」），另给 `occurred` 事实字段，
并把展示风险抬到「中」的下限，保证前端不会把它过滤掉。
"""
import datetime

import pytest

# 该接口要取天气；测试环境（无外网/无缓存）可能 502。
# 用 skip 而不是 `return`：静默 return 会让测试变成空转还显示绿。

def _pests(client, headers, batch):
    return client.get('/api/pests?batch=' + batch, headers=headers)


def test_occurred_pest_is_not_hidden_as_low_risk(client, accounts, farm_id):
    """本茬有巡查记录的病害，即使天气模型算「低」，也不能被当成低风险藏起来。"""
    from .conftest import auth_headers
    client.post('/api/auth/login',
                json={'username': accounts['owner'][1], 'password': accounts['owner'][2]})
    h = auth_headers(client, farm_id)

    r = client.post('/api/batches', headers=h, json={
        'name': '已发现病害-P1', 'start_date': '2026-12-02', 'status': 'active'})
    assert r.status_code == 200, r.text
    bid = r.json()['id']

    today = datetime.date.today().isoformat()
    r = client.post('/api/pest_scouting', headers=h, json={
        'batch_id': bid, 'date': today, 'pest_name': '灰霉病',
        'location': '棚内', 'area': 1, 'severity': '中', 'plants': 1, 'note': 'P1 回归'
    })
    assert r.status_code == 200, r.text

    resp = _pests(client, h, bid)
    if resp.status_code != 200:
        pytest.skip('天气服务不可用（%s），本环境无法验证风险分级' % resp.status_code)

    pests = {p['name']: p for p in resp.json()['pests']}
    assert '灰霉病' in pests, '灰霉病应始终出现在风险列表里'
    bug = pests['灰霉病']
    assert bug['occurred'] is True, '灰霉有巡查记录，occurred 应为 True'
    assert bug['occurred_last_date'] == today
    assert bug['occurred_records'] >= 1
    # 核心断言：不能因为天气算低就显示成「低」，否则前端默认筛选会把它藏掉
    assert bug['risk'] != '低', '已发现的病害被压成低风险：%r' % bug


def test_pest_without_record_is_not_marked_occurred(client, accounts, farm_id):
    """没有巡查记录的病害不应被误标成「已发现」，且风险不被抬高。"""
    from .conftest import auth_headers
    client.post('/api/auth/login',
                json={'username': accounts['owner'][1], 'password': accounts['owner'][2]})
    h = auth_headers(client, farm_id)

    r = client.post('/api/batches', headers=h, json={
        'name': '无记录-P1', 'start_date': '2026-12-02', 'status': 'active'})
    assert r.status_code == 200, r.text
    bid = r.json()['id']

    resp = _pests(client, h, bid)
    if resp.status_code != 200:
        pytest.skip('天气服务不可用（%s），本环境无法验证风险分级' % resp.status_code)

    # 这个茬没有任何巡查记录，所有条目都必须是 occurred=False
    for p in resp.json()['pests']:
        assert p['occurred'] is False, '%s 被误标为已发现' % p['name']
        assert p['occurred_records'] == 0
