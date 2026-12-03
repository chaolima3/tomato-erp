# -*- coding: utf-8 -*-
"""番茄拱棚种植管理系统 —— FastAPI 后端入口

运行：cd backend && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
"""
import csv
import datetime
import io
import json
import math
import os
import random
import re
import secrets
import shutil
import sqlite3
import tempfile
import threading
import time
import uuid
import zipfile
from collections import OrderedDict, defaultdict
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field, field_validator
from starlette.background import BackgroundTask
from starlette.middleware.gzip import GZipMiddleware

from . import audit, db, device, device_mqtt, security
from .agro import router as agro_router
from .audit import router as audit_router
from .breeding import router as breeding_router
from .config import BOOTSTRAP_OPEN, CORS_ORIGINS, DEBUG, JWT_SECRET_IS_WEAK, STATIC_DIR, UPLOAD_DIR
from .crop_models import router as crop_models_router
from .crud import router as crud_router
from .deps import get_current_user, get_farm_ctx, optional_user, require_owner, require_site_admin
from .device import router as device_router
from .experiment_metrics import metric_list, metric_meta
from .fertilizer import router as fertilizer_router
from .forecast import router as forecast_router
from .logging_setup import get_logger, setup_logging
from .media import file_router
from .media import router as media_router
from .price import router as price_router
from .tasks import router as tasks_router
from .weather import router as weather_router

log = get_logger('tomato.main')


@asynccontextmanager
async def _lifespan(_app):
    """启动：初始化库；弱密钥拒绝启动（原先用已废弃的 @app.on_event）"""
    setup_logging()
    if JWT_SECRET_IS_WEAK:
        raise RuntimeError(
            'TOMATO_JWT_SECRET 为弱值/过短，拒绝启动。'
            '请设置至少 32 位随机密钥，例如 openssl rand -hex 32'
        )
    db.seed_demo_if_empty()   # 首次启动：从 demo/tomato.db 装载演示数据（仅库不存在时）
    db.init_db()
    log.info('启动完成，数据库已就绪')
    _purge_device_readings()
    device_mqtt.start()      # 配置了 TOMATO_MQTT_BROKER 才真正启动
    yield
    device_mqtt.stop()


def _purge_device_readings():
    """启动时清一次超期原始读数（保留期 TOMATO_DEVICE_RETAIN_DAYS，默认 90 天）。"""
    try:
        conn = db.get_conn()
        try:
            n = device.purge_old_readings(conn)
            conn.commit()
        finally:
            conn.close()
        if n:
            log.info('已清理 %d 条超期传感器读数', n)
    except Exception:
        log.warning('清理传感器读数失败', exc_info=True)


app = FastAPI(
    title='番茄拱棚种植管理系统 API',
    version='0.1.0',
    docs_url='/docs' if DEBUG else None,
    redoc_url=None,
    openapi_url='/openapi.json' if DEBUG else None,
    lifespan=_lifespan,
)


@app.exception_handler(RequestValidationError)
async def _validation_error_handler(request: Request, exc: RequestValidationError):
    """把请求体校验失败转成可 JSON 序列化的 422。

    审计 16.2 #1：`area: 1e309` 被 Pydantic 解析成 inf，默认处理器的 detail 里
    带着 inf，序列化时再抛一次错 → 500。这里把所有非有限浮点降级成字符串。
    """
    errors = []
    for e in exc.errors():
        item = {'loc': list(e.get('loc', ())), 'msg': str(e.get('msg', '参数不合法')),
                'type': str(e.get('type', ''))}
        inp = e.get('input')
        item['input'] = inp if isinstance(inp, (str, int, float, bool, type(None))) and \
            not (isinstance(inp, float) and not math.isfinite(inp)) else str(inp)
        errors.append(item)
    return JSONResponse({'detail': '请求参数不合法', 'errors': errors}, status_code=422)

if JWT_SECRET_IS_WEAK:
    # 不在导入时退出，交给 startup 抛出可读错误；生产环境绝不能用占位密钥
    pass

_SENSITIVE_JSON = re.compile(
    r'("(?:password|old_password|new_password|refresh_token|access_token|media_token|token)"\s*:\s*")[^"]*(")',
    re.I,
)


def _redact_body(text: str) -> str:
    return _SENSITIVE_JSON.sub(r'\1***\2', text or '')


def _body_guard(request: Request):
    """限制 API 写请求体大小：普通 JSON 1MB，媒体上传 100MB。

    没有 Content-Length 的 chunked 写请求直接拒绝，避免绕过上限。
    """
    if request.method not in ('POST', 'PUT', 'PATCH'):
        return None
    path = request.url.path
    if not path.startswith('/api/'):
        return None
    cl = request.headers.get('content-length')
    if cl is None:
        if request.headers.get('transfer-encoding'):
            return JSONResponse({'detail': '请提供 Content-Length 后重试'}, status_code=411)
        return None
    try:
        size = int(cl)
    except ValueError:
        return JSONResponse({'detail': 'Content-Length 无效'}, status_code=400)
    limit = 100 * 1024 * 1024 if path.endswith('/media/upload') else 1024 * 1024
    if size > limit:
        return JSONResponse({'detail': '请求体过大'}, status_code=413)
    return None


# 安全响应头（防 MIME 嗅探 / 点击劫持 / Referer 泄露 token / XSS 纵深）
@app.middleware('http')
async def security_headers(request, call_next):
    blocked = _body_guard(request)
    if blocked is not None:
        return blocked
    resp = await call_next(request)
    resp.headers['X-Content-Type-Options'] = 'nosniff'
    resp.headers['X-Frame-Options'] = 'DENY'
    resp.headers['Referrer-Policy'] = 'no-referrer'
    resp.headers['Content-Security-Policy'] = (
        "default-src 'self'; img-src 'self' data: blob:; media-src 'self' blob:; "
        "script-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self' data:; "
        "connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
    )
    return resp

@app.middleware('http')
async def audit_writes(request, call_next):
    """记录写操作；只采集小请求体，密码类字段脱敏，避免鉴权前无界缓冲。"""
    blocked = _body_guard(request)
    if blocked is not None:
        return blocked
    path = request.url.path
    body_text = ''
    try:
        cl = request.headers.get('content-length')
        small = False
        if cl is not None:
            try:
                small = int(cl) <= 8192
            except ValueError:
                small = False
        if request.method in ('POST', 'PUT', 'PATCH', 'DELETE') and path.startswith('/api/') \
                and not path.startswith('/api/auth/') \
                and not path.startswith('/api/admin/') \
                and '/media/upload' not in path and small:
            raw = await request.body()
            if raw:
                body_text = _redact_body(raw.decode('utf-8', 'replace'))[:600]

            async def _replay():
                return {'type': 'http.request', 'body': raw}
            request._receive = _replay
    except Exception:
        body_text = ''
    resp = await call_next(request)
    if resp.status_code >= 500:
        log.error('服务端错误 %s %s -> %s', request.method, path, resp.status_code)
    try:
        if request.method in ('POST', 'PUT', 'PATCH', 'DELETE') and path.startswith('/api/') \
                and not path.startswith('/api/auth/') and not path.startswith('/api/audit_logs') \
                and not path.startswith('/api/admin/') \
                and resp.status_code < 500:
            # 只记已通过 get_farm_ctx 校验的农场；否则任何成员都能往别人农场写审计记录
            farm_id = getattr(request.state, 'farm_id', '')
            user = {}
            # 鉴权来源可能是 Authorization 头（设备/脚本）或 Cookie（浏览器）
            auth_header = request.headers.get('authorization', '')
            raw_token = ''
            if auth_header.startswith('Bearer '):
                raw_token = auth_header[7:]
            else:
                raw_token = request.cookies.get(security.ACCESS_COOKIE, '') or ''
            if raw_token:
                try:
                    user = security.decode(raw_token, expected='access')
                except Exception:
                    user = {}
            parts = path.strip('/').split('/')
            if user:
                detail = path + ((' | ' + body_text) if body_text else '')
                # 审计 2026-11-29 P1-1：中间件只写**农场级**记录（farm_id 已通过
                # get_farm_ctx 校验）。站点级记录（管理员建号/改密/删号）由那几个
                # 端点自己显式写，因为只有它们知道动作的业务语义。
                #
                # ⚠️ 这里不能用「farm_id 为空 → 当成站点级」：CSRF 校验失败、未登录、
                # 农场权限不足这三种情况都在 get_farm_ctx 之前/之中就返回了，
                # farm_id 同样为空。照那样判，农场内的越权尝试会被错记成站点级
                # 操作，把管理员的账号审计视图淹掉。
                if farm_id:
                    audit.record(farm_id, user.get('sub', ''), user.get('username', ''),
                                 request.method, parts[1] if len(parts) > 1 else '',
                                 parts[2] if len(parts) > 2 else '', resp.status_code, detail[:900],
                                 request.client.host if request.client else '', scope='farm')
    except Exception:
        log.warning('审计日志写入失败 path=%s', path, exc_info=True)
    return resp


if CORS_ORIGINS:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=['*'],
        allow_headers=['*'],
    )

