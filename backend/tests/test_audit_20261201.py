# -*- coding: utf-8 -*-
"""2026-12-01 全量审计回归：schedules 必填放宽、breeding 自由 JSON 收口（M1/M3）、
_norm_weights 多入口、task_templates 下限、media 删除正路径、MAS 导入边界。
注：发含 NaN 字面量的非法 JSON 需用 content= 原始文本（httpx 的 json= 参数
按 allow_nan=False 序列化，会在客户端直接抛 ValueError）。"""
import pytest

from app import db

from .conftest import auth_headers, login


@pytest.fixture()
def owner_client(client, accounts):
    r = client.post('/api/auth/login',
                    json={'username': accounts['owner'][1], 'password': accounts['owner'][2]})
    assert r.status_code == 200, r.text
    return client


def _cleanup_schedules(owner_client, farm_id, **match):
    rows = owner_client.get('/api/schedules', headers={'X-Farm-Id': farm_id}).json()
    h = auth_headers(owner_client)
    for s in rows:
        if all(s.get(k) == v for k, v in match.items()):
            owner_client.delete('/api/schedules/' + s['id'], headers=h)


# ---------------- schedules 必填放宽（上轮审计：零覆盖） ----------------

def test_schedule_accepts_free_text_user_name(owner_client, farm_id):
    r = owner_client.post('/api/schedules',
                          json={'date': '2026-12-05', 'user_id': '', 'user_name': '临时帮工小王',
                                'start_time': '08:00', 'end_time': '12:00', 'role': '白班'},
                          headers=auth_headers(owner_client))
    assert r.status_code == 200, r.text
    rows = owner_client.get('/api/schedules', headers={'X-Farm-Id': farm_id}).json()
    assert any(s.get('user_name') == '临时帮工小王' for s in rows)
    _cleanup_schedules(owner_client, farm_id, user_name='临时帮工小王')


def test_schedule_requires_user_id_or_name(owner_client):
    r = owner_client.post('/api/schedules',
                          json={'date': '2026-12-05', 'user_id': '', 'user_name': '',
                                'start_time': '08:00', 'end_time': '12:00'},
                          headers=auth_headers(owner_client))
    assert r.status_code == 400
    assert '请填写人员' in r.json()['detail']


def test_schedule_free_text_overlap_checked(owner_client, farm_id):
    """L4：自由文本人员同样做同日重叠检查，不再绕过。"""
    h = auth_headers(owner_client)
    body = {'date': '2026-12-06', 'user_id': '', 'user_name': '重叠检查工',
            'start_time': '08:00', 'end_time': '12:00'}
    r1 = owner_client.post('/api/schedules', json=body, headers=h)
    assert r1.status_code == 200, r1.text
    r2 = owner_client.post('/api/schedules',
                           json={**body, 'start_time': '10:00', 'end_time': '14:00'}, headers=h)
    assert r2.status_code == 400
    assert '重叠' in r2.json()['detail']
    _cleanup_schedules(owner_client, farm_id, user_name='重叠检查工')


def test_schedule_legacy_user_id_still_accepted(owner_client, accounts, farm_id):
    """旧路径回归：只带 user_id（owner 自己）仍可创建。"""
    r = owner_client.post('/api/schedules',
                          json={'date': '2026-12-07', 'user_id': accounts['owner'][0],
                                'start_time': '08:00', 'end_time': '12:00', 'role': '白班'},
                          headers=auth_headers(owner_client))
    assert r.status_code == 200, r.text
    _cleanup_schedules(owner_client, farm_id, date='2026-12-07')


# ---------------- M1：breeding 自由 JSON 字段 NaN 收口 ----------------

def test_cross_rejects_nan_and_list_survives(owner_client, farm_id):
    """M1：targets 含 NaN → 400；crosses 列表不再被脏数据挂死。"""
    h = auth_headers(owner_client)
    # NaN 字面量必须用原始 JSON 文本发送（httpx json= 会拒绝序列化 NaN）
    r = owner_client.post('/api/breeding/crosses',
                          content='{"name":"NaN组合","targets":{"a":NaN},"result":{}}',
                          headers={**h, 'Content-Type': 'application/json'})
    assert r.status_code == 400, r.text
    assert '非法数值' in r.json()['detail']
    rows = owner_client.get('/api/breeding/crosses', headers={'X-Farm-Id': farm_id}).json()
    assert not any(c.get('name') == 'NaN组合' for c in rows)


def test_line_rejects_nan_in_parents(owner_client):
    """M1：parents 含 NaN → 400（修复前会落库并让 lines 列表 500）。"""
    r = owner_client.post('/api/breeding/lines',
                          content='{"name":"NaN材料","parents":{"cross_id":NaN}}',
                          headers={**auth_headers(owner_client), 'Content-Type': 'application/json'})
    assert r.status_code == 400, r.text
    assert '非法数值' in r.json()['detail']


def test_update_cross_rejects_nan_in_result(owner_client, farm_id):
    """M1：update 路径同样收口。"""
    h = auth_headers(owner_client)
    r = owner_client.post('/api/breeding/crosses',
                          json={'name': '更新收口组合', 'targets': {}, 'result': {}}, headers=h)
    assert r.status_code == 200, r.text
    cid = r.json()['id']
    r2 = owner_client.put('/api/breeding/crosses/' + cid,
                          content='{"result":{"a":Infinity}}',
                          headers={**h, 'Content-Type': 'application/json'})
    assert r2.status_code == 400, r2.text


