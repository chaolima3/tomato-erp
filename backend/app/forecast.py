# -*- coding: utf-8 -*-
"""产量预测与销售计划：历史单产 / 人工目标 + 本茬已采收，按周分配预计产量"""
import datetime

from fastapi import APIRouter, Depends, HTTPException

from . import db
from .agro import gdd
from .deps import get_farm_ctx, require_owner
from .logging_setup import get_logger
from .price import _fetch_price_data

log = get_logger('tomato.forecast')
router = APIRouter(prefix='/api')

DEFAULT_YIELD_PER_MU = 6000.0  # 拱棚番茄参考单产 kg/亩
DEFAULT_PRICE = 6.0
WEEK_CURVE = [6, 12, 18, 20, 18, 14, 8, 4]  # 8 周分配占比，合计 100
TOMATO_PRICE_CODE = 'E000005'


def _week_start(d):
    return d - datetime.timedelta(days=d.weekday())


@router.get('/yield/forecast')
def yield_forecast(batch: str = None, variety: str = None, ctx: dict = Depends(get_farm_ctx)):
    require_owner(ctx)
    conn = db.get_conn()
    try:
        farm = conn.execute('SELECT area FROM farms WHERE id=?', (ctx['farm_id'],)).fetchone()
        area = float(farm['area'] or 1) if farm else 1.0
        if batch:
            b = conn.execute('SELECT * FROM batches WHERE id=? AND farm_id=?',
                             (batch, ctx['farm_id'])).fetchone()
        else:
            b = conn.execute("SELECT * FROM batches WHERE farm_id=? AND status='active' "
                             "ORDER BY start_date DESC LIMIT 1", (ctx['farm_id'],)).fetchone()
        if not b:
            raise HTTPException(404, '暂无茬期可预测')
        if variety:
            v = conn.execute('SELECT id, name FROM varieties WHERE id=? AND farm_id=?',
                             (variety, ctx['farm_id'])).fetchone()
            if not v:
                variety = None
        vname = ''
        if variety:
            vname = conn.execute('SELECT name FROM varieties WHERE id=? AND farm_id=?',
                                 (variety, ctx['farm_id'])).fetchone()['name']
        variety_count = conn.execute('SELECT COUNT(*) FROM varieties WHERE farm_id=? AND batch_id=?',
                                     (ctx['farm_id'], b['id'])).fetchone()[0] or 1

        vfilter = ' AND variety_id=?' if variety else ''
        vargs = (variety,) if variety else ()

        hist_yields = []
        samples = []
        for hb in conn.execute('SELECT id, name, status FROM batches WHERE farm_id=? AND id<>? '
                               'ORDER BY start_date', (ctx['farm_id'], b['id'])).fetchall():
            w = conn.execute('SELECT COALESCE(SUM(weight),0) FROM harvests WHERE farm_id=? AND batch_id=?'
                             + vfilter, (ctx['farm_id'], hb['id']) + vargs).fetchone()[0] or 0
            if not w:
                w = conn.execute('SELECT COALESCE(SUM(weight),0) FROM incomes WHERE farm_id=? AND batch_id=?'
                                 + vfilter, (ctx['farm_id'], hb['id']) + vargs).fetchone()[0] or 0
            if w and area:
                y = float(w) / area
                hist_yields.append(y)
                # 样本透明化：让用户能看到「历史均值」到底是哪几茬撑起来的，
                # 探针茬/失败茬混进均值时一眼能看出来（后续阶段再加 is_test 排除）。
                samples.append({'batch_id': hb['id'], 'batch_name': hb['name'] or '',
                                'status': hb['status'] or '', 'weight_kg': round(float(w), 1),
                                'yield_per_mu': round(y, 1)})
        avg_yield = sum(hist_yields) / len(hist_yields) if hist_yields else DEFAULT_YIELD_PER_MU
        override = float(b['expected_yield'] or 0)

        amt, kg = conn.execute('SELECT COALESCE(SUM(amount),0), COALESCE(SUM(weight),0) '
                               'FROM incomes WHERE farm_id=?' + vfilter,
                               (ctx['farm_id'],) + vargs).fetchone()
        if not kg:
            amt, kg = conn.execute('SELECT COALESCE(SUM(amount),0), COALESCE(SUM(weight),0) '
                                   'FROM incomes WHERE farm_id=?', (ctx['farm_id'],)).fetchone()
        # 均价口径：有历史成交按历史；没有时先置空，等市场价取回后回退（见下方）
        avg_price = (float(amt) / float(kg)) if kg else None
        price_basis = 'history' if kg else 'market'

        total_harvested = conn.execute('SELECT COALESCE(SUM(weight),0) FROM harvests '
                                       'WHERE farm_id=? AND batch_id=?',
                                       (ctx['farm_id'], b['id'])).fetchone()[0] or 0
        harvested = conn.execute('SELECT COALESCE(SUM(weight),0) FROM harvests '
                                 'WHERE farm_id=? AND batch_id=?' + vfilter,
                                 (ctx['farm_id'], b['id']) + vargs).fetchone()[0] or 0
        if not harvested:
            harvested = conn.execute('SELECT COALESCE(SUM(weight),0) FROM incomes '
                                     'WHERE farm_id=? AND batch_id=?' + vfilter,
                                     (ctx['farm_id'], b['id']) + vargs).fetchone()[0] or 0
        first_harvest = conn.execute('SELECT MIN(date) FROM harvests WHERE farm_id=? AND batch_id=?'
                                     + vfilter, (ctx['farm_id'], b['id']) + vargs).fetchone()[0]
    finally:
        conn.close()

    if not first_harvest:
        try:
            g = gdd(batch=b['id'], variety=variety, ctx=ctx)
            stage = next((s for s in g['stages'] if s['name'] == '第一穗成熟采收'), None)
            first_harvest = stage['date'] if stage else None
        except Exception:
            log.warning('预测：GDD 推算首次采收日失败，回退到定植日+100 天', exc_info=True)
            first_harvest = None
    if not first_harvest:
        try:
            first_harvest = (datetime.date.fromisoformat(b['start_date'])
                             + datetime.timedelta(days=100)).isoformat()
        except (TypeError, ValueError):
            first_harvest = (datetime.date.today() + datetime.timedelta(days=30)).isoformat()

    today = datetime.date.today()
    share = 1.0
    if variety:
        share = (float(harvested) / float(total_harvested)) if total_harvested else (1.0 / max(1, variety_count))
    yield_per_mu = override if override > 0 else avg_yield
    expected_total = round(yield_per_mu * area * share, 1)
    harvested = round(float(harvested or 0), 1)
    remaining = round(max(0.0, expected_total - harvested), 1)
    overproduced = round(max(0.0, harvested - expected_total), 1)
    first_d = datetime.date.fromisoformat(first_harvest)
    start_week = _week_start(max(today, first_d))

    market_500g = market_per_kg = None
    market_date = None
    try:
        p = _fetch_price_data(TOMATO_PRICE_CODE)
        latest = p.get('latest') or {}
        if latest.get('wholesale') is not None:
            market_500g = round(float(latest['wholesale']), 2)
            market_per_kg = round(market_500g * 2, 2)
            market_date = latest.get('date')
    except Exception:
        log.info('预测：菜价行情不可用，跳过市场价参考')

    # 无历史成交价：优先当日市场批发价（并标明口径），拿不到才用参考价
    if avg_price is None:
        if market_per_kg:
            avg_price = market_per_kg
            price_basis = 'market'
        else:
            avg_price = DEFAULT_PRICE
            price_basis = 'default'

    weeks = []
    if b['status'] != 'closed' and remaining > 0:
        for i, pct in enumerate(WEEK_CURVE):
            ws = start_week + datetime.timedelta(days=7 * i)
            we = ws + datetime.timedelta(days=6)
            week_kg = round(remaining * pct / 100.0, 1)
            weeks.append({'start': ws.isoformat(), 'end': we.isoformat(),
                          'label': '%s~%s' % (ws.strftime('%m-%d'), we.strftime('%m-%d')),
                          'kg': week_kg, 'revenue': round(week_kg * avg_price, 2)})

    basis = 'batch' if override > 0 else ('history' if hist_yields else 'default')
    if override > 0:
        note = '按本茬设定的目标单产 %.0f kg/亩推算' % override
    elif hist_yields:
        note = '按历史 %d 茬平均单产推算（%s）' % (
            len(hist_yields), '、'.join(s['batch_name'] for s in samples[:5]))
    else:
        note = '暂无历史产量：%.0f kg/亩 仅为行业参考值，不是本棚预测；请在下方设置目标单产' % DEFAULT_YIELD_PER_MU
    if price_basis == 'history':
        note += '；均价按本棚历史成交'
    elif price_basis == 'market':
        note += '；均价暂无成交记录，按当日市场批发价'
    else:
        note += '；均价为参考价（无成交也无行情）'
    if variety:
        note += '；品种「%s」按当前产量占比 %.0f%% 分摊' % (vname, share * 100)

    sample_count = len(hist_yields)
    confidence = 'none' if sample_count == 0 else ('low' if sample_count == 1 else 'normal')

    return {
        'batch_id': b['id'], 'batch_name': b['name'], 'status': b['status'],
        'variety_id': variety, 'variety_name': vname, 'variety_share': round(share, 3),
        'area_mu': area, 'avg_yield_per_mu': round(yield_per_mu, 1),
        'yield_basis': basis, 'expected_yield_override': override or None,
        'expected_total_kg': expected_total, 'harvested_kg': harvested,
        'remaining_kg': remaining, 'overproduced_kg': overproduced,
        'avg_price': round(avg_price, 2), 'price_basis': price_basis,
        'samples': samples, 'sample_count': sample_count, 'confidence': confidence,
        'first_harvest_date': first_harvest,
        'weeks': weeks, 'note': note,
        'market_price_500g': market_500g, 'market_price_per_kg': market_per_kg,
        'market_price_date': market_date,
    }
