# -*- coding: utf-8 -*-
"""密码哈希（bcrypt）与 JWT 签发/校验"""
import hashlib
import hmac
import secrets
import time

import bcrypt
import jwt

from .config import ACCESS_TTL, COOKIE_SECURE, JWT_SECRET, MEDIA_TTL, REFRESH_TTL

# bcrypt 5.0 对超过 72 字节的输入直接抛 ValueError（而不是旧版的静默截断），
# 因此注册/改密/重置密码都会被 500。这里按字节截断且不切坏多字节字符。
BCRYPT_MAX_BYTES = 72

# ---------------- 会话 Cookie ----------------
# 审计 2026-11-29 P3-6：令牌原先存在 localStorage，任何一次 XSS 都能把
# access/refresh token 直接读走（XSS 能读 localStorage，也能读接口响应体，
# 所以「令牌不出现在响应体」是这条修复能成立的前提）。
# 现在 access/refresh 走 HttpOnly Cookie，JS 拿不到；media token 仍需进 URL
# （<img src>），只能留在 JS 侧，但它只授权读取图片视频，且 12 小时过期。
ACCESS_COOKIE = 'tomato_access'
REFRESH_COOKIE = 'tomato_refresh'
CSRF_COOKIE = 'tomato_csrf'


def _password_bytes(password: str) -> bytes:
    raw = (password or '').encode('utf-8')
    if len(raw) <= BCRYPT_MAX_BYTES:
        return raw
    cut = raw[:BCRYPT_MAX_BYTES]
    # 截断点可能落在多字节字符中间，去掉不完整的尾字节
    while cut:
        try:
            cut.decode('utf-8')
            break
        except UnicodeDecodeError:
            cut = cut[:-1]
    return cut


def hash_password(password: str) -> str:
    return bcrypt.hashpw(_password_bytes(password), bcrypt.gensalt()).decode('utf-8')


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(_password_bytes(password), hashed.encode('utf-8'))
    except ValueError:
        return False


def _make_token(user_id: str, username: str, ttl: int, token_type: str, version=0, sid=None) -> str:
    now = int(time.time())
    payload = {'sub': user_id, 'username': username, 'type': token_type,
               'ver': int(version or 0), 'iat': now, 'exp': now + ttl}
    if sid:
        payload['sid'] = sid
    return jwt.encode(payload, JWT_SECRET, algorithm='HS256')


def make_access(user: dict, sid=None) -> str:
    return _make_token(user['id'], user['username'], ACCESS_TTL, 'access', user.get('token_version', 0), sid)


def make_refresh(user: dict, sid=None) -> str:
    return _make_token(user['id'], user['username'], REFRESH_TTL, 'refresh', user.get('token_version', 0), sid)


def make_media(user: dict, sid=None) -> str:
    return _make_token(user['id'], user['username'], MEDIA_TTL, 'media', user.get('token_version', 0), sid)


def decode(token: str, expected: str = 'access') -> dict:
    payload = jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
    if payload.get('type') != expected:
        raise ValueError('token type mismatch')
    return payload


def token_id(payload: dict, token: str = '') -> str:
    """会话/令牌撤销标识。

    新令牌带 sid（同一次登录签发的 access/refresh/media 共用）。
    旧令牌没有 sid，退化为令牌本身的 sha256，升级后仍可被单独撤销。
    """
    return str(payload.get('sid') or hashlib.sha256((token or '').encode('utf-8')).hexdigest())


def is_session_revoked(conn, payload: dict, token: str = '') -> bool:
    return bool(conn.execute('SELECT 1 FROM revoked_sessions WHERE token_id=?',
                             (token_id(payload, token),)).fetchone())


def revoke_session(conn, payload: dict, token: str = ''):
    """撤销当前会话；access/refresh/media 使用同一 sid 时会一起失效。

    审计 2026-12-02 P2-1：撤销记录的过期时间原来取「被撤销令牌自身的 exp」——
    logout 只解码到 access（exp≈30 分钟后）时，吊销记录 30 分钟后被过期清理，
    同 sid 的 refresh（7 天）随后通过 is_session_revoked 检查，被登出的会话
    可以复活。现在取 max(令牌 exp, now+REFRESH_TTL)：同 sid 最长寿的令牌是
    refresh（签发时刻+7d ≥ 撤销时刻+7d-30min），该上界保证吊销覆盖整个会话
    生命期；记录量=活跃会话数×7 天，DELETE 清理下规模可控。
    """
    tid = token_id(payload, token)
    expires = max(float(payload.get('exp') or 0), time.time() + REFRESH_TTL)
    conn.execute('INSERT OR IGNORE INTO revoked_sessions(token_id,user_id,expires_at) VALUES(?,?,?)',
                 (tid, payload.get('sub') or '', expires))
    # 顺手清理已过期记录，避免撤销表随登录/刷新次数无限增长
    conn.execute('DELETE FROM revoked_sessions WHERE expires_at<?', (time.time(),))


# ---------------- Cookie 读写 ----------------

def cookie_secure(request) -> bool:
    """是否给 Cookie 加 Secure 属性。

    auto：请求本身是 HTTPS（含反代带的 X-Forwarded-Proto: https）才加。
    裸机 HTTP 部署时若强制加 Secure，浏览器不会回传 Cookie，登录会"成功但
    立刻掉线"，这种静默故障比没有 Secure 更难排查。
    """
    mode = (COOKIE_SECURE or 'auto').lower()
    if mode in ('1', 'true', 'yes', 'on'):
        return True
    if mode in ('0', 'false', 'no', 'off'):
        return False
    proto = (request.headers.get('x-forwarded-proto') or '').split(',')[0].strip().lower()
    if proto == 'https':
        return True
    return request.url.scheme == 'https'


def new_csrf_token() -> str:
    return secrets.token_urlsafe(24)


def set_session_cookies(response, request, access: str, refresh: str, csrf: str = ''):
    """下发会话 Cookie。access 全站有效；refresh 只在 /api/auth 下发，
    缩小它出现在服务端访问日志/代理日志里的面。"""
    secure = cookie_secure(request)
    response.set_cookie(
        ACCESS_COOKIE, access, httponly=True, samesite='strict',
        secure=secure, max_age=ACCESS_TTL, path='/')
    response.set_cookie(
        REFRESH_COOKIE, refresh, httponly=True, samesite='strict',
        secure=secure, max_age=REFRESH_TTL, path='/api/auth')
    # 双提交令牌：非 HttpOnly，前端从 document.cookie 读出来放进 X-CSRF-Token 头。
    # 跨站脚本读不到别的源的 cookie，所以拿不到这个值 → 伪造的写请求会被拦。
    response.set_cookie(
        CSRF_COOKIE, csrf or new_csrf_token(), httponly=False, samesite='strict',
        secure=secure, max_age=REFRESH_TTL, path='/')
    return response


def clear_session_cookies(response, request):
    secure = cookie_secure(request)
    for name, path in ((ACCESS_COOKIE, '/'), (REFRESH_COOKIE, '/api/auth'), (CSRF_COOKIE, '/')):
        response.delete_cookie(name, path=path, secure=secure, samesite='strict')
    return response


def csrf_ok(request) -> bool:
    """校验双提交 CSRF 令牌：Cookie 里的值必须与 X-CSRF-Token 头一致。

    两边都为空时返回 False（fail closed）——否则「没有 cookie」会被当成"匹配"。
    """
    cookie_val = request.cookies.get(CSRF_COOKIE, '') or ''
    header_val = request.headers.get('x-csrf-token', '') or ''
    if not cookie_val or not header_val:
        return False
    return hmac.compare_digest(cookie_val, header_val)
