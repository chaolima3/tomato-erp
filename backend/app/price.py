# -*- coding: utf-8 -*-
"""菜价行情代理（北京市发改委便民查询，免费公开）+ 内存/SQLite 双层缓存

上游限流保护：
- 品类清单内存缓存 6 小时，抓取失败不缓存空结果
- 单个品类按天缓存（内存 + SQLite），当天重复查看不再请求上游
- 强制刷新 60 秒内只回缓存，不重复打上游
- 同一品类并发去重，所有上游请求全局串行
- 上游失败时回退到最近一次缓存，并标记 stale
"""
import datetime
import json
import re
import threading
import time
import urllib.request

from fastapi import APIRouter, Depends, HTTPException

from . import db
from .deps import get_current_user
from .logging_setup import get_logger

router = APIRouter(prefix='/api')

log = get_logger('tomato.price')

PRICE_BASE = 'https://project.fgw.beijing.gov.cn/bmcx'
MENU_TTL = 6 * 3600          # 品类清单缓存 6 小时
FORCE_MIN_INTERVAL = 60      # 强制刷新最小间隔（秒）
# 审计3 P2-2：内存缓存/锁/节流时间戳按 code 无界增长，随机 code 可撑爆内存；
# 品类总数远小于上限，正常使用不会触发淘汰
_MEM_MAX = 300
_LOCKS_MAX = 512

_PRICE_MENU_CACHE = None
_PRICE_MENU_TS = 0.0
_PRICE_MENU_FAIL_TS = 0.0
_PRICE_MEM = {}              # {code: {'date': 'YYYY-MM-DD', 'data': {...}}}
_PRICE_FETCH_TS = {}         # {code: 最近一次尝试上游的时间戳}
_PRICE_LOCKS = {}
_LOCKS_GUARD = threading.Lock()
_FETCH_LOCK = threading.Lock()  # 上游请求全局串行，避免并发触发限流


def _http_get_json(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode('utf-8'))


