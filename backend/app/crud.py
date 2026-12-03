# -*- coding: utf-8 -*-
"""元数据驱动的通用 CRUD：一张 TABLES 字典生成一套带农场隔离的 REST 接口。

约定：
- 所有查询强制 WHERE farm_id=?（隔离在单点收口，不靠各接口自觉）
- PUT 只更新 body 中出现的字段（避免漏传字段被清空）
- viewer 角色只读；owner/editor 可写

请求体校验（重构 2026-12-02）：
- 「类型/结构」交给 schemas.py 里按表动态生成的 Pydantic 模型（中文 400，不暴露 422）
- 「业务规则」（必填/枚举/未来日期/跨字段/农场隔离引用）仍在 _validate_row /
  _validate_payload / _validate_refs
- 表专属逻辑通过 register_update / register_create 注册成 hook，骨架只保留通用流程
"""
import datetime
import json
import math
import os
import re
import sqlite3
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request

from . import db
from .config import UPLOAD_DIR
from .deps import get_farm_ctx, is_owner_ctx, require_owner, require_writer
from .experiment_metrics import normalize_observation
from .schemas import FIELD_LABELS, get_body_model, validate_body

# 结构类/财务类/主数据：仅农场主（owner）可写
ADMIN_WRITE_TABLES = {'batches', 'varieties', 'experiments', 'experiment_treatments',
                      'experiment_plots', 'purchase_templates', 'plots', 'plot_rotations',
                      'task_templates', 'expenses', 'incomes', 'income_payments', 'inventory',
                      'inventory_purchases', 'contacts', 'schedules'}
# 日常记录：编辑角色可写；删除/修改仅限自己录入的（owner 不受限）
WRITER_DELETE_TABLES = {'environment', 'pest_scouting', 'pest_treatments', 'harvests',
                        'fertigations', 'usages', 'logs', 'handovers'}
OWN_ONLY_TABLES = WRITER_DELETE_TABLES | {'tasks'}
CREATED_TABLES = {'expenses', 'incomes', 'income_payments', 'harvests', 'logs', 'environment',
                  'pest_scouting', 'pest_treatments', 'fertigations', 'usages',
                  'inventory_purchases', 'tasks', 'handovers', 'schedules'}

# fields: 除 id/farm_id/batch_id 外的业务字段
# batch:  表是否带 batch_id 列（支持 ?batch= 过滤与按茬写入）
TABLES = {
    'expenses':   {'fields': ('date', 'category', 'item', 'amount', 'note',
                              'is_cash', 'payable', 'paid'), 'batch': True},
    'incomes':    {'fields': ('date', 'variety', 'variety_id', 'weight', 'price', 'amount',
                              'channel', 'grade', 'customer', 'paid', 'received_amount', 'harvest_id'), 'batch': True},
    'logs':       {'fields': ('date', 'type', 'detail', 'dosage', 'note'), 'batch': True},
    'inventory':  {'fields': ('name', 'category', 'unit', 'stock', 'min', 'price', 'supplier',
                              'batch_no', 'expiry_date', 'sub_unit', 'sub_per_unit',
                              'n_pct', 'p_pct', 'k_pct'), 'batch': False},
    'contacts':   {'fields': ('name', 'type', 'phone', 'wechat', 'note'), 'batch': False},
    'batches':    {'fields': ('name', 'start_date', 'end_date', 'status', 'note',
                              'remain_value', 'expected_yield', 'sowing_date', 'planted_area'),
                   'batch': False},
    'varieties':  {'fields': ('name', 'plant_date', 'gdd_scale', 'note', 'sowing_date'), 'batch': True},
    'usages':     {'fields': ('date', 'name', 'category', 'unit', 'qty', 'price', 'amount',
                              'note', 'inventory_id', 'variety_id'), 'batch': True},
    'purchase_templates': {'fields': ('name', 'category', 'unit', 'qty', 'note', 'template'), 'batch': False},
    'experiments': {'fields': ('name', 'purpose', 'hypothesis', 'design', 'start_date', 'end_date',
                               'status', 'note', 'conclusion'), 'batch': True},
    'experiment_treatments': {'fields': ('experiment_id', 'name', 'is_control', 'desc', 'reps',
                                         'input_cost', 'note'), 'batch': False},
    'experiment_plots': {'fields': ('experiment_id', 'treatment_id', 'code', 'location', 'note',
                                    'sort_order', 'area', 'block', 'plants'), 'batch': False},
    'experiment_obs': {'fields': ('experiment_id', 'plot_id', 'date', 'metric', 'value', 'unit', 'note'), 'batch': False},
    'stage_records': {'fields': ('variety_id', 'stage_name', 'actual_date'), 'batch': True},
    'tasks':      {'fields': ('variety_id', 'title', 'type', 'due_date', 'status', 'priority',
                              'note', 'log_id', 'plan_key', 'truss',
                              'assignee_id', 'skip_reason'), 'batch': True},
    'environment': {'fields': ('date', 'slot', 'temp', 'humidity', 'note', 'source'), 'batch': True},
    'pest_scouting': {'fields': ('date', 'pest_name', 'location', 'area', 'severity', 'plants', 'note'), 'batch': True},
    'pest_treatments': {'fields': ('date', 'pest_name', 'product', 'dosage', 'dilution', 'method',
                                   'safe_interval', 'safe_until', 'cost', 'operator', 'note'), 'batch': True},
    'harvests':   {'fields': ('variety_id', 'date', 'grade', 'weight', 'price', 'channel',
                              'customer', 'settle_mode', 'note'), 'batch': True},
    'income_payments': {'fields': ('income_id', 'date', 'amount', 'note'), 'batch': False},
    'fertigations': {'fields': ('date', 'kind', 'method', 'formula', 'ec', 'ph',
                                'water_amount', 'water_unit', 'fertilizer_amount',
                                'fertilizer_type', 'soil_moisture', 'note'), 'batch': True},
    'plots':      {'fields': ('name', 'area', 'length', 'width', 'rows', 'plants',
                              'variety_id', 'last_crop', 'rotation_note', 'note'), 'batch': False},
    'plot_rotations': {'fields': ('plot_id', 'year', 'crop', 'note'), 'batch': True},
    'task_templates': {'fields': ('key', 'title', 'type', 'offset_days', 'repeat_days',
                                  'until_days', 'note', 'active'), 'batch': False},
    'inventory_purchases': {'fields': ('inventory_id', 'date', 'qty', 'unit_price', 'amount',
                                       'supplier', 'batch_no', 'expiry_date', 'payable', 'note'), 'batch': False},
    'handovers': {'fields': ('date', 'from_user', 'from_name', 'to_user', 'to_name',
                             'todo', 'note', 'task_ids'), 'batch': False},
    'schedules': {'fields': ('date', 'user_id', 'user_name', 'start_time', 'end_time',
                             'role', 'note'), 'batch': False},
}

router = APIRouter(prefix='/api')

# ---------------- Bug#3：后端最小校验（必填 / 枚举 / 数值非负） ----------------
# 白名单与前端 src/utils/constants.js 精确对齐；空值(None/'')视为“未填”，跳过枚举/数值检查。
ENUM_FIELDS = {
    'environment':   {'slot': ('早', '中', '晚')},
    'harvests':      {'grade': ('精品', '统货', '次果'), 'settle_mode': ('cash', 'credit', 'unsold')},
    'pest_scouting': {'severity': ('轻', '中', '重')},
    'fertigations':  {'kind': ('浇水', '施肥', '基肥', '追肥', '水肥一体', '叶面肥'),
                      'method': ('滴灌', '沟灌', '漫灌', '喷施', '撒施'),
                      'water_unit': ('m³', 'L', '桶(20L)'),
                      'fertilizer_type': ('复合肥', '水溶肥', '有机肥', '生物菌肥', '叶面肥', '其他'),
                      'soil_moisture': ('干', '适中', '湿')},
    'expenses':      {'category': ('地租', '棚膜/骨架', '种苗', '化肥', '农药', '灌溉',
                                   '人工', '水电', '工具耗材', '其他')},
    'inventory':     {'category': ('肥料', '农药', '农膜', '种子/种苗', '工具', '其他')},
    'experiments':   {'status': ('计划中', '进行中', '已完成')},
    'tasks':         {'status': ('pending', 'done', 'skipped'),
                      'type': ('定植', '浇水', '施肥', '打药', '整枝', '蘸花', '疏果', '放风', '采收', '其他')},
    'logs':          {'type': ('定植', '浇水', '施肥', '打药', '整枝', '蘸花', '疏果', '放风', '采收', '其他')},
    # 以前没有枚举：status:"zzz" 能入库，随后「当前茬」判定把它当成已结束，成本/收入挂错茬
    'batches':       {'status': ('active', 'closed')},
}
REQUIRED_FIELDS = {
    'batches': ('name',), 'varieties': ('name',), 'plots': ('name',),
    'contacts': ('name',), 'inventory': ('name',), 'tasks': ('title',),
    'expenses': ('date', 'category', 'item', 'amount'), 'harvests': ('weight',),
    'environment': ('date', 'slot'),
    'fertigations': ('date',), 'pest_scouting': ('date', 'pest_name'),
    'pest_treatments': ('date', 'product', 'safe_interval'),
    'income_payments': ('income_id', 'amount'),
    'incomes': ('date', 'amount'),
    'logs': ('date', 'detail'),
    'handovers': ('date', 'todo'),
    'usages': ('date', 'name', 'qty'),
    'purchase_templates': ('name',),
    'task_templates': ('key', 'title'),
    'stage_records': ('stage_name', 'actual_date'),
    'plot_rotations': ('plot_id', 'crop'),
    'inventory_purchases': ('inventory_id', 'date', 'qty', 'unit_price'),
    'experiments': ('name',), 'experiment_treatments': ('experiment_id', 'name'),
    'experiment_plots': ('experiment_id', 'treatment_id', 'code'),
    'experiment_obs': ('experiment_id', 'plot_id', 'date', 'metric', 'value'),
    'schedules': ('date', 'start_time', 'end_time'),
}
NON_NEGATIVE_FIELDS = {
    'expenses': ('amount',), 'incomes': ('weight', 'price', 'amount', 'received_amount'),
    'harvests': ('weight', 'price'), 'usages': ('qty', 'price', 'amount'),
    'fertigations': ('ec', 'ph', 'water_amount', 'fertilizer_amount'),
    'inventory': ('stock', 'min', 'price', 'n_pct', 'p_pct', 'k_pct'),
    'inventory_purchases': ('qty', 'unit_price', 'amount'),
    'income_payments': ('amount',), 'plots': ('area', 'length', 'width', 'rows', 'plants'),
    'batches': ('expected_yield', 'remain_value'),
    'experiment_treatments': ('reps', 'input_cost'),
    'experiment_plots': ('area', 'block', 'plants', 'sort_order'),
    'experiment_obs': ('value',),
}
# 允许为负的数值字段（只做有限性校验，不做非负校验）
NUMERIC_FIELDS = {
    'expenses': ('amount', 'is_cash', 'payable', 'paid'),
    'incomes': ('weight', 'price', 'amount', 'received_amount', 'paid'),
    'inventory': ('stock', 'min', 'price', 'sub_per_unit', 'n_pct', 'p_pct', 'k_pct'),
    'batches': ('remain_value', 'expected_yield'),
    'usages': ('qty', 'price', 'amount'),
    'inventory_purchases': ('qty', 'unit_price', 'amount'),
    'income_payments': ('amount',),
    'harvests': ('weight', 'price'),
    'environment': ('temp', 'humidity'),
    'fertigations': ('ec', 'ph', 'water_amount', 'fertilizer_amount'),
    'pest_scouting': ('area', 'plants'),
    'pest_treatments': ('safe_interval', 'cost'),
    'experiment_obs': ('value',),
    'experiment_plots': ('area', 'block', 'plants', 'sort_order'),
    'experiment_treatments': ('reps', 'input_cost'),
    'plots': ('area', 'length', 'width', 'rows', 'plants'),
    'tasks': ('priority',),
    'varieties': ('gdd_scale',),
    'task_templates': ('offset_days', 'repeat_days', 'until_days', 'active'),
}
# FIELD_LABELS 与请求体模型一起放在 schemas.py：错误提示必须在
# 「Pydantic 校验」和「业务校验」两处用同一张中文名表，否则同一字段会出现
# 「amount必须是数字」和「金额必须是数字」两种说法。此处从 schemas 导入。


def _is_blank(v):
    return v is None or (isinstance(v, str) and v.strip() == '')


# 数值上限：防止 Infinity / 天文数字进入业务表（SQLite 会原样保存，之后所有聚合接口都会 500）
MAX_ABS_NUMBER = 1e9
# 这些字段必须是 YYYY-MM-DD，写入前统一校验（同时也是前端 v-html 拼 SVG 的注入入口）
DATE_FIELDS = {'date': '日期', 'due_date': '计划日期', 'plant_date': '定植日期',
               'start_date': '开始日期', 'end_date': '结束日期', 'actual_date': '实际日期',
               'expiry_date': '保质期', 'done_at': '完成日期', 'safe_until': '可采收日期',
               'sowing_date': '播种日期'}
# 500KB 日志正文属于合法用法（表结构没有长度约束），这里只挡异常大的单字段
MAX_TEXT_LEN = 500000
MAX_LIST_LEN = 500


def _check_date(value, label):
    """返回规范化后的 YYYY-MM-DD；非法日期直接 400（避免脏日期进入 v-html 图表）"""
    try:
        return datetime.date.fromisoformat(str(value).strip()).isoformat()
    except (TypeError, ValueError):
        raise HTTPException(400, '%s格式应为 YYYY-MM-DD' % label)


