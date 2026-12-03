# -*- coding: utf-8 -*-
"""通用 CRUD 的请求体模型（按 TABLES 动态生成，重建于 2026-12-02 重构）。

为什么要动态生成：
- TABLES 里 30 张表字段各不一样，手写 30 个类等于把同一份字段清单抄两遍，
  迟早和 crud.TABLES 漂移；
- 这里直接从 `db.SCHEMA`（db.py 里的 CREATE TABLE 声明）解析列类型，
  TEXT→str、INTEGER→int、REAL→float，再叠加 `_add_cols` 迁移新增的列，
  保持「表结构的单一事实源在 db.py」。

为什么全部字段可空、且 `extra='allow'`：
- 现有前端大量字段是「想填就填」（PUT 只更新出现的字段），把字段设成必填会把
  合法的部分更新直接拒掉；必填/枚举/日期/跨字段规则继续留在 crud._validate_row。
- 前端历史上会送「看起来像字符串」的数字（`amount: "500"`、`safe_interval: "3"`）。
  Pydantic v2 不会把 str 自动转成 int/float，所以用 BeforeValidator 按旧
  `_coerce_by_column_type` 的口径宽松收口：能转就转，转不了才报中文 400。
- `extra='allow'` 让 `force` / `dedupe_skip` / `remain_suggestion` 这类
  「不进库但业务要用」的键继续原样透传，不会被静默丢弃。

审计 2026-12-02（请求体无结构校验）：create/update 以前走 `await request.json()`
再手工判断，`amount: {}` / `weight: []` 要靠后续 float() 抛 ValueError 才暴露。
现在在最前面统一转成 400，且 detail 仍是中文，保持前端 `e.response.data.detail`。
"""
import math
import re
from typing import Annotated, Any, Optional, Union

from pydantic import BeforeValidator, ConfigDict, Field, ValidationError, create_model
from pydantic_core import PydanticCustomError

from .db import SCHEMA

# 数值上限：防止 Infinity / 天文数字进入业务表（SQLite 会原样保存，之后所有聚合接口都会 500）
MAX_ABS_NUMBER = 1e9

# 字段中文名：错误提示与前端表头共用。放在 schemas 而不是 crud，避免 schemas↔crud 循环导入。
FIELD_LABELS = {
    'slot': '时段', 'grade': '等级', 'settle_mode': '结算方式', 'severity': '严重程度',
    'kind': '类型', 'method': '方式', 'water_unit': '水量单位', 'category': '类别',
    'status': '状态', 'type': '类型', 'title': '标题', 'name': '名称', 'amount': '金额',
    'weight': '重量', 'date': '日期', 'pest_name': '病虫害名称', 'product': '药剂',
    'income_id': '收入记录', 'qty': '数量', 'price': '单价',
    'experiment_id': '试验', 'plot_id': '小区', 'metric': '指标', 'value': '数值',
    'code': '小区编号', 'experiment_treatments': '处理组',
    'input_cost': '额外投入', 'reps': '重复次数', 'block': '区组', 'plants': '株数',
    'fertilizer_type': '肥料类型', 'soil_moisture': '土壤墒情',
    'user_id': '人员', 'start_time': '上班时间', 'end_time': '下班时间', 'role': '班次',
    # 下面这些是 2026-12-02 重构补的：请求体在 Pydantic 层就被拒绝时，
    # 提示里也得是中文字段名，不能把 note/unit 原样抛给前端。
    'note': '备注', 'item': '项目', 'detail': '详情', 'dosage': '用量',
    'channel': '渠道', 'customer': '客户', 'supplier': '供货商', 'batch_no': '批次号',
    'unit': '单位', 'stock': '库存', 'min': '库存预警', 'expiry_date': '保质期',
    'sub_unit': '小单位', 'sub_per_unit': '换算系数', 'n_pct': '氮含量',
    'p_pct': '磷含量', 'k_pct': '钾含量', 'variety': '品种', 'variety_id': '品种',
    'inventory_id': '农资', 'payable': '赊账', 'paid': '已付', 'is_cash': '现金',
    'received_amount': '已收金额', 'harvest_id': '采收记录',
    'safe_interval': '安全间隔期', 'safe_until': '可采收日期', 'cost': '成本',
    'operator': '操作人', 'temp': '温度', 'humidity': '湿度', 'location': '位置',
    'dilution': '稀释倍数', 'formula': '配方', 'ec': 'EC', 'ph': 'pH',
    'water_amount': '用水量', 'fertilizer_amount': '用肥量', 'priority': '优先级',
    'due_date': '计划日期', 'assignee_id': '负责人', 'skip_reason': '跳过原因',
    'start_date': '开始日期', 'end_date': '结束日期', 'sowing_date': '播种日期',
    'plant_date': '定植日期', 'actual_date': '实际日期', 'stage_name': '阶段',
    'expected_yield': '预计产量', 'planted_area': '种植面积', 'remain_value': '剩余价值',
    'gdd_scale': '积温系数', 'template': '模板', 'offset_days': '偏移天数',
    'repeat_days': '重复天数', 'until_days': '截止天数', 'active': '启用',
    'from_user': '交班人', 'to_user': '接班人', 'from_name': '交班人', 'to_name': '接班人',
    'todo': '待办事项', 'task_ids': '关联任务', 'user_name': '人员',
    'purpose': '目的', 'hypothesis': '假设', 'design': '设计', 'conclusion': '结论',
    'desc': '说明', 'is_control': '对照', 'sort_order': '排序', 'area': '面积',
    'length': '长度', 'width': '宽度', 'rows': '行数', 'year': '年份', 'crop': '作物',
    'last_crop': '上茬作物', 'rotation_note': '轮作备注',
}


