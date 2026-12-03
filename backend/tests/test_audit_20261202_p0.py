# -*- coding: utf-8 -*-
"""2026-12-02 两个 P0 的回归锁：

1. 结束茬期时 `remain_value` 预填不能用「全农场库存」，也不能覆盖用户显式填的 0；
2. 灰霉/晚疫这类低温高湿病害必须能用「夜间温度 + 叶面湿润」触发预警，
   而不是被「当日最高温达不到 18℃」永久压成低风险。
"""
import itertools

from app.agro import PESTS

# ---------- P0-1：结束茬期剩余价值 ----------

def test_close_batch_zero_purchase_keeps_remain_zero(client, accounts, farm_id):
    """零采购茬：用户显式填 remain_value=0 时必须尊重，不能预填成整笔开销。"""
    client.post('/api/auth/login',
                json={'username': accounts['owner'][1], 'password': accounts['owner'][2]})
    from .conftest import auth_headers
    h = auth_headers(client, farm_id)

    r = client.post('/api/batches', headers=h, json={
        'name': '零采购茬-P0回归', 'start_date': '2026-12-02', 'status': 'active'})
    assert r.status_code == 200, r.text
    bid = r.json()['id']

    # 开销 500、收入 600，但这一茬从未采购过任何农资
    client.post('/api/expenses', headers=h, json={
        'batch_id': bid, 'date': '2026-12-02', 'category': '人工',
        'item': '工钱', 'amount': 500, 'is_cash': 1, 'paid': 1})
    client.post('/api/incomes', headers=h, json={
        'batch_id': bid, 'date': '2026-12-02', 'variety': '果', 'amount': 600,
        'paid': 1, 'received_amount': 600})

    # 显式填 0 结束茬期
    r = client.put('/api/batches/' + bid, headers=h, json={
        'name': '零采购茬-P0回归', 'start_date': '2026-12-02', 'end_date': '2026-12-02',
        'status': 'closed', 'remain_value': 0})
    assert r.status_code == 200, r.text
    assert r.json()['remain_value'] == 0, '显式填 0 被预填覆盖了：%r' % r.json()

    summary = client.get('/api/batches/summary?batch=' + bid, headers=h).json()
    rows = summary if isinstance(summary, list) else [summary]
    s = next(x for x in rows if x['id'] == bid)
    assert s['remain_value'] == 0
    assert s['actual_cost'] == 500, 'actual_cost 被抹平：%r' % s['actual_cost']
    assert s['profit'] == 100, '凭空多出利润：%r' % s['profit']


def test_close_batch_without_remain_does_not_invent_profit(client, accounts, farm_id):
    """不填 remain 时不得用「全农场库存」预填，否则零采购茬会凭空多出利润。"""
    client.post('/api/auth/login',
                json={'username': accounts['owner'][1], 'password': accounts['owner'][2]})
    from .conftest import auth_headers
    h = auth_headers(client, farm_id)

    r = client.post('/api/batches', headers=h, json={
        'name': '零采购茬-自动预填', 'start_date': '2026-12-02', 'status': 'active'})
    bid = r.json()['id']
    client.post('/api/expenses', headers=h, json={
        'batch_id': bid, 'date': '2026-12-02', 'category': '人工',
        'item': '工钱', 'amount': 800, 'is_cash': 1, 'paid': 1})

    r = client.put('/api/batches/' + bid, headers=h, json={
        'name': '零采购茬-自动预填', 'start_date': '2026-12-02', 'end_date': '2026-12-02',
        'status': 'closed'})
    assert r.status_code == 200, r.text
    # 这一茬没采购任何农资 → 期末结存必须为 0，不能用全场库存预填
    assert r.json()['remain_value'] == 0, '用了全场库存预填：%r' % r.json()
    # 仍提供一个只读建议值供前端提示，但不写库
    body = r.json()
    assert 'remain_suggestion' in body or body['remain_value'] == 0


# ---------- P0-2：灰霉低温高湿预警 ----------

def _grey_mould():
    return next(p for p in PESTS if p['name'] == '灰霉病')


def test_grey_mould_covers_low_temperature_high_humidity():
    """冬春棚 12~17℃ + 叶面结露是灰霉主因，阈值必须覆盖这个区间。"""
    p = _grey_mould()
    assert p['tmin'] <= 12, '灰霉阈值下限仍是 %d℃，冬春棚整季漏报' % p['tmin']
    assert p.get('humidity_basis') == 'night', '灰霉必须用夜间温度 + 结露判据'
    assert 15 <= p['tmax'], '阈值上限 %d℃ 太窄' % p['tmax']


def test_grey_mould_rated_high_at_15c_92pct():
    """复现审计场景：棚内 15~17℃、湿度 92%、连续 3 天 → 必须不是「低」。"""
    p = _grey_mould()
    # 棚内多时段：早 15/80、中 17/92、晚 12/88  → t_night 取最低
    days = [
        {'t': 17.0, 't_night': 13.0, 'h': 92.0},
        {'t': 16.0, 't_night': 14.0, 'h': 92.0},
        {'t': 15.0, 't_night': 12.0, 'h': 90.0},
    ]
    flags = []
    for d in days:
        ok_t = p['tmin'] <= d['t_night'] <= p['tmax']
        ok_h = p['hmin'] <= d['h'] <= p['hmax']
        flags.append(1 if (ok_t and ok_h) else 0)
    low_wet = sum(1 for d in days
                  if d['h'] >= 90 and 10 <= d['t_night'] <= 20 and p['tmin'] <= d['t_night'] <= p['tmax'])
    suitable = sum(flags)
    longest = max([len(list(g)) for k, g in itertools.groupby(flags) if k], default=0)
    risk = ('高' if (longest >= 3 or suitable >= 5)
            else '中' if (longest >= 2 or suitable >= 3 or low_wet >= 2) else '低')
    assert risk == '高', '15℃/92%% 三天仍判 %s —— 冬春棚灰霉漏报' % risk


def test_late_blight_covers_10c_infection_window():
    """晚疫病描述自己写「10~13℃ 游动孢子即可侵染」，阈值不能从 18℃ 起。"""
    p = next(x for x in PESTS if x['name'] == '晚疫病')
    assert p['tmin'] <= 12, '晚疫 tmin=%d 与其描述（10~13℃可侵染）矛盾' % p['tmin']
    assert p.get('humidity_basis') == 'night'
