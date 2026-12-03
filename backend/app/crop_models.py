# -*- coding: utf-8 -*-
"""模型实验室：TOMGRO / TOMSIM 番茄生长模型 Playground（独立功能，不与农场数据联动）。

两个模型的结构均按原始文献实现，参数逐条标注出处；公开文献拿不到完整参数表的
部分（TOMGRO 1991 全文与 Heuvelink 1995 博士论文附录为付费文献）采用同族文献的
公开锚点并明确标注「改编」，Playground 界面同步展示这些声明。

TOMGRO 简化版（Jones, Kenig & Vallejos 1999, Trans. ASAE 42(1):255-265）：
  5 个状态变量（节数 N、叶面积 LA、叶干重 WL、茎干重 WS、果干重 WF），
  输入温度/辐射/CO2。dN/dt = Nm·f(T)。

TOMSIM（Heuvelink 1995 博士论文；1999 Annals of Botany 83:417-425）：
  日步长：总同化 Pgc（冠层同化）− 维持呼吸 Rm → ×转换效率 0.71
  → 按器官库强分配（TOMSIM 1.0 营养库强取常数；果实库强 = Σ 正在生长的
  果穗数 × 单果潜在生长速率 f(T)）；忽略根（原文口径）。
"""
import math

from fastapi import APIRouter, Depends, HTTPException

from .deps import get_current_user

router = APIRouter(prefix='/api')

# ---------------- 公共参数与函数 ----------------

CH2O_PER_CO2 = 30.0 / 44.0        # CO2 → CH2O 质量转换
MINERAL_FRACTION = 0.05           # 干物质矿物质占比（SUCROS 口径，Goudriaan & van Laar 1994）
DM_PER_CH2O = CH2O_PER_CO2 * (1 - MINERAL_FRACTION)   # ≈ 0.648 g DM / g CH2O


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


def f_temp_bell(t, tmin, topt_low, topt_high, tmax):
    """作物生理温度钟形函数（0~1）。"""
    if t <= tmin or t >= tmax:
        return 0.0
    if t < topt_low:
        return (t - tmin) / (topt_low - tmin)
    if t <= topt_high:
        return 1.0
    return (tmax - t) / (tmax - topt_high)


def f_co2_saturating(co2, ref=350.0):
    """C3 光合对 CO2 的响应（350ppm 归一 1.0）。

    >350：饱和增长 1 + 0.45×(1−exp(−(c−350)/400))，700ppm≈1.30（文献量级：
    CO2 倍增光合 +40~50%、产量 +20~30%）；<350：线性下降至补偿点。"""
    if co2 <= 80:
        return 0.0
    if co2 <= ref:
        return max(0.15, 1.0 - 0.85 * (ref - co2) / ref)
    return 1.0 + 0.30 * (1.0 - math.exp(-(co2 - ref) / 400.0))


def daily_par(radiation_mj):
    """日总辐射 MJ/m²/d → PAR（占比 0.5，SUCROS 口径）。"""
    return radiation_mj * 0.5


# 三点高斯积分（Goudriaan 1986 boxcar 法，TOMSIM 原文同款）：
# 白昼三个代表时刻的太阳高度 sinβ 与权重
_GAUSS3 = ((0.2, 5.0 / 18.0), (1.0, 8.0 / 18.0), (0.2, 5.0 / 18.0))


def daily_pgc(par_mj, lai, k, amax_leaf, eff, temp, co2, day_hours=12.0):
    """冠层日总同化（g CO2/m²/d）。

    TOMSIM 口径：对白昼做三点高斯积分——每个时刻按瞬时吸收辐照算叶级
    负指数光响应（Amax·(1−exp(−ε·I_abs/Amax))），再加权求和。瞬时即饱和，
    但日总量随辐射亚线性持续上升，不会出现日级硬饱和。
    """
    fT_pn = f_temp_bell(temp, 5, 25, 28, 42)
    fCO2 = f_co2_saturating(co2)
    amax = amax_leaf * fT_pn * fCO2                     # g CO2/m²/h（瞬时能力）
    par_w = daily_par(par_mj) * 1e6 / 86400.0           # 24h 平均 W/m² PAR
    i0_day = par_w * 24.0 / day_hours                   # 白昼当量辐照（sinβ=1 时）
    absorb = 1.0 - math.exp(-k * max(lai, 0.05))
    eps = eff * 0.1                                     # g CO2/m²·h per W/m²
    pgc = 0.0
    for sinb, w in _GAUSS3:
        i_abs = i0_day * sinb * absorb                  # 被吸收的瞬时辐照 W/m²
        p_i = amax * (1.0 - math.exp(-eps * i_abs / max(amax, 1e-9)))
        pgc += w * p_i
    return max(0.0, pgc * day_hours)