def _label(field):
    return FIELD_LABELS.get(field, field)


# ---------------- 从 db.SCHEMA 解析列声明类型 ----------------
# 迁移新增、且 TABLES 里真的有字段用到的列（db._add_cols）。只补这些，
# 其他 recommending 列（deleted_at/randomization/avg_cost…）不在 TABLES.fields 里，
# 由 extra='allow' 透传，不需要建模也不应该建模（客户端不能直接写）。
_ADDED_COLUMN_TYPES = {
    'experiment_plots': {'block': 'INTEGER', 'plants': 'INTEGER'},
    'tasks': {'assignee_id': 'TEXT', 'truss': 'TEXT'},
    'fertigations': {'fertilizer_type': 'TEXT', 'soil_moisture': 'TEXT'},
}

# 不在 TABLES.fields（客户端不能直接写）、但会作为 extra 键出现在 body 里的
# 服务端列，需要按列类型收口（force 是 INTEGER、remain_suggestion 是 NUMERIC）。
_EXTRA_COLUMN_TYPES = {
    ('harvests', 'force'): 'INTEGER',
    ('harvests', 'force_by'): 'TEXT',
    ('harvests', 'force_note'): 'TEXT',
    ('harvests', 'income_id'): 'TEXT',
    ('tasks', 'done_at'): 'TEXT',
    ('tasks', 'done_by'): 'TEXT',
    ('tasks', 'done_by_id'): 'TEXT',
    ('tasks', 'skip_by'): 'TEXT',
    ('tasks', 'skip_at'): 'TEXT',
    ('pest_treatments', 'voided'): 'INTEGER',
}

_CREATE_TABLE_RE = re.compile(r'CREATE TABLE IF NOT EXISTS\s+(\w+)\s*\((.*?)\);', re.S)


def _parse_schema():
    """返回 {table: {column: 'INTEGER'|'REAL'|'TEXT'}}。纯字符串解析，不碰数据库。"""
    out = {}
    for m in _CREATE_TABLE_RE.finditer(SCHEMA):
        table, body = m.group(1), m.group(2)
        cols, depth, cur = {}, 0, ''
        for ch in body:
            if ch == '(':
                depth += 1
            elif ch == ')':
                depth -= 1
            if ch == ',' and depth == 0:
                token, cur = cur, ''
            else:
                token = None
                cur += ch
            if token is not None:
                _add_column(cols, token)
        _add_column(cols, cur)
        out[table] = cols
    for table, extra in _ADDED_COLUMN_TYPES.items():
        out.setdefault(table, {}).update(extra)
    return out


