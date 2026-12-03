# -*- coding: utf-8 -*-
"""安全边界：媒体上传与路径穿越、请求体上限、安全响应头、令牌类型。"""

import pytest

from .conftest import auth_headers


@pytest.fixture()
def owner_client(client, accounts):
    client.post('/api/auth/login',
                json={'username': accounts['owner'][1], 'password': accounts['owner'][2]})
    return client


def test_media_path_traversal_blocked(owner_client):
    """farm_id / 文件名都按 uuid 收口，不能越界读 data 目录。

    未命中路由的路径会落到 SPA 回退（返回 index.html），所以断言不是"404"，
    而是"绝不能把 data 目录或系统文件的内容吐出来"。
    """
    for path in ('/media/..%2f..%2ftomato.db',
                 '/media/../../../etc/passwd',
                 '/media/' + 'f' * 32 + '/..%2f..%2ftomato.db'):
        r = owner_client.get(path)
        assert r.status_code in (401, 404, 200), path
        body = r.text
        # 命中 SPA 回退时必须是前端 HTML 壳
        if r.status_code == 200:
            assert 'root:x:' not in body, '把 /etc/passwd 读出来了'
            assert 'SQLite format 3' not in body, '把数据库文件读出来了'
            assert body.lstrip().startswith('<'), path


def test_media_requires_media_token(owner_client, farm_id):
    """access token 不能当媒体令牌用（会进 URL / 历史 / 代理日志）。"""
    import time

    import jwt

    from app import db as _db
    from app.config import JWT_SECRET

    conn = _db.get_conn()
    try:
        row = conn.execute("SELECT id, token_version FROM users WHERE username='farmowner'").fetchone()
    finally:
        conn.close()
    token = jwt.encode({'sub': row['id'], 'username': 'farmowner', 'type': 'access',
                        'ver': row['token_version'] or 0,
                        'iat': int(time.time()), 'exp': int(time.time()) + 3600},
                       JWT_SECRET, algorithm='HS256')
    r = owner_client.get('/media/%s/x.png?t=%s' % (farm_id, token))
    assert r.status_code == 401


def test_upload_rejects_fake_extension(owner_client, farm_id):
    """只看扩展名会让任意字节改名 .png 就落盘——必须按文件头判真实类型。"""
    payload = b'#!/bin/sh\necho pwned\n' * 10
    r = owner_client.post('/api/media/upload?type=image&filename=evil.png',
                          content=payload,
                          headers={**auth_headers(owner_client, farm_id),
                                   'Content-Type': 'application/octet-stream'})
    assert r.status_code == 400


def test_upload_rejects_oversized_content_length(owner_client, farm_id):
    r = owner_client.post('/api/media/upload?type=image&filename=big.png',
                          content=b'x',
                          headers={**auth_headers(owner_client, farm_id),
                                   'Content-Type': 'application/octet-stream',
                                   'Content-Length': str(200 * 1024 * 1024)})
    assert r.status_code == 413


def test_oversized_json_body_rejected(owner_client, farm_id):
    big = {'date': '2026-01-01', 'type': '其他', 'detail': 'x' * (2 * 1024 * 1024)}
    r = owner_client.post('/api/logs', json=big, headers=auth_headers(owner_client, farm_id))
    assert r.status_code == 413


def test_security_headers_present(owner_client):
    r = owner_client.get('/api/health')
    assert r.headers['x-content-type-options'] == 'nosniff'
    assert r.headers['x-frame-options'] == 'DENY'
    assert r.headers['referrer-policy'] == 'no-referrer'
    assert 'default-src' in r.headers['content-security-policy']


