# -*- coding: utf-8 -*-
"""传感器设备接入：设备令牌 → 原始读数入库 →（可选）自动补棚内环境时段记录。

设计要点
- **设备不用用户账号**：每台设备一个随机令牌，库里只存 sha256；令牌泄露可单独轮换。
- **两条传输共用一套入库逻辑**：HTTP `POST /api/device/ingest`，或 MQTT 订阅
  （`app/device_mqtt.py`，需要额外安装 paho-mqtt 并配置 TOMATO_MQTT_BROKER）。
- **原始读数与人工记录分开存**：`device_readings` 是完整时序；`environment` 仍按
  早/中/晚三格存聚合值。自动填充遵守「**人工优先**」：已有人工记录的时段不覆盖。
- **时间以服务端为准**：ESP32 断网后时钟会漂，设备上报的 ts 只写进 extra 供排查。
"""
import datetime
import hashlib
import json
import math
import os
import secrets
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request

from . import db
from .deps import get_farm_ctx, require_owner
from .logging_setup import get_logger

log = get_logger('tomato.device')

router = APIRouter(prefix='/api')

# 传感器量的合理范围；越界认为是接错线/解析错，直接拒收，避免污染 GDD 与病虫预警
RANGES = {
    'temp': (-40.0, 80.0, '温度', '℃'),
    'humidity': (0.0, 100.0, '湿度', '%'),
    'lux': (0.0, 200000.0, '光照', 'lx'),
    'soil_moisture': (0.0, 100.0, '土壤湿度', '%'),
    'battery': (0.0, 100.0, '电量', '%'),
}
MEASURES = ('temp', 'humidity', 'lux', 'soil_moisture')
SLOT_RULES = ((10, '早'), (15, '中'), (24, '晚'))   # 与前端 defaultSlot 保持一致
# extra 只用于排查信息（固件版本、原始时间戳等），不接收大对象：往库里塞 500KB 没有意义
MAX_EXTRA_BYTES = 2048
# 读数保留天数：60 秒一条 = 每天 1440 行/设备，30 天约 4.3 万行；超期在启动时与写入时清理
READING_RETAIN_DAYS = int(os.environ.get('TOMATO_DEVICE_RETAIN_DAYS') or 90)

# 板卡类型白名单。`kind` 以前是死字段（建了列、写死 'env'、全项目无人读取），
# 现在承载硬件类型：只用于展示与排查，不参与入库逻辑。
# 新增类型时同步前端 env.kind.* 文案（i18n 中英键必须对齐）。
DEVICE_KINDS = ('env', 'esp32', 'esp8266', 'raspberrypi', 'arduino', 'other')


def normalize_kind(value):
    """把 kind 归一化到白名单；空/未知一律回 'env'。

    只用于展示，所以未知值回退而不是报错——老库里的自定义值不会因此 400。
    """
    value = value.strip().lower() if isinstance(value, str) else ''
    return value if value in DEVICE_KINDS else 'env'


def _hash(token):
    return hashlib.sha256((token or '').encode('utf-8')).hexdigest()


def _now():
    return datetime.datetime.now()


def _slot_for(dt):
    for limit, slot in SLOT_RULES:
        if dt.hour < limit:
            return slot
    return '晚'


def _num(payload, key):
    """取数值：None/'' 视为未提供；非数字或非有限值直接 400。"""
    if key not in payload:
        return None
    v = payload.get(key)
    if v is None or (isinstance(v, str) and v.strip() == ''):
        return None
    if isinstance(v, bool) or not isinstance(v, (int, float, str)):
        raise HTTPException(400, '%s 格式不正确' % key)
    try:
        f = float(v)
    except (TypeError, ValueError):
        raise HTTPException(400, '%s 必须是数字' % key)
    lo, hi, label, unit = RANGES[key]
    if not math.isfinite(f) or f < lo or f > hi:
        raise HTTPException(400, '%s 超出合理范围 %s~%s%s' % (label, lo, hi, unit))
    return round(f, 2)