def _add_column(cols, token):
    token = token.strip()
    if not token:
        return
    words = token.split()
    if words[0].upper() in ('PRIMARY', 'UNIQUE', 'CONSTRAINT', 'FOREIGN', 'CHECK'):
        return
    cols[words[0]] = ' '.join(words[1:]).upper()


COLUMN_TYPES = _parse_schema()


# ---------------- 宽松但口径与旧 _coerce_by_column_type 一致的转换 ----------------

def _int_coerce(field):
    """INTEGER 列：与旧 `_as_int` 等价，含空白串原样保留（旧库允许空串落 INTEGER 列）。"""
    label = _label(field)

    def conv(value):
        if value is None:
            return None
        if isinstance(value, bool):
            return 1 if value else 0
        if isinstance(value, int):
            return value
        if isinstance(value, float):
            if not math.isfinite(value) or not float(value).is_integer():
                raise PydanticCustomError('crud_int', '%s必须是整数' % label)
            return int(value)
        if isinstance(value, str):
            if value.strip() == '':
                return value
            try:
                return int(value.strip())
            except ValueError:
                raise PydanticCustomError('crud_int', '%s必须是整数' % label)
        raise PydanticCustomError('crud_int', '%s格式不正确' % label)
    return conv


def _real_coerce(field):
    """REAL 列：与旧 `_as_real` 等价（有限性 + 1e9 上限）。"""
    label = _label(field)

    def conv(value):
        if value is None:
            return None
        if isinstance(value, bool):
            v = 1.0 if value else 0.0
        elif isinstance(value, (int, float)):
            v = float(value)
        elif isinstance(value, str):
            if value.strip() == '':
                return value
            try:
                v = float(value.strip())
            except ValueError:
                raise PydanticCustomError('crud_real', '%s必须是数字' % label)
        else:
            raise PydanticCustomError('crud_real', '%s格式不正确' % label)
        if not math.isfinite(v):
            raise PydanticCustomError('crud_real', '%s必须是有限数字' % label)
        if abs(v) > MAX_ABS_NUMBER:
            raise PydanticCustomError('crud_real', '%s数值超出允许范围' % label)
        return v
    return conv


def _text_coerce(field):
    """TEXT 列：非字符串直接 400（旧行为：int/dict/list 拼进文本或绑进 SQL 会 500）。"""
    label = _label(field)

    def conv(value):
        if value is None or isinstance(value, str):
            return value
        raise PydanticCustomError('crud_text', '%s应为文本' % label)
    return conv


def _column_type(table, field):
    """列声明类型：SCHEMA 解析结果 + 迁移/服务端列补丁（不连数据库，导入期即可确定）。"""
    return (COLUMN_TYPES.get(table, {}).get(field)
            or _EXTRA_COLUMN_TYPES.get((table, field)) or 'TEXT')


def _annotation(table, field):
    decl = _column_type(table, field)
    if 'INT' in decl:
        return Annotated[Optional[Union[int, str]], BeforeValidator(_int_coerce(field))]
    if 'REAL' in decl or 'FLOA' in decl or 'DOUB' in decl or 'NUM' in decl or 'DEC' in decl:
        return Annotated[Optional[Union[float, str]], BeforeValidator(_real_coerce(field))]
    return Annotated[Optional[str], BeforeValidator(_text_coerce(field))]


# extra 键如果恰好是这张表的真实列（harvests.force / tasks.done_at / force_note…），
# 仍按列类型收口——旧 _coerce_by_column_type 对 body 里所有键都这么干，
# 不保留会让 `force: "0"` 在 PUT 里从 False 变成 True（字符串恒为真）。
_EXTRA_ADAPTERS = {}


def _extra_adapter(table, field):
    key = (table, field)
    adapter = _EXTRA_ADAPTERS.get(key)
    if adapter is None:
        from pydantic import TypeAdapter
        adapter = TypeAdapter(_annotation(table, field))
        _EXTRA_ADAPTERS[key] = adapter
    return adapter