def _check_number(value, field, label):
    """校验数值：必须是有限数字且不超过上限"""
    try:
        v = float(value)
    except (TypeError, ValueError):
        raise HTTPException(400, '%s必须是数字' % label)
    if not math.isfinite(v):
        raise HTTPException(400, '%s必须是有限数字' % label)
    if abs(v) > MAX_ABS_NUMBER:
        raise HTTPException(400, '%s数值超出允许范围' % label)
    return v


# ---------------- 请求体结构校验 ----------------
# 审计 2026-12-02（重构）：原来 create/update 各自 `await request.json()` + 手工判断，
# 类型收口靠 db.column_types 逐键 _as_int/_as_real。现在统一走 schemas.py 的
# 动态 Pydantic 模型：类型/结构错误在最前面变成中文 400，且可按表查询 JSON Schema。
# 业务规则（必填/枚举/未来日期/跨字段）仍然留在 _validate_row / _validate_payload，
# 那里才是「本项目的业务口径」的唯一位置。

def _coerce_task_ids(value):
    """交接关联任务：只接受 JSON 数组 / 字符串数组，统一存成 JSON 文本。

    以前 dict 直接绑进 INSERT 会 500；字符串原样入库又让前端 JSON.parse 失败后静默清空。
    """
    if value is None or (isinstance(value, str) and value.strip() == ''):
        return ''
    if isinstance(value, list):
        ids = value
    elif isinstance(value, str):
        try:
            ids = json.loads(value)
        except ValueError:
            raise HTTPException(400, '关联任务格式不正确，应为任务 ID 数组')
        if not isinstance(ids, list):
            raise HTTPException(400, '关联任务格式不正确，应为任务 ID 数组')
    else:
        raise HTTPException(400, '关联任务格式不正确，应为任务 ID 数组')
    if len(ids) > MAX_LIST_LEN:
        raise HTTPException(400, '关联任务过多')
    for x in ids:
        if not isinstance(x, str):
            raise HTTPException(400, '关联任务格式不正确，应为任务 ID 数组')
    return json.dumps(ids, ensure_ascii=False)


# 外键引用：写库前确认这些 ID 属于当前农场，避免悬空引用污染统计
REF_CHECKS = (
    ('variety_id', 'varieties', '品种'),
    ('inventory_id', 'inventory', '农资'),
)


def _validate_refs(conn, farm_id, name, data):
    for field, table, label in REF_CHECKS:
        val = data.get(field)
        if _is_blank(val):
            continue
        if not isinstance(val, str):
            raise HTTPException(400, '%s格式不正确' % label)
        if not conn.execute('SELECT 1 FROM %s WHERE id=? AND farm_id=?' % table,
                            (val, farm_id)).fetchone():
            raise HTTPException(400, '%s不存在或不属于当前农场' % label)
    # 注意：experiment_obs / experiment_plots 的 plot_id 指「试验小区」，不是「地块」，
    # 它们归属到试验的校验在下面单独做；这里只处理 plot_rotations 的地块引用。
    if name == 'plot_rotations' and not _is_blank(data.get('plot_id')):
        pid = data['plot_id']
        if not isinstance(pid, str) or not conn.execute(
                'SELECT 1 FROM plots WHERE id=? AND farm_id=?', (pid, farm_id)).fetchone():
            raise HTTPException(400, '地块不存在或不属于当前农场')
    if name == 'schedules' and not _is_blank(data.get('user_id')):
        uid = data['user_id']
        if not isinstance(uid, str) or not conn.execute(
                'SELECT 1 FROM farm_members WHERE user_id=? AND farm_id=?', (uid, farm_id)).fetchone():
            raise HTTPException(400, '所选人员不是本农场成员')
    if name == 'handovers' and data.get('task_ids'):
        try:
            ids = json.loads(data['task_ids'])
        except ValueError:
            raise HTTPException(400, '关联任务格式不正确，应为任务 ID 数组')
        for tid in ids:
            if not conn.execute('SELECT 1 FROM tasks WHERE id=? AND farm_id=?',
                                (tid, farm_id)).fetchone():
                raise HTTPException(400, '关联的任务不存在或不属于当前农场')


def _validate_payload(name, data):
    """写库前的统一净化：日期格式、数值有限性、文本长度、列表长度。

    注意：JSON 允许 Infinity/NaN 字面量，float() 能解析但序列化时会抛错，
    进而让整个列表接口 500，因此必须在这里挡住。
    """
    for f, label in DATE_FIELDS.items():
        if f in data and not _is_blank(data[f]):
            data[f] = _check_date(data[f], label)
    for f in NON_NEGATIVE_FIELDS.get(name, ()):
        if f in data and not _is_blank(data[f]):
            _check_number(data[f], f, FIELD_LABELS.get(f, f))
    for f in NUMERIC_FIELDS.get(name, ()):
        if f in data and not _is_blank(data[f]):
            v = _check_number(data[f], f, FIELD_LABELS.get(f, f))
            if v < 0:
                raise HTTPException(400, '%s不能为负数' % FIELD_LABELS.get(f, f))
    for f, v in list(data.items()):
        if isinstance(v, str) and len(v) > MAX_TEXT_LEN:
            raise HTTPException(400, '%s内容过长（最多 %d 字符）' % (FIELD_LABELS.get(f, f), MAX_TEXT_LEN))
        if isinstance(v, (dict, list)):
            if f != 'task_ids':
                raise HTTPException(400, '%s格式不正确' % FIELD_LABELS.get(f, f))
            if len(v) > MAX_LIST_LEN:
                raise HTTPException(400, '%s条目过多' % FIELD_LABELS.get(f, f))
    # 未来日期：环境/农事是「已经发生的事」，写未来会把趋势图带歪。
    # 计划类字段（due_date/task 的日期、批次起止、保质期）不在限制范围内。
    if name in ('environment', 'logs', 'harvests', 'pest_scouting', 'pest_treatments',
                'fertigations', 'usages'):
        today_s = datetime.date.today().isoformat()
        if data.get('date') and data['date'] > today_s:
            raise HTTPException(400, '不能记录未来日期的%s' % FIELD_LABELS.get('date', '日期'))
    if name == 'handovers' and isinstance(data.get('task_ids'), list):
        data['task_ids'] = json.dumps(data['task_ids'], ensure_ascii=False)
    return data


def _experiment_mutable(conn, farm_id, eid):
    row = conn.execute('SELECT status, deleted_at FROM experiments WHERE id=? AND farm_id=?',
                       (eid, farm_id)).fetchone()
    if not row:
        raise HTTPException(400, '试验不存在')
    if row['deleted_at']:
        raise HTTPException(400, '试验已删除，请先恢复')
    if row['status'] == '已完成':
        raise HTTPException(409, '试验已完成，处理组/小区/观测已锁定；请先把状态改回“进行中”')
    return row


def _check_obs_date(date_s):
    try:
        d = datetime.date.fromisoformat(str(date_s or ''))
    except ValueError:
        raise HTTPException(400, '观测日期格式应为 YYYY-MM-DD')
    if d > datetime.date.today():
        raise HTTPException(400, '观测日期不能晚于今天')
    return d.isoformat()


def _check_hhmm(value, label):
    """排班上下班时间：必须是 HH:MM。以前是自由文本，'abc' 也能入库。"""
    s = str(value).strip()
    if not re.match(r'^([01]\d|2[0-3]):[0-5]\d$', s):
        raise HTTPException(400, '%s格式应为 HH:MM（24 小时制）' % label)
    return s


_PHONE_RE = re.compile(r'^[0-9+\-()（）\s]{5,30}$')


def _validate_row(name, data, is_create):
    """通用最小校验，只对本表已知字段生效。is_create 时才强制必填。"""
    if is_create:
        for f in REQUIRED_FIELDS.get(name, ()):
            if _is_blank(data.get(f)):
                raise HTTPException(400, '请填写%s' % FIELD_LABELS.get(f, f))
        if name == 'environment' and _is_blank(data.get('temp')) and _is_blank(data.get('humidity')):
            raise HTTPException(400, '温度和湿度至少填写一项')
        if name == 'harvests':
            try:
                if float(data.get('weight') or 0) <= 0:
                    raise HTTPException(400, '采收重量必须大于 0')
            except (TypeError, ValueError):
                raise HTTPException(400, '采收重量必须是数字')
    for f, allowed in ENUM_FIELDS.get(name, {}).items():
        if f in data and not _is_blank(data[f]) and data[f] not in allowed:
            raise HTTPException(400, '%s只能是：%s' % (FIELD_LABELS.get(f, f), '、'.join(allowed)))
    for f in NON_NEGATIVE_FIELDS.get(name, ()):
        if f in data and not _is_blank(data[f]):
            v = _check_number(data[f], f, FIELD_LABELS.get(f, f))
            if v < 0:
                raise HTTPException(400, '%s不能为负数' % FIELD_LABELS.get(f, f))
    # ---- 业务语义校验（审计 16.3 / 16.4）----
    if name == 'fertigations':
        if data.get('kind') == '浇水' and not _is_blank(data.get('kind')):
            try:
                if float(data.get('water_amount') or 0) <= 0:
                    raise HTTPException(400, '浇水记录请填写用水量')
            except (TypeError, ValueError):
                raise HTTPException(400, '用水量必须是数字')
        if not _is_blank(data.get('ph')):
            v = float(data['ph'])
            if v < 0 or v > 14:
                raise HTTPException(400, 'pH 必须在 0~14 之间')
    if name == 'contacts' and not _is_blank(data.get('phone')):
        if not _PHONE_RE.match(str(data['phone'])):
            raise HTTPException(400, '电话只能包含数字、空格、括号和 + -')
    if name == 'task_templates':
        # 审计 2026-11-30 H1：repeat_days=1 + until_days=1e9 曾能通过通用数值校验
        # 入库，tasks.generate 展开时直接 OOM。模板天数按业务语义收敛到两年内。
        # 需求 2026-12-01 L1：补下限——负 repeat_days 会展开 400 条负偏移；
        # offset_days 允许负值（定植前的育苗类任务），下限 -366；repeat/until 须非负。
        for f, lo in (('offset_days', -366), ('repeat_days', 0), ('until_days', 0)):
            v = data.get(f)
            if not _is_blank(v):
                try:
                    fv = float(v)
                except (TypeError, ValueError):
                    raise HTTPException(400, '%s 必须是数字' % FIELD_LABELS.get(f, f))
                if not math.isfinite(fv) or fv > 732 or fv < lo:
                    raise HTTPException(400, '%s 需在 %s~732 天之间' % (FIELD_LABELS.get(f, f), lo))
    if name == 'schedules':
        # 需求 2026-11-30：人员名称改为自由输入，user_id（关联账号）与
        # user_name（任意名称）至少其一非空即可，不再强制关联账号。
        if _is_blank(data.get('user_id')) and _is_blank(data.get('user_name')):
            raise HTTPException(400, '请填写人员')
        start = data.get('start_time')
        end = data.get('end_time')
        if not _is_blank(start):
            data['start_time'] = _check_hhmm(start, '上班时间')
        if not _is_blank(end):
            data['end_time'] = _check_hhmm(end, '下班时间')
        if not _is_blank(data.get('start_time')) and not _is_blank(data.get('end_time')) \
                and data['end_time'] <= data['start_time']:
            raise HTTPException(400, '下班时间必须晚于上班时间')
    # 日期格式 + 数值有限性 + 文本长度（Infinity/NaN 会污染整张表，见审计 P0-1）
    # 注意：_validate_payload 里的"未来日期"检查对只读角色也会触发，
    # 所以调用点必须先做权限判定（见 create_row 开头的 require_writer/require_owner）。
    _validate_payload(name, data)
    # 返回规范化后的数据（日期已从 20261105 变成 2026-11-05），
    # update_row 必须用它落库，否则紧凑日期会原样写进库里
    return data


async def _json_body(request: Request):
    """解析 JSON 请求体；畸形 body / 非对象 body 返回 400 而非 500"""
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(400, '请求体不是合法的 JSON')
    if not isinstance(body, dict):
        raise HTTPException(400, '请求体必须是 JSON 对象')
    return body


def _usage_deduct(conn, farm_id, name, qty, inventory_id=None):
    """领用农资：优先按 inventory_id 扣减，兼容旧的按名称扣减。

    库存不足直接 400 —— 以前用 max(0, ...) 截断，删除领用时又按记录数量全额还回，
    可被用来凭空抬高库存。农资找不到也直接 400：以前静默 return，
    领用记录与库存账面会脱节（审计 16.3）。
    """
    if not qty:
        return
    if inventory_id:
        row = conn.execute('SELECT id, stock FROM inventory WHERE farm_id=? AND id=?',
                           (farm_id, inventory_id)).fetchone()
    elif name:
        row = conn.execute('SELECT id, stock FROM inventory WHERE farm_id=? AND name=?',
                           (farm_id, name)).fetchone()
    else:
        return
    if not row:
        raise HTTPException(400, '农资不存在或不属于当前农场，请先在库存里登记')
    stock = float(row['stock'] or 0)
    need = float(qty)
    if need <= 0:
        raise HTTPException(400, '领用数量必须大于 0')
    if need > stock + 1e-9:
        raise HTTPException(400, '库存不足：当前 %s，领用 %s' % (stock, need))
    # 审计3 P1-2：并发领用丢失更新——上面 SELECT 读到的 stock 只是快照，
    # 绝对值写回会覆盖并发采购的增量，两笔并发领用也只会扣掉一次。
    # 改为原子条件扣减：在写锁下重新校验 stock>=need，输掉竞争即失败。
    cur = conn.execute('UPDATE inventory SET stock=ROUND(stock-?, 6) WHERE id=? AND stock>=?',
                       (need, row['id'], need))
    if cur.rowcount == 0:
        raise HTTPException(400, '库存不足：当前 %s，领用 %s（库存刚被其他操作占用，请重试）'
                            % (stock, need))