def purge_old_readings(conn, days=None):
    """删除超过保留期的原始读数。

    审计发现 device_readings 只增不删：60 秒一条 = 单设备 52.5 万行/年。
    保留期默认 90 天（TOMATO_DEVICE_RETAIN_DAYS 可调），聚合后的 environment 不受影响。
    """
    days = READING_RETAIN_DAYS if days is None else int(days)
    if days <= 0:
        return 0
    cutoff = (_now() - datetime.timedelta(days=days)).isoformat(timespec='seconds')
    return conn.execute('DELETE FROM device_readings WHERE ts<?', (cutoff,)).rowcount


def _device_public(row):
    d = dict(row)
    d.pop('token_hash', None)
    # kind 是历史死字段，库里可能存着任意旧值；输出时统一归一化，
    # 前端就不必处理未知枚举（显示层按 env 兜底）。
    d['kind'] = normalize_kind(d.get('kind'))
    online = False
    try:
        online = bool(d.get('last_seen_at') and
                      datetime.datetime.fromisoformat(d['last_seen_at'])
                      > datetime.datetime.now() - datetime.timedelta(minutes=10))
    except (TypeError, ValueError):
        online = False
    d['online'] = online
    return d


def find_device(conn, token):
    """按令牌找设备；不存在/已停用返回 None。"""
    if not token or not isinstance(token, str):
        return None
    row = conn.execute('SELECT * FROM devices WHERE token_hash=?', (_hash(token.strip()),)).fetchone()
    if not row or not int(row['enabled'] or 0):
        return None
    return row


def _device_fields(device):
    """sqlite3.Row → 可安全取列的轻量 dict（旧库可能没有新增列）。"""
    keys = device.keys() if hasattr(device, 'keys') else ()
    return {k: device[k] for k in (k for k in keys if k in ('id', 'name', 'device_key'))}


def device_identity_matches(device, claimed):
    """请求声称的设备标识是否与令牌绑定的设备一致。

    `claimed` 为空/None 视为「未声明」，一律通过——这是**向后兼容的关键**：
    现有固件与只发令牌的客户端不会因为这次改造被拒。

    声明的来源有两个：
      - HTTP 报文里的 `device_key`；
      - MQTT 主题 `tomato/<name>/env` 里的 `<name>`。

    匹配口径（存在即通过，任一相符即可）：device_key、设备名称、设备 id。
    device_key 是首选（可任意命名，改设备显示名不影响），名称/id 是为了兼容
    「主题里直接写设备名」的既有部署。
    """
    if claimed is None:
        return True
    if not isinstance(claimed, str):
        return False
    claimed = claimed.strip()
    if not claimed:
        return True
    f = _device_fields(device)
    candidates = {str(f.get('id') or ''), str(f.get('name') or ''), str(f.get('device_key') or '')}
    candidates.discard('')
    return claimed in candidates