def _known_column(table, field):
    """该键是否是这张表真实存在的列（含 _add_cols 迁移出来的服务端列）。

    以前 _coerce_by_column_type 遍历的是整个 body，所以连 source/deleted_at/avg_cost
    这种「客户端不该写、但确实是列」的键也会被类型收口；这里必须同样处理，
    否则 `deleted_at: 5` 会从 400 变成静默忽略。
    """
    if field in COLUMN_TYPES.get(table, {}):
        return True
    if (table, field) in _EXTRA_COLUMN_TYPES:
        return True
    try:
        from . import db
        return field in db.column_types(table)
    except Exception:
        return False


# handovers.task_ids 是「JSON 数组 / 字符串数组→JSON 文本」，允许 list 原样进来，
# 由 crud._coerce_task_ids 统一成 TEXT 再入库（放在校验层做会把两种合法形态的报错口径改掉）。
_ANY_FIELDS = {('handovers', 'task_ids')}


_BODY_MODELS = {}


def get_body_model(table, fields):
    """按表生成/缓存请求体模型。第一次调用时 table 名已确定，字段来自 crud.TABLES。

    缓存键只按表名：TABLES 是模块常量，不会在运行时变。
    """
    model = _BODY_MODELS.get(table)
    if model is not None:
        return model
    defs = {}
    for f in fields:
        label = _label(f)
        if (table, f) in _ANY_FIELDS:
            # 中文 title 让 /api/{name}/schema 的文档与实际错误提示一致
            # （错误里已经是「金额必须是数字」，文档却写 Date/Category 会让人以为是两套规则）
            defs[f] = (Optional[Any], Field(None, title=label))
        else:
            defs[f] = (_annotation(table, f), Field(None, title=label))
    model = create_model(
        '%sBody' % table.title().replace('_', ''),
        __config__=ConfigDict(extra='allow', title='%s 请求体' % table),
        **defs,
    )
    _BODY_MODELS[table] = model
    return model


def body_models():
    """一次性返回已生成的 {table: model}，供调试/文档脚本使用。"""
    return dict(_BODY_MODELS)


def build_body_model(table, fields):
    """按表生成（并缓存）请求体模型；/api/{name}/schema 与文档脚本都走这里。"""
    return get_body_model(table, fields)


def _first_message(exc: ValidationError):
    """把 Pydantic 的英文 msg 换成中文；自定义校验器抛的消息本身就是中文。"""
    err = exc.errors()[0] if exc.errors() else {}
    msg = err.get('msg') or '请求体格式不正确'
    for prefix in ('Value error, ', 'Assertion failed, '):
        if msg.startswith(prefix):
            msg = msg[len(prefix):]
    # 自家 BeforeValidator 抛的就是可直接展示的中文，不要再套一层兜底前缀。
    if str(err.get('type', '')).startswith('crud_'):
        return msg
    if msg in ('Input should be a valid string', 'Input should be a valid string type'):
        return '参数应为文本'
    if msg in ('Input should be a valid integer', 'Input should be a valid number',
               'Input should be a valid float', 'Input should be a valid dictionary or object'):
        return '参数必须是数字'
    # 兜底：自定义校验器之外不该再走到这里；真走到了也必须是中文，
    # 不能把 Pydantic 的英文 msg 原样给前端（前端直接展示 detail）。
    return '请求体格式不正确：%s' % msg


def validate_body(table, fields, body):
    """校验并规范化请求体；失败一律抛 400 + 中文 detail（不暴露 FastAPI 的 422 格式）。

    返回只包含「客户端实际传了」的键（含 extra），这样 PUT 仍然只更新出现的字段。
    """
    from fastapi import HTTPException

    model = get_body_model(table, fields)
    try:
        parsed = model.model_validate(body)
    except ValidationError as e:
        raise HTTPException(400, _first_message(e))
    out = parsed.model_dump(exclude_unset=True)
    # extra 键里若有本表真实列（不在 TABLES.fields 的服务端列），同样按列类型收口，
    # 保持与旧 _coerce_by_column_type 完全相同的口径（它遍历的是整个 body）。
    for key, value in list(out.items()):
        if key in model.model_fields:
            continue
        if not _known_column(table, key):
            continue
        try:
            out[key] = _extra_adapter(table, key).validate_python(value)
        except ValidationError as e:
            raise HTTPException(400, _first_message(e))
    return out