def test_openapi_not_exposed(client):
    """生产环境不暴露接口结构。

    生产关闭 openapi_url 后，/openapi.json 应由 SPA 回退返回前端 HTML（200），
    或直接 404（部署未构建前端时，如 CI 的后端 job）。两种都不应返回 OpenAPI 文档。
    """
    r = client.get('/openapi.json')
    assert r.status_code in (200, 404)
    body = r.text.lstrip()
    # 404 时会返回 {"detail":"Not Found"} 这类错误体，属正常；关键是不能出现 OpenAPI 结构
    assert '"openapi"' not in body, 'openapi.json 返回了 OpenAPI 文档，接口结构泄露'


def test_register_requires_admin(client, accounts):
    """已有管理员后，匿名注册必须被拒。"""
    r = client.post('/api/auth/register',
                    json={'username': 'sneaky-user', 'password': 'Sneaky#2026'})
    assert r.status_code == 403


def test_site_admin_operations_are_audited(owner_client, accounts):
    """审计 2026-11-29 P1-1：管理员改密码/删号必须留痕。"""

    # 建一个临时账号
    r = owner_client.post('/api/auth/register',
                          json={'username': 'audit_probe_user', 'password': 'AuditProbe#2026'},
                          headers=auth_headers(owner_client))
    assert r.status_code == 200, r.text
    uid = r.json()['user']['id']

    # 重置它的密码
    r = owner_client.put('/api/admin/accounts/' + uid,
                         json={'password': 'AuditProbe2#2026'},
                         headers=auth_headers(owner_client))
    assert r.status_code == 200, r.text

    # 站点级审计里必须能查到
    logs = owner_client.get('/api/admin/audit_logs?limit=50').json()
    actions = [x['action'] for x in logs]
    assert 'RESET_PASSWORD' in actions
    assert 'CREATE_ACCOUNT' in actions
    assert any('audit_probe_user' in (x.get('detail') or '') for x in logs)

    # 删掉临时账号
    r = owner_client.delete('/api/admin/accounts/' + uid, headers=auth_headers(owner_client))
    assert r.status_code == 200

    # 农场级审计里不应该出现站点级记录
    farm_logs = owner_client.get('/api/audit_logs?limit=50',
                                 headers={'X-Farm-Id': 'ab6ef96d39994a75b4a915a689a3409e'}).json()
    assert all(x.get('scope', 'farm') == 'farm' for x in farm_logs)


def test_farm_audit_scope_filtered(owner_client, farm_id):
    r = owner_client.get('/api/audit_logs?limit=50', headers={'X-Farm-Id': farm_id})
    assert r.status_code == 200
    for row in r.json():
        assert row['farm_id'] == farm_id


def test_failed_farm_write_is_not_logged_as_site_scope(owner_client, farm_id):
    """回归：CSRF 校验失败发生在 get_farm_ctx 之前，farm_id 同样为空。

    如果按「farm_id 为空 → 站点级」来判，农场内的越权/伪造请求会被错记成
    站点级操作，把管理员的账号审计视图淹掉。"""
    before = len(owner_client.get('/api/admin/audit_logs?limit=200').json())
    r = owner_client.post('/api/logs',
                          json={'date': '2026-01-01', 'type': '其他', 'detail': 'csrf-fail-probe'},
                          headers={'X-Farm-Id': farm_id})  # 故意不带 CSRF 头
    assert r.status_code == 403
    after = owner_client.get('/api/admin/audit_logs?limit=200').json()
    assert len(after) == before, 'CSRF 失败的农场内请求被误记成站点级操作'


def test_failed_admin_operation_is_audited(owner_client, accounts):
    """管理员操作失败也要留痕（只记成功等于给反复试探的人擦痕迹）。"""
    before = owner_client.get('/api/admin/audit_logs?limit=200').json()
    r = owner_client.put('/api/admin/accounts/deadbeef' + '0' * 24,
                         json={'password': 'Whatever#2026'},
                         headers=auth_headers(owner_client))
    assert r.status_code == 404
    after = owner_client.get('/api/admin/audit_logs?limit=200').json()
    assert len(after) == len(before) + 1
    assert after[0]['action'] == 'RESET_PASSWORD'
    assert after[0]['status'] == 404
