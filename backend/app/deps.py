# -*- coding: utf-8 -*-
"""认证依赖：解析 JWT、校验农场成员身份（数据隔离的单点收口）"""
import re

from fastapi import Depends, HTTPException, Request

from . import db, security

# 农场 id 一律 uuid4().hex（main._create_farm 生成）。用它做第一道收口：
# farm_id 会参与文件系统路径拼接（uploads 子目录、rmtree），任意字符串
# （含 `..` 这类路径片段）穿透过去就是任意目录删除/写入（审计3 P1-1）。
FARM_ID_RE = re.compile(r'^[0-9a-f]{32}$')

# 写操作（CSRF 敏感）：Cookie 鉴权时必须带双提交令牌
_MUTATING = ('POST', 'PUT', 'PATCH', 'DELETE')


def _extract_token(request: Request):
    """取 access token，并记录来源。

    来源决定要不要 CSRF 校验：
      - Bearer 头 → 设备/脚本/API 客户端，攻击者无法跨站伪造自定义头，CSRF 天然免疫；
      - Cookie    → 浏览器会自动带上，跨站请求也可能带上来，必须校验 CSRF 令牌。
    审计 2026-11-29 P3-6：令牌从 localStorage 迁到 HttpOnly Cookie 后，
    CSRF 就从"理论风险"变成必须处理的一环。
    """
    auth_header = request.headers.get('authorization', '')
    if auth_header.startswith('Bearer '):
        tok = auth_header[7:].strip()
        if tok:
            return tok, 'bearer'
    tok = request.cookies.get(security.ACCESS_COOKIE, '') or ''
    if tok:
        return tok, 'cookie'
    return '', ''


def get_current_user(request: Request) -> dict:
    token, source = _extract_token(request)
    if not token:
        raise HTTPException(401, '未登录')
    # Cookie 鉴权 + 写操作 → 校验双提交 CSRF 令牌
    if source == 'cookie' and request.method in _MUTATING:
        if not security.csrf_ok(request):
            raise HTTPException(403, 'CSRF 校验失败，请重新登录')
    try:
        payload = security.decode(token, expected='access')
    except Exception:
        raise HTTPException(401, '登录已过期，请重新登录')
    request.state.auth_source = source
    # 校验用户仍存在、token 版本未失效、会话未被登出/轮换撤销
    conn = db.get_conn()
    try:
        if security.is_session_revoked(conn, payload, token):
            raise HTTPException(401, '登录已失效，请重新登录')
        row = conn.execute('SELECT username, role, token_version FROM users WHERE id=?', (payload['sub'],)).fetchone()
    finally:
        conn.close()
    if not row:
        raise HTTPException(401, '账号不存在，请重新登录')
    if int(payload.get('ver', 0)) != int(row['token_version'] or 0):
        raise HTTPException(401, '登录已失效，请重新登录')
    return {'id': payload['sub'], 'username': payload.get('username', row['username']),
            'role': row['role'] or 'worker', 'token_version': int(row['token_version'] or 0)}


def optional_user(request: Request, enforce_csrf: bool = False) -> dict | None:
    """尽力解析当前用户，解析不出来返回 None（不抛异常）。

    审计 2026-11-29 P3-6 遗留：/api/auth/register 原来只认 Authorization 头里的
    Bearer token 来判断"是不是管理员在建号"。令牌搬进 HttpOnly Cookie 之后，
    浏览器发请求不再带那个头 → 管理员在界面上建号会被误判成匿名而 403。
    这里改成 Cookie / Bearer 两种来源都认。

    enforce_csrf=True 用于注册这类"有登录态时才允许写"的入口：
    不能因为鉴权是可选的，就把 Cookie 写请求的 CSRF 校验也一并跳过。
    """
    token, source = _extract_token(request)
    if not token:
        return None
    if enforce_csrf and source == 'cookie' and request.method in _MUTATING:
        if not security.csrf_ok(request):
            raise HTTPException(403, 'CSRF 校验失败，请重新登录')
    try:
        payload = security.decode(token, expected='access')
    except Exception:
        return None
    conn = db.get_conn()
    try:
        if security.is_session_revoked(conn, payload, token):
            return None
        row = conn.execute('SELECT id, username, role, token_version FROM users WHERE id=?',
                           (payload['sub'],)).fetchone()
    finally:
        conn.close()
    if not row:
        return None
    if int(payload.get('ver', 0)) != int(row['token_version'] or 0):
        return None
    return {'id': row['id'], 'username': row['username'], 'role': row['role'] or 'worker',
            'token_version': int(row['token_version'] or 0),
            'ver': int(payload.get('ver', 0))}


def get_farm_ctx(request: Request, user: dict = Depends(get_current_user)) -> dict:
    """从 X-Farm-Id 请求头取当前农场，并校验访问权；返回 farm_id 与角色。

    站点管理员（role=admin）可访问任意农场，权限视同 owner（能使用所有功能）；
    普通成员按 farm_members 中的角色（editor 可写日常数据 / viewer 只读）。
    """
    farm_id = request.headers.get('X-Farm-Id', '')
    if not farm_id:
        raise HTTPException(400, '缺少 X-Farm-Id 请求头')
    if not FARM_ID_RE.match(farm_id):
        raise HTTPException(404, '农场不存在')
    conn = db.get_conn()
    row = conn.execute('SELECT role FROM farm_members WHERE user_id=? AND farm_id=?',
                       (user['id'], farm_id)).fetchone()
    if row:
        role = row['role'] or 'viewer'
        # 站点管理员不论在成员表里是什么角色，都按 owner 处理：
        # 以前这里只认表里的角色，导致 admin 被加成 editor 时
        # /batches/summary 等 require_owner 接口 403，而前端却按管理员展示这些页面。
        if user.get('role') == 'admin':
            role = 'owner'
    elif user.get('role') == 'admin':
        # 审计3 P1-1：admin 也必须指向真实存在的农场。以前对 admin 完全不校验，
        # 任意 farm_id 会一路穿透到 crud 落库、fertilizer 播种、audit 记录，
        # 以及 rmtree(UPLOAD_DIR/farm_id)（/api/clear、媒体上传）等汇聚点。
        if not conn.execute('SELECT 1 FROM farms WHERE id=?', (farm_id,)).fetchone():
            conn.close()
            raise HTTPException(404, '农场不存在')
        role = 'owner'
    else:
        conn.close()
        raise HTTPException(403, '无权访问该农场')
    conn.close()
    # 审计中间件只能使用这里校验过的农场，不能直接信客户端 X-Farm-Id 头
    request.state.farm_id = farm_id
    return {'user': user, 'farm_id': farm_id, 'role': role}


def is_owner_ctx(ctx: dict) -> bool:
    """唯一的所有者判定口径（get_farm_ctx 已把站点管理员折算成 owner）"""
    return ctx.get('role') == 'owner' or (ctx.get('user') or {}).get('role') == 'admin'


def require_writer(ctx: dict):
    if ctx['role'] not in ('owner', 'editor'):
        raise HTTPException(403, '只读成员无权修改数据')


def require_owner(ctx: dict):
    if not is_owner_ctx(ctx):
        raise HTTPException(403, '仅农场管理员可进行此操作')


def require_site_admin(user: dict):
    """站点管理员判定（users.role='admin'，全局唯一）。

    放在 deps.py 而不是 main.py：audit 路由要复用，main.py 导入 audit 路由，
    放一起会成环。
    """
    if user.get('role') != 'admin':
        raise HTTPException(403, '仅管理员可操作')
