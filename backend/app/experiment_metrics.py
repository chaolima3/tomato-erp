# -*- coding: utf-8 -*-
"""田间试验指标字典：单位、方向、聚合方式、有效范围。

只保留 1 亩拱棚番茄真正会用到的指标；自定义指标仍允许，按 latest/原单位保存。
"""
import math

METRIC_DEFS = {
    '株高': {'unit': 'cm', 'direction': 'up', 'aggregation': 'latest',
             'min': 0, 'max': 300, 'convert': {'mm': 0.1, 'm': 100}},
    '茎粗': {'unit': 'mm', 'direction': 'up', 'aggregation': 'latest',
             'min': 0, 'max': 50, 'convert': {'cm': 10}},
    '叶片数': {'unit': '片', 'direction': 'up', 'aggregation': 'latest',
               'min': 0, 'max': 100},
    '单株果数': {'unit': '个/株', 'direction': 'up', 'aggregation': 'latest',
                 'min': 0, 'max': 200},
    '单株产量': {'unit': 'kg/株', 'direction': 'up', 'aggregation': 'latest',
                 'min': 0, 'max': 20, 'convert': {'g': 0.001, 'kg': 1}},
    '单果重': {'unit': 'g', 'direction': 'up', 'aggregation': 'latest',
               'min': 0, 'max': 1000, 'convert': {'kg': 1000}},
    '小区产量': {'unit': 'kg/小区', 'direction': 'up', 'aggregation': 'sum',
                 'min': 0, 'max': 1000, 'convert': {'g': 0.001, '斤': 0.5}},
    '产量': {'unit': 'kg', 'direction': 'up', 'aggregation': 'sum',
             'min': 0, 'max': 100000, 'convert': {'g': 0.001, '斤': 0.5}},
    '亩产': {'unit': 'kg/亩', 'direction': 'up', 'aggregation': 'latest',
             'min': 0, 'max': 20000, 'convert': {'斤/亩': 0.5}},
    '糖度': {'unit': 'Brix', 'direction': 'up', 'aggregation': 'latest',
             'min': 0, 'max': 20, 'convert': {'%': 1}},
    '可溶性固形物': {'unit': 'Brix', 'direction': 'up', 'aggregation': 'latest',
                     'min': 0, 'max': 20, 'convert': {'%': 1}},
    '病株数': {'unit': '株', 'direction': 'down', 'aggregation': 'latest',
               'min': 0, 'max': 10000},
    '发病率': {'unit': '%', 'direction': 'down', 'aggregation': 'latest',
               'min': 0, 'max': 100},
    '病情指数': {'unit': '0-100', 'direction': 'down', 'aggregation': 'latest',
                 'min': 0, 'max': 100},
    '果实硬度': {'unit': 'kg/cm²', 'direction': 'up', 'aggregation': 'latest',
                 'min': 0, 'max': 50},
    '裂果率': {'unit': '%', 'direction': 'down', 'aggregation': 'latest',
               'min': 0, 'max': 100},
    '畸形果率': {'unit': '%', 'direction': 'down', 'aggregation': 'latest',
                 'min': 0, 'max': 100},
}


def metric_list():
    return [
        {'name': name, 'unit': d['unit'], 'direction': d.get('direction', 'up'),
         'aggregation': d.get('aggregation', 'latest'),
         'min': d.get('min'), 'max': d.get('max'),
         'yield': bool(d.get('yield')) or name in ('小区产量', '产量', '亩产')}
        for name, d in METRIC_DEFS.items()
    ]


# 审计 2026-12-02 P2-9：自定义指标与已知指标同用上限——1e300 量级的观测会让
# 汇总页 std() 平方溢出为 inf，JSON 序列化拒绝 inf 导致接口永久 500（且数据
# 不自愈）。1e12 对田间观测绰绰有余。
CUSTOM_METRIC_MAX = 1e12


def normalize_observation(metric, value, unit):
    """返回 (metric, value, unit)；已知指标做单位换算/范围校验，自定义指标只做非负数字校验。"""
    name = (metric or '').strip()
    if not name:
        raise ValueError('请填写指标')
    try:
        v = float(value)
    except (TypeError, ValueError):
        raise ValueError('数值必须是数字')
    if not math.isfinite(v) or v < 0:
        raise ValueError('数值必须是非负数字')
    d = METRIC_DEFS.get(name)
    if not d:
        if v > CUSTOM_METRIC_MAX:
            raise ValueError('自定义指标数值不能超过 1e12')
        return name, round(v, 4), (unit or '').strip()
    u = (unit or d['unit']).strip()
    if u != d['unit']:
        conv = d.get('convert') or {}
        if u not in conv:
            allowed = '、'.join([d['unit']] + list(conv.keys()))
            raise ValueError('%s单位只能是：%s' % (name, allowed))
        v = v * conv[u]
        u = d['unit']
    if d.get('min') is not None and v < d['min']:
        raise ValueError('%s不能小于%s%s' % (name, d['min'], u))
    if d.get('max') is not None and v > d['max']:
        raise ValueError('%s不能大于%s%s' % (name, d['max'], u))
    return name, round(v, 4), u


def metric_meta(metric):
    d = METRIC_DEFS.get(metric)
    if not d:
        return {'name': metric, 'unit': '', 'direction': 'up',
                'aggregation': 'latest', 'min': None, 'max': None, 'yield': False}
    return {'name': metric, 'unit': d['unit'], 'direction': d.get('direction', 'up'),
            'aggregation': d.get('aggregation', 'latest'),
            'min': d.get('min'), 'max': d.get('max'),
            'yield': bool(d.get('yield')) or metric in ('小区产量', '产量', '亩产')}