# ---------------- TOMGRO 简化版 ----------------

TOMGRO_REFS = [
    'Jones, J.W., Dayan, E., Allen, L.H., Van Iersel, M.W., Chiesa, G. (1991). '
    'Dynamic tomato growth and yield model (TOMGRO). Trans. ASAE 34(2):618-629.',
    'Jones, J.W., Kenig, A., Vallejos, C.E. (1999). Reduced state-variable tomato growth model. '
    'Trans. ASAE 42(1):255-265.（dN/dt = Nm·f(T)，5 状态变量）',
    'De Koning, A.N.M. (1994). 叶片出现速率随温度线性上升（12℃ 约 0.2 片/天），经 Boote et al. 2012 转引。',
    'Bacci et al. (2012). Evaluation and adaptation of TOMGRO to Italian conditions.',
]

TOMGRO_PARAMS = [
    ('temp_mean', '日均温', 21.0, 5, 35, 0.5, '℃', '恒温假设（简化：日温恒定）'),
    ('radiation', '日总辐射', 14.0, 2, 30, 0.5, 'MJ/m²/d', '温室实测典型 5~25'),
    ('co2', 'CO2 浓度', 400.0, 300, 1200, 50, 'ppm', '增施 CO2 提升光合，饱和响应'),
    ('density', '种植密度', 2.5, 0.5, 6, 0.1, '株/m²', '影响 LAI→干重的换算'),
    ('days', '模拟天数', 160, 30, 365, 10, '天', '恒定气候下模拟的天数'),
    ('nm', '最大节点出现速率 Nm', 0.35, 0.2, 0.8, 0.01, '节/天',
     'Jones 1999 dN/dt=Nm·f(T)；De Koning 1994：12℃ 约 0.2 片/天，最适约 0.5'),
    ('tb', '发育基点温度 Tb', 10.0, 4, 14, 0.5, '℃', ''),
    ('topt', '发育最适温度下沿', 21.0, 16, 26, 0.5, '℃', 'topt~topt+4℃ 全速发育，再往上随温度下降'),
    ('tmax_dev', '发育上限温度', 32.0, 26, 40, 0.5, '℃', ''),
    ('n_total', '总节数（打顶）', 30, 15, 60, 1, '节', '无限生长型打顶口径'),
    ('n_ff', '第一花序节数 NFF', 22, 10, 30, 1, '节', 'Jones 1999：NFF=22 节（门果开花）'),
    ('sla0', '初期比叶面积 SLA', 0.033, 0.015, 0.05, 0.001, 'm²/g',
     '番茄幼苗 SLA 约 300~350 cm²/g，随生育期下降（改编）'),
    ('sla_min', '后期比叶面积 SLA', 0.020, 0.012, 0.04, 0.001, 'm²/g', ''),
    ('amax_leaf', '叶片最大同化速率', 3.4, 0.5, 8, 0.05, 'g CO2/m²/h',
     '≈34 kg CO2/ha/h（SUCROS 族番茄口径，Heuvelink 1999 同量级）'),
    ('eff', '光能利用率初始斜率', 0.5, 0.2, 0.8, 0.02, 'g CO2/ha·h per J/m²·s',
     'SUCROS 族 ε=0.45~0.5'),
    ('k_ext', '消光系数 k', 0.72, 0.4, 1.0, 0.02, '-', '番茄冠层（Heuvelink 1999 口径）'),
    ('maint_leaf', '叶维持呼吸系数', 0.030, 0.01, 0.06, 0.002, '/天 @25℃',
     'SUCROS 族（Spitters et al. 1989）'),
    ('maint_stem', '茎维持呼吸系数', 0.015, 0.005, 0.04, 0.002, '/天 @25℃', ''),
    ('maint_root', '根维持呼吸系数', 0.015, 0.005, 0.04, 0.002, '/天 @25℃', ''),
    ('maint_fruit', '果维持呼吸系数', 0.007, 0.003, 0.03, 0.001, '/天 @25℃', ''),
    ('lai_cap', 'LAI 衰亡触发阈值', 3.5, 1.5, 6, 0.1, '-',
     'LAI 超过阈值时老叶按日加速衰亡（渐近收敛到阈值附近），部分干重再分配进果（改编）'),
    ('tt_ripe', '果实成熟积温', 1100, 600, 1800, 50, '℃·d (基点6℃)',
     '20℃ 约 55~60 天成熟 → 1100~1200℃·d（De Koning 1994 量级）'),
]