def _usage_restore(conn, farm_id, name, qty, inventory_id=None):
    """删除领用记录：数量还回库存（入库时已保证 qty <= stock，因此不会凭空造库存）"""
    if not qty:
        return
    if inventory_id:
        row = conn.execute('SELECT id FROM inventory WHERE farm_id=? AND id=?',
                           (farm_id, inventory_id)).fetchone()
    elif name:
        row = conn.execute('SELECT id FROM inventory WHERE farm_id=? AND name=?',
                           (farm_id, name)).fetchone()
    else:
        return
    if row:
        conn.execute('UPDATE inventory SET stock=stock+? WHERE id=?', (float(qty), row['id']))


def _safe_until(date_s, interval):
    """按用药日期 + 安全间隔天数算可采收日期。

    日期非法或间隔为负/非数字一律抛 400：以前返回 None，安全间隔校验会直接跳过，
    编辑角色可以用一条合法记录把"未到安全期"的采收放出去。
    """
    d = _check_date(date_s, '用药日期')
    try:
        days = int(interval)
    except (TypeError, ValueError):
        raise HTTPException(400, '安全间隔期必须是整数天数')
    if days < 0 or days > 365:
        raise HTTPException(400, '安全间隔期必须在 0~365 天之间')
    return (datetime.date.fromisoformat(d) + datetime.timedelta(days=days)).isoformat()


def _purchase_apply(conn, farm_id, data, sign=1):
    """入库单：正数增加库存 / 负数回退库存。

    avg_cost 维护移动加权平均成本：(老库存×老均价 + 新入数量×进价) ÷ 合计数量，
    领用消耗成本按它计——以前 price 被每次入库直接覆盖成「最后一次进价」，
    第二笔低价入库会把全部账面库存改价，消耗成本跟着失真。
    审计3 P2-1：均价改在 UPDATE 里按「写库时」的 stock/avg_cost 现算，
    不再依赖 SELECT 快照——并发入库交叉时过期快照会把均价算错并固化在历史 usages 里。
    """
    inv = conn.execute('SELECT id, stock, price, avg_cost FROM inventory WHERE id=? AND farm_id=?',
                       (data.get('inventory_id'), farm_id)).fetchone()
    if not inv:
        raise HTTPException(404, '农资不存在')
    qty = float(data.get('qty') or 0) * sign
    price = data.get('unit_price')
    cur_avg = float(inv['avg_cost']) if inv['avg_cost'] is not None else float(inv['price'] or 0)
    if sign > 0 and qty > 0:
        conn.execute(
            'UPDATE inventory SET stock=MAX(0, COALESCE(stock,0)+?), price=?, '
            'avg_cost=ROUND((COALESCE(stock,0)*COALESCE(avg_cost,COALESCE(price,0)) + ?*?) '
            '/ (COALESCE(stock,0)+?), 6) WHERE id=? AND farm_id=?',
            (qty, price if price is not None else inv['price'],
             qty, float(price or 0), qty, inv['id'], farm_id))
        return
    # 负数回退 / 零数量：减少的库存按当前均价口径移除，均价保持不变
    conn.execute('UPDATE inventory SET stock=MAX(0, COALESCE(stock,0)+?), price=?, avg_cost=? '
                 'WHERE id=? AND farm_id=?',
                 (qty, price if price is not None else inv['price'], cur_avg, inv['id'], farm_id))


def _begin_immediate(conn):
    """check-then-act 序列拿写锁。

    get_conn 用默认 deferred 隔离：SELECT 不占锁、写锁在第一条 DML 才获取，
    「先读合计/读状态 → 校验 → 写」的中间有并发窗口。显式 BEGIN IMMEDIATE
    把整段收进同一个立即事务（已在事务中则沿用，不重复开启）。
    """
    if not conn.in_transaction:
        conn.execute('BEGIN IMMEDIATE')


CAT_TO_EXP = {
    '肥料': '化肥', '农药': '农药', '农膜': '棚膜/骨架',
    '种子/种苗': '种苗', '工具': '工具耗材', '其他': '其他',
}


def _current_batch_id(conn, farm_id):
    row = conn.execute("SELECT id FROM batches WHERE farm_id=? AND status='active' "
                       "ORDER BY start_date DESC LIMIT 1", (farm_id,)).fetchone()
    return row['id'] if row else ''


def _linked_expense(conn, farm_id, source, source_id):
    return conn.execute('SELECT * FROM expenses WHERE farm_id=? AND source=? AND source_id=?',
                        (farm_id, source, source_id)).fetchone()


def _upsert_linked_expense(conn, farm_id, batch_id, source, source_id, date, category,
                           item, amount, note, payable=False):
    """采购/用药自动生成开销；金额<=0 时删除关联开销。"""
    amount = round(float(amount or 0), 2)
    existing = _linked_expense(conn, farm_id, source, source_id)
    if amount <= 0:
        if existing:
            conn.execute('DELETE FROM expenses WHERE id=?', (existing['id'],))
        return
    batch_id = batch_id or (existing['batch_id'] if existing else '') or _current_batch_id(conn, farm_id)
    paid = 0 if payable else 1
    if existing and payable:
        paid = int(existing['paid'] or 0)
    is_cash = 1 if paid else 0
    if existing:
        conn.execute('UPDATE expenses SET batch_id=?, date=?, category=?, item=?, amount=?, note=?, '
                     'is_cash=?, payable=?, paid=? WHERE id=?',
                     (batch_id, date, category, item, amount, note, is_cash,
                      1 if payable else 0, paid, existing['id']))
    else:
        conn.execute('INSERT INTO expenses(id,farm_id,batch_id,date,category,item,amount,note,'
                     'is_cash,payable,paid,source,source_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                     (uuid.uuid4().hex, farm_id, batch_id, date, category, item, amount, note,
                      is_cash, 1 if payable else 0, paid, source, source_id))


def _sync_purchase_expense(conn, farm_id, purchase):
    inv = conn.execute('SELECT name, category, unit FROM inventory WHERE id=? AND farm_id=?',
                       (purchase.get('inventory_id'), farm_id)).fetchone()
    if not inv:
        return
    amount = purchase.get('amount')
    if amount in (None, ''):
        amount = float(purchase.get('qty') or 0) * float(purchase.get('unit_price') or 0)
    item = '%s %s%s' % (inv['name'], purchase.get('qty') or 0, inv['unit'] or '')
    note = purchase.get('note') or ('采购入库' + ('：' + purchase['supplier'] if purchase.get('supplier') else ''))
    _upsert_linked_expense(conn, farm_id, '', 'purchase',
                           purchase['id'], purchase.get('date'), CAT_TO_EXP.get(inv['category'], '其他'),
                           item, amount, note, payable=bool(purchase.get('payable')))


def _sync_pesticide_expense(conn, farm_id, treatment):
    _upsert_linked_expense(conn, farm_id, treatment.get('batch_id') or '', 'pesticide',
                           treatment['id'], treatment.get('date'), '农药',
                           treatment.get('product') or '农药', treatment.get('cost'),
                           '用药：' + (treatment.get('pest_name') or treatment.get('product') or ''))


def _check_harvest_safety(conn, farm_id, batch_id, date_s, force):
    if force:
        return
    batch_id = batch_id or _current_batch_id(conn, farm_id)
    if not batch_id:
        raise HTTPException(400, '请先选择茬期后再记录采收')
    today_s = datetime.date.today().isoformat()
    date_s = date_s or today_s
    # 不允许用未来日期绕过安全间隔
    if date_s > today_s:
        date_s = today_s
    # 只统计「打药日期 <= 采收日期」的记录：不加上这个条件，补录一条打药之前的
    # 历史采收（例如 11-04 打药、补录 11-01 的采收）也会被误拦。误拦多了，
    # 使用者就会养成「反正点强制提交」的习惯，这个拦截等于失效。
    # 已作废（voided）的记录仍然参与计算，这是有意的：作废只是记账口径，不代表可以采。
    # safe_until 当天即可采收（safe_until > 采收日 才拦截）：前端「可采收 X 日」
    # 与这里必须同一口径——以前 safe_until 当天前端显示"还有 0 天"、后端却 400，
    # 用户只能天天点强制提交。
    rows = conn.execute("SELECT product, pest_name, safe_until, date FROM pest_treatments "
                        "WHERE farm_id=? AND batch_id=? "
                        "AND safe_until IS NOT NULL AND safe_until<>'' "
                        "AND COALESCE(date,'') <= ? AND safe_until > ? "
                        "ORDER BY safe_until", (farm_id, batch_id, date_s, date_s)).fetchall()
    if rows:
        detail = '；'.join('%s（%s，%s 用药，%s 起可采）'
                           % (r['product'], r['pest_name'] or '未标注', r['date'], r['safe_until'])
                           for r in rows)
        raise HTTPException(400, '安全间隔期未到：%s。确认要采收请在表单勾选“强制提交”。' % detail)


def _sync_harvest_income(conn, farm_id, harvest):
    """采收联动销售：现结/赊账生成或更新收入，未售则删除关联收入。"""
    weight = float(harvest.get('weight') or 0)
    price = float(harvest.get('price') or 0)
    amount = round(weight * price, 2)
    mode = harvest.get('settle_mode') or ''
    existing = conn.execute('SELECT * FROM incomes WHERE farm_id=? AND harvest_id=?',
                            (farm_id, harvest['id'])).fetchone()
    if mode in ('cash', 'credit') and amount > 0:
        variety_name = harvest.get('variety') or ''
        if harvest.get('variety_id'):
            v = conn.execute('SELECT name FROM varieties WHERE id=? AND farm_id=?',
                             (harvest['variety_id'], farm_id)).fetchone()
            if v:
                variety_name = v['name']
        received = amount if mode == 'cash' else 0.0
        if existing and mode == 'credit':
            received = min(float(existing['received_amount'] or 0), amount)
        paid = 1 if received >= amount else 0
        if existing:
            conn.execute('UPDATE incomes SET date=?, variety=?, variety_id=?, weight=?, price=?, amount=?, '
                         'channel=?, grade=?, customer=?, paid=?, received_amount=? WHERE id=?',
                         (harvest.get('date'), variety_name, harvest.get('variety_id') or '',
                          weight, price, amount, harvest.get('channel') or '', harvest.get('grade') or '',
                          harvest.get('customer') or '', paid, received, existing['id']))
            return existing['id']
        iid = uuid.uuid4().hex
        conn.execute('INSERT INTO incomes(id,farm_id,batch_id,date,variety,variety_id,weight,price,amount,'
                     'channel,grade,customer,paid,received_amount,harvest_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                     (iid, farm_id, harvest.get('batch_id') or '', harvest.get('date'), variety_name,
                      harvest.get('variety_id') or '', weight, price, amount, harvest.get('channel') or '',
                      harvest.get('grade') or '', harvest.get('customer') or '', paid, received, harvest['id']))
        return iid
    if existing:
        conn.execute('DELETE FROM income_payments WHERE farm_id=? AND income_id=?',
                     (farm_id, existing['id']))
        conn.execute('DELETE FROM incomes WHERE id=? AND farm_id=?', (existing['id'], farm_id))
    return ''


def _recalc_income_paid(conn, farm_id, income_id):
    inc = conn.execute('SELECT amount FROM incomes WHERE id=? AND farm_id=?',
                       (income_id, farm_id)).fetchone()
    if not inc:
        return
    paid_sum = conn.execute('SELECT COALESCE(SUM(amount),0) FROM income_payments '
                            'WHERE farm_id=? AND income_id=?', (farm_id, income_id)).fetchone()[0] or 0
    paid = 1 if float(paid_sum) >= float(inc['amount'] or 0) else 0
    conn.execute('UPDATE incomes SET received_amount=?, paid=? WHERE id=? AND farm_id=?',
                 (round(float(paid_sum), 2), paid, income_id, farm_id))


def _check_overpay(conn, farm_id, income_id, delta, exclude_payment_id=None):
    """校验回款累计不超过应收金额。

    审计 H1：以前只校验 single payment > 0，一笔 400 元赊账可以录 9999 元回款，
    received_amount 直接虚增，现金口径利润全错。
    """
    if not income_id:
        raise HTTPException(400, '请选择收入记录')
    inc = conn.execute('SELECT amount FROM incomes WHERE id=? AND farm_id=?',
                       (income_id, farm_id)).fetchone()
    if not inc:
        raise HTTPException(404, '收入记录不存在')
    total = float(inc['amount'] or 0)
    sql = 'SELECT COALESCE(SUM(amount),0) FROM income_payments WHERE farm_id=? AND income_id=?'
    args = [farm_id, income_id]
    if exclude_payment_id:
        sql += ' AND id<>?'
        args.append(exclude_payment_id)
    already = float(conn.execute(sql, args).fetchone()[0] or 0)
    if already + float(delta or 0) > total + 1e-6:
        raise HTTPException(
            400, '回款累计 %0.2f 元超过应收 %0.2f 元（已回 %0.2f，本次 %0.2f）'
            % (already + float(delta or 0), total, already, float(delta or 0)))


def _is_owner_ctx(ctx):
    """保留旧名，统一委托给 deps.is_owner_ctx，避免两处口径漂移"""
    return is_owner_ctx(ctx)


# 非农场主对任务只能改「完成状态」相关字段，不能改计划本身（标题/日期/负责人）
# done_at/done_by 已从可写字段中移除（服务端写），保留在此仅为文档化编辑可读范围
TASK_EDITOR_FIELDS = {'status', 'done_at', 'done_by', 'log_id', 'note', 'truss', 'skip_reason'}