# 弱网首屏：前端主包与 CSS 合计 1.3MB，不压缩在 2G/3G 下要等很久。
# 只压文本类（minimum_size 提到 1KB，避免压缩小响应反而变大）。
app.add_middleware(GZipMiddleware, minimum_size=1024)




# ---------------- Schemas ----------------

class RegisterIn(BaseModel):
    # 审计 2026-12-02 P2-2：无上限的 username 会全文进登录限速键（4096 条 × 1MB
    # body 可把单进程内存放大到 GB 级），password 过长也会白耗 bcrypt 前处理。
    username: str = Field(max_length=64)
    password: str = Field(max_length=128)
    farm_id: str = ''       # 管理员创建成员时可直接分配农场
    member_role: str = 'editor'  # editor | viewer


class LoginIn(BaseModel):
    username: str = Field(max_length=64)
    password: str = Field(max_length=128)


class RefreshIn(BaseModel):
    # Cookie 鉴权时前端不再带 refresh_token（它在 HttpOnly Cookie 里）；
    # 保留字段供设备/脚本等无 Cookie 环境的 API 客户端使用。
    refresh_token: str = ''


class FarmIn(BaseModel):
    """农场设置。面积/经纬度/棚温差的取值范围必须卡死：

    审计 16.2 #1 —— area: 1e309 会以 inf 落库，之后 /api/auth/me、/api/farms、
    /api/auth/login 全部 500（JSON 序列化拒绝 inf），等于把管理端锁死。
    """
    name: str
    area: float = 1.0
    lat: float = 39.9
    lon: float = 116.4
    greenhouse_delta: float = 3.0

    @field_validator('name')
    @classmethod
    def _name_ok(cls, v):
        v = (v or '').strip()
        if not v:
            raise ValueError('农场名称不能为空')
        if len(v) > 60:
            raise ValueError('农场名称最多 60 个字符')
        return v

    @field_validator('area')
    @classmethod
    def _area_ok(cls, v):
        if v is None or not math.isfinite(v) or v <= 0 or v > 100000:
            raise ValueError('面积必须是 0~100000 亩之间的有限数字')
        return round(float(v), 4)

    @field_validator('lat')
    @classmethod
    def _lat_ok(cls, v):
        if v is None or not math.isfinite(v) or v < -90 or v > 90:
            raise ValueError('纬度必须在 -90~90 之间')
        return float(v)

    @field_validator('lon')
    @classmethod
    def _lon_ok(cls, v):
        if v is None or not math.isfinite(v) or v < -180 or v > 180:
            raise ValueError('经度必须在 -180~180 之间')
        return float(v)

    @field_validator('greenhouse_delta')
    @classmethod
    def _delta_ok(cls, v):
        if v is None or not math.isfinite(v) or v < -20 or v > 20:
            raise ValueError('棚内增温必须在 -20~20 ℃ 之间')
        return round(float(v), 2)


class MemberIn(BaseModel):
    username: str
    role: str = 'viewer'  # editor | viewer


class PasswordIn(BaseModel):
    password: str = Field(max_length=128)


class PasswordChangeIn(BaseModel):
    old_password: str = Field(max_length=128)
    new_password: str = Field(max_length=128)


# ---------------- 登录限速（进程内滑动窗口） ----------------

_FAIL_WINDOW = 600      # 10 分钟
_FAIL_MAX = 5           # 同一 IP+用户名 10 分钟内最多 5 次失败
# 纯 IP 维度的阈值：同一 IP 允许尝试的用户名更多（共用 NAT / 手机上多人登录），
# 但足以拦住「轮换用户名爆破」。
_FAIL_MAX_IP = 30
# 条目数上限。审计 2026-11-29 P2-2：过去 _failures 是无上限 dict，而清理只发生在
# 「该 key 被再次查询」或「登录成功」时。攻击者轮换用户名 → 每个 "IP|用户名"
# 生成一个永不过期的条目，内存被慢慢撑大。这里给条目数封顶并做定期清扫。
_FAIL_MAX_KEYS = 4096

_failures = OrderedDict()
_fail_lock = threading.Lock()


def _sweep_expired(now: float):
    """丢弃窗口外的条目（只在该 key 被访问时清理，所以需要主动扫一遍）。"""
    dead = [k for k, arr in _failures.items()
            if not any(now - t < _FAIL_WINDOW for t in arr)]
    for k in dead:
        _failures.pop(k, None)


def _trim_keys():
    """条目数超上限时按「最久未使用」淘汰（LRU）。"""
    while len(_failures) > _FAIL_MAX_KEYS:
        _failures.popitem(last=False)


def _fail_key(request: Request, username: str) -> str:
    ip = request.client.host if request.client else '?'
    # 审计 2026-12-02 P2-2：防御纵深——即便上游校验被绕过，用户名全文进键
    # 也只占 64 字符上限，限速表无法被超长字段撑大。
    return ip + '|' + (username or '').strip().lower()[:64]


def _fail_key_ip(request: Request) -> str:
    """纯 IP 维度：审计 H5——只按 IP+用户名计数，轮换用户名即可无限尝试。"""
    ip = request.client.host if request.client else '?'
    return ip + '|*'


def _is_blocked(key: str) -> bool:
    now = time.time()
    with _fail_lock:
        arr = [t for t in _failures.get(key, []) if now - t < _FAIL_WINDOW]
        if arr:
            _failures[key] = arr
            _failures.move_to_end(key)
        else:
            _failures.pop(key, None)
        return len(arr) >= _FAIL_MAX


def _is_blocked_ip(key: str) -> bool:
    now = time.time()
    with _fail_lock:
        arr = [t for t in _failures.get(key, []) if now - t < _FAIL_WINDOW]
        if arr:
            _failures[key] = arr
            _failures.move_to_end(key)
        else:
            _failures.pop(key, None)
        return len(arr) >= _FAIL_MAX_IP


def _record_failure(key: str):
    now = time.time()
    with _fail_lock:
        arr = [t for t in _failures.get(key, []) if now - t < _FAIL_WINDOW]
        arr.append(now)
        _failures[key] = arr
        _failures.move_to_end(key)
        # 定期清扫过期条目 + LRU 封顶，避免内存被"轮换用户名"撑大
        if len(_failures) > _FAIL_MAX_KEYS // 2:
            _sweep_expired(now)
            _trim_keys()


def _clear_failures(key: str):
    with _fail_lock:
        _failures.pop(key, None)


# ---------------- 认证 ----------------

def _tokens(user: dict, sid: str = '') -> dict:
    """签发令牌。

    审计 2026-11-29 P3-6：access/refresh 不再放进响应体（XSS 能读响应体，
    放进去等于没做 HttpOnly），改由 set_session_cookies 写进 HttpOnly Cookie。
    media_token 仍需拼进 <img src="?t=...">，只能留在响应体；
    它只授权读取图片视频，12 小时过期，风险面被限制在"读媒体"这一件事上。
    sid 把同一次登录的 access/refresh/media 绑在一起，登出或刷新时统一撤销。
    """
    sid = sid or uuid.uuid4().hex
    return {
        'access_token': security.make_access(user, sid),
        'refresh_token': security.make_refresh(user, sid),
        'media_token': security.make_media(user, sid),
        'token_type': 'bearer',
    }