def run_tomgro(cfg):
    """TOMGRO 简化五状态版：日步长积分，绿果用（干重, 剩余积温）队列。"""
    temp = float(cfg['temp_mean'])
    rad = float(cfg['radiation'])
    co2 = float(cfg['co2'])
    days = int(cfg['days'])
    nm = float(cfg['nm'])
    tb, topt, tmax_dev = float(cfg['tb']), float(cfg['topt']), float(cfg['tmax_dev'])
    n_total = float(cfg['n_total'])
    n_ff = float(cfg['n_ff'])
    sla0, sla_min = float(cfg['sla0']), float(cfg['sla_min'])
    amax_leaf = float(cfg['amax_leaf'])
    eff = float(cfg['eff'])
    k = float(cfg['k_ext'])
    ml, ms, mr, mf = (float(cfg['maint_leaf']), float(cfg['maint_stem']),
                      float(cfg['maint_root']), float(cfg['maint_fruit']))
    tt_ripe = float(cfg['tt_ripe'])
    lai_cap = float(cfg['lai_cap'])
    tb_ripe = 6.0

    fT_dev = f_temp_bell(temp, tb, topt, topt + 4.0, tmax_dev)   # 最适区间 topt~topt+4 全速
    n = 2.0        # 出苗时已有子叶+1 片真叶
    wl, ws, wr = 0.02, 0.01, 0.005
    green = []     # [[干重 g/m², 剩余积温 ℃·d]]
    ripe_cum = 0.0
    daily = []
    for day in range(1, days + 1):
        n = min(n + nm * fT_dev, n_total)
        ds = n / n_total
        sla = sla0 + (sla_min - sla0) * _clamp(ds, 0, 1)
        # 老叶衰亡：LAI 超上限部分按日 3% 衰亡，其中 30% 干重再分配进绿果（改编）
        if wl * sla > lai_cap:
            senescence = (wl * sla - lai_cap) / sla * 0.15
            wl -= senescence
            green = [[g + senescence * 0.1, t] for g, t in green]
        lai = wl * sla
        pgc = daily_pgc(rad, lai, k, amax_leaf, eff, temp, co2)
        rm = (ml * wl + ms * ws + mr * wr + mf * sum(g for g, _ in green)) \
            * (2.0 ** ((temp - 25.0) / 10.0))
        dm_gain = max(0.0, pgc * DM_PER_CH2O - rm)
        # 分配系数随 DS 线性移转（门果开花后果库逐渐主导，锚定 HI≈0.7）
        ds_ff = n_ff / n_total
        if ds <= ds_ff:
            f_leaf, f_stem, f_root, f_fruit = 0.50, 0.32, 0.18, 0.0
        else:
            x = _clamp((ds - ds_ff) / (1 - ds_ff), 0, 1)
            f_leaf = 0.50 + (0.15 - 0.50) * x
            f_stem = 0.32 + (0.08 - 0.32) * x
            f_root = 0.18 + (0.05 - 0.18) * x
            f_fruit = 0.65 * x
        tot = f_leaf + f_stem + f_root + f_fruit
        wl += dm_gain * f_leaf / tot
        ws += dm_gain * f_stem / tot
        wr += dm_gain * f_root / tot
        # 绿果积温与成熟
        tt_day = max(0.0, temp - tb_ripe)
        still, newly_ripe = [], 0.0
        for g_dm, g_tt in green:
            g_tt2 = g_tt - tt_day
            if g_tt2 <= 0:
                newly_ripe += g_dm
            else:
                still.append([g_dm, g_tt2])
        fruit_gain = dm_gain * f_fruit / tot
        if fruit_gain > 0:
            still.append([fruit_gain, tt_ripe])
        green = still
        ripe_cum += newly_ripe
        wf_total = sum(g for g, _ in green) + ripe_cum
        daily.append({
            'day': day, 'N': round(n, 2), 'DS': round(ds, 3), 'LAI': round(lai, 3),
            'Wleaf': round(wl, 2), 'Wstem': round(ws, 2), 'Wroot': round(wr, 2),
            'Wfruit': round(wf_total, 2), 'WfruitRipe': round(ripe_cum, 2),
            'DMtotal': round(wl + ws + wr + wf_total, 2),
            'PGC': round(pgc, 2), 'RM': round(rm, 2),
        })
    last = daily[-1]
    hi = last['Wfruit'] / last['DMtotal'] if last['DMtotal'] > 0 else 0
    return {'daily': daily,
            'summary': {'nodes': last['N'], 'lai': last['LAI'],
                        'dm_total': last['DMtotal'], 'fruit_dm': last['Wfruit'],
                        'ripe_dm': last['WfruitRipe'], 'hi': round(hi, 3),
                        'fruit_fresh_gm2': round(last['WfruitRipe'] / 0.055, 1),
                        'fruit_fresh_tha': round(last['WfruitRipe'] / 0.055 / 100, 1)}}