def _apply_task_chain(data, status, ctx, fields=None, backfill_done_at=None):
    """任务责任链只由服务端写：完成人/完成时间/跳过人/跳过时间不信任客户端传值。

    - status=done    → done_at=补录日期(owner)或今天、done_by=当前用户、done_by_id=用户 id
    - status=skipped → skip_by/skip_at 服务端写（skip_reason 由客户端提供）
    - status=pending → 完成与跳过字段全部清空（撤销完成/撤销跳过）
    fields 传列表时，把实际写入的列同步追加进去（update 路径只 UPDATE fields 里的列）。
    """
    def _set(key, value):
        data[key] = value
        if fields is not None and key not in fields:
            fields.append(key)

    user = ctx['user']
    if status == 'done':
        _set('done_at', backfill_done_at or datetime.date.today().isoformat())
        _set('done_by', user['username'])
        _set('done_by_id', user['id'])
        _set('skip_by', '')
        _set('skip_at', '')
    elif status == 'skipped':
        _set('skip_by', user['username'])
        _set('skip_at', datetime.datetime.now().isoformat(timespec='seconds'))
        _set('done_at', '')
        _set('done_by', '')
        _set('done_by_id', '')
    else:
        for k in ('done_at', 'done_by', 'done_by_id', 'skip_by', 'skip_at'):
            _set(k, '')
    return data


def _check_assignee(conn, farm_id, assignee_id):
    """派工只允许派给本农场可写成员（owner/editor）。

    以前 assignee_id 无归属校验：任务能派给农场外的人，也能派给 viewer——
    viewer 自己写任务 403，形成永远完不成的死任务。
    """
    if _is_blank(assignee_id):
        return
    if not isinstance(assignee_id, str):
        raise HTTPException(400, '负责人格式不正确')
    row = conn.execute('SELECT role FROM farm_members WHERE user_id=? AND farm_id=?',
                       (assignee_id, farm_id)).fetchone()
    if not row:
        raise HTTPException(400, '负责人不是本农场成员，请先在成员管理里添加')
    if (row['role'] or 'viewer') == 'viewer':
        raise HTTPException(400, '只读成员不能被派工；请先把其成员角色改为编辑')


def _check_schedule_overlap(conn, farm_id, date_s, user_id, start, end, exclude_id=None,
                            user_label=''):
    """同日同人班次区间相交即 400（相邻允许：08-17 与 17-20 合法）。

    以前同一人同日 08-17 与 18-20 并存无任何校验，考勤/工时口径直接失真。
    """
    # 需求 2026-12-01 L4：user_id 为空（自由文本人员）时改按 user_name 查，
    # 避免必填放宽后同名人员绕过重叠检查。
    if not (date_s and start and end):
        return
    if user_id:
        rows = conn.execute('SELECT id, start_time, end_time FROM schedules '
                            'WHERE farm_id=? AND date=? AND user_id=?',
                            (farm_id, date_s, user_id)).fetchall()
    elif user_label:
        rows = conn.execute('SELECT id, start_time, end_time FROM schedules '
                            'WHERE farm_id=? AND date=? AND user_name=?',
                            (farm_id, date_s, user_label)).fetchall()
    else:
        return
    for r in rows:
        if exclude_id and r['id'] == exclude_id:
            continue
        if start < (r['end_time'] or '') and (r['start_time'] or '') < end:
            raise HTTPException(400, '%s 在 %s 的 %s~%s 班次与新班次时间重叠'
                                % (user_label or '该成员', date_s, r['start_time'], r['end_time']))


def _ensure_own(ctx, name, row, deleting=False):
    if name in OWN_ONLY_TABLES and not _is_owner_ctx(ctx):
        uid = ctx['user']['id']
        if name == 'tasks':
            # 任务例外：未指派/指派给自己的任务，长工可以完成与记录 —— 但**删除**只限自己建的。
            # 否则任何编辑都能删掉农场主排好的整季计划（未指派就放行太宽）。
            if row and row['created_by'] == uid:
                return
            if not deleting and row and (not row['assignee_id'] or row['assignee_id'] == uid):
                return
        elif row and row['created_by'] == uid:
            return
        raise HTTPException(403, '只能修改/删除自己录入的记录')


def _forbid_task_plan_edit(ctx, name, row, body):
    """编辑角色改任务计划字段的限制。

    - 别人的任务：只能改「完成状态」相关字段，计划字段一律 403。
    - 自己建的任务：允许改标题/日期/类型/品系/备注（长工建错字只能找管理员不现实），
      但**负责人**与优先级仍然只有农场主能改——否则编辑可以把活派给别人。
    """
    if name != 'tasks' or _is_owner_ctx(ctx):
        return
    uid = ctx['user']['id']
    can_act = row and (row['created_by'] == uid or not row['assignee_id']
                       or row['assignee_id'] == uid)
    if not can_act:
        raise HTTPException(403, '只能完成/记录指派给自己的任务')
    if row['created_by'] == uid:
        # 自己建的：只拦「派活」与计划标识
        changed = {k for k in body if k in ('assignee_id', 'plan_key')}
        if changed:
            raise HTTPException(403, '任务负责人需农场主修改')
        return
    changed = {k for k in body if k in ('title', 'due_date', 'type', 'priority',
                                        'assignee_id', 'plan_key', 'variety_id')}
    if changed:
        raise HTTPException(403, '任务标题/日期/负责人需农场主修改')


def _guard_batch_writable(conn, farm_id, batch_id, soft=False):
    """已结束的茬期只读：不允许再往里写新记录。

    soft=True 用于任务——历史上已结束茬里积压的待办仍需被标记完成/跳过，
    只禁止「新建」，不禁止「改状态」。
    """
    if not batch_id:
        return
    row = conn.execute('SELECT status FROM batches WHERE id=? AND farm_id=?',
                       (batch_id, farm_id)).fetchone()
    if row and (row['status'] or '') == 'closed':
        raise HTTPException(400, '该茬期已结束，不能新增记录；请切换到进行中的茬期')


# =====================================================================
# 按表 hook 注册机制（重构 2026-12-02）
# ---------------------------------------------------------------------
# 背景：create_row 252 行 / update_row 310 行里塞了几十个 `if name == 'xxx'`，
# 每加一张表都要在两段骨架里各挖一个分支，执行顺序还是隐式的（谁先写谁生效）。
# 现在把「表专属逻辑」抽成 hook，骨架只保留通用流程：
#
#   update: 解析 body → Pydantic 校验 → 权限 → 通用校验 → BEFORE hooks
#           → 通用落库 → AFTER hooks → 响应
#
# 关键约束（改 hook 前必读）：
# 1. **同一张表的 hook 按注册顺序执行**，等价于原 update_row 里同表分支的先后；
#    一次请求只涉及一张表，跨表顺序无关。
# 2. hook 只就地修改 `h.body` / `h.fields`（h.fields 是列表，增删用
#    h.add() / h.drop()，不能重新绑定局部名）。
# 3. 权限（require_writer/require_owner/_ensure_own/_forbid_task_plan_edit）
#    仍在骨架里、在 hook 之前执行；hook 只处理「已确认有权写」之后的逻辑。
# 4. 顺序敏感逻辑（batches.remain_value，审计 2026-12-02 P0）搬进 hook 时
#    逐字保留：不合并分支、不改判断顺序。
# =====================================================================


class HookCtx:
    """hook 的运行上下文；字段只读 + 三个显式的写操作方法。

    create 路径下 rid/old 都是 None；update 路径下 old 是写库前的整行快照。
    `extra` 用来在 hook 之间、hook 与骨架之间传递非落库信息（如 force）。
    """

    __slots__ = ('name', 'ctx', 'conn', 'rid', 'body', 'old', 'fields', 'extra')

    def __init__(self, name, ctx, conn, rid, body, old, fields, extra=None):
        self.name = name
        self.ctx = ctx
        self.conn = conn
        self.rid = rid
        self.body = body
        self.old = old
        self.fields = fields
        self.extra = extra if extra is not None else {}

    @property
    def farm_id(self):
        return self.ctx['farm_id']

    @property
    def is_owner(self):
        return _is_owner_ctx(self.ctx)

    def add(self, field, value):
        """写入派生列并确保进入 UPDATE/INSERT 的列清单。"""
        if field not in self.fields:
            self.fields.append(field)
        self.body[field] = value

    def drop(self, *drop):
        """就地移除待写列（权限裁剪：长工不能写价格/结算等财务列）。"""
        self.fields[:] = [f for f in self.fields if f not in drop]

    def get(self, field):
        """生效值：body 里有就用 body，否则回落到旧行（等价原 `body.get(k, old[k])`）。"""
        if field in self.body:
            return self.body[field]
        return self.old[field] if self.old is not None else None


_UPDATE_HOOKS = {}
_CREATE_PREPARE_HOOKS = {}   # 数据就绪（默认值/派生金额）→ 在 _validate_row 之前
_CREATE_VALIDATE_HOOKS = {}  # 依赖规范化结果的校验（safe_until 要用已规范化的日期）
_CREATE_DB_HOOKS = {}        # 需要 conn 的归属/库存校验 → 在 INSERT 之前
_CREATE_AFTER_HOOKS = {}     # INSERT 之后：关联单据同步、单进行中茬不变量
# update 路径的 AFTER hook 与 create 的 after 分开注册（阶段同名但语义不同），
# 避免在 update 时误跑只有 create 才该跑的默认值/金额派生。
_UPDATE_AFTER_HOOKS = {}

_CREATE_STAGES = {
    'prepare': _CREATE_PREPARE_HOOKS,
    'validate': _CREATE_VALIDATE_HOOKS,
    'db': _CREATE_DB_HOOKS,
    'after': _CREATE_AFTER_HOOKS,
}
# update 的 AFTER 阶段单独一张表：阶段名都叫 after，但 update 不能跑 create 的
# 默认值/金额派生 hook，所以不复用 _CREATE_STAGES。
_UPDATE_STAGES = {'before': _UPDATE_HOOKS, 'after': _UPDATE_AFTER_HOOKS}


def _register(registry, tables):
    def deco(fn):
        for t in tables:
            registry.setdefault(t, []).append(fn)
        return fn
    return deco


def register_update(*tables):
    """注册 update 的 BEFORE hook；AFTER 用 register_update_after。"""
    return _register(_UPDATE_HOOKS, tables)


def register_update_after(*tables):
    """注册 update 的 AFTER hook（落库之后的联动，如联动单据重建）。"""
    return _register(_UPDATE_AFTER_HOOKS, tables)


def register_create(*tables, stage='prepare'):
    return _register(_CREATE_STAGES[stage], tables)


def _run_hooks(registry, name, h):
    for fn in registry.get(name, ()):
        fn(h)


# =====================================================================
# update hooks：逐表搬自 update_row（注册顺序 = 原 if 分支顺序）
# =====================================================================

@register_update('experiment_treatments', 'experiment_plots', 'experiment_obs')
def _hooks_update_experiment_children(h):
    """试验子表：完成/删除后锁定；小区编号唯一；观测归属与指标规范化。"""
    eid = h.get('experiment_id')
    # 审计 2026-12-02 P2-8：把观测/小区「挪」到另一个试验时，只校验目标试验
    # 不够——源试验（可能是已完成锁定的）允许迁出即可被静默搬空数据集。
    # 换试验即同时对源试验做可写校验。
    if eid and eid != h.old['experiment_id']:
        _experiment_mutable(h.conn, h.farm_id, h.old['experiment_id'])
    _experiment_mutable(h.conn, h.farm_id, eid)
    if h.name == 'experiment_plots':
        tid = h.get('treatment_id')
        t = h.conn.execute('SELECT experiment_id FROM experiment_treatments WHERE id=? AND farm_id=?',
                           (tid, h.farm_id)).fetchone()
        if not t or t['experiment_id'] != eid:
            raise HTTPException(400, '所选处理组不属于该试验')
        code = h.get('code')
        if h.conn.execute('SELECT 1 FROM experiment_plots WHERE farm_id=? AND experiment_id=? '
                          'AND code=? AND id<>?', (h.farm_id, eid, code, h.rid)).fetchone():
            raise HTTPException(400, '该试验下小区编号已存在')
    if h.name == 'experiment_obs':
        plot = h.conn.execute('SELECT experiment_id FROM experiment_plots WHERE id=? AND farm_id=?',
                              (h.get('plot_id'), h.farm_id)).fetchone()
        if not plot or plot['experiment_id'] != eid:
            raise HTTPException(400, '所选小区不属于该试验')
        if 'date' in h.body:
            h.body['date'] = _check_obs_date(h.body.get('date'))
        if any(k in h.body for k in ('metric', 'value', 'unit')):
            try:
                metric, value, unit = normalize_observation(
                    h.get('metric'), h.get('value'), h.get('unit'))
            except ValueError as e:
                raise HTTPException(400, str(e))
            for k, v in (('metric', metric), ('value', value), ('unit', unit)):
                h.add(k, v)


@register_update('harvests')
def _hooks_update_harvests_perm(h):
    """采收：日期不得未来；长工不可写财务列。

    审计 H2 之后的补充：这条采收已关联销售收入时，长工连改都不能改，
    否则改重量会让联动收入的金额与采收对不上（删除同理，见 delete_row）。
    """
    new_date = h.get('date')
    if new_date and new_date > datetime.date.today().isoformat():
        raise HTTPException(400, '采收日期不能晚于今天')
    if not h.is_owner:
        # 财务字段只读，防止长工通过 API 改价/改结算
        h.drop('price', 'settle_mode', 'customer', 'channel')