def _list_farms(user_id: str):
    conn = db.get_conn()
    rows = conn.execute(
        'SELECT f.id, f.name, f.area, f.lat, f.lon, f.greenhouse_delta, f.created_at, m.role '
        'FROM farms f JOIN farm_members m ON m.farm_id=f.id '
        'WHERE m.user_id=? ORDER BY f.created_at, f.id', (user_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def _create_farm(conn, user_id: str, name: str, area, lat, lon, delta) -> dict:
    """建农场 + 设为 owner + 自动开「第1茬」，返回农场摘要"""
    farm_id = uuid.uuid4().hex
    now = datetime.datetime.now().isoformat(timespec='seconds')
    conn.execute('INSERT INTO farms(id,name,area,lat,lon,greenhouse_delta,created_at) VALUES(?,?,?,?,?,?,?)',
                 (farm_id, name, area, lat, lon, delta, now))
    conn.execute('INSERT INTO farm_members(user_id,farm_id,role) VALUES(?,?,?)',
                 (user_id, farm_id, 'owner'))
    conn.execute('INSERT INTO batches(id,farm_id,name,start_date,end_date,status,note,remain_value) '
                 'VALUES(?,?,?,?,?,?,?,?)',
                 (uuid.uuid4().hex, farm_id, '第1茬', now[:10], '', 'active', '', 0))
    return {'id': farm_id, 'name': name, 'role': 'owner'}


@app.post('/api/auth/register')
def register(body: RegisterIn, request: Request):
    """创建账号。

    - 全新系统（无任何管理员）：仅当 TOMATO_BOOTSTRAP_OPEN=1 时允许注册首个账号（自动成为管理员）
    - 已有管理员后：仅管理员可创建成员账号（worker），可直接分配农场与角色
    公网部署推荐用 create_admin.py 在服务器本地创建管理员，避免首账号被抢注。
    """
    rk = _fail_key(request, body.username)
    if _is_blocked(rk):
        raise HTTPException(429, '尝试次数过多，请 10 分钟后再试')
    username = body.username.strip()
    if len(username) < 2:
        raise HTTPException(400, '用户名至少 2 个字符')
    if len(body.password) < 8:
        raise HTTPException(400, '密码至少 8 位')
    # 审计 2026-11-29 P3-6 遗留：原来只认 Authorization 头里的 Bearer token，
    # 令牌搬进 HttpOnly Cookie 后浏览器不再带那个头 → 管理员在界面上建号
    # 会被当成匿名而 403。这里 Cookie / Bearer 两种来源都认。
    # 必须在 BEGIN IMMEDIATE 之前解析：它自己会开连接，
    # 在写锁事务里再开连接读库会撞 SQLite 的写锁（database is locked）。
    actor = optional_user(request, enforce_csrf=True)
    conn = db.get_conn()
    try:
        # 审计3：has_admin 判定与 INSERT 之间无锁，空库并发注册（BOOTSTRAP_OPEN=1）
        # 会双双读 has_admin=0 → 产生两个 admin。立即拿写锁把「判角色→插用户→建成员」
        # 收进同一个事务（crud._begin_immediate 同款手法）。
        if not conn.in_transaction:
            conn.execute('BEGIN IMMEDIATE')
        has_admin = conn.execute("SELECT COUNT(*) FROM users WHERE role='admin'").fetchone()[0]
        if has_admin:
            # optional_user 已校验过 token_version（改密/删除/吊销的旧 token 解析不出来）
            if not actor or actor['role'] != 'admin':
                raise HTTPException(403, '仅管理员可创建成员账号')
        elif not BOOTSTRAP_OPEN:
            raise HTTPException(403, '系统未初始化：请在服务器上运行 create_admin.py 创建管理员')
        exists = conn.execute('SELECT id FROM users WHERE lower(username)=lower(?)',
                              (username,)).fetchone()
        if exists:
            _record_failure(rk)
            raise HTTPException(400, '用户名已存在')
        role = 'admin' if not has_admin else 'worker'
        user_id = uuid.uuid4().hex
        conn.execute('INSERT INTO users(id,username,password_hash,created_at,role) VALUES(?,?,?,?,?)',
                     (user_id, username, security.hash_password(body.password),
                      datetime.datetime.now().isoformat(timespec='seconds'), role))
        farm_id = ''
        if has_admin and body.farm_id:
            farm = conn.execute('SELECT id FROM farms WHERE id=?', (body.farm_id,)).fetchone()
            if farm:
                mrole = body.member_role if body.member_role in ('editor', 'viewer') else 'editor'
                dup = conn.execute('SELECT 1 FROM farm_members WHERE user_id=? AND farm_id=?',
                                   (user_id, body.farm_id)).fetchone()
                if not dup:
                    conn.execute('INSERT INTO farm_members(user_id,farm_id,role) VALUES(?,?,?)',
                                 (user_id, body.farm_id, mrole))
                farm_id = body.farm_id
        conn.commit()
    finally:
        conn.close()
    _clear_failures(rk)
    # 审计 2026-11-29 P1-1：管理员建号也是站点级安全操作，同样要留痕。
    # 首个账号（bootstrap 引导）没有操作人，不记站点级审计。
    if actor and actor.get('role') == 'admin':
        audit.record('', actor['id'], actor['username'], 'CREATE_ACCOUNT', 'admin/accounts', user_id,
                     200, '管理员创建账号：%s（角色 %s）' % (username, role),
                     request.client.host if request.client else '', scope='site')
    return {'user': {'id': user_id, 'username': username, 'role': role}, 'farm_id': farm_id}


@app.post('/api/auth/login')
def login(body: LoginIn, request: Request, response: Response):
    rk = _fail_key(request, body.username)
    ik = _fail_key_ip(request)
    # 审计 H5：只按 IP+用户名计数时，轮换用户名即可绕过限速无限尝试。
    # 现在再叠一层纯 IP 维度（阈值放宽 6 倍，避免多人共用 NAT 时误锁）。
    if _is_blocked(rk) or _is_blocked_ip(ik):
        raise HTTPException(429, '尝试次数过多，请 10 分钟后再试')
    conn = db.get_conn()
    row = conn.execute('SELECT * FROM users WHERE lower(username)=lower(?)',
                       (body.username.strip(),)).fetchone()
    conn.close()
    if not row or not security.verify_password(body.password, row['password_hash']):
        _record_failure(rk)
        _record_failure(ik)
        raise HTTPException(401, '用户名或密码错误')
    _clear_failures(rk)
    _clear_failures(ik)
    user = {'id': row['id'], 'username': row['username'], 'role': row['role'] or 'worker',
            'token_version': int(row['token_version'] or 0)}
    tk = _tokens(user)
    # access/refresh 走 HttpOnly Cookie（JS 读不到），media_token 留在响应体
    security.set_session_cookies(response, request, tk['access_token'], tk['refresh_token'])
    return {'media_token': tk['media_token'], 'user': user, 'farms': _list_farms(user['id'])}


@app.post('/api/auth/refresh')
def refresh(body: RefreshIn, request: Request, response: Response):
    """用 refresh token 换新令牌。

    审计 2026-11-29 P3-6：refresh token 从请求体改为 HttpOnly Cookie
    （Path=/api/auth，缩小它出现在日志里的面）。仍保留请求体作为兼容入口，
    供设备/脚本这类无 Cookie 环境的 API 客户端使用。
    """
    raw = (request.cookies.get(security.REFRESH_COOKIE) or body.refresh_token or '').strip()
    if not raw:
        raise HTTPException(401, '登录已过期，请重新登录')
    try:
        payload = security.decode(raw, expected='refresh')
    except Exception:
        raise HTTPException(401, '登录已过期，请重新登录')
    # 校验用户仍存在、token 版本未失效、会话未被登出/轮换撤销
    conn = db.get_conn()
    try:
        # 立即拿写锁：两个并发 refresh 不能同时通过"未撤销"检查，
        # 否则同一个旧 refresh 会被重放成两个新会话。
        conn.execute('BEGIN IMMEDIATE')
        if security.is_session_revoked(conn, payload, raw):
            raise HTTPException(401, '登录已失效，请重新登录')
        row = conn.execute('SELECT id, username, role, token_version FROM users WHERE id=?',
                           (payload['sub'],)).fetchone()
        if not row:
            raise HTTPException(401, '账号不存在，请重新登录')
        if int(payload.get('ver', 0)) != int(row['token_version'] or 0):
            raise HTTPException(401, '登录已失效，请重新登录')
        user = {'id': row['id'], 'username': row['username'], 'role': row['role'] or 'worker',
                'token_version': int(row['token_version'] or 0)}
        # 每次刷新都换新 sid，并撤销旧 sid：旧 refresh 不能重放，
        # 同一会话的旧 access/media 也一起失效。
        tk = _tokens(user, uuid.uuid4().hex)
        security.revoke_session(conn, payload, raw)
        conn.commit()
    finally:
        conn.close()
    # 审计 2026-11-30 L7：保留现有 CSRF 双提交值——每次 refresh 都轮换 CSRF cookie
    # 会与在途写请求竞态（旧 X-CSRF-Token 头 + 新 cookie → 403 → 前端强制登出，
    # 用户丢失未保存表单）。双提交模式本无轮换必要。
    security.set_session_cookies(response, request, tk['access_token'], tk['refresh_token'],
                                 csrf=request.cookies.get(security.CSRF_COOKIE, ''))
    return {'media_token': tk['media_token']}


@app.post('/api/auth/logout')
def logout(request: Request, response: Response):
    """主动登出：撤销当前会话并清掉服务端下发的 Cookie。

    审计 2026-11-30：以前只清 Cookie，不吊销令牌。被复制走的 access/refresh
    在登出后仍能继续使用，refresh 还能反复重放。现在按 sid 撤销整个会话。
    """
    candidates = []
    auth_header = request.headers.get('authorization', '')
    if auth_header.startswith('Bearer '):
        candidates.append((auth_header[7:].strip(), 'access'))
    candidates.append((request.cookies.get(security.ACCESS_COOKIE, '') or '', 'access'))
    candidates.append((request.cookies.get(security.REFRESH_COOKIE, '') or '', 'refresh'))
    payload = None
    raw = ''
    for token, expected in candidates:
        if not token:
            continue
        try:
            payload = security.decode(token, expected=expected)
            raw = token
            break
        except Exception:
            continue
    # logout 保持幂等：SameSite=Strict 已阻断跨站 Cookie，这里不因 CSRF 失败
    # 返回 403（前端拦截器会再次调用 logout 形成递归）；有有效令牌就撤销会话。
    if payload:
        conn = db.get_conn()
        try:
            security.revoke_session(conn, payload, raw)
            conn.commit()
        finally:
            conn.close()
    security.clear_session_cookies(response, request)
    return {'ok': True}


@app.get('/api/auth/me')
def me(user: dict = Depends(get_current_user)):
    return {**user, 'farms': _list_farms(user['id'])}


@app.put('/api/auth/password')
def change_password(body: PasswordChangeIn, user: dict = Depends(get_current_user)):
    """成员自助修改密码：校验旧密码，新密码至少 8 位；改完旧 token/refresh 全部失效"""
    if len(body.new_password or '') < 8:
        raise HTTPException(400, '新密码至少 8 位')
    conn = db.get_conn()
    try:
        row = conn.execute('SELECT password_hash FROM users WHERE id=?', (user['id'],)).fetchone()
        if not row or not security.verify_password(body.old_password, row['password_hash']):
            raise HTTPException(400, '旧密码不正确')
        conn.execute('UPDATE users SET password_hash=?, token_version=COALESCE(token_version,0)+1 '
                     'WHERE id=?', (security.hash_password(body.new_password), user['id']))
        conn.commit()
    finally:
        conn.close()
    return {'ok': True}


# ---------------- 农场 ----------------

@app.get('/api/farms')
def my_farms(user: dict = Depends(get_current_user)):
    return _list_farms(user['id'])


@app.post('/api/farms')
def create_farm(body: FarmIn, user: dict = Depends(get_current_user)):
    if user['role'] != 'admin':
        raise HTTPException(403, '仅管理员可创建农场')
    name = body.name.strip()
    if not name:
        raise HTTPException(400, '农场名称不能为空')
    conn = db.get_conn()
    try:
        farm = _create_farm(conn, user['id'], name, body.area, body.lat, body.lon, body.greenhouse_delta)
        conn.commit()
    finally:
        conn.close()
    return farm


@app.put('/api/farms/{farm_id}')
def update_farm(farm_id: str, body: FarmIn, ctx: dict = Depends(get_farm_ctx)):
    if ctx['farm_id'] != farm_id:
        raise HTTPException(403, '无权访问该农场')
    require_owner(ctx)  # 农场设置仅管理员/农场主可改
    conn = db.get_conn()
    try:
        old = conn.execute('SELECT * FROM farms WHERE id=?', (farm_id,)).fetchone()
        if not old:
            raise HTTPException(404, '农场不存在')
        # 审计 H4：以前是全量写入，`PUT {"name": "x"}` 会把面积/经纬度/增温
        # 静默重置成模型默认值（1 亩 / 北京 / +3℃），而 GDD、病虫预警、
        # 气象灾害、产销预测全部依赖这几个数 —— 「数据看着正常但全错」。
        # 现在只更新请求体里真正给出的字段。
        given = body.model_fields_set
        name = body.name.strip() if 'name' in given else old['name']
        area = body.area if 'area' in given else old['area']
        lat = body.lat if 'lat' in given else old['lat']
        lon = body.lon if 'lon' in given else old['lon']
        delta = body.greenhouse_delta if 'greenhouse_delta' in given else old['greenhouse_delta']
        conn.execute('UPDATE farms SET name=?, area=?, lat=?, lon=?, greenhouse_delta=? WHERE id=?',
                     (name, area, lat, lon, delta, farm_id))
        conn.commit()
    finally:
        conn.close()
    return {'ok': True}


@app.delete('/api/farms/{farm_id}')
def delete_farm(farm_id: str, user: dict = Depends(get_current_user)):
    """删除农场（站点管理员或农场 owner）：级联删除全部业务数据、茬期与媒体文件"""
    # 审计3 P1-1：farm_id 来自路径参数且不走 get_farm_ctx，以前不校验存在性——
    # admin 传 `..` 会穿透到第 613 行的 rmtree(UPLOAD_DIR/farm_id) 删掉整个 data 目录。
    if not re.fullmatch(r'[0-9a-f]{32}', farm_id or ''):
        raise HTTPException(404, '农场不存在')
    conn = db.get_conn()
    try:
        if not conn.execute('SELECT 1 FROM farms WHERE id=?', (farm_id,)).fetchone():
            raise HTTPException(404, '农场不存在')
        m = conn.execute('SELECT role FROM farm_members WHERE user_id=? AND farm_id=?',
                         (user['id'], farm_id)).fetchone()
        is_owner = bool(m and m['role'] == 'owner')
        if user.get('role') != 'admin' and not is_owner:
            raise HTTPException(403, '仅农场管理员可删除农场')
        for t in FARM_CASCADE_TABLES:
            conn.execute('DELETE FROM %s WHERE farm_id=?' % t, (farm_id,))
        conn.execute('DELETE FROM farm_members WHERE farm_id=?', (farm_id,))
        conn.execute('DELETE FROM farms WHERE id=?', (farm_id,))
        conn.commit()
    finally:
        conn.close()
    shutil.rmtree(os.path.join(UPLOAD_DIR, farm_id), ignore_errors=True)
    return {'ok': True}


# ---------------- 农场成员管理 ----------------

@app.get('/api/farms/{farm_id}/members')
def list_members(farm_id: str, ctx: dict = Depends(get_farm_ctx)):
    if ctx['farm_id'] != farm_id:
        raise HTTPException(403, '无权访问该农场')
    conn = db.get_conn()
    try:
        rows = conn.execute(
            'SELECT u.id, u.username, m.role, u.created_at '
            'FROM farm_members m JOIN users u ON u.id=m.user_id '
            'WHERE m.farm_id=? ORDER BY CASE m.role WHEN "owner" THEN 0 ELSE 1 END, u.created_at',
            (farm_id,)).fetchall()
    finally:
        conn.close()
    return [dict(r) for r in rows]


@app.post('/api/farms/{farm_id}/members')
def add_member(farm_id: str, body: MemberIn, ctx: dict = Depends(get_farm_ctx)):
    if ctx['farm_id'] != farm_id:
        raise HTTPException(403, '无权访问该农场')
    require_owner(ctx)
    if body.role not in ('editor', 'viewer'):
        raise HTTPException(400, '角色只能是 editor 或 viewer')
    conn = db.get_conn()
    try:
        u = conn.execute('SELECT id FROM users WHERE lower(username)=lower(?)',
                         (body.username.strip(),)).fetchone()
        if not u:
            raise HTTPException(404, '用户不存在，请确认对方已注册')
        dup = conn.execute('SELECT 1 FROM farm_members WHERE user_id=? AND farm_id=?',
                           (u['id'], farm_id)).fetchone()
        if dup:
            raise HTTPException(400, '该用户已是农场成员')
        conn.execute('INSERT INTO farm_members(user_id,farm_id,role) VALUES(?,?,?)',
                     (u['id'], farm_id, body.role))
        conn.commit()
    finally:
        conn.close()
    return {'ok': True}


@app.put('/api/farms/{farm_id}/members/{member_user_id}')
def update_member(farm_id: str, member_user_id: str, body: MemberIn, ctx: dict = Depends(get_farm_ctx)):
    if ctx['farm_id'] != farm_id:
        raise HTTPException(403, '无权访问该农场')
    require_owner(ctx)
    if body.role not in ('editor', 'viewer'):
        raise HTTPException(400, '角色只能是 editor 或 viewer')
    conn = db.get_conn()
    try:
        row = conn.execute('SELECT role FROM farm_members WHERE user_id=? AND farm_id=?',
                           (member_user_id, farm_id)).fetchone()
        if not row:
            raise HTTPException(404, '成员不存在')
        if row['role'] == 'owner':
            raise HTTPException(400, '不能修改农场所有者的角色')
        conn.execute('UPDATE farm_members SET role=? WHERE user_id=? AND farm_id=?',
                     (body.role, member_user_id, farm_id))
        conn.commit()
    finally:
        conn.close()
    return {'ok': True}


@app.delete('/api/farms/{farm_id}/members/{member_user_id}')
def remove_member(farm_id: str, member_user_id: str, ctx: dict = Depends(get_farm_ctx)):
    if ctx['farm_id'] != farm_id:
        raise HTTPException(403, '无权访问该农场')
    require_owner(ctx)
    conn = db.get_conn()
    try:
        row = conn.execute('SELECT role FROM farm_members WHERE user_id=? AND farm_id=?',
                           (member_user_id, farm_id)).fetchone()
        if not row:
            raise HTTPException(404, '成员不存在')
        if row['role'] == 'owner':
            raise HTTPException(400, '不能移除农场所有者')
        conn.execute('DELETE FROM farm_members WHERE user_id=? AND farm_id=?',
                     (member_user_id, farm_id))
        conn.commit()
    finally:
        conn.close()
    return {'ok': True}


# ---------------- 茬期核算 ----------------

@app.get('/api/batches/summary')
def batch_summary(ctx: dict = Depends(get_farm_ctx)):
    require_owner(ctx)
    conn = db.get_conn()
    try:
        farm = conn.execute('SELECT area FROM farms WHERE id=?', (ctx['farm_id'],)).fetchone()
        area = float(farm['area'] or 1) if farm else 1.0
        # 库存估值（农场级）：按移动加权均价口径，作为「存货资产」与收茬剩余价值预填的依据
        stock_value = float(conn.execute(
            'SELECT COALESCE(SUM(COALESCE(stock,0)*COALESCE(avg_cost,COALESCE(price,0))),0) '
            'FROM inventory WHERE farm_id=?', (ctx['farm_id'],)).fetchone()[0] or 0)
        batches = conn.execute('SELECT * FROM batches WHERE farm_id=? ORDER BY start_date',
                               (ctx['farm_id'],)).fetchall()
        out = []
        for b in batches:
            exp = conn.execute('SELECT COALESCE(SUM(amount),0) FROM expenses WHERE farm_id=? AND batch_id=?',
                               (ctx['farm_id'], b['id'])).fetchone()[0] or 0
            exp_cash = conn.execute(
                'SELECT COALESCE(SUM(amount),0) FROM expenses WHERE farm_id=? AND batch_id=? '
                'AND COALESCE(is_cash,1)=1 AND COALESCE(paid,1)=1',
                (ctx['farm_id'], b['id'])).fetchone()[0] or 0
            payable_out = conn.execute(
                'SELECT COALESCE(SUM(amount),0) FROM expenses WHERE farm_id=? AND batch_id=? '
                'AND COALESCE(payable,0)=1 AND COALESCE(paid,1)=0',
                (ctx['farm_id'], b['id'])).fetchone()[0] or 0
            inc = conn.execute('SELECT COALESCE(SUM(amount),0) FROM incomes WHERE farm_id=? AND batch_id=?',
                               (ctx['farm_id'], b['id'])).fetchone()[0] or 0
            # 实收：已到账的钱。老数据可能没有 received_amount，按「已结清则全额」兜底。
            inc_received = conn.execute(
                'SELECT COALESCE(SUM(CASE WHEN received_amount IS NOT NULL THEN received_amount '
                'WHEN COALESCE(paid,1)=1 THEN amount ELSE 0 END),0) '
                'FROM incomes WHERE farm_id=? AND batch_id=?',
                (ctx['farm_id'], b['id'])).fetchone()[0] or 0
            usg = conn.execute('SELECT COALESCE(SUM(amount),0) FROM usages WHERE farm_id=? AND batch_id=?',
                               (ctx['farm_id'], b['id'])).fetchone()[0] or 0
            # 消耗制口径：采购=存货资产（不计当期成本），领用=消耗成本。
            # 采购自动生成的开销（source='purchase'）从「直接成本」中剔除，避免囤货压利润。
            purchase_sourced = conn.execute(
                "SELECT COALESCE(SUM(amount),0) FROM expenses WHERE farm_id=? AND batch_id=? "
                "AND source='purchase'", (ctx['farm_id'], b['id'])).fetchone()[0] or 0
            direct_expense = float(exp) - float(purchase_sourced)
            consumed_cost = float(usg)
            cost_consumption = round(direct_expense + consumed_cost, 2)
            hw = conn.execute('SELECT COALESCE(SUM(weight),0) FROM harvests WHERE farm_id=? AND batch_id=?',
                              (ctx['farm_id'], b['id'])).fetchone()[0] or 0
            gw = conn.execute("SELECT COALESCE(SUM(weight),0) FROM harvests WHERE farm_id=? AND batch_id=? "
                              "AND COALESCE(grade,'统货')<>'次果'",
                              (ctx['farm_id'], b['id'])).fetchone()[0] or 0
            remain = float(b['remain_value'] or 0)
            actual_cost = max(0.0, exp - remain)
            harvest_weight = float(hw)
            good_rate = round(float(gw) / harvest_weight * 100, 1) if harvest_weight else 0
            # 亩均分母：优先本茬「实际种植面积」，未填回退农场面积并标注口径。
            # 以前一律按农场面积，棚内只种了部分地块时亩产/亩成本被稀释且无法解释。
            planted_area = float(b['planted_area'] or 0)
            area_basis = 'batch' if planted_area > 0 else 'farm'
            area_used = planted_area if planted_area > 0 else area
            inc_received_f = float(inc_received)
            # 应收未收 = 应收 − 实收。超收（实收 > 应收）不能静默截成 0：
            # 以前 max(0,...) 会把「收了 130 却只记 100 收入」掩盖成"自洽"，
            # bridge 的 residual 再兜一刀，用户永远看不出账不平。
            receivable = round(float(inc) - inc_received_f, 2)
            over_received = round(max(0.0, -receivable), 2)
            receivable = round(max(0.0, receivable), 2)
            noncash = round(float(exp) - float(exp_cash), 2)
            book_profit = float(inc) - float(exp)
            cash_profit = round(inc_received_f - float(exp_cash), 2)
            complete_profit = float(inc) - actual_cost
            out.append({
                'id': b['id'], 'name': b['name'], 'status': b['status'],
                'start_date': b['start_date'], 'end_date': b['end_date'],
                'area': area,
                'planted_area': planted_area or None,
                'area_basis': area_basis,
                'expense': exp, 'expense_cash': exp_cash,
                'expense_noncash': noncash, 'payable_outstanding': payable_out,
                'income': inc, 'income_received': round(inc_received_f, 2),
                'receivable_outstanding': receivable,
                # 超收单独暴露：出现非 0 说明录入数据本身矛盾，需要人工核账
                'over_received': over_received,
                'usage_amount': usg, 'remain_value': remain,
                'remain_excess': round(max(0.0, remain - exp), 2),
                # 消耗制口径：存货资产 / 领用消耗 / 消耗制成本与利润
                'purchase_total': round(float(purchase_sourced), 2),
                'direct_expense': round(direct_expense, 2),
                'consumed_cost': round(consumed_cost, 2),
                'cost_consumption': cost_consumption,
                'profit_consumption': round(float(inc) - cost_consumption, 2),
                'stock_value_farm': round(stock_value, 2),
                'actual_cost': actual_cost,
                'profit': complete_profit,     # 完全成本净利润（扣除剩余价值）
                'book_profit': book_profit,    # 账面盈亏
                # 现金口径 = 实收 − 已付现支出（赊账未收回的不算进兜里的钱）
                'cash_profit': cash_profit,
                # 桥接：让三口径的差额可以对着念出来，而不是让用户自己猜
                # 完全成本 = 账面 + 剩余价值；现金 = 账面 − 应收未收 + 非现金/未付支出
                'bridge': {
                    'book_to_complete': {'label': '加回剩余价值（未消耗的库存与期初投入）',
                                         'value': round(remain, 2)},
                    'book_to_cash': [
                        {'label': '减：应收未收（赊账还没到钱）', 'value': round(-receivable, 2)},
                        {'label': '加：非现金/未付支出（还没掏钱的部分）', 'value': round(noncash, 2)},
                    ],
                    'residual': round(cash_profit - (book_profit - receivable + noncash), 2),
                },
                'harvest_weight': harvest_weight, 'good_weight': float(gw),
                'good_rate': good_rate,
                'yield_per_mu': round(harvest_weight / area_used, 1) if area_used else 0,
                'income_per_mu': round(inc / area_used, 2) if area_used else 0,
                'cost_per_mu': round(actual_cost / area_used, 2) if area_used else 0,
                'profit_per_mu': round(complete_profit / area_used, 2) if area_used else 0,
                'expected_yield': b['expected_yield'],
            })
    finally:
        conn.close()
    return out


@app.get('/api/health')
def health():
    """健康检查：必须真的碰一次库，否则库锁死/损坏时 Docker HEALTHCHECK 仍会通过"""
    try:
        conn = db.get_conn()
        try:
            conn.execute('SELECT 1').fetchone()
        finally:
            conn.close()
    except Exception:
        raise HTTPException(503, '数据库不可用')
    return {'ok': True}


# ---------------- 数据导出 / 备份 ----------------

# 删农场/清空数据的唯一权威表清单（以前两处各写一份，漏了 purchase_templates 和版本表）
FARM_CASCADE_TABLES = [
    'expenses', 'incomes', 'income_payments', 'logs', 'inventory', 'contacts', 'media',
    'varieties', 'usages', 'experiments', 'experiment_treatments', 'experiment_plots',
    'experiment_obs', 'stage_records', 'tasks', 'environment', 'pest_scouting',
    'pest_treatments', 'harvests', 'fertigations', 'plots', 'plot_rotations',
    'task_templates', 'purchase_templates', 'inventory_purchases', 'audit_logs',
    'handovers', 'schedules', 'fertilizer_recipe_items', 'fertilizer_recipe_versions',
    'fertilizer_recipes', 'fertilizer_materials', 'batches', 'devices', 'device_readings',
    'breeding_lines', 'breeding_crosses', 'breeding_selections', 'breeding_goals',
]
# 清空业务数据：保留茬期、地块、模板、审计日志与传感器设备配置
CLEAR_TABLES = [t for t in FARM_CASCADE_TABLES
                if t not in ('batches', 'plots', 'plot_rotations', 'task_templates',
                             'purchase_templates', 'audit_logs', 'devices')]

EXPORT_TABLES = [
    'expenses', 'incomes', 'income_payments', 'harvests', 'logs', 'inventory',
    'inventory_purchases', 'usages', 'batches', 'varieties', 'environment',
    'pest_scouting', 'pest_treatments', 'fertigations', 'plots', 'plot_rotations',
    'experiments', 'experiment_treatments', 'experiment_plots', 'experiment_obs',
    'tasks', 'task_templates', 'purchase_templates', 'contacts', 'media', 'handovers', 'schedules',
    'fertilizer_materials', 'fertilizer_recipes', 'fertilizer_recipe_items',
    'fertilizer_recipe_versions', 'stage_records',
    'breeding_lines', 'breeding_crosses', 'breeding_selections', 'breeding_goals',
]


def _csv_safe(v):
    """审计 2026-12-02 P3-6：以 = + - @ \t \r 开头的文本单元格会被 Excel/
    LibreOffice 当公式执行（DDE 下载、数据外带钓鱼）。前置单引号按文本显示；
    数字类型不受影响，原样返回。"""
    if isinstance(v, str) and v[:1] in ('=', '+', '-', '@', '\t', '\r'):
        return "'" + v
    return v


def _csv_text(headers, rows):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(headers)
    for row in rows:
        w.writerow([_csv_safe(v) for v in row])
    return '\ufeff' + buf.getvalue()


@app.get('/api/export/all')
def export_all(request: Request, ctx: dict = Depends(get_farm_ctx)):
    """导出当前农场全部业务数据为 ZIP（每个表一个 CSV，含茬期汇总）。"""
    require_owner(ctx)
    # 审计 2026-12-02 P3-3：整场数据外带是敏感读操作，GET 不经过审计中间件，
    # 这里显式留痕（农场级，owner 可在审计页追溯）。
    audit.record(ctx['farm_id'], ctx['user']['id'], ctx['user']['username'],
                 'EXPORT_ALL', 'farm', '', 200, '导出农场全部业务数据（CSV ZIP）',
                 request.client.host if request.client else '')
    summary = batch_summary(ctx)
    conn = db.get_conn()
    files = {}
    try:
        for table in EXPORT_TABLES:
            cols = [r[1] for r in conn.execute('PRAGMA table_info(%s)' % table).fetchall()]
            if not cols:
                continue
            rows = conn.execute('SELECT * FROM %s WHERE farm_id=? ORDER BY rowid' % table,
                                (ctx['farm_id'],)).fetchall()
            files['%s.csv' % table] = _csv_text(cols, [list(r) for r in rows])
    finally:
        conn.close()
    headers = ['id', 'name', 'status', 'start_date', 'end_date', 'area', 'planted_area',
               'area_basis', 'expense', 'expense_cash',
               'expense_noncash', 'payable_outstanding', 'income', 'income_received',
               'receivable_outstanding', 'usage_amount', 'remain_value',
               'purchase_total', 'direct_expense', 'consumed_cost', 'cost_consumption',
               'profit_consumption', 'stock_value_farm',
               'actual_cost', 'profit', 'book_profit', 'cash_profit', 'harvest_weight', 'good_weight',
               'good_rate', 'yield_per_mu', 'income_per_mu', 'cost_per_mu', 'profit_per_mu', 'expected_yield']
    files['茬期汇总.csv'] = _csv_text(headers, [[s.get(h) for h in headers] for s in summary])
    files['说明.txt'] = ('番茄拱棚种植管理系统导出\n'
                        '每个 CSV 对应一张业务表，UTF-8 BOM 编码，可直接用 Excel 打开。\n'
                        '照片/视频不在本压缩包内，请使用“下载数据库备份”获取完整数据。\n')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, text in files.items():
            z.writestr(name, text)
    return Response(content=buf.getvalue(), media_type='application/zip',
                    headers={'Content-Disposition': 'attachment; filename="tomato_farm_export.zip"'})


@app.get('/api/backup')
def backup_all(request: Request, ctx: dict = Depends(get_farm_ctx)):
    """下载完整 SQLite 数据库 + 全部上传文件（仅站点管理员）。"""
    if ctx['user'].get('role') != 'admin':
        raise HTTPException(403, '仅站点管理员可下载完整备份')
    # 审计 2026-12-02 P3-3：全库备份含全部农场的业务数据与全部用户密码哈希，
    # 是全站最敏感的数据外带操作，必须留痕（站点级，/api/admin/audit_logs 可查）。
    audit.record('', ctx['user']['id'], ctx['user']['username'],
                 'BACKUP_DB', 'admin/backup', '', 200, '下载全库备份（DB+uploads）',
                 request.client.host if request.client else '', scope='site')
    tmpdir = tempfile.mkdtemp(prefix='tomato_backup_')
    db_copy = os.path.join(tmpdir, 'tomato.db')
    src = db.get_conn()
    try:
        dst = sqlite3.connect(db_copy)
        src.backup(dst)
        dst.close()
    finally:
        src.close()
    zip_path = os.path.join(tmpdir, 'tomato_backup.zip')
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.write(db_copy, 'tomato.db')
        if os.path.isdir(UPLOAD_DIR):
            for root, _dirs, names in os.walk(UPLOAD_DIR):
                for name in names:
                    full = os.path.join(root, name)
                    z.write(full, os.path.join('uploads', os.path.relpath(full, UPLOAD_DIR)))
        z.writestr('恢复说明.txt',
                   '停止服务后，把 tomato.db 放回 backend/data/，把 uploads/ 放回 backend/data/uploads/ 即可恢复。\n')
    return FileResponse(zip_path, media_type='application/zip', filename='tomato_backup.zip',
                        background=BackgroundTask(shutil.rmtree, tmpdir, True))


@app.post('/api/clear')
def clear(ctx: dict = Depends(get_farm_ctx)):
    """清空当前农场业务数据，保留茬期与农场设置；媒体文件一并删除（农场主/站点管理员）"""
    require_owner(ctx)
    conn = db.get_conn()
    try:
        for t in CLEAR_TABLES:
            conn.execute('DELETE FROM %s WHERE farm_id=?' % t, (ctx['farm_id'],))
        # 读数被清掉了，设备台账上的「最后值 / 累计条数」也要归零，否则页面显示过期数字
        # （审计发现：清空后 devices.readings 与 last_temp 仍是旧值）
        conn.execute(
            'UPDATE devices SET readings=0, last_temp=NULL, last_humidity=NULL, '
            'last_lux=NULL, last_battery=NULL, last_rssi=NULL WHERE farm_id=?',
            (ctx['farm_id'],))
        conn.commit()
    finally:
        conn.close()
    shutil.rmtree(os.path.join(UPLOAD_DIR, ctx['farm_id']), ignore_errors=True)
    return {'ok': True}


# ---------------- 田间试验结果对比 ----------------

def _betacf(a, b, x):
    MAXIT, EPS, FPMIN = 200, 3e-7, 1e-30
    qab, qap, qam = a + b, a + 1, a - 1
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < FPMIN:
        d = FPMIN
    d = 1.0 / d
    h = d
    for m in range(1, MAXIT + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < FPMIN:
            d = FPMIN
        c = 1.0 + aa / c
        if abs(c) < FPMIN:
            c = FPMIN
        d = 1.0 / d
        de = d * c
        h *= de
        if abs(de - 1.0) < EPS:
            break
    return h


def _betai(a, b, x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    bt = math.exp(math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
                  + a * math.log(x) + b * math.log(1 - x))
    if x < (a + 1) / (a + b + 2):
        return bt * _betacf(a, b, x) / a
    return 1 - bt * _betacf(b, a, 1 - x) / b


def _t_pvalue(t, df):
    if df <= 0:
        return None
    x = df / (df + t * t)
    return _betai(df / 2.0, 0.5, x)


def _welch(a, b):
    """Welch t 检验（双侧），小样本也适用；返回 t/df/p/significant"""
    if len(a) < 2 or len(b) < 2:
        return None
    m1, m2 = sum(a) / len(a), sum(b) / len(b)
    v1 = sum((x - m1) ** 2 for x in a) / (len(a) - 1)
    v2 = sum((x - m2) ** 2 for x in b) / (len(b) - 1)
    se = math.sqrt(v1 / len(a) + v2 / len(b))
    if se == 0:
        return None
    t = (m1 - m2) / se
    denom = (v1 / len(a)) ** 2 / (len(a) - 1) + (v2 / len(b)) ** 2 / (len(b) - 1)
    if denom == 0:
        return None
    df = (v1 / len(a) + v2 / len(b)) ** 2 / denom
    p = _t_pvalue(t, df)
    return {'t': round(t, 3), 'df': round(df, 1), 'p': round(p, 4) if p is not None else None,
            'significant': bool(p is not None and p < 0.05)}


@app.get('/api/experiment_metrics')
def experiment_metric_list(ctx: dict = Depends(get_farm_ctx)):
    return metric_list()


def _date_param(value: str, label: str) -> str:
    if not value:
        return ''
    try:
        return datetime.date.fromisoformat(value).isoformat()
    except ValueError:
        raise HTTPException(400, '%s格式应为 YYYY-MM-DD' % label)


@app.get('/api/experiments/{eid}/summary')
def experiment_summary(eid: str, mode: str = 'auto', date_from: str = '', date_to: str = '',
                       price: float = 0, ctx: dict = Depends(get_farm_ctx)):
    """试验结果对比：按指标字典自动聚合，支持日期范围、亩产/亩成本/增量收益。"""
    require_owner(ctx)
    mode = 'avg' if mode == 'average' else mode
    if mode not in ('auto', 'latest', 'sum', 'avg'):
        raise HTTPException(400, '汇总方式只能是 auto/latest/sum/avg')
    date_from = _date_param(date_from, '开始日期')
    date_to = _date_param(date_to, '结束日期')
    if date_from and date_to and date_from > date_to:
        raise HTTPException(400, '开始日期不能晚于结束日期')
    # Infinity/NaN 会被写进经济分析结果，响应序列化时抛错（审计 16.2 #17）
    try:
        price = float(price or 0)
    except (TypeError, ValueError):
        raise HTTPException(400, '单价必须是数字')
    if not math.isfinite(price) or price < 0 or price > 1e9:
        raise HTTPException(400, '单价必须是有限且非负的数字')
    price = round(price, 4)
    conn = db.get_conn()
    try:
        exp = conn.execute("SELECT id FROM experiments WHERE id=? AND farm_id=? "
                           "AND COALESCE(deleted_at,'')=''", (eid, ctx['farm_id'])).fetchone()
        if not exp:
            raise HTTPException(404, '试验不存在')
        treatments = conn.execute(
            'SELECT * FROM experiment_treatments WHERE experiment_id=? AND farm_id=? '
            'ORDER BY is_control DESC, rowid', (eid, ctx['farm_id'])).fetchall()
        plots = conn.execute('SELECT * FROM experiment_plots WHERE experiment_id=? AND farm_id=?',
                             (eid, ctx['farm_id'])).fetchall()
        sql = 'SELECT * FROM experiment_obs WHERE experiment_id=? AND farm_id=?'
        args = [eid, ctx['farm_id']]
        if date_from:
            sql += ' AND date>=?'
            args.append(date_from)
        if date_to:
            sql += ' AND date<=?'
            args.append(date_to)
        obs = conn.execute(sql + ' ORDER BY date, rowid', args).fetchall()
    finally:
        conn.close()

    by_metric_plot = defaultdict(lambda: defaultdict(list))
    metric_units = defaultdict(set)
    dates = set()
    for o in obs:
        if o['value'] is None:
            continue
        by_metric_plot[o['metric']][o['plot_id']].append(o)
        metric_units[o['metric']].add(o['unit'] or '')
        if o['date']:
            dates.add(o['date'])

    unit_warnings = {m: sorted(u for u in us if u) for m, us in metric_units.items()
                     if len([u for u in us if u]) > 1}

    def std(vals):
        """样本标准差（n-1），小样本更保守"""
        if len(vals) < 2:
            return 0.0
        m = sum(vals) / len(vals)
        return (sum((v - m) ** 2 for v in vals) / (len(vals) - 1)) ** 0.5

    def aggregate(series, how):
        if not series:
            return None
        if how == 'sum':
            return sum(series)
        if how == 'avg':
            return sum(series) / len(series)
        return series[-1]

    metrics = sorted(by_metric_plot)
    t_out = []
    control_mean = {}
    for t in treatments:
        t_plots = [p for p in plots if p['treatment_id'] == t['id']]
        t_plot_ids = [p['id'] for p in t_plots]
        area_m2 = sum(float(p['area'] or 0) for p in t_plots)
        by_metric = {}
        for m in metrics:
            how = mode if mode != 'auto' else metric_meta(m)['aggregation']
            per_plot = []
            raw_units = set()
            for pid in t_plot_ids:
                rows = sorted(by_metric_plot.get(m, {}).get(pid, []), key=lambda r: r['date'] or '')
                vals = [float(r['value']) for r in rows]
                agg = aggregate(vals, how)
                if agg is not None:
                    per_plot.append(agg)
                raw_units.update((r['unit'] or '') for r in rows)
            if not per_plot:
                continue
            mean = sum(per_plot) / len(per_plot)
            meta = metric_meta(m)
            unit = meta['unit'] or (sorted(u for u in raw_units if u)[0] if any(raw_units) else '')
            by_metric[m] = {
                'values': [round(v, 2) for v in per_plot],
                'mean': round(mean, 2), 'std': round(std(per_plot), 2),
                'min': round(min(per_plot), 2), 'max': round(max(per_plot), 2),
                'cv': round(std(per_plot) / mean * 100, 1) if mean else None,
                'n': len(per_plot), 'total': round(sum(per_plot), 2),
                'aggregation': how, 'unit': unit,
            }
            if t['is_control'] and m not in control_mean:
                control_mean[m] = mean
        cost_per_plot = float(t['input_cost'] or 0)
        cost_per_mu = round(cost_per_plot * len(t_plots) / area_m2 * 667, 2) if area_m2 > 0 else None
        t_out.append({'id': t['id'], 'name': t['name'], 'is_control': t['is_control'],
                      'plot_count': len(t_plot_ids), 'area_m2': round(area_m2, 2),
                      'input_cost_per_plot': cost_per_plot,
                      'input_cost_total': round(cost_per_plot * len(t_plots), 2),
                      'input_cost_per_mu': cost_per_mu,
                      'by_metric': by_metric})

    # 产量指标优先按“小区产量/产量/亩产”；用小区面积折算亩产、亩成本、净收益
    yield_metric = next((m for m in ('小区产量', '产量', '亩产') if m in metrics), None)
    control = next((t for t in t_out if t['is_control']), None)
    control_yield_mu = None
    if control and yield_metric and control['area_m2'] > 0:
        yd = control['by_metric'].get(yield_metric)
        if yd:
            control_yield_mu = (yd['mean'] if yield_metric == '亩产' else
                                yd['total'] / control['area_m2'] * 667)
    for t in t_out:
        yd = t['by_metric'].get(yield_metric) if yield_metric else None
        yield_mu = None
        if yd and t['area_m2'] > 0:
            yield_mu = yd['mean'] if yield_metric == '亩产' else yd['total'] / t['area_m2'] * 667
        econ = {'price': price, 'yield_per_mu': round(yield_mu, 2) if yield_mu is not None else None,
                'cost_per_mu': t['input_cost_per_mu'],
                'revenue_per_mu': round(yield_mu * price, 2) if yield_mu is not None and price > 0 else None,
                'net_per_mu': None, 'vs_control': None}
        if econ['revenue_per_mu'] is not None and econ['cost_per_mu'] is not None:
            econ['net_per_mu'] = round(econ['revenue_per_mu'] - econ['cost_per_mu'], 2)
        if (not t['is_control'] and control and control_yield_mu is not None
                and yield_mu is not None and t['area_m2'] > 0):
            cost_diff = (None if control['input_cost_per_mu'] is None or t['input_cost_per_mu'] is None
                         else round(t['input_cost_per_mu'] - control['input_cost_per_mu'], 2))
            yield_diff = round(yield_mu - control_yield_mu, 2)
            econ['vs_control'] = {
                'yield_diff_per_mu': yield_diff,
                'revenue_diff_per_mu': round(yield_diff * price, 2) if price > 0 else None,
                'cost_diff_per_mu': cost_diff,
                'net_diff_per_mu': (round(yield_diff * price - cost_diff, 2)
                                    if price > 0 and cost_diff is not None else None),
            }
        t['economics'] = econ

    for t in t_out:
        if t['is_control'] or not control:
            continue
        sig = {}
        for m in metrics:
            a = t['by_metric'].get(m, {}).get('values') or []
            b = control['by_metric'].get(m, {}).get('values') or []
            res = _welch(a, b)
            if res:
                sig[m] = res
        t['significance'] = sig

    improvement = {}
    for m in metrics:
        cm = control_mean.get(m)
        if cm:
            improvement[m] = {}
            for t in t_out:
                bm = t['by_metric'].get(m)
                if bm and not t['is_control'] and cm:
                    improvement[m][t['id']] = round((bm['mean'] - cm) / cm * 100, 1)
    controls = [t for t in t_out if t['is_control']]
    return {'metrics': metrics, 'mode': mode,
            'metric_meta': {m: metric_meta(m) for m in metrics},
            'metric_modes': {m: (mode if mode != 'auto' else metric_meta(m)['aggregation']) for m in metrics},
            'treatments': t_out, 'improvement': improvement,
            'unit_warnings': unit_warnings, 'dates': sorted(dates),
            'date_from': date_from, 'date_to': date_to, 'price': price,
            'yield_metric': yield_metric,
            'control_warning': len(controls) > 1}


@app.post('/api/experiments/{eid}/restore')
def restore_experiment(eid: str, ctx: dict = Depends(get_farm_ctx)):
    require_owner(ctx)
    conn = db.get_conn()
    try:
        cur = conn.execute("UPDATE experiments SET deleted_at=NULL WHERE id=? AND farm_id=?",
                           (eid, ctx['farm_id']))
        if cur.rowcount == 0:
            raise HTTPException(404, '试验不存在')
        conn.commit()
    finally:
        conn.close()
    return {'ok': True}


@app.post('/api/experiments/{eid}/randomize')
async def randomize_experiment(eid: str, request: Request, ctx: dict = Depends(get_farm_ctx)):
    """按区组内 Fisher-Yates 随机排列，seed 落库可复现；已完成/已有观测的试验拒绝重排。"""
    require_owner(ctx)
    try:
        body = await request.json()
        if not isinstance(body, dict):
            body = {}
    except Exception:
        body = {}
    seed = body.get('seed')
    if seed in (None, ''):
        seed = secrets.randbelow(1_000_000_000)
    else:
        # 只接受整数：int(1.5) 会静默截断，int(Infinity) 抛 OverflowError
        if isinstance(seed, bool) or not isinstance(seed, (int, float, str)):
            raise HTTPException(400, 'seed 必须是整数')
        try:
            f = float(seed)
        except (TypeError, ValueError):
            raise HTTPException(400, 'seed 必须是整数')
        if not math.isfinite(f) or not f.is_integer():
            raise HTTPException(400, 'seed 必须是整数')
        seed = int(f)
    if seed == 0:
        seed = 1
    conn = db.get_conn()
    try:
        exp = conn.execute("SELECT status, deleted_at FROM experiments WHERE id=? AND farm_id=?",
                           (eid, ctx['farm_id'])).fetchone()
        if not exp:
            raise HTTPException(404, '试验不存在')
        if exp['deleted_at']:
            raise HTTPException(400, '试验已删除，请先恢复')
        if exp['status'] == '已完成':
            raise HTTPException(409, '试验已完成，不能重新随机排列')
        has_obs = conn.execute('SELECT 1 FROM experiment_obs WHERE experiment_id=? AND farm_id=? LIMIT 1',
                               (eid, ctx['farm_id'])).fetchone()
        if has_obs:
            raise HTTPException(400, '已有观测数据，重排会让旧观测与小区顺序错位；请先导出并清空观测')
        plots = conn.execute('SELECT id, code, block FROM experiment_plots WHERE experiment_id=? AND farm_id=?',
                             (eid, ctx['farm_id'])).fetchall()
        if not plots:
            raise HTTPException(400, '请先生成小区')
        groups = defaultdict(list)
        for p in plots:
            block = p['block']
            if block is None:
                m = re.search(r'-(\d+)$', p['code'] or '')
                block = int(m.group(1)) if m else 1
                conn.execute('UPDATE experiment_plots SET block=? WHERE id=?', (block, p['id']))
            groups[int(block)].append(dict(p))
        rnd = random.Random(seed)
        order = []
        seq = 0
        for block in sorted(groups):
            items = groups[block]
            rnd.shuffle(items)
            for p in items:
                seq += 1
                conn.execute('UPDATE experiment_plots SET sort_order=? WHERE id=?', (seq, p['id']))
                order.append({'block': block, 'code': p['code'], 'id': p['id'], 'sort_order': seq})
        randomization = {'seed': seed, 'order': order,
                         'at': datetime.datetime.now().isoformat(timespec='seconds')}
        conn.execute('UPDATE experiments SET randomization=? WHERE id=? AND farm_id=?',
                     (json.dumps(randomization, ensure_ascii=False), eid, ctx['farm_id']))
        conn.commit()
    finally:
        conn.close()
    return {'ok': True, 'seed': seed, 'order': order,
            'blocks': {str(b): [x['code'] for x in order if x['block'] == b] for b in sorted(groups)}}



# ---------------- 成员账号管理（仅站点管理员） ----------------

@app.get('/api/admin/accounts')
def admin_accounts(user: dict = Depends(get_current_user)):
    """列出全部账号及其所属农场（仅管理员）"""
    require_site_admin(user)
    conn = db.get_conn()
    try:
        users = conn.execute(
            "SELECT id, username, role, created_at FROM users "
            "ORDER BY CASE role WHEN 'admin' THEN 0 ELSE 1 END, created_at, id").fetchall()
        mapping = {}
        for r in conn.execute(
                'SELECT m.user_id, m.role AS member_role, f.name AS farm_name '
                'FROM farm_members m JOIN farms f ON f.id=m.farm_id'):
            mapping.setdefault(r['user_id'], []).append({'farm': r['farm_name'], 'role': r['member_role']})
    finally:
        conn.close()
    return [dict(u, farms=mapping.get(u['id'], [])) for u in users]


@app.put('/api/admin/accounts/{uid}')
def admin_reset_password(uid: str, body: PasswordIn, request: Request,
                         user: dict = Depends(get_current_user)):
    """重置成员账号密码（仅管理员；管理员也可重置自己的密码）"""
    require_site_admin(user)
    ip = request.client.host if request.client else ''
    target_name = ''
    try:
        if len(body.password) < 8:
            raise HTTPException(400, '密码至少 8 位')
        conn = db.get_conn()
        try:
            t = conn.execute('SELECT id, username FROM users WHERE id=?', (uid,)).fetchone()
            if not t:
                raise HTTPException(404, '账号不存在')
            target_name = t['username']
            conn.execute('UPDATE users SET password_hash=?, token_version=COALESCE(token_version,0)+1 '
                         'WHERE id=?', (security.hash_password(body.password), uid))
            conn.commit()
        finally:
            conn.close()
    except HTTPException as e:
        # 审计 2026-11-29 P1-1：失败的管理员操作同样要留痕（改密码失败、删号失败…），
        # 只记成功就等于把"有人反复试图重置别人的密码"这段痕迹抹掉。
        audit.record('', user['id'], user['username'], 'RESET_PASSWORD', 'admin/accounts', uid,
                     e.status_code, '管理员重置账号密码失败（%s）：%s' % (e.detail, target_name or uid),
                     ip, scope='site')
        raise
    # 审计 2026-11-29 P1-1：管理员改密码是站点级安全操作，必须留痕。
    # 这里显式写一条（scope='site'），密码本身不落库。
    audit.record('', user['id'], user['username'], 'RESET_PASSWORD', 'admin/accounts', uid,
                 200, '管理员重置账号密码：%s' % target_name, ip, scope='site')
    return {'ok': True}


@app.delete('/api/admin/accounts/{uid}')
def admin_delete_account(uid: str, request: Request, user: dict = Depends(get_current_user)):
    """删除成员账号（仅管理员；管理员账号不可删除）。其录入的业务数据保留在农场中。"""
    require_site_admin(user)
    ip = request.client.host if request.client else ''
    target_name = ''
    try:
        if uid == user['id']:
            raise HTTPException(400, '不能删除当前登录的账号')
        conn = db.get_conn()
        try:
            t = conn.execute('SELECT role, username FROM users WHERE id=?', (uid,)).fetchone()
            if not t:
                raise HTTPException(404, '账号不存在')
            target_name = t['username']
            if t['role'] == 'admin':
                raise HTTPException(400, '不能删除管理员账号')
            conn.execute('DELETE FROM farm_members WHERE user_id=?', (uid,))
            conn.execute('DELETE FROM users WHERE id=?', (uid,))
            conn.commit()
        finally:
            conn.close()
    except HTTPException as e:
        # 审计 2026-11-29 P1-1：删除失败同样留痕
        audit.record('', user['id'], user['username'], 'DELETE_ACCOUNT', 'admin/accounts', uid,
                     e.status_code, '管理员删除账号失败（%s）：%s' % (e.detail, target_name or uid),
                     ip, scope='site')
        raise
    # 审计 2026-11-29 P1-1：删号同样必须留痕
    audit.record('', user['id'], user['username'], 'DELETE_ACCOUNT', 'admin/accounts', uid,
                 200, '管理员删除账号：%s' % target_name, ip, scope='site')
    return {'ok': True}


# 注意：以下路由的匹配顺序不能变——具体路由在前，通配 CRUD 必须最后挂载
app.include_router(media_router)
app.include_router(file_router)
app.include_router(agro_router)
app.include_router(price_router)
app.include_router(tasks_router)
app.include_router(weather_router)
app.include_router(forecast_router)
app.include_router(audit_router)
app.include_router(fertilizer_router)
app.include_router(crop_models_router)
app.include_router(device_router)
app.include_router(breeding_router)
app.include_router(crud_router)

# ---------------- 生产模式：托管前端构建产物（SPA 回退到 index.html） ----------------

if STATIC_DIR and os.path.isdir(STATIC_DIR):
    _INDEX = os.path.join(STATIC_DIR, 'index.html')
    _STATIC_ROOT = os.path.realpath(STATIC_DIR)

    @app.get('/{full_path:path}', include_in_schema=False)
    def spa(full_path: str):
        # Bug#2：未匹配的 /api 路径应返回 404 JSON，而不是回退到 index.html
        # （否则误用不存在的接口会静默拿到 200 + 一整页 HTML，极难排查）
        if full_path == 'api' or full_path.startswith('api/'):
            raise HTTPException(404, '接口不存在')
        fpath = os.path.realpath(os.path.join(_STATIC_ROOT, full_path))
        # 用 commonpath 判断越界：字符串前缀比较会让 dist_evil/ 这类同名前缀目录绕过
        try:
            inside = os.path.commonpath([fpath, _STATIC_ROOT]) == _STATIC_ROOT
        except ValueError:  # Windows 跨盘符时 commonpath 抛 ValueError，直接视为越界
            inside = False
        if not inside:
            raise HTTPException(404)
        if full_path and os.path.isfile(fpath):
            # 带内容哈希的构建产物可长缓存；index.html 每次协商，保证升级即时生效
            return FileResponse(fpath, headers={'Cache-Control': 'public, max-age=31536000, immutable'})
        return FileResponse(_INDEX, headers={'Cache-Control': 'no-cache'})