# ---------------- TOMSIM ----------------

TOMSIM_REFS = [
    'Heuvelink, E. (1995). Growth, development and yield of a tomato crop. PhD thesis, Wageningen.',
    'Heuvelink, E. (1999). Evaluation of a dynamic simulation model for tomato crop growth and '
    'development, TOMSIM. Annals of Botany 83:417-425.（Pgc−Rm 后 ×转换效率 0.71）',
    'Heuvelink, E. (1996). Dry matter partitioning in tomato: validation of a dynamic simulation '
    'model. Annals of Botany 77:71-80.（库强分配假说）',
    'Bertin, C., Heuvelink, E. (1993). Dry-matter production in a tomato crop: comparison of two '
    'simulation models. J. Hortic. Sci.（TOMSIM 营养库强取常数；两模型 Rm/转换效率同口径）',
    'Spitters, C.J.T. et al. (1989). SUCROS 一族参数（维持呼吸系数、Q10=2、消光系数）。',
]

TOMSIM_PARAMS = [
    ('temp_mean', '日均温', 20.0, 8, 32, 0.5, '℃', ''),
    ('radiation', '日总辐射', 14.0, 2, 30, 0.5, 'MJ/m²/d', ''),
    ('co2', 'CO2 浓度', 400.0, 300, 1200, 50, 'ppm', '增施 CO2 提升光合，饱和响应'),
    ('days', '模拟天数', 200, 30, 365, 10, '天', '恒定气候下模拟的天数'),
    ('lai_max', '最大叶面积指数', 3.5, 1, 6, 0.1, '-',
     'TOMSIM 中 LAI 由叶干重×SLA 与摘叶策略共同决定，此处给封顶值（改编）'),
    ('k_ext', '消光系数 k', 0.72, 0.4, 1.0, 0.02, '-', 'Heuvelink 1999'),
    ('amax_leaf', '叶片最大同化速率', 3.4, 0.5, 8, 0.05, 'g CO2/m²/h',
     '≈34 kg CO2/ha/h（25℃、350ppm 参照）'),
    ('eff', '光能利用率初始斜率', 0.5, 0.2, 0.8, 0.02, 'g CO2/ha·h per J/m²·s', ''),
    ('cf', '同化物→干物质转换效率', 0.71, 0.6, 0.8, 0.01, '-',
     'Heuvelink 1999：净同化 ×0.71 转为干物质'),
    ('maint_leaf', '叶维持呼吸系数', 0.030, 0.01, 0.06, 0.002, '/天 @25℃', 'Spitters 族'),
    ('maint_stem', '茎维持呼吸系数', 0.015, 0.005, 0.04, 0.002, '/天 @25℃', ''),
    ('maint_fruit', '果维持呼吸系数', 0.007, 0.003, 0.03, 0.001, '/天 @25℃', ''),
    ('veg_sink', '营养库强（常数）', 4.5, 0.5, 12, 0.1, 'g DM/m²/d',
     'TOMSIM 1.0 营养库强取常数（Bertin & Heuvelink 1993）'),
    ('truss_interval_20', '20℃ 时穗间隔', 9.0, 5, 15, 0.5, '天',
     '番茄约每 9 天一穗（20℃），随温度按比例缩放（De Koning 1994 口径）'),
    ('fruits_per_truss', '每穗果数', 8, 3, 12, 1, '个', ''),
    ('pgr_fruit_20', '20℃ 单果潜在生长速率', 0.32, 0.1, 0.8, 0.01, 'g DM/个/天',
     '圆果番茄量级（De Koning 1994）'),
    ('tt_fruit', '果实生长积温', 1100, 600, 1800, 50, '℃·d (基点4℃)',
     '20℃ 约 55~60 天收获 → 1100~1200℃·d'),
    ('dmc', '果实干物质含量', 5.5, 4, 8, 0.1, '%', '番茄果实干物质约 5~6%'),
]


