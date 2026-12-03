# -*- coding: utf-8 -*-
"""设备通路回归（审计 2026-12-02 P2-15：设备鉴权域此前零测试覆盖）。

覆盖：X-Device-Token 认证（缺头/无效/停用令牌 401）、device_key 归属校验 403、
读数范围与 extra 上限 400、角色权限（viewer/editor 越权 403）、令牌轮换后旧令牌
失效、上报体积预检 413（鉴权前拦截，审计 2026-12-02 P2-11 的回归锁）。
"""
import json
import uuid

import pytest

from .conftest import EDITOR_PW, OWNER_PW, VIEWER_PW, auth_headers, login

FARM = 'ab6ef96d39994a75b4a915a689a3409e'


@pytest.fixture()
def device_token(client, accounts):
    """owner 建一台设备，返回明文令牌（只在创建响应出现一次）。

    设备名带随机后缀：devices 表数据跨用例持久，同名会撞唯一约束。
    """
    login(client, 'farmowner', OWNER_PW)
    r = client.post('/api/devices', json={'name': '回归探头-%s' % uuid.uuid4().hex[:8]},
                    headers=auth_headers(client))
    assert r.status_code == 200, r.text
    return r.json()['token']


def _ingest(client, token, body, farm=FARM):
    return client.post('/api/device/ingest', json=body,
                       headers={'X-Device-Token': token, 'X-Farm-Id': farm})


def test_ingest_without_token_401(client):
    r = client.post('/api/device/ingest', json={'temp': 25})
    assert r.status_code == 401


def test_ingest_invalid_token_401(client):
    r = _ingest(client, 'not-a-real-token', {'temp': 25})
    assert r.status_code == 401


def test_ingest_ok_and_readings_listed(client, device_token):
    r = _ingest(client, device_token, {'temp': 25.5, 'humidity': 60, 'battery': 88})
    assert r.status_code == 200, r.text
    assert r.json()['ok'] is True
    login(client, 'farmowner', OWNER_PW)
    rows = client.get('/api/device_readings', headers={'X-Farm-Id': FARM}).json()
    assert any(row['temp'] == 25.5 for row in rows)


def test_ingest_out_of_range_400(client, device_token):
    r = _ingest(client, device_token, {'temp': 999})
    assert r.status_code == 400
    assert '温度' in r.json()['detail']


def test_ingest_non_finite_400(client, device_token):
    r = _ingest(client, device_token, {'temp': 'nan'})
    assert r.status_code == 400


def test_ingest_oversized_extra_400(client, device_token):
    r = _ingest(client, device_token, {'temp': 25, 'extra': {'pad': 'x' * 3000}})
    assert r.status_code == 400
    assert 'extra' in r.json()['detail']


def test_ingest_wrong_device_key_403(client, device_token):
    r = _ingest(client, device_token, {'temp': 25, 'device_key': '别的设备'})
    assert r.status_code == 403


def test_ingest_matching_device_key_ok(client, device_token):
    """device_key 与设备名一致时应放行（归属校验正路径）。"""
    login(client, 'farmowner', OWNER_PW)
    r = client.post('/api/devices',
                    json={'name': '命名探头-%s' % uuid.uuid4().hex[:8], 'device_key': 'dk-%s' % uuid.uuid4().hex[:8]},
                    headers=auth_headers(client))
    assert r.status_code == 200, r.text
    token = r.json()['token']
    dk = r.json()['device_key']
    r = _ingest(client, token, {'temp': 26, 'device_key': dk})
    assert r.status_code == 200, r.text


def test_ingest_disabled_device_401(client, accounts):
    login(client, 'farmowner', OWNER_PW)
    r = client.post('/api/devices', json={'name': '停用探头-%s' % uuid.uuid4().hex[:8]},
                    headers=auth_headers(client))
    did = r.json()['id']
    token = r.json()['token']
    r = client.put('/api/devices/%s' % did, json={'enabled': 0},
                   headers=auth_headers(client))
    assert r.status_code == 200, r.text
    r = _ingest(client, token, {'temp': 25})
    assert r.status_code == 401


def test_ingest_oversized_body_413_before_auth(client):
    """审计 2026-12-02 P2-11 回归：体积预检在令牌校验之前，无效令牌+大 body 也 413。"""
    big = 'x' * (64 * 1024 + 1)
    r = client.post('/api/device/ingest', content=json.dumps({'pad': big}).encode(),
                    headers={'X-Device-Token': 'invalid', 'Content-Type': 'application/json'})
    assert r.status_code == 413


def test_ingest_normal_size_not_413(client, device_token):
    r = _ingest(client, device_token, {'temp': 25, 'extra': {'pad': 'x' * 100}})
    assert r.status_code == 200


def test_viewer_cannot_create_device(client, accounts):
    login(client, 'viewer01', VIEWER_PW)
    r = client.post('/api/devices', json={'name': '越权探头'},
                    headers=auth_headers(client))
    assert r.status_code == 403


def test_editor_cannot_create_device(client, accounts):
    login(client, 'editor01', EDITOR_PW)
    r = client.post('/api/devices', json={'name': '越权探头'},
                    headers=auth_headers(client))
    assert r.status_code == 403


def test_editor_cannot_rotate_device(client, accounts):
    login(client, 'farmowner', OWNER_PW)
    r = client.post('/api/devices', json={'name': '轮换探头-%s' % uuid.uuid4().hex[:8]},
                    headers=auth_headers(client))
    did = r.json()['id']
    login(client, 'editor01', EDITOR_PW)
    r = client.post('/api/devices/%s/rotate' % did, headers=auth_headers(client))
    assert r.status_code == 403


def test_rotate_invalidates_old_token(client, accounts):
    login(client, 'farmowner', OWNER_PW)
    r = client.post('/api/devices', json={'name': '轮换回归-%s' % uuid.uuid4().hex[:8]},
                    headers=auth_headers(client))
    did = r.json()['id']
    old_token = r.json()['token']
    r = client.post('/api/devices/%s/rotate' % did, headers=auth_headers(client))
    assert r.status_code == 200, r.text
    new_token = r.json()['token']
    assert _ingest(client, old_token, {'temp': 25}).status_code == 401
    assert _ingest(client, new_token, {'temp': 25}).status_code == 200


def test_device_list_hides_token_hash(client, accounts):
    login(client, 'farmowner', OWNER_PW)
    r = client.post('/api/devices', json={'name': '脱敏探头-%s' % uuid.uuid4().hex[:8]},
                    headers=auth_headers(client))
    assert r.status_code == 200, r.text
    rows = client.get('/api/devices', headers={'X-Farm-Id': FARM}).json()
    assert all('token_hash' not in row and 'token' not in row for row in rows)