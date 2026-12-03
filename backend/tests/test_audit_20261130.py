# -*- coding: utf-8 -*-
"""2026-11-30 独立审计回归：模板展开收敛、二项式数值稳定、fertilizer 标量上限、
媒体删除属主、refresh 保留 CSRF、权重收口。"""
import uuid

import pytest
from starlette.testclient import TestClient

from app import db
from app.main import app

from .conftest import auth_headers, login


@pytest.fixture()
def owner_client(client, accounts):
    r = client.post('/api/auth/login',
                    json={'username': accounts['owner'][1], 'password': accounts['owner'][2]})
    assert r.status_code == 200, r.text
    return client


# ---------------- H1：任务模板展开收敛 ----------------

def test_occurrences_is_bounded():
    from app.tasks import MAX_OCCURRENCES_PER_TEMPLATE, _occurrences
    # 旧实现 repeat=1 + until=1e9 会展开 10 亿元素列表直接 OOM
    days = _occurrences(0, 1, 10 ** 9)
    assert len(days) <= MAX_OCCURRENCES_PER_TEMPLATE
    # 正常业务不受影响：默认跨度 125 天、显式截止天仍然生效
    assert len(_occurrences(7, 7, None)) >= 16
    assert _occurrences(7, 7, 110)[-1] <= 110


def test_task_template_rejects_huge_until(owner_client):
    r = owner_client.post('/api/task_templates',
                          json={'key': 'boom', 'title': 'x', 'type': '浇水',
                                'offset_days': 0, 'repeat_days': 1, 'until_days': 10 ** 9},
                          headers=auth_headers(owner_client))
    assert r.status_code == 400
    assert '732' in r.json()['detail']


def test_task_generate_total_is_bounded(owner_client, farm_id):
    conn = db.get_conn()
    bid = uuid.uuid4().hex
    conn.execute('INSERT INTO batches(id,farm_id,name,start_date,end_date,status,note,remain_value) '
                 "VALUES(?,?,?,?,?,?,?,?)",
                 (bid, farm_id, '回归茬', '2026-01-01', '', 'active', '', 0))
    conn.commit()
    conn.close()
    r = owner_client.post('/api/tasks/generate', json={'batch_id': bid},
                          headers=auth_headers(owner_client, farm_id))
    assert r.status_code == 200, r.text
    assert r.json()['created'] <= 1000


# ---------------- M1：二项式数值稳定 ----------------

def test_binom_ge_is_numerically_stable():
    from app.breeding import _binom_ge, plants_for_k
    # 旧实现对 p∈[0.001,0.2]、k=200 稳定抛 OverflowError → HTTP 500
    for p in (0.001, 0.01, 0.05, 0.1, 0.2):
        n = plants_for_k(p, 200)
        assert n is not None and 200 <= n <= 2000000
    # 极小 p：对数下溢分支，涨到 cap 返回
    assert plants_for_k(1e-9, 200) == 2000000
    # 与旧精确实现一致的锚点（旧实现实测值）
    assert plants_for_k(0.5, 200) == 450
    # 基本语义（与精确二项值核对：P(X>=9|B(10,.5)) = 11/1024 ≈ 0.01074，
    # P(X>=5|B(10,.5)) = 638/1024 ≈ 0.623）
    assert 0.010 < _binom_ge(10, 9, 0.5) < 0.012
    assert 0.6 < _binom_ge(10, 5, 0.5) < 0.65
    assert _binom_ge(10, 0, 0.5) == 1.0
    assert _binom_ge(10, 11, 0.5) == 0.0


def test_predict_accepts_small_f2_rate(owner_client, farm_id):
    r = owner_client.post('/api/breeding/predict',
                          json={'p1': {}, 'p2': {}, 'generation': 'F2', 'keep_plants': 200,
                                'targets': {'fruit_weight': {'f2_rate': 0.01}}},
                          headers=auth_headers(owner_client, farm_id))
    assert r.status_code == 200, r.text
    assert r.json()['target_prob'] == 0.01


def test_weights_reject_non_finite(owner_client, farm_id):
    r = owner_client.post('/api/breeding/predict',
                          json={'p1': {}, 'p2': {}, 'weights': {'brix': 'NaN'}},
                          headers=auth_headers(owner_client, farm_id))
    assert r.status_code == 400
    r2 = owner_client.post('/api/breeding/predict',
                           json={'p1': {}, 'p2': {}, 'weights': {'brix': 'Infinity'}},
                           headers=auth_headers(owner_client, farm_id))
    assert r2.status_code == 400


# ---------------- M2：fertilizer 标量上限 ----------------

def test_fertilizer_preview_rejects_huge_water(owner_client, farm_id):
    r = owner_client.post('/api/fertilizer_preview',
                          json={'items': [], 'water_l': 1e308, 'mode': 'soil'},
                          headers=auth_headers(owner_client, farm_id))
    assert r.status_code == 400


# ---------------- L5：媒体删除属主 ----------------