def run_tomsim(cfg):
    """TOMSIM：日步长，Pgc−Rm→×Cf→按库强分配；穗/果为显式队列（结构忠实）。

    忠实项：营养库强常数、果实库强=Σ果数×潜在生长速率 f(T)、忽略根、×0.71。
    改编项（界面标注）：LAI 由叶干重×固定 SLA 加封顶并按穗数摘叶；
    果干重按「果数×单果潜在速率」加权分摊到各穗。
    """
    temp = float(cfg['temp_mean'])
    rad = float(cfg['radiation'])
    co2 = float(cfg['co2'])
    days = int(cfg['days'])
    lai_max = float(cfg['lai_max'])
    k = float(cfg['k_ext'])
    amax_leaf = float(cfg['amax_leaf'])
    eff = float(cfg['eff'])
    cf = float(cfg['cf'])
    ml, ms, mf = float(cfg['maint_leaf']), float(cfg['maint_stem']), float(cfg['maint_fruit'])
    veg_sink = float(cfg['veg_sink'])
    interval20 = float(cfg['truss_interval_20'])
    fruits_per_truss = float(cfg['fruits_per_truss'])
    pgr20 = float(cfg['pgr_fruit_20'])
    tt_fruit = float(cfg['tt_fruit'])
    dmc = float(cfg['dmc']) / 100.0
    tb_fruit = 4.0

    # 穗队列：[果数, 穗干重 g/m², 剩余积温]
    trusses = []
    truss_carry = 0.0
    dm_leaf, dm_stem = 0.02, 0.01
    ripe_dm = 0.0
    daily = []
    for day in range(1, days + 1):
        interval = max(4.0, interval20 * 20.0 / max(temp, 8.0))
        truss_carry += 1.0 / interval
        while truss_carry >= 1.0:
            trusses.append([fruits_per_truss, 0.0, tt_fruit])
            truss_carry -= 1.0
        pgr = pgr20 * _clamp((temp - 6.0) / 14.0, 0.1, 1.5)
        fruit_sink = sum(n for n, _, _ in trusses) * pgr
        veg_sink_eff = veg_sink * (0.3 + 0.7 * f_temp_bell(temp, 8, 20, 26, 36))
        total_sink = fruit_sink + veg_sink_eff
        prune = _clamp(0.004 * len(trusses), 0, 0.45)
        lai = min(lai_max, dm_leaf * 0.024 * (1 - prune))
        pgc = daily_pgc(rad, lai, k, amax_leaf, eff, temp, co2)
        rm = (ml * dm_leaf + ms * dm_stem + mf * sum(n for n, _, _ in trusses) * 0.03) \
            * (2.0 ** ((temp - 25.0) / 10.0))
        net_dm = max(0.0, pgc - rm) * DM_PER_CH2O * cf   # g DM/m²/d
        fruit_frac = fruit_sink / total_sink if total_sink > 0 else 0.0
        fruit_dm_gain = net_dm * fruit_frac
        veg_dm_gain = net_dm - fruit_dm_gain
        dm_leaf += veg_dm_gain * 0.6
        dm_stem += veg_dm_gain * 0.4
        # 果干重按「果数×单果潜在速率」加权分摊到各穗，按积温成熟
        tt_day = max(0.0, temp - tb_fruit)
        still, newly_ripe = [], 0.0
        wsum = sum(n * pgr for n, _, _ in trusses)
        for n_f, dm, tt_left in trusses:
            dm2 = dm + (fruit_dm_gain * (n_f * pgr / wsum) if wsum > 0 else 0.0)
            tt2 = tt_left - tt_day
            if tt2 <= 0:
                newly_ripe += dm2
            else:
                still.append([n_f, dm2, tt2])
        trusses = still
        ripe_dm += newly_ripe
        on_plant_fruit_dm = sum(dm for _, dm, _ in trusses)
        daily.append({
            'day': day, 'trusses': len(trusses),
            'growingFruits': round(sum(n for n, _, _ in trusses), 1),
            'LAI': round(lai, 3),
            'DMleaf': round(dm_leaf, 2), 'DMstem': round(dm_stem, 2),
            'DMfruit': round(on_plant_fruit_dm, 2), 'DMripe': round(ripe_dm, 2),
            'PGC': round(pgc, 2), 'RM': round(rm, 2),
            'fruitFraction': round(fruit_frac, 3),
        })
    last = daily[-1]
    dm_total = last['DMleaf'] + last['DMstem'] + last['DMfruit'] + last['DMripe']
    fresh_gm2 = last['DMripe'] / dmc if dmc > 0 else 0   # g 鲜果 / m²
    return {'daily': daily,
            'summary': {'trusses': last['trusses'], 'lai': last['LAI'],
                        'dm_total': round(dm_total, 2), 'fruit_dm_on_plant': last['DMfruit'],
                        'ripe_dm': last['DMripe'],
                        'hi': round(last['DMripe'] / dm_total, 3) if dm_total else 0,
                        'fruit_fresh_gm2': round(fresh_gm2, 1),
                        'yield_tha': round(fresh_gm2 / 100, 1)}}


