# -*- coding: utf-8 -*-
"""农事任务：标准种植计划生成（按茬期/品种的定植日推算，幂等去重）"""
import datetime
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request

from . import db
from .deps import get_farm_ctx, require_owner

router = APIRouter(prefix='/api')

# (key, 起始天, 重复间隔天, 重复截止天, 类型, 标题, 说明)
# 相对「定植日」的天数；重复项按间隔展开，只生成今天及以后的待办
TASK_TEMPLATE = [
    ('plant',       0, None, None, '定植', '定植', '按计划株行距定植，浇透定植水'),
    ('water',       1, None, None, '浇水', '浇定植水', '定植后浇透水，促进缓苗'),
    ('check',       3, None, None, '其他', '查苗补苗', '检查缺苗死苗，及时补栽'),
    ('vent',        7, None, None, '放风', '缓苗放风', '晴天中午开始放风炼苗，逐步加大通风'),
    ('vent2',       7,    7,  110, '放风', '放风控温', '晴天中午放风，棚温超过 30℃ 及时通风'),
    ('fertilize',  10, None, None, '施肥', '提苗肥', '随水追施平衡型水溶肥'),
    ('trellis',    15, None, None, '整枝', '吊蔓/插架', '搭架或吊蔓，引蔓上架'),
    ('prune',      18,    7,  110, '整枝', '整枝打杈', '去除侧枝与下部老叶，改善通风透光'),
    ('pollinate',  22,    5,   70, '蘸花', '蘸花保果', '上午蘸花，浓度随棚温调整'),
    ('thin',       25, None, None, '疏果', '疏果', '每穗留 3~4 个果，疏除畸形果'),
    ('fertilize2', 28,   14,  112, '施肥', '追施膨果肥', '高钾水溶肥，促进果实膨大'),
    ('spray',      30,   14,  112, '打药', '病虫害预防', '重点防灰霉/晚疫/白粉虱，严格遵守安全间隔期'),
    ('dehumid',    35, None, None, '放风', '花前放风控湿', '控制棚内湿度，降低灰霉病风险'),
    ('harvest',    70, None, None, '采收', '采收准备', '准备采收筐，确定分级标准'),
    ('pick',       75,    7,  125, '采收', '采收', '按成熟度分批采收并记录产量'),
    ('clean',     125, None, None, '其他', '拉秧清园', '病残体集中处理，准备闷棚消毒'),
]

# 重复任务没填截止天时的默认跨度：覆盖一茬番茄的完整生长期
DEFAULT_SPAN_DAYS = 125
# 审计 2026-11-30 H1：until_days 经通用 CRUD 的数值校验放行（上限 1e9），
# 这里若不收敛，repeat_days=1 + until_days=1e9 会展开成 10 亿元素列表直接 OOM。
MAX_OCCURRENCES_PER_TEMPLATE = 400
# 单次生成任务总数上限（模板数 × 展开数的第二道闸）
MAX_TASKS_PER_GENERATE = 1000


def _occurrences(offset, repeat, until):
    """展开重复任务。

    审计 H8：以前 `until` 为空时除首日外一次都不展开——用户建「每 3 天浇水」
    却没填截止天，只能得到 1 条一次性任务，与直觉相反且无提示。
    现在缺省跨度用 DEFAULT_SPAN_DAYS。

    审计 2026-11-30 H1：显式超大的 until 收敛到约一年的跨度，
    并对单模板展开条数设硬上限——正常业务（一茬 ≤ 半年）完全不受影响。
    """
    days = [offset]
    if repeat:
        end = until if until is not None else offset + DEFAULT_SPAN_DAYS
        end = min(end, offset + DEFAULT_SPAN_DAYS * 4)
        d = offset + repeat
        while d <= end and len(days) < MAX_OCCURRENCES_PER_TEMPLATE:
            days.append(d)
            d += repeat
    return days


async def _json_body(request: Request):
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(400, '请求体不是合法的 JSON')
    if not isinstance(body, dict):
        raise HTTPException(400, '请求体必须是 JSON 对象')
    return body


