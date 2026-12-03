# -*- coding: utf-8 -*-
"""气象灾害预警：基于 Open-Meteo 未来 7 天预报，结合拱棚增温"""
import datetime
import json
import time
import urllib.request

from fastapi import APIRouter, Depends, HTTPException

from . import db
from .deps import get_farm_ctx
from .logging_setup import get_logger

log = get_logger('tomato.weather')
router = APIRouter(prefix='/api')


def _num(v, default):
    try:
        return float(v)
    except (TypeError, ValueError):
        return default


def _get_json(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode('utf-8'))


# 灾害预警原先每次打开页面都串行请求 Open-Meteo（最坏 15s），且无缓存。
# 按 (lat, lon, 日期) 缓存 30 分钟：预警数据本来按天变化，不需要秒级新鲜度。
_ALERT_CACHE = {}
_ALERT_TTL = 30 * 60
# 审计 2026-11-30 L8：key 含日期且此前无淘汰，随农场数 × 天数慢性泄漏；
# 与 agro._GDD_WEATHER_CACHE 同款「超限删最旧」策略。
_ALERT_CACHE_MAX = 200

# 蒲福风级下限（m/s）：0~12 级共 13 档，取每级起始风速
_BEAUFORT_MIN = (0.0, 0.3, 1.6, 3.4, 5.5, 8.0, 10.8, 13.9, 17.2, 20.8, 24.5, 28.5, 32.7)


def _beaufort(speed):
    """风速(m/s) → 蒲福风级。以前用 round(speed/1.6) 线性换算，级数会明显偏高。"""
    level = 0
    for i, lo in enumerate(_BEAUFORT_MIN):
        if speed >= lo:
            level = i
    return level


def _cached_alerts_json(lat, lon, url):
    key = (round(float(lat), 3), round(float(lon), 3), datetime.date.today().isoformat())
    now = time.time()
    hit = _ALERT_CACHE.get(key)
    if hit and now - hit[0] < _ALERT_TTL:
        return hit[1]
    data = _get_json(url)
    _ALERT_CACHE[key] = (now, data)
    if len(_ALERT_CACHE) > _ALERT_CACHE_MAX:
        oldest = sorted(list(_ALERT_CACHE.items()), key=lambda kv: kv[1][0])[:50]
        for k, _ in oldest:
            _ALERT_CACHE.pop(k, None)
    return data


@router.get('/weather/alerts')
def weather_alerts(ctx: dict = Depends(get_farm_ctx)):
    conn = db.get_conn()
    farm = conn.execute('SELECT lat, lon, greenhouse_delta FROM farms WHERE id=?',
                        (ctx['farm_id'],)).fetchone()
    conn.close()
    lat = _num(farm['lat'] if farm else None, 39.9)
    lon = _num(farm['lon'] if farm else None, 116.4)
    delta = _num(farm['greenhouse_delta'] if farm else None, 3.0)
    daily_vars = ('temperature_2m_max,temperature_2m_min,precipitation_sum,'
                  'relative_humidity_2m_max,wind_speed_10m_max')
    url = ('https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s&daily=%s'
           '&timezone=Asia%%2FShanghai&forecast_days=7&past_days=1' % (lat, lon, daily_vars))
    try:
        daily = _cached_alerts_json(lat, lon, url).get('daily', {})
    except Exception:
        log.warning('气象数据获取失败 lat=%s lon=%s', lat, lon, exc_info=True)
        raise HTTPException(502, '气象数据获取失败')

    times = daily.get('time', [])
    rows = []
    for i, t in enumerate(times):
        def pick(key):
            arr = daily.get(key, [])
            return arr[i] if i < len(arr) else None
        tmax, tmin = pick('temperature_2m_max'), pick('temperature_2m_min')
        rows.append({
            'date': t, 'tmax': tmax, 'tmin': tmin,
            'inside_max': round(tmax + delta, 1) if tmax is not None else None,
            'inside_min': round(tmin + delta, 1) if tmin is not None else None,
            'precip': pick('precipitation_sum'), 'humax': pick('relative_humidity_2m_max'),
            'wind': pick('wind_speed_10m_max'),
        })
    if not rows:
        raise HTTPException(502, '气象数据获取失败')

    alerts = []
    today = datetime.date.today().isoformat()
    for r in rows:
        if r['date'] < today:
            continue
        d = r['date']
        tmin, imax, precip, humax, wind = r['tmin'], r['inside_max'], r['precip'], r['humax'], r['wind']
        if tmin is not None and tmin <= 2:
            alerts.append({'date': d, 'type': '低温霜冻', 'level': 'danger' if tmin <= 0 else 'warn',
                           'message': '夜间最低 %s℃，棚内约 %s℃' % (tmin, r['inside_min']),
                           'action': '夜间加盖保温被/草帘，关严风口，预防冻害'})
        if imax is not None and imax >= 35:
            alerts.append({'date': d, 'type': '高温', 'level': 'danger' if imax >= 38 else 'warn',
                           'message': '棚内最高约 %s℃' % imax,
                           'action': '中午加大放风，必要时遮阳降温，避免落花落果'})
        if precip is not None and precip >= 25:
            alerts.append({'date': d, 'type': '强降雨', 'level': 'danger' if precip >= 50 else 'warn',
                           'message': '预计降雨 %s mm' % precip,
                           'action': '提前关闭风口，检查棚周排水，防止雨水倒灌'})
        if wind is not None and wind >= 10.8:
            # 审计 L1：以前用 round(wind/1.6) 线性换算，10.8 m/s 会报「7 级」（实际 6 级）。
            # 改用蒲福风级的标准区间查表。
            level = _beaufort(wind)
            alerts.append({'date': d, 'type': '大风', 'level': 'danger' if wind >= 17.2 else 'warn',
                           'message': '最大风速 %s m/s（约 %d 级）' % (wind, level),
                           'action': '加固压膜线、地锚和棚门，收起遮阳网'})
        if humax is not None and humax >= 95 and imax is not None and 15 <= imax <= 30:
            alerts.append({'date': d, 'type': '高湿病害', 'level': 'warn',
                           'message': '外界湿度 %s%%，棚内易结露' % humax,
                           'action': '加强放风排湿，重点预防灰霉病、叶霉病和晚疫病'})

    rainy = [r['date'] for r in rows if r['date'] >= today and (r['precip'] or 0) >= 1]
    if len(rainy) >= 3:
        alerts.append({'date': rainy[0], 'type': '连阴雨', 'level': 'warn',
                       'message': '未来有 %d 天降雨，光照不足、湿度偏高' % len(rainy),
                       'action': '减少浇水，加强放风，必要时补光并提前防病'})

    for i in range(1, len(rows)):
        prev, cur = rows[i - 1], rows[i]
        if prev['tmax'] is not None and cur['tmax'] is not None and prev['tmax'] - cur['tmax'] >= 8:
            alerts.append({'date': cur['date'], 'type': '降温', 'level': 'warn',
                           'message': '最高温较前一天下降 %s℃' % round(prev['tmax'] - cur['tmax'], 1),
                           'action': '提前做好保温，避免植株冷害'})

    order = {'danger': 0, 'warn': 1}
    alerts.sort(key=lambda x: (x['date'], order[x['level']]))
    return {'today': today, 'lat': lat, 'lon': lon, 'greenhouse_delta': delta,
            'alerts': alerts, 'daily': rows}