# ---------------- AquaCrop（FAO 2009） ----------------

AQUACROP_REFS = [
    'Steduto, P., Hsiao, T.C., Raes, D., Fereres, E. (2009). AquaCrop—The FAO Crop Model to '
    'Simulate Yield Response to Water: I. Concepts and Underlying Principles. Agron. J. 101:426-437.',
    'Raes, D., Steduto, P., Hsiao, T.C., Fereres, E. (2009). AquaCrop—The FAO Crop Model to '
    'Simulate Yield Response to Water: II. Main Algorithms and Software Description. Agron. J. 101:438-447.',
    'FAO AquaCrop Reference Manual v7.3, Chapter 3（CC/CGC/CDC/WP*/HI0/Ks 方程与参数）',
    'Yersaw et al. (2024). Performance Evaluation of AquaCrop Model of Tomato under Stage-Wise '
    'Deficit Irrigation.（番茄校准 WP*=15 g/m²，CDC=9.2%/day）',
]

AQUACROP_PARAMS = [
    ('temp_mean', '日均温', 20.0, 5, 35, 0.5, '℃', ''),
    ('et0', '参考蒸散量 ET₀', 4.0, 1, 10, 0.1, 'mm/d', '典型温室 3~6 mm/d'),
    ('irrigation', '灌溉供水', 5.0, 0, 15, 0.5, 'mm/d', '0=完全雨养（模拟水分胁迫）'),
    ('soil_taw', '根区有效持水量 TAW', 100, 30, 200, 10, 'mm', '土壤可利用水总量'),
    ('co2', 'CO2 浓度', 400.0, 300, 1200, 50, 'ppm', '影响 WP*（饱和响应）'),
    ('days', '模拟天数', 120, 30, 365, 10, '天', ''),
    ('tbase', '基点温度 Tbase', 10.0, 5, 14, 0.5, '℃', 'FAO 默认番茄 Tbase≈10℃'),
    ('tupper', '上限温度 Tupper', 30.0, 25, 38, 0.5, '℃', ''),
    ('cc0', '初始冠层覆盖 CC₀', 0.005, 0.001, 0.05, 0.001, '-', '出苗时冠层覆盖比例（0.5%）'),
    ('ccx', '最大冠层覆盖 CCx', 0.85, 0.5, 0.98, 0.01, '-',
     '番茄典型 0.79~0.90（Cheng 2026 / IJABE 校准）'),
    ('cgc', '冠层生长系数 CGC', 0.12, 0.03, 0.20, 0.01, '/天',
     '番茄典型 0.07~0.15/天（AquaCrop-OSPy 校准）'),
    ('cdc', '冠层衰亡系数 CDC', 0.09, 0.03, 0.20, 0.01, '/天',
     '番茄校准 9.2%/day（Yersaw 2024）'),
    ('wp_star', '标准化水分生产率 WP*', 15.0, 8, 33, 0.5, 'g/m²',
     'FAO 默认番茄 15 g/m²（C3 范围 13~18，Yersaw 2024 校准）'),
    ('hi0', '参考收获指数 HI₀', 50.0, 30, 70, 1, '%', '番茄 FAO 默认 HI0 ≈ 50%'),
    ('days_to_flowering', '开花天数', 35, 15, 60, 1, '天', ''),
    ('days_to_senescence', '衰老起始天数', 100, 50, 200, 5, '天', ''),
    ('days_to_maturity', '成熟天数', 110, 60, 250, 5, '天', ''),
    ('kcb_max', '最大基础作物系数 Kcb', 1.0, 0.5, 1.3, 0.05, '-',
     'FAO 番茄 Kcb mid ≈ 1.0~1.15'),
    ('p_exp', '冠层扩展胁迫阈值 p', 0.14, 0.05, 0.4, 0.01, '-',
     '土壤消耗比超 p 时冠层扩展受阻（AquaCrop 番茄 p_exp≈0.14）'),
    ('p_sto', '气孔关闭胁迫阈值 p', 0.50, 0.2, 0.8, 0.01, '-',
     'AquaCrop 番茄 p_sto≈0.50'),
    ('p_sen', '衰老胁迫阈值 p', 0.55, 0.2, 0.85, 0.01, '-',
     'AquaCrop 番茄 p_sen≈0.55'),
]