def _auto_fill_environment(conn, device, temp, humidity, now_dt):
    """把读数写进当前 active 茬的早/中/晚格。

    人工优先：该时段已有非 sensor 来源的记录就不动（避免覆盖用户手填值）。
    返回 'created' / 'updated' / None。
    """
    if not int(device['auto_fill'] or 0):
        return None
    if temp is None and humidity is None:
        return None
    batch = conn.execute(
        "SELECT id, start_date FROM batches WHERE farm_id=? AND status='active' "
        "ORDER BY start_date DESC, rowid DESC LIMIT 1", (device['farm_id'],)).fetchone()
    if not batch:
        return None
    date_s = now_dt.date().isoformat()
    if (batch['start_date'] or '') and date_s < batch['start_date']:
        return None
    slot = _slot_for(now_dt)
    row = conn.execute(
        "SELECT id, source FROM environment WHERE farm_id=? AND batch_id=? AND date=? "
        "AND COALESCE(slot,'')=?", (device['farm_id'], batch['id'], date_s, slot)).fetchone()
    if row:
        if (row['source'] or '') != 'sensor':
            return None       # 人工记录优先，不覆盖
        conn.execute('UPDATE environment SET temp=COALESCE(?,temp), humidity=COALESCE(?,humidity), '
                     'note=?, source=? WHERE id=?',
                     (temp, humidity, '传感器自动采集（%s）' % device['name'], 'sensor', row['id']))
        return 'updated'
    cur = conn.execute(
        'INSERT OR IGNORE INTO environment(id,farm_id,batch_id,date,slot,temp,humidity,note,source,'
        'created_by,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
        (uuid.uuid4().hex, device['farm_id'], batch['id'], date_s, slot, temp, humidity,
         '传感器自动采集（%s）' % device['name'], 'sensor', 'sensor',
         now_dt.isoformat(timespec='seconds')))
    if cur.rowcount == 0:
        # 审计3 P2-4：两台设备并发上报/设备与人工同时录同一时段，后到的一方
        # 以前直接撞环境表唯一索引抛 IntegrityError → 500，且同事务里刚写的
        # device_readings 一并回滚（读数永久丢失）。改为插不进就重读：
        # 对方是人工记录则仍遵循「人工优先」，是 sensor 行则更新合并。
        row = conn.execute(
            "SELECT id, source FROM environment WHERE farm_id=? AND batch_id=? AND date=? "
            "AND COALESCE(slot,'')=?", (device['farm_id'], batch['id'], date_s, slot)).fetchone()
        if not row or (row['source'] or '') != 'sensor':
            return None
        conn.execute('UPDATE environment SET temp=COALESCE(?,temp), humidity=COALESCE(?,humidity), '
                     'note=?, source=? WHERE id=?',
                     (temp, humidity, '传感器自动采集（%s）' % device['name'], 'sensor', row['id']))
        return 'updated'
    return 'created'


def ingest_payload(conn, device, payload, claimed_key=None):
    """HTTP 与 MQTT 共用的入库逻辑；返回给设备/桥接器的响应体。

    `claimed_key`：报文/主题里声明的设备标识（可选）。为空则不做归属校验，
    完全保持旧行为；提供了但与令牌不符则拒绝（403），避免拿错令牌写错设备。
    """
    if not isinstance(payload, dict):
        raise HTTPException(400, '请求体必须是 JSON 对象')
    # 只有「确实声明了非空标识」才校验；未声明（缺失/None/空串）= 旧行为，一律放行
    declared = claimed_key is not None and not (isinstance(claimed_key, str) and not claimed_key.strip())
    if declared and not device_identity_matches(device, claimed_key):
        log.warning('设备归属校验失败：声称=%r，令牌对应设备=%r(id=%s)',
                    claimed_key, device['name'], device['id'])
        raise HTTPException(403, '设备标识与令牌不匹配')
    vals = {k: _num(payload, k) for k in RANGES}
    now_dt = _now()
    ts = now_dt.isoformat(timespec='seconds')

    extra = payload.get('extra')
    if extra is not None and not isinstance(extra, (dict, list)):
        extra = {'extra': str(extra)}
    if 'ts' in payload:
        extra = dict(extra or {}) if isinstance(extra, dict) else {'extra': extra}
        extra['device_ts'] = str(payload.get('ts'))[:40]
        extra = extra or None
    # 审计发现：extra 无上限，500KB 也照收。只保留少量排查信息，超限直接 400。
    if extra is not None:
        raw_extra = json.dumps(extra, ensure_ascii=False)
        if len(raw_extra.encode('utf-8')) > MAX_EXTRA_BYTES:
            raise HTTPException(400, 'extra 过大（最多 %d 字节），只放排查用的少量信息'
                                % MAX_EXTRA_BYTES)

    if not any(vals[k] is not None for k in MEASURES):
        # 只有心跳（设备刚上电、还没接传感器）：只更新在线状态与电量/信号
        conn.execute(
            'UPDATE devices SET last_seen_at=?, last_battery=COALESCE(?,last_battery), '
            'last_rssi=COALESCE(?,last_rssi) WHERE id=? AND farm_id=?',
            (ts, vals['battery'], _as_int(payload.get('rssi')), device['id'], device['farm_id']))
        return {'ok': True, 'heartbeat': True, 'device_id': device['id'], 'ts': ts}

    rid = uuid.uuid4().hex
    conn.execute(
        'INSERT INTO device_readings(id,farm_id,device_id,ts,temp,humidity,lux,soil_moisture,'
        'battery,rssi,extra,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
        (rid, device['farm_id'], device['id'], ts, vals['temp'], vals['humidity'], vals['lux'],
         vals['soil_moisture'], vals['battery'], _as_int(payload.get('rssi')),
         json.dumps(extra, ensure_ascii=False) if extra else None, ts))
    conn.execute(
        'UPDATE devices SET last_seen_at=?, last_temp=COALESCE(?,last_temp), '
        'last_humidity=COALESCE(?,last_humidity), last_lux=COALESCE(?,last_lux), '
        'last_battery=COALESCE(?,last_battery), last_rssi=COALESCE(?,last_rssi), '
        'readings=COALESCE(readings,0)+1 WHERE id=? AND farm_id=?',
        (ts, vals['temp'], vals['humidity'], vals['lux'], vals['battery'],
         _as_int(payload.get('rssi')), device['id'], device['farm_id']))
    filled = _auto_fill_environment(conn, device, vals['temp'], vals['humidity'], now_dt)
    # 每 200 条顺手清一次超期读数（不必每次上报都扫）
    if (int(device['readings'] or 0) + 1) % 200 == 0:
        purge_old_readings(conn)
    return {'ok': True, 'device_id': device['id'], 'reading_id': rid, 'ts': ts,
            'slot': _slot_for(now_dt) if filled else None, 'environment': filled}


