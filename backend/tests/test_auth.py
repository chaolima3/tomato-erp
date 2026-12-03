# -*- coding: utf-8 -*-
"""认证与会话：Cookie 登录、CSRF 双提交、刷新、登出、令牌吊销。"""

from .conftest import auth_headers


def test_login_sets_httponly_cookie_and_hides_tokens(client, accounts):
    r = client.post('/api/auth/login',
                    json={'username': accounts['owner'][1], 'password': accounts['owner'][2]})
    assert r.status_code == 200, r.text
    # 响应体里不能再出现 access/refresh token —— XSS 能读响应体，
    # 令牌放进去等于 HttpOnly 白做
    assert 'access_token' not in r.json()
    assert 'refresh_token' not in r.json()
    assert r.json().get('media_token')

    cookies = {c.name: c for c in client.cookies.jar}
    assert 'tomato_access' in cookies
    assert 'tomato_refresh' in cookies
    assert 'tomato_csrf' in cookies
    # access / refresh 必须 HttpOnly（JS 读不到）；csrf 必须非 HttpOnly（前端要读）
    # http.cookiejar 把 HttpOnly 存成 _rest 里的一个键（值为 None）
    assert 'HttpOnly' in cookies['tomato_access']._rest
    assert 'HttpOnly' in cookies['tomato_refresh']._rest
    assert 'HttpOnly' not in cookies['tomato_csrf']._rest


def test_login_cookie_is_samesite_strict(client, accounts):
    client.post('/api/auth/login',
                json={'username': accounts['owner'][1], 'password': accounts['owner'][2]})
    for name in ('tomato_access', 'tomato_refresh', 'tomato_csrf'):
        c = next(x for x in client.cookies.jar if x.name == name)
        assert (c._rest.get('SameSite') or '').lower() == 'strict'


def test_wrong_password_is_401(client, accounts):
    r = client.post('/api/auth/login',
                    json={'username': accounts['owner'][1], 'password': 'definitely-wrong'})
    assert r.status_code == 401


def test_unauthenticated_request_is_401(client):
    assert client.get('/api/logs').status_code == 401


def test_cookie_auth_works(client, accounts):
    client.post('/api/auth/login',
                json={'username': accounts['owner'][1], 'password': accounts['owner'][2]})
    assert client.get('/api/auth/me').status_code == 200


def test_write_without_csrf_header_is_403(client, accounts, farm_id):
    """Cookie 鉴权的写请求必须带 CSRF 双提交令牌，否则跨站伪造就能改数据。"""
    client.post('/api/auth/login',
                json={'username': accounts['owner'][1], 'password': accounts['owner'][2]})
    r = client.post('/api/logs',
                    json={'date': '2026-01-01', 'type': '其他', 'detail': 'x'},
                    headers={'X-Farm-Id': farm_id})
    assert r.status_code == 403
    assert 'CSRF' in r.json()['detail']


def test_write_with_wrong_csrf_token_is_403(client, accounts, farm_id):
    client.post('/api/auth/login',
                json={'username': accounts['owner'][1], 'password': accounts['owner'][2]})
    r = client.post('/api/logs',
                    json={'date': '2026-01-01', 'type': '其他', 'detail': 'x'},
                    headers={'X-Farm-Id': farm_id, 'X-CSRF-Token': 'wrong-token'})
    assert r.status_code == 403


def test_write_with_correct_csrf_token_succeeds(client, accounts, farm_id):
    client.post('/api/auth/login',
                json={'username': accounts['owner'][1], 'password': accounts['owner'][2]})
    r = client.post('/api/logs',
                    json={'date': '2026-01-01', 'type': '其他', 'detail': 'csrf-ok'},
                    headers=auth_headers(client, farm_id))
    assert r.status_code == 200, r.text


def test_read_does_not_need_csrf(client, accounts, farm_id):
    client.post('/api/auth/login',
                json={'username': accounts['owner'][1], 'password': accounts['owner'][2]})
    assert client.get('/api/logs', headers={'X-Farm-Id': farm_id}).status_code == 200


def test_refresh_rotates_session(client, accounts):
    client.post('/api/auth/login',
                json={'username': accounts['owner'][1], 'password': accounts['owner'][2]})
    r = client.post('/api/auth/refresh', json={})
    assert r.status_code == 200, r.text
    assert 'access_token' not in r.json()
    assert client.get('/api/auth/me').status_code == 200


def test_refresh_without_session_is_401(client):
    assert client.post('/api/auth/refresh', json={}).status_code == 401


def test_logout_clears_cookies(client, accounts):
    client.post('/api/auth/login',
                json={'username': accounts['owner'][1], 'password': accounts['owner'][2]})
    assert client.get('/api/auth/me').status_code == 200
    r = client.post('/api/auth/logout', json={})
    assert r.status_code == 200
    # 登出后 Cookie 必须真的被删掉，否则重新打开页面就自动登录了
    assert client.get('/api/auth/me').status_code == 401


def test_password_change_invalidates_old_session(client, accounts, farm_id):
    client.post('/api/auth/login',
                json={'username': accounts['viewer'][1], 'password': accounts['viewer'][2]})
    assert client.get('/api/auth/me').status_code == 200
    r = client.put('/api/auth/password',
                   json={'old_password': accounts['viewer'][2], 'new_password': 'NewViewer#2026Test'},
                   headers=auth_headers(client, farm_id))
    assert r.status_code == 200, r.text
    # 改完密码旧会话必须立刻失效
    assert client.get('/api/auth/me').status_code == 401
    # 换回原密码，避免影响其它用例
    client.post('/api/auth/login',
                json={'username': accounts['viewer'][1], 'password': 'NewViewer#2026Test'})
    client.put('/api/auth/password',
               json={'old_password': 'NewViewer#2026Test', 'new_password': accounts['viewer'][2]},
               headers=auth_headers(client, farm_id))


def test_bearer_header_still_supported(client, accounts):
    """设备/脚本/API 客户端继续用 Authorization 头，不受 Cookie 改造影响。

    登录响应不再下发 access_token，所以脚本侧要么改用 Cookie，
    要么自己用共享密钥签 token。这里验证后者仍然可用。
    """
    import time

    import jwt

    from app.config import JWT_SECRET

    uid, username, _pw = accounts['owner']
    token = jwt.encode({'sub': uid, 'username': username, 'type': 'access', 'ver': 0,
                        'iat': int(time.time()), 'exp': int(time.time()) + 3600},
                       JWT_SECRET, algorithm='HS256')
    r = client.get('/api/auth/me', headers={'Authorization': 'Bearer ' + token})
    assert r.status_code == 200
    assert r.json()['username'] == username


def test_bearer_token_bypasses_csrf_requirement(client, accounts, farm_id):
    """Bearer 鉴权的写请求不校验 CSRF：跨站脚本无法设置自定义请求头，天然免疫。"""
    import time

    import jwt

    from app.config import JWT_SECRET

    uid, username, _pw = accounts['owner']
    token = jwt.encode({'sub': uid, 'username': username, 'type': 'access', 'ver': 0,
                        'iat': int(time.time()), 'exp': int(time.time()) + 3600},
                       JWT_SECRET, algorithm='HS256')
    r = client.post('/api/logs',
                    json={'date': '2026-01-01', 'type': '其他', 'detail': 'bearer-probe'},
                    headers={'Authorization': 'Bearer ' + token, 'X-Farm-Id': farm_id})
    assert r.status_code == 200, r.text