def _ks_stress(dr, taw, p):
    """AquaCrop 水分胁迫系数 Ks：dr=根区消耗量，p=胁迫阈值比例。dr > p×TAW 时开始 <1。"""
    raw = p * taw
    if dr <= raw or taw <= 0:
        return 1.0
    ks = (taw - dr) / (taw - raw)
    return max(0.0, ks)


def run_aquacrop(cfg):
    """AquaCrop：日步长。CC→Tr→B(WP*·Tr/ET0)→HI→Y，含简化的根区水分平衡。

    忠实项：B = WP* × Σ(Tr/ET₀)（Steduto 2009 核心方程）；
    CC 两阶段发育（指数→补偿）与 CDC 衰亡；Ks 胁迫系数体系。
    改编项：根区水平衡简化为单层（无深层渗漏/毛管上升）；
    Kcb 不随生育期变化（取最大值）；HI 线性 buildup（原文有非线性调整）。
    """
    # 温度参数（temp_mean / tbase / tupper）在 AQUACROP_PARAMS 里仍然声明并校验，
    # 但本实现走日历天数模式，温度不参与光合与发育计算——见 AQUACROP_META['notes']。
    et0 = float(cfg['et0'])
    irrigation = float(cfg['irrigation'])
    taw = float(cfg['soil_taw'])
    co2 = float(cfg['co2'])
    days = int(cfg['days'])
    cc0 = float(cfg['cc0'])
    ccx = float(cfg['ccx'])
    cgc = float(cfg['cgc'])
    cdc = float(cfg['cdc'])
    wp_star = float(cfg['wp_star'])
    hi0 = float(cfg['hi0']) / 100.0
    d_flo = int(cfg['days_to_flowering'])
    d_sen = int(cfg['days_to_senescence'])
    d_mat = int(cfg['days_to_maturity'])
    kcb_max = float(cfg['kcb_max'])
    p_exp = float(cfg['p_exp'])
    p_sto = float(cfg['p_sto'])
    p_sen = float(cfg['p_sen'])

    fCO2 = f_co2_saturating(co2)
    wp_adj = wp_star * fCO2

    cc = cc0
    dr = 0.0            # 初始消耗=0（田间持水量，AquaCrop 默认口径）
    bio_cum = 0.0
    hi = 0.0
    daily = []
    for day in range(1, days + 1):
        # --- 水分平衡（简化单层：Dr += ET0 - irrigation；clamp 0~TAW） ---
        dr = _clamp(dr + et0 - irrigation, 0.0, taw)
        ks_sto = _ks_stress(dr, taw, p_sto)
        ks_exp = _ks_stress(dr, taw, p_exp)
        ks_sen = _ks_stress(dr, taw, p_sen)
        # --- 冠层覆盖发育 ---
        if day <= d_sen:
            # 生长阶段：两段式（指数→补偿），受 Ks_exp 胁迫
            if cc <= ccx / 2:
                cc = cc0 * math.exp(cgc * ks_exp * day)
            else:
                # 补偿生长：CC 趋向 CCx
                t0 = math.log(ccx / (2 * cc0)) / cgc   # 达到 CCx/2 的天数
                cc = ccx - (ccx - cc0) * math.exp(-cgc * ks_exp * (day - t0))
            cc = min(cc, ccx)
        else:
            # 衰亡阶段
            sen_d = day - d_sen
            cc = max(0.0, cc * (1.0 - cdc * ks_sen * sen_d / max(1, d_mat - d_sen)))
        # --- 蒸腾与生物量 ---
        kcb = kcb_max * _clamp(day / max(d_flo, 1), 0.3, 1.0)
        tr = ks_sto * kcb * (cc / ccx) * et0 if ccx > 0 else 0.0
        bio_gain = wp_adj * (tr / et0) if et0 > 0 else 0.0
        bio_cum += bio_gain
        # --- HI 与产量 ---
        if day >= d_flo:
            fill_frac = _clamp((day - d_flo) / max(1, d_mat - d_flo), 0.0, 1.0)
            hi = hi0 * fill_frac
        yield_dm = bio_cum * hi
        daily.append({
            'day': day, 'CC': round(cc * 100, 2),
            'Tr': round(tr, 3), 'Ks_sto': round(ks_sto, 3),
            'Dr': round(dr, 1),
            'Biomass': round(bio_cum, 2),
            'HI': round(hi * 100, 2),
            'Yield': round(yield_dm, 2),
            'PGC': 0, 'RM': 0,
        })
    last = daily[-1]
    fresh_gm2 = last['Yield'] / 0.055 if last['Yield'] > 0 else 0   # g 鲜果 / m²
    return {'daily': daily,
            'summary': {'cc_final': last['CC'], 'lai': round(last['CC'] * 0.035, 3),
                        'dm_total': last['Biomass'], 'yield_dm': last['Yield'],
                        'hi': round(last['HI'] / 100, 3),
                        'fruit_fresh_gm2': round(fresh_gm2, 1),
                        'yield_tha': round(fresh_gm2 / 100, 1)}}