def _f(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _lock_for(code):
    with _LOCKS_GUARD:
        lock = _PRICE_LOCKS.get(code)
        if lock is None:
            # 审计3 P2-2：锁按 code 无界增长（随机 code 打一份留一把），封顶后淘汰最早的
            if len(_PRICE_LOCKS) >= _LOCKS_MAX:
                for k in list(_PRICE_LOCKS)[:len(_PRICE_LOCKS) - _LOCKS_MAX + 1]:
                    _PRICE_LOCKS.pop(k, None)
            lock = _PRICE_LOCKS.setdefault(code, threading.Lock())
        return lock


def _parse_price_menu():
    """解析品类清单，返回 [{code, name, type}]；成功结果缓存 6 小时"""
    global _PRICE_MENU_CACHE, _PRICE_MENU_TS, _PRICE_MENU_FAIL_TS
    now = time.time()
    if _PRICE_MENU_CACHE and now - _PRICE_MENU_TS < MENU_TTL:
        return _PRICE_MENU_CACHE
    if now - _PRICE_MENU_FAIL_TS < FORCE_MIN_INTERVAL:
        return _PRICE_MENU_CACHE or []
    try:
        with _FETCH_LOCK:
            raw = _http_get_json(PRICE_BASE + '/menus.json')
    except Exception:
        _PRICE_MENU_FAIL_TS = now
        return _PRICE_MENU_CACHE or []
    items = []

    def walk(o):
        if isinstance(o, dict):
            if 'ItemCode' in o and 'ItemName' in o:
                items.append({'code': o['ItemCode'], 'name': o['ItemName'], 'type': o.get('type', '')})
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    walk(raw)
    seen = set()
    out = []
    for it in items:
        if it['code'] in seen:
            continue
        seen.add(it['code'])
        out.append(it)
    if out:
        _PRICE_MENU_CACHE = out
        _PRICE_MENU_TS = now
        return out
    return _PRICE_MENU_CACHE or []


def _trim_mem():
    """审计3 P2-2：内存缓存无界增长的兜底（白名单是主防线，这里防菜单不可用时退化）"""
    if len(_PRICE_MEM) > _MEM_MAX:
        for k in list(_PRICE_MEM)[:len(_PRICE_MEM) - _MEM_MAX]:
            _PRICE_MEM.pop(k, None)


def _remember_fetch(code):
    if len(_PRICE_FETCH_TS) > _MEM_MAX:
        for k in list(_PRICE_FETCH_TS)[:len(_PRICE_FETCH_TS) - _MEM_MAX]:
            _PRICE_FETCH_TS.pop(k, None)
    _PRICE_FETCH_TS[code] = time.time()


def _cache_read(code):
    """读取任意日期的缓存，返回 (data, fetched_date) 或 (None, None)"""
    mem = _PRICE_MEM.get(code)
    if mem:
        return mem['data'], mem['date']
    conn = db.get_conn()
    try:
        row = conn.execute('SELECT data, fetched_date FROM price_cache WHERE code=?',
                           (code,)).fetchone()
    finally:
        conn.close()
    if not row:
        return None, None
    try:
        data = json.loads(row['data'])
    except Exception:
        return None, None
    _PRICE_MEM[code] = {'date': row['fetched_date'], 'data': data}
    _trim_mem()
    return data, row['fetched_date']


def _cache_read_today(code):
    data, fetched = _cache_read(code)
    if data is not None and fetched == datetime.date.today().isoformat():
        return data
    return None


def _cache_write(code, data):
    today = datetime.date.today().isoformat()
    _PRICE_MEM[code] = {'date': today, 'data': data}
    _trim_mem()
    conn = db.get_conn()
    try:
        conn.execute('INSERT OR REPLACE INTO price_cache(code,data,fetched_date) VALUES(?,?,?)',
                     (code, json.dumps(data, ensure_ascii=False), today))
        conn.commit()
    finally:
        conn.close()


def _cached_response(code, throttled=False):
    """把缓存包装成接口响应；stale 表示不是今天的数据"""
    data, fetched = _cache_read(code)
    if data is None:
        return None
    out = dict(data)
    out['cached'] = True
    out['stale'] = fetched != datetime.date.today().isoformat()
    out['fetched_date'] = fetched
    out['throttled'] = throttled
    return out


def _today_response(data):
    out = dict(data)
    out['cached'] = True
    out['stale'] = False
    out['fetched_date'] = datetime.date.today().isoformat()
    out['throttled'] = False
    return out


def _fetch_price_data(code, force=False):
    """抓取某品类价格（带缓存与限流保护），返回 {code,name,unit,latest,trend,cached,stale,...}"""
    if not force:
        cached_today = _cache_read_today(code)
        if cached_today is not None:
            return _today_response(cached_today)

    now = time.time()
    # 距离上次尝试（成功或失败）不足 60 秒：强制刷新只回缓存，普通请求回退旧缓存
    if now - _PRICE_FETCH_TS.get(code, 0) < FORCE_MIN_INTERVAL:
        cached = _cached_response(code, throttled=force)
        if cached is not None:
            return cached
        raise HTTPException(429 if force else 502,
                            '刷新过于频繁，请稍后再试' if force else '行情暂时不可用，请稍后再试')

    lock = _lock_for(code)
    with lock:
        # 拿到锁后再次检查当天缓存，避免并发请求重复打上游
        if not force:
            cached_today = _cache_read_today(code)
            if cached_today is not None:
                return _today_response(cached_today)
        try:
            with _FETCH_LOCK:
                raw = _http_get_json('%s/%s/data.json' % (PRICE_BASE, code))
        except Exception:
            _remember_fetch(code)
            cached = _cached_response(code)
            if cached is not None:
                return cached
            raise

        latest = {'date': None, 'wholesale': None, 'market': None, 'supermarket': None}
        name, unit = '', '元/500克'
        trend = []
        for part in raw:
            if isinstance(part, dict) and 'ItemName' in part and 'PriceDate' in part:
                name = part.get('ItemName', name)
                unit = part.get('ItemUnit', unit)
                latest = {
                    'date': part.get('PriceDate'),
                    'wholesale': _f(part.get('Price02')),
                    'market': _f(part.get('Price03')),
                    'supermarket': _f(part.get('Price04')),
                }
            elif isinstance(part, dict) and 'echartsList' in part:
                try:
                    lists = part['echartsList'][0]['list']
                    wp, mp, sp, dates = lists[0], lists[1], lists[2], lists[3]
                    for i in range(len(dates)):
                        trend.append({
                            'date': dates[i],
                            'wholesale': _f(wp[i]),
                            'market': _f(mp[i]),
                            'supermarket': _f(sp[i]),
                        })
                except Exception:
                    pass
        data = {'code': code, 'name': name, 'unit': unit, 'latest': latest,
                'trend': trend, 'cached': False, 'stale': False,
                'fetched_date': datetime.date.today().isoformat(), 'throttled': False}
        _remember_fetch(code)
        _cache_write(code, data)
        return data


def _change_of(data):
    """取最近两个有效批发价，返回 (最新, 上一期, 差值)。"""
    trend = [t for t in (data.get('trend') or []) if t.get('wholesale') is not None]
    if len(trend) >= 2:
        last, prev = trend[-1]['wholesale'], trend[-2]['wholesale']
        return last, prev, round(last - prev, 3)
    last = (data.get('latest') or {}).get('wholesale')
    return last, None, None


OVERVIEW_BUDGET = 8.0  # 首屏补齐未缓存品类的时间预算（秒）


@router.get('/price/overview')
def price_overview(user: dict = Depends(get_current_user)):
    """品类涨跌概览：当天已缓存直接读，未缓存的在预算内补抓，超预算留空。"""
    menu = [m for m in _parse_price_menu() if m.get('type') == 'Vegetables']
    started = time.time()
    out = []
    for m in menu:
        code = m['code']
        data = _cache_read_today(code)
        if data is None and time.time() - started < OVERVIEW_BUDGET:
            try:
                data = _fetch_price_data(code)
            except Exception:
                data = None
        last = prev = diff = pct = None
        date = None
        if data:
            last, prev, diff = _change_of(data)
            date = (data.get('latest') or {}).get('date') or data.get('fetched_date')
            if diff is not None and prev:
                pct = round(diff / prev * 100, 2)
        out.append({'code': code, 'name': m['name'], 'wholesale': last,
                    'prev': prev, 'change': diff, 'pct': pct, 'date': date})
    return out


@router.get('/price/menu')
def price_menu(user: dict = Depends(get_current_user)):
    return _parse_price_menu()


@router.get('/price/{code}')
def price(code: str, force: str = '0', user: dict = Depends(get_current_user)):
    # code 会拼进上游 URL：只允许品类编码字符，避免路径注入/把 404 包装成 502
    if not re.match(r'^[A-Za-z0-9_-]{1,32}$', code or ''):
        raise HTTPException(400, '品类编码不合法')
    # 审计3 P2-2：白名单外的 code 一律 404。以前任意 code 都能打上游并占住一份
    # 缓存/锁/节流时间戳，60 秒节流对新 code 也不生效——循环请求随机 code 即可
    # 对上游形成请求放大、内存与 price_cache 表双向无界增长。
    # 菜单暂时拉不到时退化为只靠缓存上限兜底，不把行情页整体打死。
    menu = _parse_price_menu()
    if menu and code not in {m['code'] for m in menu}:
        raise HTTPException(404, '品类不存在')
    try:
        return _fetch_price_data(code, force == '1')
    except HTTPException:
        raise
    except Exception as e:
        # 审计 2026-11-30 L8：URLError 文本含完整上游 URL，回显给客户端会泄露
        # 内部代理结构；细节进日志，对外统一固定文案。
        log.warning('行情获取失败 code=%s: %s', code, str(e)[:200])
        raise HTTPException(502, '行情暂时不可用，请稍后再试')