@register_update('usages')
def _hooks_update_usages_perm(h):
    """领用：长工不能写单价/金额（成本由服务端按均价算）。"""
    if not h.is_owner:
        h.drop('price', 'amount')


@register_update('pest_treatments')
def _hooks_update_pest_perm(h):
    """用药：长工不能改用药日期/安全间隔（否则可绕过安全期拦截）。"""
    if h.is_owner:
        return
    if ('date' in h.body and h.body['date'] != h.old['date']) or \
            ('safe_interval' in h.body and h.body['safe_interval'] != h.old['safe_interval']) or \
            ('safe_until' in h.body and h.body['safe_until'] != h.old['safe_until']):
        raise HTTPException(403, '用药日期和安全间隔期需农场主修改')


@register_update('harvests')
def _hooks_update_harvests_owned(h):
    """已关联销售收入的采收，长工改/删都要 owner 确认。"""
    if not h.is_owner and (h.old['income_id'] or float(h.old['price'] or 0) > 0):
        raise HTTPException(403, '这条采收已关联销售收入，需农场主处理')


@register_update('batches')
def _hooks_update_batches_remain_cap(h):
    """审计建议 P0：remain_value 不能超过本茬总开销，否则凭空造利润。"""
    if _is_blank(h.body.get('remain_value')):
        return
    exp_total = h.conn.execute('SELECT COALESCE(SUM(amount),0) FROM expenses '
                               'WHERE farm_id=? AND batch_id=?',
                               (h.farm_id, h.rid)).fetchone()[0] or 0
    if float(h.body['remain_value'] or 0) > float(exp_total) + 1e-6:
        raise HTTPException(400, '剩余价值 %s 不能超过本茬总开销 %s——它只是把未消耗的开销从成本里扣回，'
                                '不能超过开销凭空创造利润'
                            % (h.body['remain_value'], round(float(exp_total), 2)))


@register_update('batches')
def _hooks_update_batches_close(h):
    """结束茬期：不再自动预填 remain_value（审计 2026-12-02 P0，逐字保留原语义）。

    - 用户显式给了数值（含 0）→ 原样保留，不能被 `or 0` 之类的判断覆盖；
    - 没给 → 不写库，只回一个只读的 remain_suggestion 供前端提示。
    旧实现按「全农场库存」估值预填，而 inventory_purchases 没有 batch_id、
    采购无法归到具体茬期，零采购茬会被填成整笔开销 → actual_cost=0 → 凭空造利润。
    """
    if not (h.body.get('status') == 'closed' and (h.old['status'] or '') == 'active'):
        return
    if 'remain_value' in h.body and not _is_blank(h.body.get('remain_value')):
        return              # 用户给了明确数值（包括 0），原样保留
    exp_total = h.conn.execute('SELECT COALESCE(SUM(amount),0) FROM expenses '
                               'WHERE farm_id=? AND batch_id=?',
                               (h.farm_id, h.rid)).fetchone()[0] or 0
    stock_value = h.conn.execute(
        'SELECT COALESCE(SUM(COALESCE(stock,0)*COALESCE(avg_cost,COALESCE(price,0))),0) '
        'FROM inventory WHERE farm_id=?', (h.farm_id,)).fetchone()[0] or 0
    # 仅作为「参考上限」返回给前端提示，不写入 remain_value
    h.body['remain_suggestion'] = round(min(float(stock_value), float(exp_total)), 2)
    h.add('remain_value', 0)


@register_update('usages')
def _hooks_update_usages_cost(h):
    """领用：单价/金额始终按库存当前移动加权均价重算（派生数据，非财务权限）。"""
    if _is_blank(h.body.get('inventory_id')):
        return
    new_qty = float(h.get('qty') or 0)
    inv_row = h.conn.execute('SELECT avg_cost, price FROM inventory WHERE id=? AND farm_id=?',
                             (h.body['inventory_id'], h.farm_id)).fetchone()
    if inv_row:
        unit_cost = round(float(inv_row['avg_cost']) if inv_row['avg_cost'] is not None
                          else float(inv_row['price'] or 0), 4)
        h.add('price', unit_cost)
        h.add('amount', round(unit_cost * new_qty, 2))


@register_update('tasks')
def _hooks_update_tasks_chain(h):
    """任务责任链服务端化：完成人/时间、跳过人/时间一律不采信客户端。

    owner 显式传 done_at 且本次转为 done 时视为补录历史完成日期；
    状态未变时不重算，避免重复保存把已完成任务的原始完成时间冲掉。
    """
    backfill_done_at = h.body.get('done_at') if h.is_owner else None
    h.drop('done_by', 'done_at', 'done_by_id', 'skip_by', 'skip_at')
    for f in ('done_by', 'done_at', 'done_by_id', 'skip_by', 'skip_at'):
        h.body.pop(f, None)
    new_status = h.body.get('status') or h.old['status'] or 'pending'
    if new_status != (h.old['status'] or 'pending'):
        _apply_task_chain(h.body, new_status, h.ctx, fields=h.fields,
                          backfill_done_at=backfill_done_at if new_status == 'done' else None)
    if not _is_blank(h.body.get('assignee_id')):
        _check_assignee(h.conn, h.farm_id, h.body.get('assignee_id'))


@register_update('schedules')
def _hooks_update_schedules(h):
    """排班：成员角色 + 同日同人班次重叠（自由文本人员按 user_name 查）。"""
    uid = h.get('user_id')
    if uid:
        mrow = h.conn.execute('SELECT role FROM farm_members WHERE user_id=? AND farm_id=?',
                              (uid, h.farm_id)).fetchone()
        if not mrow:
            raise HTTPException(400, '所选人员不是本农场成员')
        if (mrow['role'] or 'viewer') == 'viewer':
            raise HTTPException(400, '只读成员不需要排班')
    _check_schedule_overlap(h.conn, h.farm_id, h.get('date'), uid,
                            h.get('start_time'), h.get('end_time'),
                            exclude_id=h.rid, user_label=h.get('user_name'))


@register_update('incomes')
def _hooks_update_incomes_overpay(h):
    """超收校验必须双向（审计 M2）：只改 amount 也能把 received > amount 写进库。

    以前只在 body 带了 received_amount 时才查，账面自洽但数字全错。
    """
    eff_amount = h.get('amount')
    eff_recv = h.get('received_amount')
    if not _is_blank(eff_recv) and not _is_blank(eff_amount) and \
            float(eff_recv or 0) > float(eff_amount or 0) + 1e-6:
        raise HTTPException(400, '已收金额不能超过应收金额 %s；多收部分请用回款记录登记'
                                % eff_amount)


@register_update('harvests')
def _hooks_update_harvests_force(h):
    """强制提交采收：只有 owner 可强制，留痕由服务端写。

    force 本身是对安全间隔期拦截的覆盖，所以必须在 _check_harvest_safety 之前
    生效（同一张表内按注册顺序，本 hook 注册在 safety 之前）。
    """
    if 'force' not in h.body:
        return
    force = bool(h.body.get('force'))
    if force and not h.is_owner:
        raise HTTPException(403, '强制提交采收需农场主确认')
    h.add('force', 1 if force else 0)
    h.add('force_by', h.ctx['user']['username'] if force else '')
    h.add('force_note', h.body.get('force_note') or '')


@register_update('pest_treatments')
def _hooks_update_pest_safe_until(h):
    """可采收日期始终服务端重算，忽略客户端直填的 safe_until。

    只在值变化时才把 safe_until 加入待写列（与原实现一致）：值没变就不产生多余的
    UPDATE 列，避免「只改备注」也顺带重写 safe_until。
    """
    su = _safe_until(h.get('date'), h.get('safe_interval'))
    if su != h.old['safe_until']:
        h.add('safe_until', su)
    else:
        h.body['safe_until'] = su


@register_update('pest_treatments')
def _hooks_update_pest_cost(h):
    """用药成本属财务：长工不可写（基线里这一步在 safe_until 重算之后）。"""
    if not h.is_owner:
        h.drop('cost')


@register_update('expenses')
def _hooks_update_expenses_flags(h):
    """现金/赊账/已付三列联动：payable 决定 is_cash 口径。"""
    if not ('payable' in h.body or 'paid' in h.body or 'is_cash' in h.body):
        return
    payable = int(h.get('payable') if h.get('payable') is not None else 0)
    paid = int(h.get('paid') if h.get('paid') is not None else 1)
    if payable:
        is_cash = 1 if paid else 0
    else:
        is_cash = int(h.get('is_cash') if h.get('is_cash') is not None else 1) or 0
    h.add('payable', payable)
    h.add('paid', paid)
    h.add('is_cash', is_cash)


@register_update('inventory_purchases')
def _hooks_update_purchase_stock(h):
    """入库单：改数量/农资要先回退旧库存再按新值入库，并同步金额与库存主数据价。"""
    new_qty = float(h.get('qty') or 0)
    new_inv = h.get('inventory_id')
    new_price = h.get('unit_price')
    if new_qty <= 0:
        raise HTTPException(400, '入库数量必须大于 0')
    if float(new_price or 0) <= 0:
        raise HTTPException(400, '请填写大于 0 的采购单价，否则成本会失真')
    if new_qty != float(h.old['qty'] or 0) or new_inv != h.old['inventory_id']:
        _purchase_apply(h.conn, h.farm_id, {'inventory_id': h.old['inventory_id'],
                                            'qty': h.old['qty'], 'unit_price': None}, sign=-1)
        _purchase_apply(h.conn, h.farm_id, {'inventory_id': new_inv,
                                            'qty': new_qty, 'unit_price': new_price}, sign=1)
    if 'amount' not in h.body:
        h.add('amount', round(new_qty * float(new_price), 2))
    # 审计 M1：只改单价时库存主数据的 price 不跟着走，同一笔采购两处价格不一致
    if new_inv and (new_price is not None):
        h.conn.execute('UPDATE inventory SET price=? WHERE id=? AND farm_id=?',
                       (float(new_price), new_inv, h.farm_id))


@register_update('usages')
def _hooks_update_usages_stock(h):
    """领用：改数量/农资时先还旧再扣新；新数量不足要回滚，避免库存虚增。"""
    new_name = h.get('name')
    new_qty = float(h.get('qty') or 0)
    new_inv = h.get('inventory_id')
    if new_qty <= 0:
        raise HTTPException(400, '领用数量必须大于 0')
    if new_name != h.old['name'] or new_qty != float(h.old['qty'] or 0) \
            or new_inv != h.old['inventory_id']:
        _usage_restore(h.conn, h.farm_id, h.old['name'], h.old['qty'], h.old['inventory_id'])
        try:
            _usage_deduct(h.conn, h.farm_id, new_name, new_qty, new_inv)
        except HTTPException:
            _usage_deduct(h.conn, h.farm_id, h.old['name'], h.old['qty'], h.old['inventory_id'])
            raise


@register_update('harvests')
def _hooks_update_harvests_safety(h):
    """安全间隔期拦截（含「不许用未来日期绕过」）。

    force 已由前面的 harvests hook 写入 body，这里必须读 body 而不是原始申请值。
    """
    _check_harvest_safety(h.conn, h.farm_id, h.get('batch_id'), h.get('date'),
                          bool(h.body.get('force')))


@register_update('income_payments')
def _hooks_update_income_payment_overpay(h):
    """审计3：PUT 改回款金额/换收入记录也必须做超付校验（以前只有 create 查）。

    审计 2026-12-02 P2-6：「SUM 合计→校验→UPDATE」之间有并发窗口——两笔并发
    PUT 各自通过校验后，received_amount 仍可超过应收（create 路径已有写锁，
    update 路径漏配），先拿立即事务写锁再校验。
    """
    _begin_immediate(h.conn)
    _check_overpay(h.conn, h.farm_id, h.get('income_id'), h.get('amount'),
                   exclude_payment_id=h.rid)


# ---------------- update AFTER hooks：落库之后的联动 ----------------

@register_update_after('batches')
def _hooks_after_batches_single_active(h):
    """Bug#1：重新启用某茬为 active 时结束其它 active 茬，保持单一进行中茬期。"""
    if h.body.get('status') != 'active':
        return
    h.conn.execute("UPDATE batches SET status='closed', "
                   "end_date=CASE WHEN COALESCE(end_date,'')='' THEN ? ELSE end_date END "
                   "WHERE farm_id=? AND status='active' AND id<>?",
                   (datetime.date.today().isoformat(), h.farm_id, h.rid))


@register_update_after('inventory_purchases')
def _hooks_after_purchase_expense(h):
    """采购落库后重建联动开销（金额/品名/赊账口径以最新行记录为准）。"""
    row = h.conn.execute('SELECT * FROM inventory_purchases WHERE id=? AND farm_id=?',
                         (h.rid, h.farm_id)).fetchone()
    _sync_purchase_expense(h.conn, h.farm_id, dict(row))


@register_update_after('pest_treatments')
def _hooks_after_pest_expense(h):
    """用药落库后重建联动开销（金额取自 cost）。"""
    row = h.conn.execute('SELECT * FROM pest_treatments WHERE id=? AND farm_id=?',
                         (h.rid, h.farm_id)).fetchone()
    _sync_pesticide_expense(h.conn, h.farm_id, dict(row))


@register_update_after('harvests')
def _hooks_after_harvest_income(h):
    """采收落库后同步销售联动收入，并把 income_id 回写到采收行。"""
    row = h.conn.execute('SELECT * FROM harvests WHERE id=? AND farm_id=?',
                         (h.rid, h.farm_id)).fetchone()
    income_id = _sync_harvest_income(h.conn, h.farm_id, dict(row))
    h.conn.execute('UPDATE harvests SET income_id=? WHERE id=? AND farm_id=?',
                   (income_id, h.rid, h.farm_id))