AQUACROP_META = {
    'name': 'AquaCrop（FAO 2009）',
    'refs': AQUACROP_REFS,
    'params': AQUACROP_PARAMS,
    'notes': '结构按 Steduto/Raes 2009：B = WP* × Σ(Tr/ET₀)（标准化水分生产率核心方程）；'
             'CC 两段式发育（指数→补偿）+ CDC 衰亡；Ks 胁迫系数体系（扩展/气孔/衰老）；'
             '根区水平衡简化为单层、Kcb 不随生育期变化、HI 线性 buildup（改编已标注）。'
             ' irrig=0 可模拟完全雨养的产量损失。 温度在 AquaCrop 中驱动 GDD 发育速率，本实现用日历天数模式，温度不直接影响光合（改编口径——请调 ET₀/灌溉 探索水分胁迫）。',
}


def _cfg_from(raw, params):
    out = {}
    for key, _label, default, lo, hi, _step, _unit, _desc in params:
        v = raw.get(key, default)
        try:
            v = float(v)
        except (TypeError, ValueError):
            raise HTTPException(400, '参数 %s 必须是数字' % key)
        if not math.isfinite(v) or v < lo or v > hi:
            raise HTTPException(400, '参数 %s 超出范围 [%s, %s]' % (key, lo, hi))
        out[key] = v
    out['days'] = int(_clamp(out['days'], 10, 365))
    return out


@router.get('/model_playground/meta')
def model_meta(user: dict = Depends(get_current_user)):
    return {
        'aquacrop': AQUACROP_META,
        'tomgro': {'name': 'TOMGRO（简化五状态版）',
                   'refs': TOMGRO_REFS, 'params': TOMGRO_PARAMS,
                   'notes': '结构按 Jones et al. 1999 简化版（dN/dt=Nm·f(T)，5 状态变量）；'
                            '光合部分原文为叶级 C3 响应，此处采用同族 SUCROS 型冠层负指数'
                            '光响应（改编已标注）；分配系数随发育阶段 DS 线性移转，'
                            '锚定收获指数 ~0.7。'},
        'tomsim': {'name': 'TOMSIM（Heuvelink）',
                   'refs': TOMSIM_REFS, 'params': TOMSIM_PARAMS,
                   'notes': '结构按 Heuvelink 1995/1999：Pgc（冠层同化）−Rm（Q10=2 维持呼吸）'
                            '→×0.71→按库强分配（营养库强常数、果实库强=Σ果数×单果潜在'
                            '生长速率 f(T)）；忽略根（原文口径）；LAI/摘叶为改编项。'},
    }


@router.post('/model_playground/run')
def model_run(body: dict, user: dict = Depends(get_current_user)):
    model = str(body.get('model') or '')
    raw = body.get('params') or {}
    if not isinstance(raw, dict):
        raise HTTPException(400, 'params 必须是对象')
    if model == 'tomgro':
        cfg = _cfg_from(raw, TOMGRO_PARAMS)
        return run_tomgro(cfg)
    if model == 'tomsim':
        cfg = _cfg_from(raw, TOMSIM_PARAMS)
        return run_tomsim(cfg)
    if model == 'aquacrop':
        cfg = _cfg_from(raw, AQUACROP_PARAMS)
        return run_aquacrop(cfg)
    raise HTTPException(400, 'model 只能是 tomgro 或 tomsim')