@router.post('/tasks/generate')
async def generate_tasks(request: Request, ctx: dict = Depends(get_farm_ctx)):
    """按标准模板生成农事计划；已生成过的计划项自动跳过（仅农场主）"""
    require_owner(ctx)
    body = await _json_body(request)
    if not isinstance(body, dict):
        raise HTTPException(400, '请求体必须是 JSON 对象')
    batch_id = body.get('batch_id') or ''
    variety_id = body.get('variety_id') or ''
    # list/dict 会被原样绑进 SQLite 参数 → ProgrammingError 500（审计 16.2 #3）
    if not isinstance(batch_id, str) or not isinstance(variety_id, str):
        raise HTTPException(400, '茬期/品种标识格式不正确')
    batch_id = batch_id.strip()
    variety_id = variety_id.strip()
    if not batch_id:
        raise HTTPException(400, '缺少茬期')
    conn = db.get_conn()
    try:
        batch = conn.execute('SELECT * FROM batches WHERE id=? AND farm_id=?',
                             (batch_id, ctx['farm_id'])).fetchone()
        if not batch:
            raise HTTPException(404, '茬期不存在')
        # 审计 H3：以前只校验存在，已结束茬也能生成 32 条未来待办，
        # 「已结束茬只读」被旁路（create_row 里有拦截，这里漏了）。
        if (batch['status'] or '') == 'closed':
            raise HTTPException(400, '该茬期已结束，不能生成标准计划；请切换到进行中的茬期')
        start = batch['start_date']
        if variety_id:
            v = conn.execute('SELECT * FROM varieties WHERE id=? AND farm_id=?',
                             (variety_id, ctx['farm_id'])).fetchone()
            if not v:
                raise HTTPException(404, '品种不存在')
            start = v['plant_date'] or start
        try:
            start_date = datetime.date.fromisoformat(start)
        except (TypeError, ValueError):
            raise HTTPException(400, '茬期或品种缺少有效的定植日期')
        today = datetime.date.today()
        scope = variety_id or 'batch'
        template = conn.execute(
            'SELECT * FROM task_templates WHERE farm_id=? AND active=1 ORDER BY offset_days, rowid',
            (ctx['farm_id'],)).fetchall()
        if not template:
            for key, offset, repeat, until, ttype, title, note in TASK_TEMPLATE:
                conn.execute(
                    'INSERT OR IGNORE INTO task_templates(id,farm_id,key,title,type,offset_days,'
                    'repeat_days,until_days,note,active) VALUES(?,?,?,?,?,?,?,?,?,1)',
                    (uuid.uuid4().hex, ctx['farm_id'], key, title, ttype, offset, repeat, until, note))
            conn.commit()
            template = conn.execute(
                'SELECT * FROM task_templates WHERE farm_id=? AND active=1 ORDER BY offset_days, rowid',
                (ctx['farm_id'],)).fetchall()
        created = 0
        skipped_past = 0
        for tpl in template:
            key, ttype, title = tpl['key'], tpl['type'], tpl['title']
            note = tpl['note'] or ''
            for idx, day in enumerate(_occurrences(tpl['offset_days'] or 0,
                                                   tpl['repeat_days'], tpl['until_days'])):
                # 需求 2026-12-01 L2：检查移入内层循环，1000 成为真正的硬上限
                if created >= MAX_TASKS_PER_GENERATE:
                    raise HTTPException(400, '一次生成的任务过多（上限 %d 条）；'
                                        '请检查任务模板的重复间隔与截止天数'
                                        % MAX_TASKS_PER_GENERATE)
                due = start_date + datetime.timedelta(days=day)
                if due < today:
                    skipped_past += 1
                    continue
                plan_key = '%s:%s:%d' % (scope, key, idx)
                cur = conn.execute(
                    'INSERT OR IGNORE INTO tasks(id,farm_id,batch_id,variety_id,title,type,'
                    'due_date,status,priority,note,done_at,log_id,plan_key,created_by,created_at) '
                    'VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                    (uuid.uuid4().hex, ctx['farm_id'], batch_id, variety_id, title, ttype,
                     due.isoformat(), 'pending', 0, note, '', '', plan_key,
                     ctx['user']['id'], datetime.datetime.now().isoformat(timespec='seconds')))
                created += cur.rowcount
        conn.commit()
    finally:
        conn.close()
    return {'created': created, 'skipped_past': skipped_past}