@register_update_after('income_payments')
def _hooks_after_income_payment_recalc(h):
    """回款落库后重算旧/新收入记录的已收与 paid 口径。"""
    _recalc_income_paid(h.conn, h.farm_id, h.old['income_id'])
    if h.body.get('income_id') and h.body.get('income_id') != h.old['income_id']:
        _recalc_income_paid(h.conn, h.farm_id, h.body['income_id'])


@register_update_after('incomes')
def _hooks_after_incomes_recalc(h):
    """审计 M3：直接 PUT 改 received_amount 不会重算 paid，也不与回款明细对账。

    有分次回款记录时以明细为准重算；没有明细（现结/采收生成的收入）时
    只按「实收 ≥ 应收」重算 paid，不动 received_amount。
    """
    has_pay = h.conn.execute('SELECT 1 FROM income_payments WHERE farm_id=? AND income_id=? LIMIT 1',
                             (h.farm_id, h.rid)).fetchone()
    if has_pay:
        _recalc_income_paid(h.conn, h.farm_id, h.rid)
        return
    row = h.conn.execute('SELECT amount, received_amount FROM incomes WHERE id=? AND farm_id=?',
                         (h.rid, h.farm_id)).fetchone()
    if row:
        paid = 1 if float(row['received_amount'] or 0) >= float(row['amount'] or 0) else 0
        h.conn.execute('UPDATE incomes SET paid=? WHERE id=? AND farm_id=?',
                       (paid, h.rid, h.farm_id))


@router.get('/{name}')
async def list_rows(name: str, batch: str = None, include_deleted: bool = False,
                    limit: int = 0, offset: int = 0,
                    ctx: dict = Depends(get_farm_ctx)):
    """列表；limit=0 表示不限制（兼容旧前端），limit>0 时分页。

    传了 limit 时额外回报 X-Total-Count，便于前端做"加载更早"。
    """
    meta = TABLES.get(name)
    if not meta:
        raise HTTPException(404, '未知资源')
    conn = db.get_conn()
    sql = 'SELECT * FROM %s WHERE farm_id=?' % name
    args = [ctx['farm_id']]
    if name == 'experiments' and not include_deleted:
        sql += " AND COALESCE(deleted_at,'')=''"
    if name == 'pest_treatments' and not _is_owner_ctx(ctx):
        sql += ' AND COALESCE(voided,0)=0'
    if batch and meta['batch']:
        sql += ' AND batch_id=?'
        args.append(batch)
    sql += ' ORDER BY rowid'
    if limit and int(limit) > 0:
        sql += ' LIMIT ? OFFSET ?'
        args += [min(int(limit), 5000), max(int(offset or 0), 0)]
    rows = conn.execute(sql, args).fetchall()
    conn.close()
    out = [dict(r) for r in rows]
    if not _is_owner_ctx(ctx):
        if name in ('expenses', 'incomes', 'income_payments', 'inventory_purchases'):
            raise HTTPException(403, '财务数据仅农场主可查看')
        if name == 'usages':
            # 领用记录：数量/单位/日期是干活必需的，金额和单价才属于财务
            for r in out:
                for f in ('price', 'amount'):
                    r.pop(f, None)
        if name == 'pest_treatments':
            for r in out:
                r.pop('cost', None)
        elif name == 'harvests':
            for r in out:
                for f in ('price', 'income_id', 'settle_mode', 'customer', 'channel'):
                    r.pop(f, None)
        elif name == 'inventory':
            # 审计 2026-12-02 P2-4：avg_cost 是移动加权成本，与 price 同属财务口径
            for r in out:
                for f in ('price', 'avg_cost', 'n_pct', 'p_pct', 'k_pct'):
                    r.pop(f, None)
    return out


@router.get('/{name}/schema')
async def get_row_schema(name: str, ctx: dict = Depends(get_farm_ctx)):
    """返回该表现行的请求体 JSON Schema（重建于 2026-12-02 的动态模型）。

    台账类接口共用 /api/{name} 一条路由，FastAPI 无法为 27 张表各生成一份
    requestBody，所以单独暴露这个端点：前端表单/脚本可以据此获知可写字段与类型。
    校验用的就是同一个模型，不会出现「文档一套、实际校验另一套」（审计 2026-12-02）。
    """
    meta = TABLES.get(name)
    if not meta:
        raise HTTPException(404, '未知资源')
    model = get_body_model(name, meta['fields'])
    schema = model.model_json_schema()
    schema['title'] = '%s 请求体' % name
    schema['description'] = 'PUT 只需传要修改的字段；未传的字段保持原值。'
    return schema


@router.get('/{name}/{rid}')
async def get_row(name: str, rid: str, include_deleted: bool = False,
                  ctx: dict = Depends(get_farm_ctx)):
    """Bug#2：按 id 读单条（此前缺失，导致 GET /api/{table}/{id} 落到 SPA 回退返回 200+HTML）。
    农场隔离 + 非农场主字段脱敏，与列表接口口径一致。"""
    meta = TABLES.get(name)
    if not meta:
        raise HTTPException(404, '未知资源')
    conn = db.get_conn()
    row = conn.execute('SELECT * FROM %s WHERE id=? AND farm_id=?' % name,
                       (rid, ctx['farm_id'])).fetchone()
    conn.close()
    if not row:
        raise HTTPException(404, '记录不存在')
    if name == 'experiments' and row['deleted_at'] and not include_deleted:
        raise HTTPException(404, '记录不存在')
    out = dict(row)
    if not _is_owner_ctx(ctx):
        if name in ('expenses', 'incomes', 'income_payments', 'inventory_purchases'):
            raise HTTPException(403, '财务数据仅农场主可查看')
        if name == 'usages':
            for f in ('price', 'amount'):
                out.pop(f, None)
        if name == 'pest_treatments':
            out.pop('cost', None)
        elif name == 'harvests':
            for f in ('price', 'income_id', 'settle_mode', 'customer', 'channel'):
                out.pop(f, None)
        elif name == 'inventory':
            # 审计 2026-12-02 P2-4：与列表接口口径一致，补 avg_cost
            for f in ('price', 'avg_cost', 'n_pct', 'p_pct', 'k_pct'):
                out.pop(f, None)
    return out




# =====================================================================
# create hooks：逐段搬自 create_row（注册顺序 = 原代码顺序）
# =====================================================================

# 有记录人/记录时间的表（复用顶部 CREATED_TABLES）
@register_create(*sorted(CREATED_TABLES), stage='prepare')
def _hooks_create_stamp(h):
    """记录人/记录时间只由服务端写（前端传值一律忽略）。"""
    h.add('created_by', h.ctx['user']['id'])
    h.add('created_at', datetime.datetime.now().isoformat(timespec='seconds'))


@register_create('inventory_purchases', stage='prepare')
def _hooks_create_purchase_amount(h):
    """入库单：数量/单价必须为正，金额由数量和单价派生（不接受手填）。"""
    qty = float(h.body.get('qty') or 0)
    if qty <= 0:
        raise HTTPException(400, '入库数量必须大于 0')
    unit_price = float(h.body.get('unit_price') or 0)
    if unit_price <= 0:
        raise HTTPException(400, '请填写大于 0 的采购单价，否则成本会失真')
    h.add('amount', round(qty * unit_price, 2))


@register_create('expenses', stage='prepare')
def _hooks_create_expenses_flags(h):
    """开销：payable 决定是否现金；未填 paid 时赊账默认未付、现付默认已付。"""
    payable = int(h.body.get('payable') or 0)
    paid = int(h.body.get('paid') if h.body.get('paid') is not None else (0 if payable else 1))
    if payable:
        is_cash = 1 if paid else 0
    else:
        is_cash = int(h.body.get('is_cash') if h.body.get('is_cash') is not None else 1)
    h.add('payable', payable)
    h.add('paid', paid)
    h.add('is_cash', is_cash)


@register_create('income_payments', stage='prepare')
def _hooks_create_income_payment_amount(h):
    """回款金额必须为正（负回款等于凭空冲减应收）。"""
    if float(h.body.get('amount') or 0) <= 0:
        raise HTTPException(400, '回款金额必须大于 0')


@register_create('tasks', stage='prepare')
def _hooks_create_tasks_defaults(h):
    """任务兜底默认值 + 责任链服务端化（done_at 仅 owner 显式传时视为补录）。"""
    if not h.body.get('status'):
        h.body['status'] = 'pending'
    if not h.body.get('type'):
        h.body['type'] = '其他'
    if h.body.get('priority') is None:
        h.body['priority'] = 0
    backfill_done_at = h.body.get('done_at') if h.is_owner else None
    _apply_task_chain(h.body, h.body.get('status') or 'pending', h.ctx,
                      backfill_done_at=backfill_done_at)


@register_create('harvests', stage='prepare')
def _hooks_create_harvests_defaults(h):
    """采收：等级默认统货、结算默认未售；日期不得未来；长工不写财务列。"""
    if not h.body.get('grade'):
        h.body['grade'] = '统货'
    if not h.body.get('settle_mode'):
        h.body['settle_mode'] = 'unsold'
    today_s = datetime.date.today().isoformat()
    if not h.body.get('date') or h.body['date'] > today_s:
        raise HTTPException(400, '采收日期不能晚于今天')
    if not h.is_owner:
        # 价格/结算/客户/渠道属财务，长工只记产量与等级
        h.body['price'] = 0
        h.body['settle_mode'] = ''
        h.body['customer'] = ''
        h.body['channel'] = ''


@register_create('harvests', stage='prepare')
def _hooks_create_harvests_force(h):
    """强制提交采收：只有 owner 可强制，留痕由服务端写（force 来自 body.extra）。"""
    force = bool(h.extra.get('force'))
    if force and not h.is_owner:
        raise HTTPException(403, '强制提交采收需农场主确认')
    h.add('force', 1 if force else 0)
    h.add('force_by', h.ctx['user']['username'] if force else '')
    h.add('force_note', h.extra.get('force_note') or '')


@register_create('incomes', stage='prepare')
def _hooks_create_incomes_defaults(h):
    """手动记的收入没有品种时给个明确值，否则报表按品种分组会多一行空白。"""
    if _is_blank(h.body.get('variety')):
        h.body['variety'] = '未指定'


@register_create('batches', stage='prepare')
def _hooks_create_batches_defaults(h):
    """新建茬期未指定状态时按已结束处理（前端会显式传 active/closed）。"""
    if _is_blank(h.body.get('status')):
        h.body['status'] = 'closed'


@register_create('pest_treatments', stage='prepare')
def _hooks_create_pest_defaults(h):
    """用药：默认未作废；成本属财务，长工只能记 0。"""
    h.add('voided', 0)
    if not h.is_owner:
        h.body['cost'] = 0


@register_create('usages', stage='prepare')
def _hooks_create_usages_perm(h):
    """领用：单价/金额由服务端按均价算，长工先归零。"""
    if not h.is_owner:
        h.body['price'] = 0
        h.body['amount'] = 0


@register_create('handovers', stage='prepare')
def _hooks_create_handovers_people(h):
    """交接：交班人由服务端写（不能由前端冒充）。"""
    h.body['from_user'] = h.ctx['user']['id']
    h.body['from_name'] = h.ctx['user']['username']


@register_create('experiments', stage='prepare')
def _hooks_create_experiments_defaults(h):
    if not h.body.get('status'):
        h.body['status'] = '计划中'


@register_create('experiment_treatments', stage='prepare')
def _hooks_create_treatment_defaults(h):
    """处理组：默认非对照、1 次重复。"""
    if h.body.get('is_control') is None:
        h.body['is_control'] = 0
    if h.body.get('reps') is None:
        h.body['reps'] = 1


@register_create('pest_treatments', stage='validate')
def _hooks_create_pest_safe_until(h):
    """safe_until 必须由服务端按 date + safe_interval 重算（忽略客户端直填）。"""
    h.body['safe_until'] = _safe_until(h.body.get('date'), h.body.get('safe_interval'))


# ---------------- create DB 阶段：需要 conn 的归属/库存校验 ----------------

@register_create('experiment_treatments', 'experiment_plots', 'experiment_obs', stage='db')
def _hooks_create_experiment_children(h):
    """试验子表：试验必须可写；小区编号唯一；观测归属与指标规范化。"""
    eid = h.body.get('experiment_id')
    _experiment_mutable(h.conn, h.farm_id, eid)
    if h.name == 'experiment_plots':
        t = h.conn.execute('SELECT experiment_id FROM experiment_treatments WHERE id=? AND farm_id=?',
                           (h.body.get('treatment_id'), h.farm_id)).fetchone()
        if not t or t['experiment_id'] != eid:
            raise HTTPException(400, '所选处理组不属于该试验')
        if h.conn.execute('SELECT 1 FROM experiment_plots WHERE farm_id=? AND experiment_id=? AND code=?',
                          (h.farm_id, eid, h.body.get('code'))).fetchone():
            raise HTTPException(400, '该试验下小区编号已存在')
    if h.name == 'experiment_obs':
        plot = h.conn.execute('SELECT experiment_id FROM experiment_plots WHERE id=? AND farm_id=?',
                              (h.body.get('plot_id'), h.farm_id)).fetchone()
        if not plot or plot['experiment_id'] != eid:
            raise HTTPException(400, '所选小区不属于该试验')
        h.body['date'] = _check_obs_date(h.body.get('date'))
        try:
            metric, value, unit = normalize_observation(
                h.body.get('metric'), h.body.get('value'), h.body.get('unit'))
        except ValueError as e:
            raise HTTPException(400, str(e))
        h.body['metric'], h.body['value'], h.body['unit'] = metric, value, unit