def _as_int(v):
    if v is None or (isinstance(v, str) and v.strip() == ''):
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        raise HTTPException(400, 'rssi 必须是整数')
    # 审计发现：int(float('1e309')) 抛 OverflowError，未捕获就是 500（'1e309' 和 'Infinity' 都能触发）
    if not math.isfinite(f) or f != int(f):
        raise HTTPException(400, 'rssi 必须是整数')
    i = int(f)
    if i < -200 or i > 10:
        raise HTTPException(400, 'rssi 超出合理范围')
    return i


# ---------------- 设备上报（设备令牌鉴权，不用用户账号） ----------------

@router.post('/device/ingest')
async def device_ingest(request: Request):
    """设备上报。鉴权只看 `X-Device-Token` 头。

    审计发现：以前还接受 `?token=`，令牌会进 URL、浏览器历史与代理日志，
    与媒体 token 的处理口径矛盾；现在只认请求头。

    审计 2026-12-02 P2-11：以前在鉴权**前**就 `await request.json()` 解析完整
    请求体且无大小上限——未认证者可投递超大/深嵌套 JSON 白耗解析内存与 CPU。
    现在顺序为：体积预检 → 令牌校验 → 再解析 body；报文只有几个数值字段，
    64KB 上限绰绰有余。
    """
    declared = (request.headers.get('content-length') or '').strip()
    if declared.isdigit() and int(declared) > 64 * 1024:
        raise HTTPException(413, '上报体积超过 64KB 上限')
    raw_token = request.headers.get('x-device-token') or ''
    conn = db.get_conn()
    try:
        device = find_device(conn, raw_token)
        if not device:
            raise HTTPException(401, '设备令牌无效或已停用')
        try:
            body = await request.json()
        except Exception:
            raise HTTPException(400, '请求体不是合法的 JSON')
        if not isinstance(body, dict):
            raise HTTPException(400, '请求体必须是 JSON 对象')
        # 可选归属校验：body 带 device_key 才校验（老客户端不带，行为不变）
        claimed = body.get('device_key')
        out = ingest_payload(conn, device, body, claimed_key=claimed)
        conn.commit()
        return out
    finally:
        conn.close()


# ---------------- 设备管理（登录用户） ----------------

@router.get('/devices')
def list_devices(ctx: dict = Depends(get_farm_ctx)):
    conn = db.get_conn()
    try:
        rows = conn.execute('SELECT * FROM devices WHERE farm_id=? ORDER BY created_at, rowid',
                            (ctx['farm_id'],)).fetchall()
        return [_device_public(r) for r in rows]
    finally:
        conn.close()