# ---------------- M3：存量脏 weights 读取归一化 ----------------

def test_goal_output_sanitizes_legacy_nan(owner_client, farm_id):
    """M3：库里存量 NaN weights（修复前的旧数据）读取时归一化，goals 列表不 500。"""
    h = auth_headers(owner_client)
    r = owner_client.post('/api/breeding/goals',
                          json={'name': '存量脏目标', 'targets': {'p1': {'min': 1}},
                                'weights': {'brix': 5}}, headers=h)
    assert r.status_code == 200, r.text
    conn = db.get_conn()
    try:
        conn.execute("UPDATE breeding_goals SET weights='{\"brix\": NaN}' WHERE name='存量脏目标'")
        conn.commit()
    finally:
        conn.close()
    rows = owner_client.get('/api/breeding/goals', headers={'X-Farm-Id': farm_id}).json()
    g = next(x for x in rows if x['name'] == '存量脏目标')
    assert g['weights']['brix'] == 1.0


# ---------------- _norm_weights 多入口（上轮审计：只测了 predict） ----------------

def test_save_goal_rejects_non_finite_weights(owner_client, farm_id):
    h = auth_headers(owner_client)
    r = owner_client.post('/api/breeding/goals',
                          json={'name': '坏权重目标', 'targets': {'p1': {'min': 1}},
                                'weights': {'brix': 'Infinity'}}, headers=h)
    assert r.status_code == 400, r.text
    rows = owner_client.get('/api/breeding/goals', headers={'X-Farm-Id': farm_id}).json()
    assert not any(g.get('name') == '坏权重目标' for g in rows)


def test_rerun_rejects_non_finite_weights(owner_client):
    h = auth_headers(owner_client)
    r = owner_client.post('/api/breeding/crosses',
                          json={'name': '重放组合', 'targets': {}, 'result': {}}, headers=h)
    assert r.status_code == 200, r.text
    cid = r.json()['id']
    r2 = owner_client.post('/api/breeding/crosses/%s/rerun' % cid,
                           json={'weights': {'brix': 'NaN'}}, headers=h)
    assert r2.status_code == 400, r2.text


# ---------------- L1：task_templates 下限 ----------------

def test_task_template_rejects_negative_repeat(owner_client):
    r = owner_client.post('/api/task_templates',
                          json={'key': 'neg-repeat', 'title': 'x', 'type': '浇水',
                                'offset_days': 0, 'repeat_days': -1},
                          headers=auth_headers(owner_client))
    assert r.status_code == 400
    assert '之间' in r.json()['detail']


# ---------------- media 删除正路径（上轮审计：只有反向 403） ----------------

def test_editor_can_delete_own_media(client, accounts, farm_id):
    login(client, accounts['editor'][1], accounts['editor'][2])
    h = auth_headers(client)
    png = b'\x89PNG\r\n\x1a\n' + b'0' * 32
    up = client.post('/api/media/upload', params={'filename': 'own-editor.png', 'type': 'image'},
                     content=png, headers={**h, 'Content-Type': 'application/octet-stream'})
    assert up.status_code == 200, up.text
    rows = client.get('/api/media', headers={'X-Farm-Id': farm_id}).json()
    mine = next(m for m in rows if m.get('filename') == 'own-editor.png')
    d = client.delete('/api/media/' + mine['id'], headers=h)
    assert d.status_code == 200, d.text


# ---------------- MAS 导入边界（L3/F9） ----------------

def test_mas_import_fullwidth_edge_cases(owner_client, farm_id):
    """L3：名含全角逗号 + 半角分隔 → 正确入库；名含全角逗号 + 全角分隔（5 列）→
    报错，不再以截断名创建材料。"""
    h = auth_headers(owner_client)
    csv_text = ('line,trait,locus,genotype\n'
                '红果，大果,res_tomv,Tm-2,AA\n'
                '红果，大果，res_tomv，Tm-2，AA\n')
    r = owner_client.post('/api/breeding/lines/import',
                          json={'csv': csv_text, 'create_missing': True}, headers=h)
    assert r.status_code == 200, r.text
    data = r.json()
    assert any('列数不足' in e['reason'] for e in data['errors'])
    conn = db.get_conn()
    try:
        ok_row = conn.execute('SELECT name FROM breeding_lines WHERE farm_id=? AND name=?',
                              (farm_id, '红果，大果')).fetchone()
        assert ok_row is not None
        bad = conn.execute('SELECT COUNT(*) FROM breeding_lines WHERE farm_id=? AND name=?',
                           (farm_id, '红果')).fetchone()[0]
        assert bad == 0
    finally:
        conn.close()


def test_mas_import_locus_in_name_not_skipped(owner_client, farm_id):
    """F9：无表头 CSV 首行材料名含 locus 子串，不再被当表头静默跳过。"""
    h = auth_headers(owner_client)
    r = owner_client.post('/api/breeding/lines/import',
                          json={'csv': 'Black Locus,res_tomv,Tm-2,AA\n', 'create_missing': True},
                          headers=h)
    assert r.status_code == 200, r.text
    data = r.json()
    assert data['errors'] == [], data['errors']
    assert data['created'] == 1
    conn = db.get_conn()
    try:
        row = conn.execute('SELECT genotype FROM breeding_lines WHERE farm_id=? AND name=?',
                           (farm_id, 'Black Locus')).fetchone()
        assert row is not None
    finally:
        conn.close()