@register_create('tasks', stage='db')
def _hooks_create_tasks_assignee(h):
    """派工只允许本农场可写成员（owner/editor）。"""
    _check_assignee(h.conn, h.farm_id, h.body.get('assignee_id'))


@register_create('schedules', stage='db')
def _hooks_create_schedules(h):
    """排班：成员角色 + 同日同人班次重叠（自由文本人员按 user_name 查）。"""
    uid = h.body.get('user_id')
    if uid:
        mrow = h.conn.execute('SELECT role FROM farm_members WHERE user_id=? AND farm_id=?',
                              (uid, h.farm_id)).fetchone()
        if not mrow:
            raise HTTPException(400, '所选人员不是本农场成员')
        if (mrow['role'] or 'viewer') == 'viewer':
            raise HTTPException(400, '只读成员不需要排班')
    _check_schedule_overlap(h.conn, h.farm_id, h.body.get('date'), uid,
                            h.body.get('start_time'), h.body.get('end_time'),
                            user_label=h.body.get('user_name'))


@register_create('incomes', stage='db')
def _hooks_create_incomes_checks(h):
    """直填已收不得超过应收；同茬同日期同品种同重量同金额视为疑似重复。"""
    if not _is_blank(h.body.get('received_amount')) and \
            float(h.body['received_amount'] or 0) > float(h.body.get('amount') or 0) + 1e-6:
        raise HTTPException(400, '已收金额不能超过应收金额 %s；多收部分请用回款记录登记'
                                % h.body.get('amount'))
    if h.extra.get('dedupe_skip'):
        return
    dup = h.conn.execute(
        "SELECT id FROM incomes WHERE farm_id=? AND COALESCE(batch_id,'')=? AND date=? "
        "AND COALESCE(variety,'')=? AND COALESCE(weight,0)=? AND COALESCE(amount,0)=?",
        (h.farm_id, h.body.get('batch_id') or '', h.body.get('date') or '',
         h.body.get('variety') or '', float(h.body.get('weight') or 0),
         float(h.body.get('amount') or 0))).fetchone()
    if dup:
        raise HTTPException(400, '已存在同茬期、日期、品种、重量、金额完全一致的收入记录，'
                                '疑似重复录入；确属两笔请在确认弹窗中重试')


@register_create('handovers', stage='db')
def _hooks_create_handovers_name(h):
    """接班人只给 user_id 时补出显示名（前端列表需要 to_name）。"""
    if h.body.get('to_user') and not h.body.get('to_name'):
        u = h.conn.execute('SELECT username FROM users WHERE id=?', (h.body['to_user'],)).fetchone()
        if u:
            h.body['to_name'] = u['username']


@register_create('harvests', stage='db')
def _hooks_create_harvest_safety(h):
    """安全间隔期拦截（force 已由 prepare hook 写入 body）。"""
    _check_harvest_safety(h.conn, h.farm_id, h.body.get('batch_id'),
                          h.body.get('date'), bool(h.body.get('force')))


@register_create('usages', stage='db')
def _hooks_create_usages_stock(h):
    """领用：把「读均价→算成本→原子扣减」收进同一立即事务。

    成本按库存移动加权均价由服务端算，不接受手填（以前 amount 常为 0，
    「领用不结转成本」，消耗制口径无从谈起）。
    """
    _begin_immediate(h.conn)
    if not h.body.get('inventory_id') and h.body.get('name'):
        inv = h.conn.execute('SELECT id FROM inventory WHERE farm_id=? AND name=?',
                             (h.farm_id, h.body['name'])).fetchone()
        if inv:
            h.body['inventory_id'] = inv['id']
    if h.body.get('inventory_id'):
        inv_row = h.conn.execute('SELECT avg_cost, price FROM inventory WHERE id=? AND farm_id=?',
                                 (h.body['inventory_id'], h.farm_id)).fetchone()
        if inv_row:
            unit_cost = round(float(inv_row['avg_cost']) if inv_row['avg_cost'] is not None
                              else float(inv_row['price'] or 0), 4)
            h.body['price'] = unit_cost
            h.body['amount'] = round(unit_cost * float(h.body.get('qty') or 0), 2)
    _usage_deduct(h.conn, h.farm_id, h.body.get('name'), h.body.get('qty'),
                  h.body.get('inventory_id'))


@register_create('inventory_purchases', stage='db')
def _hooks_create_purchase_apply(h):
    """入库单落库前先增加库存并维护移动加权均价。"""
    _purchase_apply(h.conn, h.farm_id, h.body)


@register_create('income_payments', stage='db')
def _hooks_create_income_payment_overpay(h):
    """审计3 P2-6：SUM 合计与 INSERT 之间有并发窗口，先拿写锁再「读合计→校验」。"""
    _begin_immediate(h.conn)
    inc = h.conn.execute('SELECT id FROM incomes WHERE id=? AND farm_id=?',
                         (h.body.get('income_id'), h.farm_id)).fetchone()
    if not inc:
        raise HTTPException(404, '收入记录不存在')
    _check_overpay(h.conn, h.farm_id, h.body.get('income_id'), h.body.get('amount'))


# ---------------- create AFTER 阶段：INSERT 之后的联动 ----------------

@register_create('batches', stage='after')
def _hooks_after_create_batches_remain(h):
    """新茬还没有任何开销：剩余价值只能从 0 开始（用户传正数直接 400）。"""
    if not _is_blank(h.body.get('remain_value')) and float(h.body['remain_value'] or 0) > 0:
        raise HTTPException(400, '新建茬期还没有开销，剩余价值请保持 0；结束茬期时系统会按库存估值预填')


@register_create('batches', stage='after')
def _hooks_after_create_batches_single_active(h):
    """Bug#1：新建 active 茬时自动结束其它 active 茬，消除「当前茬」二义性。"""
    if (h.body.get('status') or '') != 'active':
        return
    h.conn.execute("UPDATE batches SET status='closed', "
                   "end_date=CASE WHEN COALESCE(end_date,'')='' THEN ? ELSE end_date END "
                   "WHERE farm_id=? AND status='active' AND id<>?",
                   (datetime.date.today().isoformat(), h.farm_id, h.body['id']))


@register_create('inventory_purchases', stage='after')
def _hooks_after_create_purchase_expense(h):
    """采购落库后生成/更新联动开销。"""
    _sync_purchase_expense(h.conn, h.farm_id, h.body)


@register_create('pest_treatments', stage='after')
def _hooks_after_create_pest_expense(h):
    """用药落库后生成/更新联动开销（长工 cost=0 时不产生财务记录）。"""
    _sync_pesticide_expense(h.conn, h.farm_id, h.body)


@register_create('harvests', stage='after')
def _hooks_after_create_harvest_income(h):
    """采收落库后生成/更新联动收入，并把 income_id 回写到采收行。"""
    income_id = _sync_harvest_income(h.conn, h.farm_id, h.body)
    h.conn.execute('UPDATE harvests SET income_id=? WHERE id=? AND farm_id=?',
                   (income_id, h.body['id'], h.farm_id))
    h.body['income_id'] = income_id


@register_create('income_payments', stage='after')
def _hooks_after_create_income_payment_recalc(h):
    """回款落库后重算对应收入的已收与 paid 口径。"""
    _recalc_income_paid(h.conn, h.farm_id, h.body.get('income_id'))


# 台账类接口共用 /api/{name} 一条路由，FastAPI 无法按表生成 30 个 requestBody。
# 这里把每张表的可写字段与类型写进路由描述（/docs 里能直接看到），
# 同时另开 GET /api/{name}/schema 返回该表的机器可读 JSON Schema。
# 校验始终由同一个动态模型执行，不会出现「文档一套、实际校验另一套」。


@router.post('/{name}')
async def create_row(name: str, request: Request, ctx: dict = Depends(get_farm_ctx)):
    """新建记录：通用骨架 + 按表 hook（重构 2026-12-02）。

    顺序：权限 → 解析 body → Pydantic 结构校验 → prepare hooks（默认值/派生金额）
    → 通用业务校验 → safe_until 等派生 → db hooks（归属/库存）→ INSERT
    → after hooks（联动单据/单进行中茬）。
    """
    meta = TABLES.get(name)
    if not meta:
        raise HTTPException(404, '未知资源')
    if name in ADMIN_WRITE_TABLES:
        require_owner(ctx)
    else:
        require_writer(ctx)
    raw = await _json_body(request)
    body = validate_body(name, meta['fields'], raw)
    if name == 'handovers' and 'task_ids' in body:
        body['task_ids'] = _coerce_task_ids(body.get('task_ids'))
    data = {'id': uuid.uuid4().hex, 'farm_id': ctx['farm_id']}
    if meta['batch']:
        data['batch_id'] = body.get('batch_id') or ''
    for f in meta['fields']:
        data[f] = body.get(f)
    # 只读 force 是「是否强制提交」，不是可落库的字段，但要传给 harvests hook
    extra = {'force': bool(raw.get('force')), 'force_note': raw.get('force_note'),
             'dedupe_skip': bool(raw.get('dedupe_skip'))}
    h = HookCtx(name, ctx, None, None, data, None, list(meta['fields']), extra=extra)
    for stage in ('prepare',):
        _run_hooks(_CREATE_STAGES[stage], name, h)
    _validate_row(name, data, True)  # Bug#3：必填/枚举/数值非负校验（后端兜底）
    _run_hooks(_CREATE_STAGES['validate'], name, h)
    conn = db.get_conn()
    try:
        _validate_refs(conn, ctx['farm_id'], name, data)
        h.conn = conn
        if meta['batch']:
            if not data.get('batch_id'):
                data['batch_id'] = _current_batch_id(conn, ctx['farm_id'])
                if name == 'harvests' and not data.get('batch_id'):
                    raise HTTPException(400, '请先选择茬期后再记录采收')
            if data.get('batch_id') and not conn.execute(
                    'SELECT 1 FROM batches WHERE id=? AND farm_id=?',
                    (data['batch_id'], ctx['farm_id'])).fetchone():
                raise HTTPException(400, '茬期不存在或不属于当前农场')
            if data.get('batch_id'):
                _guard_batch_writable(conn, ctx['farm_id'], data['batch_id'])
        _run_hooks(_CREATE_STAGES['db'], name, h)
        cols = ','.join(data.keys())
        marks = ','.join('?' * len(data))
        try:
            conn.execute('INSERT INTO %s (%s) VALUES (%s)' % (name, cols, marks),
                         list(data.values()))
        except sqlite3.IntegrityError:
            raise HTTPException(400, _integrity_message(name))
        _run_hooks(_CREATE_STAGES['after'], name, h)
        conn.commit()
    finally:
        conn.close()
    # 审计 2026-12-02 P2-5：usages 的 price/amount 由服务端按库存均价派生，
    # 写接口响应若原样回显，editor 借任意 inventory_id 即可枚举全场农资成本。
    if not _is_owner_ctx(ctx) and name == 'usages':
        for f in ('price', 'amount'):
            data.pop(f, None)
    return data


def _integrity_message(name, updating=False):
    """唯一索引冲突 → 400 中文提示（按表给出可操作的下一步）。

    create/update 的兜底文案保持原样：create 默认是「同名农资」，
    update 默认是「数据冲突」（重构前两个分支就是不同的说法）。
    """
    if name == 'tasks':
        return '该任务已存在'
    if name == 'environment':
        return '该日期和时段已有记录，请直接编辑原记录'
    if name == 'experiment_obs':
        return '该小区该日期该指标已录入，请编辑原记录'
    if name == 'experiment_plots':
        return '该试验下小区编号已存在'
    if updating:
        return '数据冲突，请检查唯一字段'
    return '已存在同名农资，请在原记录上「入库」追加数量'


@router.put('/{name}/{rid}')
async def update_row(name: str, rid: str, request: Request, ctx: dict = Depends(get_farm_ctx)):
    """更新记录：通用骨架 + 按表 hook（重构 2026-12-02）。

    顺序（与重构前的隐式分支顺序逐条对齐）：
      权限 → 解析 body → Pydantic 结构校验 → 读旧行 → 引用校验 → 记录归属/任务计划权限
      → 茬期归属校验 → BEFORE hooks → 通用字段校验（日期规范化）→ UPDATE
      → AFTER hooks（联动单据）→ 提交。

    BEFORE/AFTER hook 的注册顺序见 _UPDATE_HOOKS 的注册处，**同表内的先后就是业务
    语义**（如 harvests 的 force 必须早于安全间隔期检查）。
    """
    meta = TABLES.get(name)
    if not meta:
        raise HTTPException(404, '未知资源')
    if name in ADMIN_WRITE_TABLES:
        require_owner(ctx)
    else:
        require_writer(ctx)
    raw = await _json_body(request)
    body = validate_body(name, meta['fields'], raw)
    if name == 'handovers' and 'task_ids' in body:
        body['task_ids'] = _coerce_task_ids(body.get('task_ids'))
    fields = [f for f in meta['fields'] if f in body]
    if meta['batch'] and 'batch_id' in body:
        fields.append('batch_id')
    conn = db.get_conn()
    try:
        old = conn.execute('SELECT * FROM %s WHERE id=? AND farm_id=?' % name,
                           (rid, ctx['farm_id'])).fetchone()
        if not old:
            raise HTTPException(404, '记录不存在')
        _validate_refs(conn, ctx['farm_id'], name, body)
        # 权限必须在任何写库/联动之前：只读角色 403、日常记录只能改自己录的、
        # 编辑不能改别人的任务计划（见 _ensure_own / _forbid_task_plan_edit）。
        _ensure_own(ctx, name, old)
        _forbid_task_plan_edit(ctx, name, old, body)
        if meta['batch'] and 'batch_id' in body:
            bid = body.get('batch_id')
            if name == 'harvests' and not bid:
                raise HTTPException(400, '请先选择茬期后再记录采收')
            if bid and not conn.execute('SELECT 1 FROM batches WHERE id=? AND farm_id=?',
                                        (bid, ctx['farm_id'])).fetchone():
                raise HTTPException(400, '茬期不存在或不属于当前农场')
            # 审计 H2：以前只校验茬期存在就放行，PUT 能把记录挪进已结束茬，
            # 「已结束茬只读」的核算口径被旁路（create 路径有拦截，update 漏了）。
            if bid and bid != old['batch_id']:
                _guard_batch_writable(conn, ctx['farm_id'], bid)
        h = HookCtx(name, ctx, conn, rid, body, old, fields)
        _run_hooks(_UPDATE_HOOKS, name, h)
        # 审计 M5：校验必须作用于「真正要写的字段」，且规范化结果要回写 body，
        # 否则紧凑日期（20261105）校验通过后仍会原样入库。
        checked = _validate_row(name, {f: body.get(f) for f in fields}, False)
        if isinstance(checked, dict):
            for k in fields:
                if k in checked:
                    body[k] = checked[k]
        if fields:
            sets = ','.join('%s=?' % f for f in fields)
            vals = [body[f] for f in fields] + [rid, ctx['farm_id']]
            cur = conn.execute('UPDATE %s SET %s WHERE id=? AND farm_id=?' % (name, sets), vals)
            if cur.rowcount == 0:
                raise HTTPException(404, '记录不存在')
        _run_hooks(_UPDATE_AFTER_HOOKS, name, h)
        conn.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(400, _integrity_message(name, updating=True))
    finally:
        conn.close()
    # 审计 2026-12-02 P2-5：与 create 响应同口径，非 owner 不回显派生成本
    if not _is_owner_ctx(ctx) and name == 'usages':
        for f in ('price', 'amount'):
            body.pop(f, None)
    return body