@router.post('/devices')
async def create_device(request: Request, ctx: dict = Depends(get_farm_ctx)):
    require_owner(ctx)
    body = await _json_obj(request)
    name = _text(body, 'name', 40)
    if not name:
        raise HTTPException(400, '请填写设备名称')
    note = _text(body, 'note', 200, required=False)
    auto_fill = 0 if body.get('auto_fill') in (0, False, '0') else 1
    kind = _kind(body.get('kind'))
    device_key = _device_key(body.get('device_key'), required=False)
    token = secrets.token_urlsafe(24)
    did = uuid.uuid4().hex
    now = datetime.datetime.now().isoformat(timespec='seconds')
    conn = db.get_conn()
    try:
        if conn.execute('SELECT 1 FROM devices WHERE farm_id=? AND name=?',
                        (ctx['farm_id'], name)).fetchone():
            raise HTTPException(400, '已存在同名设备')
        if device_key and conn.execute('SELECT 1 FROM devices WHERE farm_id=? AND device_key=?',
                                       (ctx['farm_id'], device_key)).fetchone():
            raise HTTPException(400, '已存在相同 device_key 的设备')
        conn.execute(
            'INSERT INTO devices(id,farm_id,name,kind,token_hash,enabled,auto_fill,readings,'
            'note,device_key,created_by,created_at) VALUES(?,?,?,?,?,1,?,0,?,?,?,?)',
            (did, ctx['farm_id'], name, kind, _hash(token), auto_fill, note,
             device_key or None, ctx['user']['id'], now))
        conn.commit()
        row = conn.execute('SELECT * FROM devices WHERE id=?', (did,)).fetchone()
        out = _device_public(row)
        out['token'] = token      # 明文只在这里返回一次
        return out
    finally:
        conn.close()


@router.put('/devices/{did}')
async def update_device(did: str, request: Request, ctx: dict = Depends(get_farm_ctx)):
    require_owner(ctx)
    body = await _json_obj(request)
    conn = db.get_conn()
    try:
        row = conn.execute('SELECT * FROM devices WHERE id=? AND farm_id=?',
                           (did, ctx['farm_id'])).fetchone()
        if not row:
            raise HTTPException(404, '设备不存在')
        sets, args = [], []
        if 'name' in body:
            name = _text(body, 'name', 40)
            if not name:
                raise HTTPException(400, '设备名称不能为空')
            if conn.execute('SELECT 1 FROM devices WHERE farm_id=? AND name=? AND id<>?',
                            (ctx['farm_id'], name, did)).fetchone():
                raise HTTPException(400, '已存在同名设备')
            sets.append('name=?')
            args.append(name)
        if 'enabled' in body:
            sets.append('enabled=?')
            args.append(1 if body.get('enabled') in (1, True, '1', 'true') else 0)
        if 'auto_fill' in body:
            sets.append('auto_fill=?')
            args.append(1 if body.get('auto_fill') in (1, True, '1', 'true') else 0)
        if 'note' in body:
            sets.append('note=?')
            args.append(_text(body, 'note', 200, required=False))
        if 'kind' in body:
            sets.append('kind=?')
            args.append(_kind(body.get('kind')))
        if 'device_key' in body:
            dk = _device_key(body.get('device_key'), required=False)
            if dk and conn.execute('SELECT 1 FROM devices WHERE farm_id=? AND device_key=? AND id<>?',
                                   (ctx['farm_id'], dk, did)).fetchone():
                raise HTTPException(400, '已存在相同 device_key 的设备')
            sets.append('device_key=?')
            args.append(dk or None)
        if not sets:
            raise HTTPException(400, '没有需要更新的字段')
        conn.execute('UPDATE devices SET %s WHERE id=? AND farm_id=?' % ','.join(sets),
                     args + [did, ctx['farm_id']])
        conn.commit()
        return _device_public(conn.execute('SELECT * FROM devices WHERE id=?', (did,)).fetchone())
    finally:
        conn.close()