def test_editor_cannot_delete_legacy_media_without_owner(owner_client, accounts, farm_id):
    conn = db.get_conn()
    mid = uuid.uuid4().hex
    conn.execute('INSERT INTO media(id,farm_id,type,filename,path,date,created_by) '
                 "VALUES(?,?,?,?,?,?,NULL)",
                 (mid, farm_id, 'image', 'legacy.png',
                  '/media/%s/legacy.png' % farm_id, '2026-01-01'))
    conn.commit()
    conn.close()
    with TestClient(app) as editor:
        editor.post('/api/auth/login',
                    json={'username': accounts['editor'][1], 'password': accounts['editor'][2]})
        r = editor.delete('/api/media/' + mid, headers=auth_headers(editor, farm_id))
        assert r.status_code == 403


# ---------------- L7 后端：refresh 保留 CSRF ----------------

def test_refresh_preserves_csrf_cookie(owner_client):
    csrf_before = next(c.value for c in owner_client.cookies.jar if c.name == 'tomato_csrf')
    r = owner_client.post('/api/auth/refresh', json={})
    assert r.status_code == 200, r.text
    csrf_after = next(c.value for c in owner_client.cookies.jar if c.name == 'tomato_csrf')
    assert csrf_after == csrf_before

# ---------------- EC 阶段参考接口（记水肥窗口需求 2026-11-30） ----------------

def test_fertigation_ec_guide(owner_client):
    """登录用户可读：6 个阶段、范围递增有效、含超/欠风险文案。"""
    r = owner_client.get('/api/fertigation_ec_guide', headers=auth_headers(owner_client))
    assert r.status_code == 200
    stages = r.json()['stages']
    assert [s['stage'] for s in stages] == ['苗期', '开花期', '坐果期', '膨果期', '采收期', '通用']
    for s in stages:
        assert 0 < s['min'] < s['max']
        assert s.get('low') and s.get('high')


def test_fertigation_ec_guide_viewer_readable(client, accounts):
    """viewer 记水肥时同样能看到 EC 提示（接口只要求登录）。"""
    login(client, accounts['viewer'][1], accounts['viewer'][2])
    r = client.get('/api/fertigation_ec_guide', headers=auth_headers(client))
    assert r.status_code == 200
    assert len(r.json()['stages']) == 6

# ---------------- MAS CSV 导入解析增强（需求 2026-11-30） ----------------

def _stored_genotype(farm_id, name):
    import json as _json
    conn = db.get_conn()
    try:
        row = conn.execute('SELECT genotype FROM breeding_lines WHERE farm_id=? AND name=?',
                           (farm_id, name)).fetchone()
    finally:
        conn.close()
    assert row is not None, '材料 %s 应已被 create_missing 创建' % name
    return _json.loads(row[0])


def test_mas_import_preserves_genotype_spelling(owner_client, farm_id):
    """修复回归：旧逻辑 parts[3].upper() 把 Aa（杂合）/aa（隐性纯合）全部
    错存成 AA，MAS 导入的基因型被静默污染。修复后三种写法 + aA 归一都必须保留。"""
    csv_text = ('line,trait,locus,genotype\n'
                'MAS-Het,res_tomv,Tm-2,Aa\n'
                'MAS-Rec,res_tomv,Tm-2,aa\n'
                'MAS-Dom,res_tomv,Tm-2,AA\n'
                'MAS-Mix,res_tomv,Tm-2,aA\n')
    r = owner_client.post('/api/breeding/lines/import',
                          json={'csv': csv_text, 'create_missing': True},
                          headers=auth_headers(owner_client))
    assert r.status_code == 200, r.text
    data = r.json()
    assert data['errors'] == [], data['errors']
    assert _stored_genotype(farm_id, 'MAS-Het')['res_tomv']['Tm-2'] == 'Aa'
    assert _stored_genotype(farm_id, 'MAS-Rec')['res_tomv']['Tm-2'] == 'aa'
    assert _stored_genotype(farm_id, 'MAS-Dom')['res_tomv']['Tm-2'] == 'AA'
    assert _stored_genotype(farm_id, 'MAS-Mix')['res_tomv']['Tm-2'] == 'Aa'


def test_mas_import_bom_tab_and_fullwidth_comma(owner_client, farm_id):
    """Excel 导出 CSV 带 BOM、复制单元格区域粘贴是制表符、中文输入法写全角逗号——
    三种来源都要正确解析且不产生错误行。"""
    csv_text = ('\ufeffline\ttrait\tlocus\tgenotype\n'
                'MAS-Tab\tres_tomv\tTm-2\tAa\n'
                'MAS-Full，res_tomv，Tm-2，aa\n')
    r = owner_client.post('/api/breeding/lines/import',
                          json={'csv': csv_text, 'create_missing': True},
                          headers=auth_headers(owner_client))
    assert r.status_code == 200, r.text
    data = r.json()
    assert data['errors'] == [], data['errors']
    assert _stored_genotype(farm_id, 'MAS-Tab')['res_tomv']['Tm-2'] == 'Aa'
    assert _stored_genotype(farm_id, 'MAS-Full')['res_tomv']['Tm-2'] == 'aa'


def test_mas_import_rejects_bad_genotype(owner_client):
    """非法基因型仍逐行报错、不静默丢弃。"""
    r = owner_client.post('/api/breeding/lines/import',
                          json={'csv': 'MAS-Bad,res_tomv,Tm-2,XX', 'create_missing': True},
                          headers=auth_headers(owner_client))
    assert r.status_code == 200
    data = r.json()
    assert data['updated'] == 0 and data['created'] == 0
    assert len(data['errors']) == 1
    assert 'AA/Aa/aa' in data['errors'][0]['reason']