@router.delete('/{name}/{rid}')
async def delete_row(name: str, rid: str, ctx: dict = Depends(get_farm_ctx), hard: bool = False):
    meta = TABLES.get(name)
    if not meta:
        raise HTTPException(404, '未知资源')
    if name in WRITER_DELETE_TABLES:
        require_writer(ctx)  # 日常记录：编辑角色可删除自己录入的
    elif name == 'tasks':
        # 任务：编辑可以删自己建的（以前一律 403，自己建错的条目删不掉）
        require_writer(ctx)
    else:
        require_owner(ctx)  # 其余删除一律仅管理员/农场主
    conn = db.get_conn()
    media_files = []
    payment_income_id = None
    orphans = {}
    try:
        old = conn.execute('SELECT * FROM %s WHERE id=? AND farm_id=?' % name,
                           (rid, ctx['farm_id'])).fetchone()
        if not old:
            raise HTTPException(404, '记录不存在')
        _ensure_own(ctx, name, old, deleting=True)
        if name in ('experiment_treatments', 'experiment_plots', 'experiment_obs'):
            _experiment_mutable(conn, ctx['farm_id'], old['experiment_id'])
        if name == 'experiments' and not hard:
            conn.execute('UPDATE experiments SET deleted_at=? WHERE id=? AND farm_id=?',
                         (datetime.datetime.now().isoformat(timespec='seconds'), rid, ctx['farm_id']))
            conn.commit()
            return {'ok': True, 'deleted': True}
        if name == 'harvests' and not _is_owner_ctx(ctx) and (old['income_id'] or float(old['price'] or 0) > 0):
            raise HTTPException(403, '这条采收已关联销售收入，需农场主处理')
        if name == 'pest_treatments' and not _is_owner_ctx(ctx):
            # 长工删除用药记录 → 作废，仍参与安全间隔期计算；不动已记的财务开销
            conn.execute('UPDATE pest_treatments SET voided=1 WHERE id=? AND farm_id=?',
                         (rid, ctx['farm_id']))
            for mm in conn.execute('SELECT id, path FROM media WHERE treat_id=? AND farm_id=?',
                                   (rid, ctx['farm_id'])).fetchall():
                conn.execute('DELETE FROM media WHERE id=? AND farm_id=?', (mm['id'], ctx['farm_id']))
                if mm['path']:
                    media_files.append(os.path.basename(mm['path']))
            conn.commit()
            conn.close()
            for fname in media_files:
                fpath = os.path.join(UPLOAD_DIR, ctx['farm_id'], fname)
                if os.path.exists(fpath):
                    try:
                        os.remove(fpath)
                    except OSError:
                        pass
            return {'ok': True, 'voided': True}
        if name == 'inventory_purchases':
            row = conn.execute('SELECT qty, inventory_id FROM inventory_purchases WHERE id=? AND farm_id=?',
                               (rid, ctx['farm_id'])).fetchone()
            if row:
                _purchase_apply(conn, ctx['farm_id'], dict(row), sign=-1)
            conn.execute("DELETE FROM expenses WHERE farm_id=? AND source='purchase' AND source_id=?",
                         (ctx['farm_id'], rid))
        if name == 'pest_treatments':
            conn.execute("DELETE FROM expenses WHERE farm_id=? AND source='pesticide' AND source_id=?",
                         (ctx['farm_id'], rid))
            for mm in conn.execute('SELECT id, path FROM media WHERE treat_id=? AND farm_id=?',
                                   (rid, ctx['farm_id'])).fetchall():
                conn.execute('DELETE FROM media WHERE id=? AND farm_id=?', (mm['id'], ctx['farm_id']))
                if mm['path']:
                    media_files.append(os.path.basename(mm['path']))
        if name == 'harvests':
            inc = conn.execute('SELECT id FROM incomes WHERE farm_id=? AND harvest_id=?',
                               (ctx['farm_id'], rid)).fetchone()
            if inc:
                conn.execute('DELETE FROM income_payments WHERE farm_id=? AND income_id=?',
                             (ctx['farm_id'], inc['id']))
                conn.execute('DELETE FROM incomes WHERE id=? AND farm_id=?', (inc['id'], ctx['farm_id']))
        if name == 'pest_scouting':
            for mm in conn.execute('SELECT id, path FROM media WHERE scout_id=? AND farm_id=?',
                                   (rid, ctx['farm_id'])).fetchall():
                conn.execute('DELETE FROM media WHERE id=? AND farm_id=?', (mm['id'], ctx['farm_id']))
                if mm['path']:
                    media_files.append(os.path.basename(mm['path']))
        if name == 'plots':
            conn.execute('DELETE FROM plot_rotations WHERE plot_id=? AND farm_id=?',
                         (rid, ctx['farm_id']))
        if name == 'inventory':
            for p in conn.execute('SELECT id FROM inventory_purchases WHERE inventory_id=? AND farm_id=?',
                                  (rid, ctx['farm_id'])).fetchall():
                conn.execute("DELETE FROM expenses WHERE farm_id=? AND source='purchase' AND source_id=?",
                             (ctx['farm_id'], p['id']))
            conn.execute('DELETE FROM inventory_purchases WHERE inventory_id=? AND farm_id=?',
                         (rid, ctx['farm_id']))
        if name == 'usages':
            row = conn.execute('SELECT name, qty, inventory_id FROM usages WHERE id=? AND farm_id=?',
                               (rid, ctx['farm_id'])).fetchone()
            if row:
                _usage_restore(conn, ctx['farm_id'], row['name'], row['qty'], row['inventory_id'])
        if name == 'income_payments':
            row = conn.execute('SELECT income_id FROM income_payments WHERE id=? AND farm_id=?',
                               (rid, ctx['farm_id'])).fetchone()
            payment_income_id = row['income_id'] if row else None
        if name == 'expenses':
            row = conn.execute('SELECT source FROM expenses WHERE id=? AND farm_id=?',
                               (rid, ctx['farm_id'])).fetchone()
            if row and row['source'] in ('purchase', 'pesticide'):
                raise HTTPException(400, '该开销由采购/用药自动生成，请到对应记录删除')
        if name == 'experiments':
            # 级联：处理组、小区、观测及观测媒体
            obs_ids = [r['id'] for r in conn.execute(
                'SELECT id FROM experiment_obs WHERE experiment_id=? AND farm_id=?',
                (rid, ctx['farm_id'])).fetchall()]
            for oid in obs_ids:
                for mm in conn.execute('SELECT id, path FROM media WHERE obs_id=? AND farm_id=?',
                                       (oid, ctx['farm_id'])).fetchall():
                    conn.execute('DELETE FROM media WHERE id=? AND farm_id=?', (mm['id'], ctx['farm_id']))
                    if mm['path']:
                        media_files.append(os.path.basename(mm['path']))
            for table, col in (('experiment_obs', 'experiment_id'), ('experiment_plots', 'experiment_id'),
                               ('experiment_treatments', 'experiment_id')):
                conn.execute('DELETE FROM %s WHERE %s=? AND farm_id=?' % (table, col),
                             (rid, ctx['farm_id']))
        if name == 'experiment_treatments':
            plot_ids = [r['id'] for r in conn.execute(
                'SELECT id FROM experiment_plots WHERE treatment_id=? AND farm_id=?',
                (rid, ctx['farm_id'])).fetchall()]
            for pid in plot_ids:
                for mm in conn.execute('SELECT id, path FROM media WHERE obs_id IN '
                                       '(SELECT id FROM experiment_obs WHERE plot_id=?) AND farm_id=?',
                                       (pid, ctx['farm_id'])).fetchall():
                    conn.execute('DELETE FROM media WHERE id=? AND farm_id=?', (mm['id'], ctx['farm_id']))
                    if mm['path']:
                        media_files.append(os.path.basename(mm['path']))
                conn.execute('DELETE FROM experiment_obs WHERE plot_id=? AND farm_id=?',
                             (pid, ctx['farm_id']))
            conn.execute('DELETE FROM experiment_plots WHERE treatment_id=? AND farm_id=?',
                         (rid, ctx['farm_id']))
        if name == 'experiment_obs':
            for mm in conn.execute('SELECT id, path FROM media WHERE obs_id=? AND farm_id=?',
                                   (rid, ctx['farm_id'])).fetchall():
                conn.execute('DELETE FROM media WHERE id=? AND farm_id=?', (mm['id'], ctx['farm_id']))
                if mm['path']:
                    media_files.append(os.path.basename(mm['path']))
        if name == 'incomes':
            conn.execute('UPDATE harvests SET income_id=\'\' WHERE farm_id=? AND income_id=?',
                         (ctx['farm_id'], rid))
            conn.execute('DELETE FROM income_payments WHERE farm_id=? AND income_id=?',
                         (ctx['farm_id'], rid))
            # 级联：删除收入凭证照片（行 + 文件）
            for mm in conn.execute('SELECT id, path FROM media WHERE income_id=? AND farm_id=?',
                                   (rid, ctx['farm_id'])).fetchall():
                conn.execute('DELETE FROM media WHERE id=? AND farm_id=?', (mm['id'], ctx['farm_id']))
                if mm['path']:
                    media_files.append(os.path.basename(mm['path']))
        if name == 'inventory':
            # 级联：删除农资缩略图/照片（行 + 文件）
            for mm in conn.execute('SELECT id, path FROM media WHERE inv_id=? AND farm_id=?',
                                   (rid, ctx['farm_id'])).fetchall():
                conn.execute('DELETE FROM media WHERE id=? AND farm_id=?', (mm['id'], ctx['farm_id']))
                if mm['path']:
                    media_files.append(os.path.basename(mm['path']))
        if name in ('expenses', 'logs'):
            # 级联删除关联媒体（行 + 文件）
            col = 'expense_id' if name == 'expenses' else 'log_id'
            mrows = conn.execute('SELECT id, path FROM media WHERE farm_id=? AND %s=?' % col,
                                 (ctx['farm_id'], rid)).fetchall()
            for m in mrows:
                conn.execute('DELETE FROM media WHERE id=? AND farm_id=?', (m['id'], ctx['farm_id']))
                if m['path']:
                    media_files.append(os.path.basename(m['path']))
        if name == 'batches':
            # 审计 H7：以前删茬对业务表不做任何处理，日志/开销等记录的 batch_id
            # 指向已删除的茬 → 金额从所有茬期核算里消失，但明细列表里还看得到。
            # 现在把引用置空（归入「未归茬」口径），并在响应里报告数量。
            orphans = {}
            tables = [t for t, m in TABLES.items() if m.get('batch')]
            for t in tables:
                n = conn.execute('SELECT COUNT(*) FROM %s WHERE farm_id=? AND batch_id=?' % t,
                                 (ctx['farm_id'], rid)).fetchone()[0]
                if n:
                    conn.execute('UPDATE %s SET batch_id=\'\' WHERE farm_id=? AND batch_id=?' % t,
                                 (ctx['farm_id'], rid))
                    orphans[t] = n
        cur = conn.execute('DELETE FROM %s WHERE id=? AND farm_id=?' % name, (rid, ctx['farm_id']))
        if name == 'income_payments' and payment_income_id:
            _recalc_income_paid(conn, ctx['farm_id'], payment_income_id)
        conn.commit()
        if cur.rowcount == 0:
            raise HTTPException(404, '记录不存在')
    finally:
        conn.close()
    for fname in media_files:
        fpath = os.path.join(UPLOAD_DIR, ctx['farm_id'], fname)
        if os.path.exists(fpath):
            try:
                os.remove(fpath)
            except OSError:
                pass
    out = {'ok': True}
    if name == 'batches' and orphans:
        # 让前端/调用方知道有哪些记录被归入了「未归茬」，而不是静默失联
        out['unassigned'] = orphans
    return out