@router.post('/devices/{did}/rotate')
def rotate_device_token(did: str, ctx: dict = Depends(get_farm_ctx)):
    """轮换令牌：旧令牌立刻失效，新令牌只返回一次。"""
    require_owner(ctx)
    token = secrets.token_urlsafe(24)
    conn = db.get_conn()
    try:
        cur = conn.execute('UPDATE devices SET token_hash=? WHERE id=? AND farm_id=?',
                           (_hash(token), did, ctx['farm_id']))
        if cur.rowcount == 0:
            raise HTTPException(404, '设备不存在')
        conn.commit()
        return {'ok': True, 'id': did, 'token': token}
    finally:
        conn.close()


@router.delete('/devices/{did}')
def delete_device(did: str, ctx: dict = Depends(get_farm_ctx)):
    require_owner(ctx)
    conn = db.get_conn()
    try:
        cur = conn.execute('DELETE FROM devices WHERE id=? AND farm_id=?', (did, ctx['farm_id']))
        if cur.rowcount == 0:
            raise HTTPException(404, '设备不存在')
        conn.execute('DELETE FROM device_readings WHERE farm_id=? AND device_id=?',
                     (ctx['farm_id'], did))
        conn.commit()
        return {'ok': True}
    finally:
        conn.close()


@router.get('/device_readings')
def list_readings(device_id: str = '', hours: int = 24, limit: int = 500,
                  ctx: dict = Depends(get_farm_ctx)):
    """读数时序：默认最近 24 小时，按时间正序返回（画图用）。"""
    hours = min(max(int(hours or 24), 1), 24 * 30)
    limit = min(max(int(limit or 500), 1), 5000)
    since = (datetime.datetime.now() - datetime.timedelta(hours=hours)).isoformat(timespec='seconds')
    sql = ('SELECT id, device_id, ts, temp, humidity, lux, soil_moisture, battery, rssi '
           'FROM device_readings WHERE farm_id=? AND ts>=?')
    args = [ctx['farm_id'], since]
    if device_id:
        sql += ' AND device_id=?'
        args.append(device_id)
    sql += ' ORDER BY ts DESC LIMIT ?'
    args.append(limit)
    conn = db.get_conn()
    try:
        rows = [dict(r) for r in conn.execute(sql, args).fetchall()]
        rows.reverse()
        return rows
    finally:
        conn.close()


async def _json_obj(request):
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(400, '请求体不是合法的 JSON')
    if not isinstance(body, dict):
        raise HTTPException(400, '请求体必须是 JSON 对象')
    return body


def _kind(value):
    """校验板卡类型：白名单内，空/缺省 → 'env'（兼容老设备）。"""
    if value is None or (isinstance(value, str) and not value.strip()):
        return 'env'
    if not isinstance(value, str):
        raise HTTPException(400, '设备类型应为文本')
    value = value.strip().lower()
    if value not in DEVICE_KINDS:
        raise HTTPException(400, '设备类型无效（可选：%s）' % ' / '.join(DEVICE_KINDS))
    return value


def _device_key(value, required=True):
    """校验 device_key：可选的短标识，用于核对上报方身份。

    限制为 ASCII 可见字符，避免设备端（Arduino / 裸 socket）在编码上踩坑。
    """
    if value is None:
        if required:
            raise HTTPException(400, '请填写 device_key')
        return ''
    if not isinstance(value, str):
        raise HTTPException(400, 'device_key 应为文本')
    value = value.strip()
    if required and not value:
        raise HTTPException(400, '请填写 device_key')
    if len(value) > 40:
        raise HTTPException(400, 'device_key 太长（最多 40 字符）')
    for ch in value:
        if not (32 < ord(ch) < 127):
            raise HTTPException(400, 'device_key 只能用 ASCII 字母数字与符号')
    return value


def _text(body, key, max_len, required=True):
    v = body.get(key)
    if v is None:
        if required:
            raise HTTPException(400, '请填写%s' % key)
        return ''
    if not isinstance(v, str):
        raise HTTPException(400, '%s 应为文本' % key)
    v = v.strip()
    if required and not v:
        raise HTTPException(400, '请填写%s' % key)
    if len(v) > max_len:
        raise HTTPException(400, '%s 太长（最多 %d 字）' % (key, max_len))
    return v
