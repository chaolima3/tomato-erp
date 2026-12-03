# -*- coding: utf-8 -*-
"""番茄育种工作台：种质基因型管理 + 杂交设计 + 世代遗传推演。

## 推演口径（写死在代码里，避免和前端算法漂移）

- 基因型统一用 `AA / Aa / aa` 表示「显性纯合 / 杂合 / 隐性纯合」。
- **配子**：AA→全 A；Aa→1/2 A + 1/2 a；aa→全 a。
- **F1 = P1 × P2**；**F2~F6 为自交累进**。
- **BC1~BC3 = F1 × 轮回亲本**（`recurrent` 指定 p1/p2，默认 p1）。
  轮回亲本基因组理论回复率 `1-(1/2)^n`（BC1 75%、BC2 87.5%、BC3 93.75%）。
- **表型判定**：按性状库 `rules` 顺序取第一条命中；'D' = 至少一个显性等位、
  'h' = 杂合、'r' = 隐性纯合。亲本是杂合时 F1 会分离，这里如实返回分布。

## 三个概率口径分开返回，不合成一个数糊弄人

- `target_prob_qual`：目标**定性性状**表型的联合概率。位点默认独立相乘；
  给了 `phase` + `r` 时按两基因连锁公式替换（耦合 `0.5+(1-r)²/4`、
  互斥 `0.5+r²/4`）。
- `target_prob_quant`：目标**数量性状**的联合达标率。数量性状无法从两个亲本值
  推出后代分布，必须由用户显式给 `f2_rate`（本场历史分离数据），工具不猜。
- `target_prob`：两者相乘。

## 需株数分四档

- `phenotype_plants_95`：出现 ≥1 株**目标表型**所需株数（精确二项）。
- `stable_plants_95` / `stable_plants_k`：出现 ≥1 / ≥k 株**目标位点纯合**所需株数。
- `field_sowing`：按 发芽率 × 定植成活率 × 鉴定可靠度 折算的实际播种量。
  只按表型株数播种会选到大量杂合株，白种一代。

## 选择指数

`I = Σ w_i·z_i / Σ w_i`，`z` 用固定标尺 `(x-μ)/SD`，
`μ=(lo+hi)/2`、`SD=(hi-lo)/4`（区间≈±2SD）。方向 high 取 +z、low 取 −z、
target 取 −|x-target|/SD。**分母固定**为目标性状集，缺测项记 0 并标 `missing`——
所以「少录几项」不会让分数变高。
"""
import datetime
import hashlib
import json
import math
import uuid
from sqlite3 import IntegrityError

from fastapi import APIRouter, Depends, HTTPException, Request

from . import db
from .breeding_traits import QUANT_TRAITS, TRAIT_MAP, TRAITS
from .deps import get_farm_ctx, require_owner, require_writer

router = APIRouter(prefix='/api')

GENO = ('AA', 'Aa', 'aa')
GENERATIONS_F = ('F1', 'F2', 'F3', 'F4', 'F5', 'F6')
GENERATIONS_BC = ('BC1', 'BC2', 'BC3')
GENERATIONS = GENERATIONS_F + GENERATIONS_BC
LINE_ROLES = ('亲本', '育种中间材料', '商品品种', '野生/近缘种',
              '不育系', '保持系', '恢复系', '近等基因系')
QUANT_MAP = {t['key']: t for t in QUANT_TRAITS}
LOCUS_CHR = {loc['symbol']: loc.get('chr') for t in TRAITS if t['kind'] == 'qualitative'
             for loc in t['loci']}
LOCUS_TRAIT = {loc['symbol']: t['key'] for t in TRAITS if t['kind'] == 'qualitative'
               for loc in t['loci']}

DEFAULT_GERM = 0.90        # 发芽率
DEFAULT_ESTABLISH = 0.95   # 定植成活率
DEFAULT_ASSAY = 0.90       # 表型判读 / 分子检测可靠度
DEFAULT_K = 5              # 希望留存的稳定株数


# ---------------------------------------------------------------- 基础遗传运算

def _gametes(g):
    if g == 'AA':
        return {'A': 1.0}
    if g == 'aa':
        return {'a': 1.0}
    return {'A': 0.5, 'a': 0.5}


def _join(a1, a2):
    if a1 == 'A' and a2 == 'A':
        return 'AA'
    if a1 == 'a' and a2 == 'a':
        return 'aa'
    return 'Aa'


def cross_one(g1, g2):
    """单基因座杂交 → {基因型: 概率}"""
    out = {}
    for a1, p1 in _gametes(g1).items():
        for a2, p2 in _gametes(g2).items():
            k = _join(a1, a2)
            out[k] = out.get(k, 0.0) + p1 * p2
    return out


def self_one(g):
    """单基因座自交 → {基因型: 概率}"""
    if g == 'AA':
        return {'AA': 1.0}
    if g == 'aa':
        return {'aa': 1.0}
    return {'AA': 0.25, 'Aa': 0.5, 'aa': 0.25}


def cross_dist(d1, d2):
    """两个分布杂交（逐位点独立）"""
    out = {}
    for g1, p1 in d1.items():
        for g2, p2 in d2.items():
            for k, p in cross_one(g1, g2).items():
                out[k] = out.get(k, 0.0) + p1 * p2 * p
    return {k: round(v, 6) for k, v in out.items() if v > 1e-9}


def self_dist(d):
    out = {}
    for g, p in d.items():
        for k, pp in self_one(g).items():
            out[k] = out.get(k, 0.0) + p * pp
    return {k: round(v, 6) for k, v in out.items() if v > 1e-9}


def _locus_state(geno):
    """基因型 → 'D' / 'h' / 'r'"""
    return {'AA': 'D', 'Aa': 'h', 'aa': 'r'}[geno]


def _rule_match(rules, geno_by_locus):
    for rule in rules:
        ok = True
        for sym, cond in rule['when'].items():
            g = geno_by_locus.get(sym)
            if g is None:
                ok = False
                break
            st = _locus_state(g)
            if cond == 'D' and st not in ('D', 'h'):
                ok = False
            elif cond == 'h' and st != 'h':
                ok = False
            elif cond == 'r' and st != 'r':
                ok = False
            if not ok:
                break
        if ok:
            return rule['phenotype']
    return None


def trait_phenotype_dist(trait, locus_dists):
    """某性状在当前世代分布下的表型分布 {表型: 概率}

    各 locus 的基因型分布做笛卡尔积（3^k，k 最多为 2），逐组合套 rules 判定表型，
    再按表型合并概率。
    """
    combos = [({}, 1.0)]
    for locus in trait['loci']:
        sym = locus['symbol']
        d = locus_dists.get(sym)
        if not d:
            return {}
        combos = [(dict(c, **{sym: g}), p * q) for c, p in combos for g, q in d.items()]
    out = {}
    unknown = 0.0
    for c, p in combos:
        ph = _rule_match(trait['rules'], c)
        if ph is None:
            unknown += p
        else:
            out[ph] = out.get(ph, 0.0) + p
    if unknown > 1e-9:
        out['未定义表型'] = out.get('未定义表型', 0.0) + unknown
    return {k: round(v, 6) for k, v in sorted(out.items(), key=lambda x: -x[1]) if v > 1e-9}


# ---------------------------------------------------------------- 校验

def _norm_genotype(raw, trait_key):
    """把客户端传来的基因型规范成 {locus_symbol: 'AA'|'Aa'|'aa'}"""
    trait = TRAIT_MAP.get(trait_key)
    if not trait:
        raise HTTPException(400, '未知性状：%s' % trait_key)
    if not isinstance(raw, dict):
        raise HTTPException(400, '性状「%s」的基因型必须是对象' % trait['name'])
    valid = {loc['symbol'] for loc in trait['loci']}
    out = {}
    for sym, g in raw.items():
        if sym not in valid:
            raise HTTPException(400, '性状「%s」没有位点 %s' % (trait['name'], sym))
        if g not in GENO:
            raise HTTPException(400, '位点 %s 的基因型只能是 AA / Aa / aa' % sym)
        out[sym] = g
    return out


def _norm_quant(raw):
    """数量性状：按性状声明的 range 校验量级。

    以前只挡 0~1e6，2500 g 的单果重、24 Brix、90000 kg/亩都能静默进库，
    然后把选择指数顶到满分。数量级错的观测比没数据更危险。
    """
    if not isinstance(raw, dict):
        raise HTTPException(400, '数量性状必须是对象')
    out = {}
    for k, v in raw.items():
        t = QUANT_MAP.get(k)
        if not t:
            raise HTTPException(400, '未知数量性状：%s' % k)
        if v is None or v == '':
            continue
        try:
            f = float(v)
        except (TypeError, ValueError):
            raise HTTPException(400, '%s 必须是数字' % t['name'])
        if not math.isfinite(f) or f < 0:
            raise HTTPException(400, '%s 数值不合理' % t['name'])
        lo, hi = t['range']
        if f < lo or f > hi:
            raise HTTPException(
                400, '%s = %s 超出合理范围 %s~%s%s；若是新品种或极端值，请先确认单位'
                     '（单果重应为 g、亩产应为 kg/亩、Brix 为 °Bx）'
                % (t['name'], f, lo, hi, t['unit']))
        out[k] = round(f, 3)
    return out


def _line_genotype(line):
    try:
        g = json.loads(line['genotype'] or '{}')
    except ValueError:
        g = {}
    return g if isinstance(g, dict) else {}


def _line_quant(line):
    try:
        q = json.loads(line['quant'] or '{}')
    except ValueError:
        q = {}
    return q if isinstance(q, dict) else {}


# ---------------------------------------------------------------- 世代推进

def _locus_dists(parents, gen, recurrent='p1'):
    """给定位点 → {symbol: {基因型: 概率}}

    F1：P1×P2；Fn：自交累进；BCn：F1 与轮回亲本连续回交 n 次。
    以前 BC1/BC2 的分支是死代码（世代枚举里没有却在这里列出）。
    """
    g1, g2 = parents
    rec = g2 if recurrent == 'p2' else g1
    n_self = {'F1': 0, 'F2': 1, 'F3': 2, 'F4': 3, 'F5': 4, 'F6': 5}.get(gen, 0)
    n_bc = {'BC1': 1, 'BC2': 2, 'BC3': 3}.get(gen, 0)
    dists = {}
    symbols = set()
    for g in (g1, g2):
        for loci in g.values():
            symbols |= set(loci.keys())
    for sym in sorted(symbols):
        d1 = next((loci[sym] for loci in g1.values() if sym in loci), None)
        d2 = next((loci[sym] for loci in g2.values() if sym in loci), None)
        if d1 is None or d2 is None:
            continue
        d = cross_dist({d1: 1.0}, {d2: 1.0})
        for _ in range(n_self):
            d = self_dist(d)
        if n_bc:
            rd = next((loci[sym] for loci in rec.values() if sym in loci), None)
            if rd is None:
                continue
            for _ in range(n_bc):
                d = cross_dist(d, {rd: 1.0})
        dists[sym] = d
    return dists


def _missing_loci(parents):
    """哪些位点在任一亲本里没填 → 不参与推演"""
    g1, g2 = parents
    missing = []
    for t in TRAITS:
        if t['kind'] != 'qualitative':
            continue
        for locus in t['loci']:
            sym = locus['symbol']
            has1 = any(sym in loci for loci in g1.values())
            has2 = any(sym in loci for loci in g2.values())
            if not (has1 and has2):
                missing.append({'trait': t['name'], 'trait_key': t['key'], 'locus': sym,
                                'side': ('both' if not (has1 or has2)
                                         else ('p1' if not has1 else 'p2'))})
    return missing


def _partial_traits(parents):
    """多 locus 性状只填了一部分 → 整性状无法判定表型。

    以前这种情况会让整性状从结果里静默消失，用户只看到笼统的「N 个位点未填写」。
    """
    g1, g2 = parents
    out = []
    for t in TRAITS:
        if t['kind'] != 'qualitative' or len(t['loci']) < 2:
            continue
        syms = [loc['symbol'] for loc in t['loci']]
        filled = [s for s in syms
                  if any(s in loci for loci in g1.values())
                  and any(s in loci for loci in g2.values())]
        if filled and len(filled) < len(syms):
            out.append({'trait': t['name'], 'trait_key': t['key'],
                        'filled': filled,
                        'missing': [s for s in syms if s not in filled]})
    return out


def _homozygous(g):
    return all(v in ('AA', 'aa') for loci in g.values() for v in loci.values())


# ---------------------------------------------------------------- 连锁

def _linkage_report(parents, target_locus_syms, linkage_input):
    """按**亲本全部已填位点**做连锁体检（不只看目标性状）。

    以前只查目标性状：Sw-5 填了但没设为目标时警告直接消失，
    可最终品种里两个抗性都在。
    """
    filled = set()
    for g in parents:
        for loci in g.values():
            filled |= {s for s in loci if LOCUS_CHR.get(s)}
    by_chr = {}
    for sym in filled:
        by_chr.setdefault(LOCUS_CHR[sym], set()).add(sym)

    cfg = {}
    for item in (linkage_input or []):
        if not isinstance(item, dict):
            raise HTTPException(400, 'linkage 每项必须是对象')
        loci = item.get('loci')
        if not isinstance(loci, list) or len(loci) != 2:
            raise HTTPException(400, 'linkage 每项需给两个位点，如 {"loci":["Tm-2","Sw-5"]}')
        a, b = str(loci[0]), str(loci[1])
        if a not in LOCUS_CHR or b not in LOCUS_CHR:
            raise HTTPException(400, 'linkage 里的位点不存在：%s / %s' % (a, b))
        if LOCUS_CHR[a] != LOCUS_CHR[b]:
            raise HTTPException(400, '位点 %s 与 %s 不在同一染色体，无需连锁参数' % (a, b))
        phase = item.get('phase') or 'unknown'
        if phase not in ('coupling', 'repulsion', 'unknown'):
            raise HTTPException(400, 'phase 只能是 coupling / repulsion / unknown')
        try:
            r = float(item.get('r'))
        except (TypeError, ValueError):
            raise HTTPException(400, 'linkage 的 r（重组率）必须是 0~0.5 的数字')
        if not (0 <= r <= 0.5):
            raise HTTPException(400, '重组率 r 必须在 0~0.5 之间')
        cfg[frozenset((a, b))] = {'phase': phase, 'r': r}

    warnings, pairs = [], []
    for chrom, syms in sorted(by_chr.items()):
        if len(syms) < 2:
            continue
        syms = sorted(syms)
        in_target = sorted(set(syms) & target_locus_syms)
        pair_cfg = None
        for key, v in cfg.items():
            if key <= set(syms):
                pair_cfg = v
                break
        if pair_cfg and pair_cfg['phase'] != 'unknown':
            pairs.append({'chrom': chrom, 'loci': syms, 'in_target': in_target,
                          'phase': pair_cfg['phase'], 'r': pair_cfg['r']})
            warnings.append(
                '位点 %s 同在第 %s 号染色体，已按%s相型、重组率 r=%.2f 校正目标概率'
                % ('、'.join(in_target or syms), chrom,
                   '耦合' if pair_cfg['phase'] == 'coupling' else '互斥', pair_cfg['r']))
        else:
            pairs.append({'chrom': chrom, 'loci': syms, 'in_target': in_target,
                          'phase': 'unknown', 'r': None})
            if len(in_target) > 1:
                warnings.append(
                    '目标位点 %s 同在第 %s 号染色体，但没给相型与重组率：模型按独立分配算。'
                    '耦合相下会低估（保守、白种地），互斥相下会高估（危险，追不出来的重组体）。'
                    '请补 linkage 的 phase 与 r。'
                    % ('、'.join(in_target), chrom))
            elif in_target:
                warnings.append(
                    '亲本在 %s 号染色体上还有 %s 未参与推演；若以后纳入目标，'
                    '它们与 %s 连锁，需要相型校正。'
                    % (chrom, '、'.join(sorted(set(syms) - set(in_target))),
                       '、'.join(in_target)))
    return warnings, pairs


def _linkage_adjust(pairs, target_rows):
    """两个**单基因**目标位点同处一对连锁位点时，用两基因公式替换独立相乘。

    耦合相 F2 双显 = 0.5+(1-r)²/4；互斥相 F2 双显 = 0.5+r²/4
    """
    out = []
    for p in pairs:
        if p['phase'] == 'unknown' or p['r'] is None or len(p['in_target']) != 2:
            continue
        a, b = p['in_target']
        ra = next((t for t in target_rows if t['kind'] == 'qualitative'
                   and a in [loc['symbol'] for loc in TRAIT_MAP[t['key']]['loci']]), None)
        rb = next((t for t in target_rows if t['kind'] == 'qualitative'
                   and b in [loc['symbol'] for loc in TRAIT_MAP[t['key']]['loci']]), None)
        if not ra or not rb or ra is rb:
            continue
        if len(TRAIT_MAP[ra['key']]['loci']) != 1 or len(TRAIT_MAP[rb['key']]['loci']) != 1:
            continue          # 多基因性状的连锁不能这么简化
        r = p['r']
        joint = (0.5 + (1 - r) ** 2 / 4) if p['phase'] == 'coupling' else (0.5 + r ** 2 / 4)
        out.append({'loci': [a, b], 'phase': p['phase'], 'r': r,
                    'keys': [ra['key'], rb['key']], 'joint': round(joint, 6),
                    'independent': round(ra['prob'] * rb['prob'], 6)})
    return out


# ---------------------------------------------------------------- 株数

def _tail_sum(n, k, p, q):
    """右尾 P(X >= k)（要求 k-0.5 >= n*p，项从 i=k 起单调递减）。

    lgamma 起步（避免 math.comb 大整数转 float 溢出）+ 比值递推，
    项衰减到相对总和可忽略（1e-17）即停——p 很小时仅几次迭代。
    """
    log_t = (math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)
             + k * math.log(p) + (n - k) * math.log(q))
    if log_t < -745:
        return 0.0
    t = math.exp(log_t)
    total = t
    i = k
    while i < n:
        t *= (n - i) / (i + 1) * (p / q)
        if t <= 0.0 or t < total * 1e-17:
            break
        total += t
        i += 1
    return total


def _binom_ge(n, k, p):
    """P(X >= k)，X ~ B(n, p)。

    旧实现用 math.comb 大整数逐项累加：n 超过 ~1030 时 comb(n, n/2) 转 float
    直接 OverflowError（未捕获 → 500），任何登录用户可用 p∈[0.001,0.2]、k=200
    稳定触发（审计 2026-11-30 M1）。

    新实现全程无大整数、任意 n/p 组合数值稳定：
    - k 在分布右半（k-0.5 >= n*p）：直接右尾递推；
    - k 在左半：翻转成 B(n, q) 的右尾 P(X>=n-k+1)，返回 1 - 左尾
      （两侧都用单调递减的尾项递推，小样本也精确，误差与浮点同阶）。
    """
    if k <= 0:
        return 1.0
    if p <= 0:
        return 0.0
    if p >= 1:
        return 1.0 if n >= k else 0.0
    if k > n:
        return 0.0
    q = 1.0 - p
    if k - 0.5 >= n * p:
        return min(1.0, _tail_sum(n, k, p, q))
    # 左半：P(X>=k) = 1 - P(X<=k-1)；P(X<=k-1) = B(n, q) 的 P(X >= n-k+1)
    left = _tail_sum(n, n - k + 1, q, p)
    return min(1.0, max(0.0, 1.0 - left))


def plants_for_k(p, k=1, confidence=0.95, cap=2000000):
    """至少 k 株成功所需株数（精确二项）。

    以前用 ln(0.05)/ln(1-p) 的单株近似，只解「至少 1 株表型」，
    而育种要的是「至少 1 株纯合」甚至「留 k 株」，两者能差 3~140 倍。
    """
    if p is None or p <= 0:
        return None
    if p >= 1:
        return k
    n = k
    while n <= cap:
        if _binom_ge(n, k, p) >= confidence:
            return n
        n = int(n * 1.12) + 1
    return cap


# ---------------------------------------------------------------- 数量性状

def _norm_weights(weights):
    """选择指数权重：必须是对象，值为有限数字且 0~100。

    NaN/Infinity 之前能一路透传进响应（序列化 500）或被 save_goal 持久化
    （审计 2026-11-30 L4）。predict / rerun / save_goal 三个入口统一收口。
    """
    if not isinstance(weights, dict):
        raise HTTPException(400, 'weights 必须是对象')
    out = {}
    for k, v in weights.items():
        if v is None or v == '':
            continue
        try:
            f = float(v)
        except (TypeError, ValueError):
            raise HTTPException(400, '权重 %s 必须是数字' % k)
        if not math.isfinite(f) or f < 0 or f > 100:
            raise HTTPException(400, '权重 %s 必须在 0~100 之间' % k)
        out[k] = f
    return out


def _dump_json_strict(obj, label):
    """自由 JSON 字段入库前试序列化（需求 2026-12-01 M1）：
    NaN/Infinity 以字面量落库后，读接口序列化会 500（列表永久挂死），提前转 400。"""
    try:
        return json.dumps(obj, ensure_ascii=False, allow_nan=False)
    except (TypeError, ValueError):
        raise HTTPException(400, '%s 含非法数值（NaN/Infinity）' % label)


def _sanitize_weights(w):
    """存量脏数据读取兜底（需求 2026-12-01 M3）：weights 0~100 校验上线前的
    旧记录可能含 NaN/Infinity/超限值，读取时归一化，不回写库。"""
    out = {}
    for k, v in (w or {}).items():
        try:
            f = float(v)
        except (TypeError, ValueError):
            out[k] = 1.0
            continue
        if not math.isfinite(f) or f < 0:
            out[k] = 1.0
        elif f > 100:
            out[k] = 100.0
        else:
            out[k] = f
    return out


def _quant_report(p1, p2, weights):
    rows = []
    for t in QUANT_TRAITS:
        k = t['key']
        a, b = p1.get(k), p2.get(k)
        mid = round((a + b) / 2, 3) if (a is not None and b is not None) else None
        lo, hi = t['range']
        mu = (lo + hi) / 2
        sd = (hi - lo) / 4 or 1

        transgressive = None
        if a is not None and b is not None:
            span = (hi - lo) or 1
            if abs(a - b) < 0.15 * span:
                transgressive = '双亲接近，F2 超亲潜力小'
            else:
                transgressive = ('双亲差距较大，F2 可能出现超亲个体；能否选出取决于遗传力'
                                 '与群体规模，本工具不做量化预测')

        z = None
        if mid is not None:
            if t['best'] == 'high':
                z = (mid - mu) / sd
            elif t['best'] == 'low':
                z = -(mid - mu) / sd
            else:
                z = -abs(mid - (t.get('target') or mu)) / sd
            z = round(max(-3.0, min(3.0, z)), 3)

        rows.append({'key': k, 'name': t['name'], 'unit': t['unit'],
                     'p1': a, 'p2': b, 'mid_parent': mid,
                     'best': t['best'], 'target': t.get('target'),
                     'range': t['range'], 'z': z,
                     'z_scale': {'mu': round(mu, 3), 'sd': round(sd, 3)},
                     'weight': round(float(weights.get(k, 1.0)), 3),
                     'missing': mid is None,
                     'transgressive': transgressive, 'note': t['note']})

    # 分母固定为目标性状集，缺测记 0 —— 少录几项不会让分数变高
    basis = [k for k in weights if k in QUANT_MAP] or [t['key'] for t in QUANT_TRAITS]
    total_w = sum(float(weights.get(k, 1.0)) for k in basis)
    row_map = {r['key']: r for r in rows}
    score = 0.0
    if total_w > 0:
        for k in basis:
            r = row_map.get(k)
            if not r or r['z'] is None:
                continue
            score += r['z'] * float(weights.get(k, 1.0))
        score = round(score / total_w, 3)
    return rows, score, {'basis': basis, 'total_weight': round(total_w, 3)}


# ---------------------------------------------------------------- 推演主流程

def predict(body):
    """杂交推演主入口（纯计算，不写库；保存由调用方另行处理）"""
    gen = body.get('generation') or 'F2'
    if gen not in GENERATIONS:
        raise HTTPException(400, '世代只能是：%s' % '、'.join(GENERATIONS))
    recurrent = body.get('recurrent') or 'p1'
    if recurrent not in ('p1', 'p2'):
        raise HTTPException(400, 'recurrent 只能是 p1 或 p2')

    p1_in = body.get('p1') or {}
    p2_in = body.get('p2') or {}
    genotype1 = {k: _norm_genotype(v, k) for k, v in (p1_in.get('genotype') or {}).items()}
    genotype2 = {k: _norm_genotype(v, k) for k, v in (p2_in.get('genotype') or {}).items()}
    quant1 = _norm_quant(p1_in.get('quant') or {})
    quant2 = _norm_quant(p2_in.get('quant') or {})
    targets = body.get('targets') or {}
    if not isinstance(targets, dict):
        raise HTTPException(400, 'targets 必须是对象')

    parents = (genotype1, genotype2)
    locus_dists = _locus_dists(parents, gen, recurrent)
    missing = _missing_loci(parents)
    partial = _partial_traits(parents)

    # ---------- 全性状表型分布 ----------
    trait_rows = []
    for t in TRAITS:
        if t['kind'] != 'qualitative':
            continue
        dist = trait_phenotype_dist(t, locus_dists)
        if not dist:
            continue
        trait_rows.append({
            'key': t['key'], 'name': t['name'], 'category': t['category'],
            'favorable': t.get('favorable') or [],
            'all_phenotypes': [r['phenotype'] for r in t['rules']],
            'phenotypes': [{'name': k, 'prob': v} for k, v in dist.items()],
            'loci': [{'symbol': loc['symbol'], 'dom': loc['dom'], 'rec': loc['rec'],
                      'gene': loc.get('gene'), 'chr': loc.get('chr'),
                      'note': loc.get('note'),
                      'p1': next((loci[loc['symbol']] for loci in genotype1.values()
                                  if loc['symbol'] in loci), None),
                      'p2': next((loci[loc['symbol']] for loci in genotype2.values()
                                  if loc['symbol'] in loci), None),
                      'dist': locus_dists.get(loc['symbol'], {})}
                     for loc in t['loci']],
        })
    row_map = {r['key']: r for r in trait_rows}

    # ---------- 目标拆分 ----------
    qual_targets, quant_targets = [], []
    for tk, wanted in targets.items():
        if tk in QUANT_MAP:
            quant_targets.append((tk, wanted))
        elif tk in TRAIT_MAP and TRAIT_MAP[tk]['kind'] == 'qualitative':
            qual_targets.append((tk, wanted))
        else:
            raise HTTPException(
                400, '未知目标性状：%s（可选：%s）'
                % (tk, '、'.join([t['key'] for t in TRAITS if t['kind'] == 'qualitative']
                                 + list(QUANT_MAP))))

    # ---------- 定性目标 ----------
    target_rows = []
    joint_qual = 1.0
    stable_prob = 1.0
    target_locus_syms = set()
    for tk, wanted in qual_targets:
        row = row_map.get(tk)
        if not row:
            raise HTTPException(
                400, '目标性状「%s」无法推演：亲本缺少它的位点基因型（%s），请先录入或补齐。'
                % (TRAIT_MAP[tk]['name'],
                   '、'.join(loc['symbol'] for loc in TRAIT_MAP[tk]['loci'])))
        if isinstance(wanted, str):
            names = [wanted]
        elif isinstance(wanted, list):
            names = [str(x) for x in wanted]
        else:
            raise HTTPException(400, '目标表型格式应为字符串或数组')
        available = [p['name'] for p in row['phenotypes']]
        bad = [n for n in names if n not in available]
        if bad:
            # 表型名打错不能被包装成「遗传上不可能」，必须明确报错并给可选值
            raise HTTPException(
                400, '目标表型「%s」在「%s」的当前分离结果里不存在。可选表型：%s'
                % ('、'.join(bad), row['name'], ' / '.join(available) or '（无）'))
        prob = sum(p['prob'] for p in row['phenotypes'] if p['name'] in names)
        joint_qual *= prob

        trait = TRAIT_MAP[tk]
        rule = next((r for r in trait['rules'] if r['phenotype'] in names), None)
        stab = 1.0
        needs = []
        if rule:
            for sym, cond in rule['when'].items():
                d = locus_dists.get(sym) or {}
                if cond == 'D':
                    stab *= d.get('AA', 0.0)
                    needs.append('%s 需 AA' % sym)
                elif cond == 'h':
                    stab = 0.0
                    needs.append('%s 需 Aa（杂合表型无法固定为稳定系）' % sym)
                else:
                    stab *= d.get('aa', 0.0)
                    needs.append('%s 需 aa' % sym)
        stable_prob *= stab
        for loc in trait['loci']:
            target_locus_syms.add(loc['symbol'])

        target_rows.append({'key': tk, 'name': row['name'], 'kind': 'qualitative',
                            'want': names, 'prob': round(prob, 6),
                            'stable_prob': round(stab, 6), 'stable_needs': needs,
                            'available': available})

    # ---------- 连锁 ----------
    linkage_warn, linkage_pairs = _linkage_report(
        parents, target_locus_syms, body.get('linkage') or [])
    for item in _linkage_adjust(linkage_pairs, target_rows):
        ka, kb = item['keys']
        ra = next(t for t in target_rows if t['key'] == ka)
        rb = next(t for t in target_rows if t['key'] == kb)
        if ra['prob'] * rb['prob'] > 0:
            joint_qual = joint_qual / (ra['prob'] * rb['prob']) * item['joint']
            ra['prob'] = rb['prob'] = item['joint']
            ra['linkage_corrected'] = rb['linkage_corrected'] = item

    # ---------- 数量目标 ----------
    joint_quant = 1.0
    has_quant_target = False
    for tk, spec in quant_targets:
        t = QUANT_MAP[tk]
        if not isinstance(spec, dict):
            raise HTTPException(
                400, '数量性状「%s」必须给 {f2_rate: 0~1}（F2 达标比例）。'
                    '工具无法从两个亲本值推出后代分布，不做猜测。' % t['name'])
        rate = spec.get('f2_rate')
        if rate is None:
            raise HTTPException(
                400, '数量性状「%s」缺少 f2_rate（F2 达标比例，0~1）。'
                    '请用本场历史分离数据填写，不要套用别人的经验值。' % t['name'])
        try:
            rate = float(rate)
        except (TypeError, ValueError):
            raise HTTPException(400, '%s 的 f2_rate 必须是 0~1 的数字' % t['name'])
        if not (0 <= rate <= 1):
            raise HTTPException(400, '%s 的 f2_rate 必须在 0~1 之间' % t['name'])
        joint_quant *= rate
        stable_prob *= rate
        has_quant_target = True
        target_rows.append({'key': tk, 'name': t['name'], 'kind': 'quantitative',
                            'want': {'min': spec.get('min'), 'max': spec.get('max')},
                            'prob': round(rate, 6), 'stable_prob': round(rate, 6),
                            'stable_needs': ['数量性状需后代测定，按你给的 F2 达标率计入'],
                            'available': []})

    # round 到 12 位：8 位会把 1e-9 级的概率归零，target_prob 显示为 0 造成语义失真
    joint_qual = round(joint_qual, 12)
    joint_quant = round(joint_quant, 12)
    joint = round(joint_qual * joint_quant, 12) if target_rows else None
    stable_prob = round(stable_prob, 12) if target_rows else None

    # ---------- 株数口径 ----------
    try:
        k = int(body.get('keep_plants') or DEFAULT_K)
    except (TypeError, ValueError):
        raise HTTPException(400, 'keep_plants 必须是正整数')
    if not (1 <= k <= 200):
        raise HTTPException(400, 'keep_plants 需在 1~200 之间')
    try:
        germ = float(body.get('germination') or DEFAULT_GERM)
        estab = float(body.get('establishment') or DEFAULT_ESTABLISH)
        assay = float(body.get('assay_reliability') or DEFAULT_ASSAY)
    except (TypeError, ValueError):
        raise HTTPException(400, '发芽率/成活率/鉴定可靠度必须是数字')
    for label, v in (('发芽率', germ), ('定植成活率', estab), ('鉴定可靠度', assay)):
        if not (0 < v <= 1):
            raise HTTPException(400, '%s 必须在 0~1 之间' % label)
    surv = germ * estab * assay

    counts = None
    if joint is not None:
        n_stablek = plants_for_k(stable_prob, k)
        note = ('稳定株数只统计目标位点纯合（数量性状按你给的 F2 达标率计入）；'
                '还需后代测定确认纯合。只按表型株数播种会选到大量杂合株。')
        if joint >= 1:
            note = ('目标在本代 100% 满足，不需要按概率定量；'
                    '但纯合度仍要后代测验或标记确认。')
        counts = {
            'phenotype_plants_95': plants_for_k(joint, 1),
            'stable_plants_95': plants_for_k(stable_prob, 1),
            'stable_plants_k': n_stablek,
            'keep_plants': k,
            'survival': round(surv, 4),
            'field_sowing': int(math.ceil(n_stablek / surv)) if n_stablek else None,
            'note': note,
        }

    quant_rows, index, index_meta = _quant_report(quant1, quant2, _norm_weights(body.get('weights') or {}))

    # ---------- 警告分级（只提示真正需要的）----------
    warnings = list(linkage_warn)
    if not (_homozygous(genotype1) and _homozygous(genotype2)):
        warnings.append('至少一个亲本在部分位点上是杂合（Aa），F1 本身就会分离。'
                        '自交育种要求亲本纯合；若只是导入单个基因，改用 BC1~BC3 回交更省事。')
    if partial:
        warnings.append('这些性状只填了部分位点，整性状未参与推演：%s。补齐后再设为目标。'
                        % '；'.join('%s（缺 %s）' % (p['trait'], '、'.join(p['missing']))
                                   for p in partial))
    target_locus_missing = sorted(
        {m['locus'] for m in missing
         if LOCUS_TRAIT.get(m['locus']) in [tk for tk, _ in qual_targets]})
    if target_locus_missing:
        warnings.append('目标性状有这些位点没填：%s' % '、'.join(target_locus_missing))
    if target_rows:
        zero = [t['name'] for t in target_rows if t['prob'] == 0]
        if zero:
            warnings.append('「%s」在当前亲本下概率为 0：换亲本，或把目标放宽'
                            '（例如接受中抗/耐病）。隐性抗性（如 ol-2）在 F1 一定不表达，'
                            'F2 才有 1/4。' % '、'.join(zero))
        if joint and joint > 0 and stable_prob == 0:
            warnings.append('目标表型能选到，但无法固定成稳定系（有目标位点依赖杂合表型）。')
    if has_quant_target:
        warnings.append('数量性状的达标比例是你填的，不是模型算出来的——'
                        '请用本场历史分离数据校准。')
    if gen in GENERATIONS_BC:
        n = int(gen[-1])
        rec = '亲本 A' if recurrent == 'p1' else '亲本 B'
        warnings.append('BC%s 以 %s 为轮回亲本：理论上轮回亲本基因组回复约 %.1f%%，'
                        '但目标基因附近仍带供体片段（连锁累赘），需 MAS 做背景选择。'
                        % (n, rec, (1 - 0.5 ** (n + 1)) * 100))

    return {
        'generation': gen,
        'recurrent': recurrent,
        'uniform_f1': _homozygous(genotype1) and _homozygous(genotype2),
        'traits': trait_rows,
        'targets': target_rows,
        'target_prob': joint,
        'target_prob_qual': joint_qual if qual_targets else None,
        'target_prob_quant': joint_quant if has_quant_target else None,
        'stable_prob': stable_prob,
        'counts': counts,
        'plants_needed_95': (counts or {}).get('phenotype_plants_95'),
        'missing_loci': missing,
        'partial_traits': partial,
        'linkage': linkage_pairs,
        'warnings': warnings,
        'quant': quant_rows,
        'selection_index': index,
        'selection_index_meta': index_meta,
        'route': _route(gen, target_rows, joint, counts, recurrent),
    }


def _route(gen, target_rows, joint, counts, recurrent):
    """按遗传规律给培育路线（只给代际与操作，不猜年份）"""
    if gen in GENERATIONS_BC:
        n = int(gen[-1])
        rec = '亲本 A' if recurrent == 'p1' else '亲本 B'
        steps = [
            {'stage': 'P',
             'action': '确认轮回亲本（%s）本身是优良栽培种；供体只作为目标基因的携带者' % rec,
             'why': '回交导入的效果由轮回亲本决定，供体越差、需要回交的次数越多'},
            {'stage': 'F1', 'action': '杂交得到 F1，随即与轮回亲本回交得到 BC1',
             'why': 'F1 全部杂合，此时回交效率最高'},
        ]
        for i in range(1, n + 1):
            steps.append({
                'stage': 'BC%d' % i,
                'action': '与轮回亲本回交第 %d 次，同时做前景选择（目标基因）与背景选择（轮回背景）'
                          % i,
                'why': 'BC%d 轮回亲本基因组回复约 %.1f%%；只按表型选会带进大量连锁累赘'
                       % (i, (1 - 0.5 ** (i + 1)) * 100)})
        steps.append({'stage': 'BCnS1', 'action': '自交 1~2 代固定目标基因，逐株后代测验确认纯合',
                      'why': '回交后代目标位点仍可能杂合，不自交固定无法成为稳定系'})
        steps.append({'stage': '品比', 'action': '与轮回亲本做成对比较，确认目标性状导入且农艺性状不退化',
                      'why': '导入系最常见的问题是背景没回够，产量/果重下降'})
        return steps

    steps = [
        {'stage': 'P', 'action': '亲本纯化：两个亲本各自自交 2~3 代并逐株鉴定，确认目标位点纯合',
         'why': '亲本不纯会让 F1 直接分离，后续所有概率推演失真'},
        {'stage': 'F1', 'action': '杂交：人工去雄 + 授粉，单果留种；F1 只做真伪鉴定，不选择',
         'why': '亲本纯合时 F1 表现一致，选择无效；隐性目标性状在 F1 被显性遮盖'},
    ]
    if not target_rows or joint is None:
        steps.append({'stage': 'F2', 'action': '先选定目标性状，再决定 F2 种植规模',
                      'why': '没有目标就没有选择压，F2 群体大小无从确定'})
    else:
        c = counts or {}
        steps.append({
            'stage': 'F2',
            'action': '播种 %s 株，保证约 %s 株目标表型、%s 株目标位点纯合'
                      % (c.get('field_sowing') or '—',
                         c.get('phenotype_plants_95') or '—',
                         c.get('stable_plants_k') or '—'),
            'why': '目标表型概率 %.2f%%；表型只需 %s 株，但要固定成稳定系需 %s 株，'
                   '只按表型播种会选到大量杂合株'
                   % ((joint or 0) * 100, c.get('phenotype_plants_95') or '—',
                      c.get('stable_plants_95') or '—')})
    steps.append({'stage': 'F3~F5', 'action': '单株选择 + 株系鉴定（先选株系，再选株系内单株）',
                  'why': '隐性纯合个体在 F2 已稳定；显性目标要到 F3 起做后代测验才能确认纯合'})
    steps.append({'stage': '固定', 'action': '对显性目标位点做后代测验或分子标记辅助选择（MAS）',
                  'why': 'AA 与 Aa 表型相同，只能靠测交/自交后代分离或标记确认纯合'})
    steps.append({'stage': '品比', 'action': '稳定系（F6 以上）进入品系比较：2~3 点、3 次重复',
                  'why': '基因型稳定后才算品种比较，之前都只是选种圃'})
    steps.append({'stage': '审定', 'action': '区域试验 + DUS 测试 + 抗性/品质检测',
                  'why': '商业化推广前的法定与质量门槛'})
    return steps


# ---------------------------------------------------------------- 快照指纹

def _hash(*parts):
    raw = json.dumps(parts, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()[:32]


def _line_sig(line):
    if not line:
        return ''
    return _hash(_line_genotype(line), _line_quant(line))


# ---------------------------------------------------------------- HTTP 辅助

def _text(body, key, max_len=80, required=True, label=None):
    v = body.get(key)
    if v is None:
        if required:
            raise HTTPException(400, '请填写%s' % (label or key))
        return ''
    if not isinstance(v, str):
        raise HTTPException(400, '%s 应为文本' % (label or key))
    v = v.strip()
    if required and not v:
        raise HTTPException(400, '请填写%s' % (label or key))
    if len(v) > max_len:
        raise HTTPException(400, '%s 太长（最多 %d 字）' % (label or key, max_len))
    return v


def _line_body(body, partial=False):
    out = {}
    if 'name' in body or not partial:
        out['name'] = _text(body, 'name', 60, label='品种/材料名称')
    if 'code' in body or not partial:
        out['code'] = _text(body, 'code', 40, required=False)
    if 'role' in body or not partial:
        role = body.get('role') or '亲本'
        if role not in LINE_ROLES:
            raise HTTPException(400, '角色只能是：%s' % '、'.join(LINE_ROLES))
        out['role'] = role
    if 'generation' in body or not partial:
        out['generation'] = _text(body, 'generation', 40, required=False) or 'P'
    if 'genotype' in body or not partial:
        g = body.get('genotype') or {}
        if not isinstance(g, dict):
            raise HTTPException(400, 'genotype 必须是对象')
        out['genotype'] = json.dumps(
            {k: _norm_genotype(v, k) for k, v in g.items()}, ensure_ascii=False)
    if 'quant' in body or not partial:
        out['quant'] = json.dumps(_norm_quant(body.get('quant') or {}), ensure_ascii=False)
    if 'parents' in body or not partial:
        p = body.get('parents') or {}
        if not isinstance(p, dict):
            raise HTTPException(400, 'parents 必须是对象（如 {"cross_id": "..."}）')
        out['parents'] = _dump_json_strict(p, '系谱信息')
    if 'note' in body or not partial:
        out['note'] = _text(body, 'note', 500, required=False)
    return out


def _line_out(r):
    d = dict(r)
    for k in ('genotype', 'quant', 'parents'):
        try:
            d[k] = json.loads(d.get(k) or '{}')
        except ValueError:
            d[k] = {}
    return d


def _load_line(conn, farm_id, lid, label='亲本'):
    row = conn.execute('SELECT * FROM breeding_lines WHERE id=? AND farm_id=?',
                       (lid, farm_id)).fetchone()
    if not row:
        raise HTTPException(404, '%s材料不存在' % label)
    return row


def _load_cross(conn, farm_id, cid):
    row = conn.execute('SELECT * FROM breeding_crosses WHERE id=? AND farm_id=?',
                       (cid, farm_id)).fetchone()
    if not row:
        raise HTTPException(404, '杂交组合不存在')
    return row


async def _json(request):
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(400, '请求体不是合法的 JSON')
    if not isinstance(body, dict):
        raise HTTPException(400, '请求体必须是 JSON 对象')
    return body


def _predict_body_from(body, conn, farm_id):
    """p1_id/p2_id 展开成内联亲本，其余参数透传"""
    p1_in = dict(body.get('p1') or {})
    p2_in = dict(body.get('p2') or {})
    for key, slot in (('p1_id', p1_in), ('p2_id', p2_in)):
        lid = body.get(key)
        if not lid:
            continue
        row = _load_line(conn, farm_id, lid)
        slot.setdefault('name', row['name'])
        slot.setdefault('genotype', _line_genotype(row))
        slot.setdefault('quant', _line_quant(row))
    return {
        'p1': p1_in, 'p2': p2_in,
        'generation': body.get('generation') or 'F2',
        'recurrent': body.get('recurrent') or 'p1',
        'targets': body.get('targets') or {},
        'weights': _norm_weights(body.get('weights') or {}),
        'linkage': body.get('linkage') or [],
        'keep_plants': body.get('keep_plants'),
        'germination': body.get('germination'),
        'establishment': body.get('establishment'),
        'assay_reliability': body.get('assay_reliability'),
    }


# ---------------------------------------------------------------- 性状库

@router.get('/breeding/traits')
def traits_library(ctx: dict = Depends(get_farm_ctx)):
    """性状库。每个定性性状给出**全部可选表型**（并标出哪些是 favorable），
    前端据此把果形/叶型/生长习性这类没有默认 favorable 的性状也能设为目标。"""
    qual = []
    for t in TRAITS:
        if t['kind'] != 'qualitative':
            continue
        item = dict(t)
        item['all_phenotypes'] = [r['phenotype'] for r in t['rules']]
        qual.append(item)
    return {'qualitative': qual, 'quantitative': QUANT_TRAITS,
            'generations': list(GENERATIONS),
            'f_generations': list(GENERATIONS_F),
            'bc_generations': list(GENERATIONS_BC),
            'roles': list(LINE_ROLES), 'genotypes': list(GENO),
            'defaults': {'germination': DEFAULT_GERM,
                         'establishment': DEFAULT_ESTABLISH,
                         'assay_reliability': DEFAULT_ASSAY,
                         'keep_plants': DEFAULT_K}}


# ---------------------------------------------------------------- 种质材料

@router.get('/breeding/lines')
def list_lines(ctx: dict = Depends(get_farm_ctx)):
    conn = db.get_conn()
    try:
        rows = conn.execute('SELECT * FROM breeding_lines WHERE farm_id=? ORDER BY rowid DESC',
                            (ctx['farm_id'],)).fetchall()
        return [_line_out(r) for r in rows]
    finally:
        conn.close()


@router.post('/breeding/lines')
async def create_line(request: Request, ctx: dict = Depends(get_farm_ctx)):
    require_writer(ctx)
    body = await _json(request)
    data = _line_body(body)
    lid = uuid.uuid4().hex
    now = datetime.datetime.now().isoformat(timespec='seconds')
    conn = db.get_conn()
    try:
        if conn.execute('SELECT 1 FROM breeding_lines WHERE farm_id=? AND name=?',
                        (ctx['farm_id'], data['name'])).fetchone():
            raise HTTPException(400, '已存在同名品种/材料')
        cols = ['id', 'farm_id'] + list(data.keys()) + ['created_by', 'created_at']
        vals = [lid, ctx['farm_id']] + list(data.values()) + [ctx['user']['id'], now]
        conn.execute('INSERT INTO breeding_lines(%s) VALUES(%s)'
                     % (','.join(cols), ','.join('?' * len(cols))), vals)
        conn.commit()
        return _line_out(conn.execute('SELECT * FROM breeding_lines WHERE id=?',
                                      (lid,)).fetchone())
    finally:
        conn.close()


@router.put('/breeding/lines/{lid}')
async def update_line(lid: str, request: Request, ctx: dict = Depends(get_farm_ctx)):
    require_writer(ctx)
    body = await _json(request)
    data = _line_body(body, partial=True)
    if not data:
        raise HTTPException(400, '没有需要更新的字段')
    conn = db.get_conn()
    try:
        _load_line(conn, ctx['farm_id'], lid, '')
        if 'name' in data and conn.execute(
                'SELECT 1 FROM breeding_lines WHERE farm_id=? AND name=? AND id<>?',
                (ctx['farm_id'], data['name'], lid)).fetchone():
            raise HTTPException(400, '已存在同名品种/材料')
        sets = ','.join('%s=?' % k for k in data)
        conn.execute('UPDATE breeding_lines SET %s WHERE id=? AND farm_id=?' % sets,
                     list(data.values()) + [lid, ctx['farm_id']])
        conn.commit()
        return _line_out(conn.execute('SELECT * FROM breeding_lines WHERE id=?',
                                      (lid,)).fetchone())
    finally:
        conn.close()


@router.delete('/breeding/lines/{lid}')
def delete_line(lid: str, ctx: dict = Depends(get_farm_ctx)):
    require_owner(ctx)
    conn = db.get_conn()
    try:
        cur = conn.execute('DELETE FROM breeding_lines WHERE id=? AND farm_id=?',
                           (lid, ctx['farm_id']))
        if cur.rowcount == 0:
            raise HTTPException(404, '材料不存在')
        conn.execute('DELETE FROM breeding_crosses WHERE farm_id=? AND (p1_id=? OR p2_id=?)',
                     (ctx['farm_id'], lid, lid))
        conn.execute('DELETE FROM breeding_selections WHERE farm_id=? AND line_id=?',
                     (ctx['farm_id'], lid))
        conn.commit()
        return {'ok': True}
    finally:
        conn.close()


# ---------------------------------------------------------------- MAS 导入

@router.post('/breeding/lines/import')
async def import_genotypes(request: Request, ctx: dict = Depends(get_farm_ctx)):
    """CSV 导入基因型，替代手点 AA/Aa/aa。

    列：`line,trait,locus,genotype`（首行列名可选）
    `trait` 可用 key（如 res_tomv）或中文名（如 抗烟草花叶病毒 (ToMV)）。
    默认只更新已存在的材料；`create_missing=1` 时自动建材料。
    不认识的行逐条报告，不静默丢弃。
    """
    require_writer(ctx)
    body = await _json(request)
    csv_text = body.get('csv')
    if not isinstance(csv_text, str) or not csv_text.strip():
        raise HTTPException(400, '请提供 csv 文本')
    create_missing = bool(body.get('create_missing'))
    name_map = {t['name']: t['key'] for t in TRAITS}
    sym_owner = {loc['symbol']: t['key'] for t in TRAITS
                 if t['kind'] == 'qualitative' for loc in t['loci']}

    # 需求 2026-11-30：解析增强——剥离 Excel BOM、自适应分隔符（tab/半角/全角逗号）、
    # 基因型大小写规范化。旧逻辑 parts[3].upper() 会把 Aa/aa 全部错存成 AA，
    # 杂合与隐性纯合数据被静默污染，必须按写法保留。
    text = csv_text.lstrip('\ufeff')
    rows = [ln.strip() for ln in text.replace('\r\n', '\n').replace('\r', '\n').split('\n') if ln.strip()]

    def _split_row(ln):
        """分隔符自适应：Excel 直接复制粘贴是制表符；正常 CSV 是半角逗号；
        全角逗号仅在行内无 tab/半角逗号、且切分后恰好 4 列时启用——
        否则材料名含全角逗号的行会被错误拆分（需求 2026-12-01 L3）。"""
        if '\t' in ln:
            return ln.split('\t')
        if ',' in ln:
            return ln.split(',')
        if '，' in ln:
            parts = ln.split('，')
            if len(parts) == 4:
                return parts
        return [ln]

    # 需求 2026-12-01 L3：限流——1MB body 可塞约 2.5 万行，每行 1~2 条同步 SQL
    # 会长期挤占 SQLite 写锁。
    if len(rows) > 5000:
        raise HTTPException(400, '单次导入最多 5000 行，请分批导入')

    # 需求 2026-12-01 F9：表头识别收紧——旧逻辑 'locus' in rows[0] 会把材料名
    # 含 locus（如 Black Locus）的数据行静默跳过，违背"逐行报告"的承诺。
    def _looks_like_header(ln):
        cells = [c.strip().lower() for c in _split_row(ln)]
        return len(cells) >= 4 and any(c in ('line', 'trait', 'locus', 'genotype') for c in cells)
    if rows and _looks_like_header(rows[0]):
        rows = rows[1:]

    conn = db.get_conn()
    out = {'updated': 0, 'created': 0, 'errors': [], 'lines': {}}
    try:
        for i, ln in enumerate(rows, start=1):
            parts = [p.strip() for p in _split_row(ln)]
            if len(parts) < 4:
                out['errors'].append({'row': i, 'line': ln,
                                      'reason': '列数不足（需 line,trait,locus,genotype）'})
                continue
            line_name, trait_ref, locus, raw_geno = parts[0], parts[1], parts[2], parts[3]
            # 大小写宽容：查表归一——AA/Aa/aa 原样保留，aA 归一为 Aa（显性等位
            # 记在前是标准记法），其余写法原样交给下面的校验报错。
            # 旧逻辑 .upper() 把 Aa→AA、aa→AA 全部错存成纯合显性，必须按写法保留。
            geno = {'AA': 'AA', 'Aa': 'Aa', 'aA': 'Aa', 'aa': 'aa'}.get(raw_geno, raw_geno)
            if geno not in GENO:
                out['errors'].append({'row': i, 'line': ln,
                                      'reason': '基因型只能是 AA/Aa/aa，收到 %s' % parts[3]})
                continue
            tk = name_map.get(trait_ref) or (trait_ref if trait_ref in TRAIT_MAP else None)
            if not tk or TRAIT_MAP[tk]['kind'] != 'qualitative':
                out['errors'].append({'row': i, 'line': ln,
                                      'reason': '未知定性性状：%s' % trait_ref})
                continue
            if locus not in sym_owner or sym_owner[locus] != tk:
                out['errors'].append({
                    'row': i, 'line': ln,
                    'reason': '位点 %s 不属于性状 %s（该性状位点：%s）'
                              % (locus, trait_ref,
                                 '、'.join(loc['symbol'] for loc in TRAIT_MAP[tk]['loci']))})
                continue
            row = conn.execute('SELECT * FROM breeding_lines WHERE farm_id=? AND name=?',
                               (ctx['farm_id'], line_name)).fetchone()
            if not row:
                if not create_missing:
                    out['errors'].append({
                        'row': i, 'line': ln,
                        'reason': '材料不存在：%s（可加 create_missing=1 自动创建）' % line_name})
                    continue
                now = datetime.datetime.now().isoformat(timespec='seconds')
                try:
                    conn.execute(
                        'INSERT INTO breeding_lines(id,farm_id,name,code,role,generation,'
                        'genotype,quant,parents,note,created_by,created_at) '
                        'VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',
                        (uuid.uuid4().hex, ctx['farm_id'], line_name, '', '亲本', 'P',
                         json.dumps({tk: {locus: geno}}, ensure_ascii=False), '{}', '{}',
                         '由 MAS 导入创建', ctx['user']['id'], now))
                except IntegrityError:
                    # 需求 2026-12-01 F6：并发导入同名 create_missing 撞 UNIQUE 索引时
                    # 逐行报告，不让整个请求 500 且整批丢失。
                    out['errors'].append({'row': i, 'line': ln,
                                          'reason': '材料创建冲突（并发导入同名材料）：%s' % line_name})
                    continue
                out['created'] += 1
                out['lines'][line_name] = out['lines'].get(line_name, 0) + 1
                continue
            g = _line_genotype(row)
            g.setdefault(tk, {})[locus] = geno
            conn.execute('UPDATE breeding_lines SET genotype=? WHERE id=? AND farm_id=?',
                         (json.dumps(g, ensure_ascii=False), row['id'], ctx['farm_id']))
            out['updated'] += 1
            out['lines'][line_name] = out['lines'].get(line_name, 0) + 1
        conn.commit()
        return out
    finally:
        conn.close()


# ---------------------------------------------------------------- 推演

@router.post('/breeding/predict')
async def breeding_predict(request: Request, ctx: dict = Depends(get_farm_ctx)):
    """杂交推演：可直接传两条内联亲本，也可传 p1_id/p2_id 读库里的材料。"""
    body = await _json(request)
    conn = db.get_conn()
    try:
        payload = _predict_body_from(body, conn, ctx['farm_id'])
    finally:
        conn.close()
    out = predict(payload)
    out['p1_name'] = payload['p1'].get('name') or ''
    out['p2_name'] = payload['p2'].get('name') or ''
    return out


# ---------------------------------------------------------------- 杂交组合

def _cross_out(r, conn=None):
    d = dict(r)
    for k in ('targets', 'result'):
        try:
            d[k] = json.loads(d.get(k) or '{}')
        except ValueError:
            d[k] = {}
    d['stale'] = False
    d['stale_detail'] = ''
    if conn is not None and d.get('parent_hash'):
        r1 = r2 = None
        if d.get('p1_id'):
            r1 = conn.execute('SELECT * FROM breeding_lines WHERE id=? AND farm_id=?',
                              (d['p1_id'], d['farm_id'])).fetchone()
        if d.get('p2_id'):
            r2 = conn.execute('SELECT * FROM breeding_lines WHERE id=? AND farm_id=?',
                              (d['p2_id'], d['farm_id'])).fetchone()
        if _hash(_line_sig(r1), _line_sig(r2)) != d['parent_hash']:
            d['stale'] = True
            d['stale_detail'] = ('亲本材料在保存后已改动，快照里的概率可能失效；'
                                 '点「重算」按当前亲本重新推演')
    return d


@router.get('/breeding/crosses')
def list_crosses(ctx: dict = Depends(get_farm_ctx)):
    conn = db.get_conn()
    try:
        rows = conn.execute('SELECT * FROM breeding_crosses WHERE farm_id=? ORDER BY rowid DESC',
                            (ctx['farm_id'],)).fetchall()
        return [_cross_out(r, conn) for r in rows]
    finally:
        conn.close()


@router.post('/breeding/crosses')
async def save_cross(request: Request, ctx: dict = Depends(get_farm_ctx)):
    """保存一份杂交设计（含当前推演结果的快照，方便日后对照）。"""
    require_writer(ctx)
    body = await _json(request)
    name = _text(body, 'name', 60, label='组合名称')
    gen = body.get('generation') or 'F2'
    if gen not in GENERATIONS:
        raise HTTPException(400, '世代只能是：%s' % '、'.join(GENERATIONS))
    targets = body.get('targets') or {}
    if not isinstance(targets, dict):
        raise HTTPException(400, 'targets 必须是对象')
    p1_id = _text(body, 'p1_id', 64, required=False)
    p2_id = _text(body, 'p2_id', 64, required=False)
    conn = db.get_conn()
    try:
        r1 = _load_line(conn, ctx['farm_id'], p1_id) if p1_id else None
        r2 = _load_line(conn, ctx['farm_id'], p2_id) if p2_id else None
        result = body.get('result')
        if not isinstance(result, dict):
            result = {}
        targets_json = _dump_json_strict(targets, '育种目标')
        result_json = _dump_json_strict(result, '推演快照')
        cid = uuid.uuid4().hex
        now = datetime.datetime.now().isoformat(timespec='seconds')
        conn.execute(
            'INSERT INTO breeding_crosses(id,farm_id,name,p1_id,p2_id,generation,targets,'
            'result,status,note,parent_hash,created_by,created_at) '
            'VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
            (cid, ctx['farm_id'], name, p1_id, p2_id, gen,
             targets_json, result_json, '设计中',
             _text(body, 'note', 500, required=False),
             _hash(_line_sig(r1), _line_sig(r2)), ctx['user']['id'], now))
        conn.commit()
        return _cross_out(conn.execute('SELECT * FROM breeding_crosses WHERE id=?',
                                       (cid,)).fetchone(), conn)
    finally:
        conn.close()


@router.put('/breeding/crosses/{cid}')
async def update_cross(cid: str, request: Request, ctx: dict = Depends(get_farm_ctx)):
    """可改 status / note / name / generation / targets / result。
    改 result 时同步刷新亲本指纹（等于承认当前快照有效）。"""
    require_writer(ctx)
    body = await _json(request)
    conn = db.get_conn()
    try:
        old = _load_cross(conn, ctx['farm_id'], cid)
        sets, args = [], []
        if 'status' in body:
            st = body.get('status')
            if st not in ('设计中', '已配组', 'F1 种植', 'F2 选择', '已淘汰', '已定名'):
                raise HTTPException(400, '状态只能是：设计中/已配组/F1 种植/F2 选择/已淘汰/已定名')
            sets.append('status=?')
            args.append(st)
        if 'note' in body:
            sets.append('note=?')
            args.append(_text(body, 'note', 500, required=False))
        if 'name' in body:
            sets.append('name=?')
            args.append(_text(body, 'name', 60, label='组合名称'))
        if 'generation' in body:
            gen = body.get('generation')
            if gen not in GENERATIONS:
                raise HTTPException(400, '世代只能是：%s' % '、'.join(GENERATIONS))
            sets.append('generation=?')
            args.append(gen)
        if 'targets' in body:
            tg = body.get('targets')
            if not isinstance(tg, dict):
                raise HTTPException(400, 'targets 必须是对象')
            sets.append('targets=?')
            args.append(_dump_json_strict(tg, '育种目标'))
        if 'result' in body:
            res = body.get('result')
            if not isinstance(res, dict):
                raise HTTPException(400, 'result 必须是对象')
            sets.append('result=?')
            args.append(_dump_json_strict(res, '推演快照'))
            r1 = conn.execute('SELECT * FROM breeding_lines WHERE id=? AND farm_id=?',
                              (old['p1_id'], ctx['farm_id'])).fetchone() if old['p1_id'] else None
            r2 = conn.execute('SELECT * FROM breeding_lines WHERE id=? AND farm_id=?',
                              (old['p2_id'], ctx['farm_id'])).fetchone() if old['p2_id'] else None
            sets.append('parent_hash=?')
            args.append(_hash(_line_sig(r1), _line_sig(r2)))
        if not sets:
            raise HTTPException(400, '没有需要更新的字段')
        conn.execute('UPDATE breeding_crosses SET %s WHERE id=? AND farm_id=?'
                     % ','.join(sets), args + [cid, ctx['farm_id']])
        conn.commit()
        return _cross_out(conn.execute('SELECT * FROM breeding_crosses WHERE id=?',
                                       (cid,)).fetchone(), conn)
    finally:
        conn.close()


@router.post('/breeding/crosses/{cid}/rerun')
async def rerun_cross(cid: str, request: Request, ctx: dict = Depends(get_farm_ctx)):
    """按当前亲本重算，并把新结果与指纹写回组合（消除「快照过期」）。"""
    require_writer(ctx)
    body = await _json(request)
    conn = db.get_conn()
    try:
        old = _load_cross(conn, ctx['farm_id'], cid)
        gen = body.get('generation') or old['generation']
        targets = body.get('targets')
        if targets is None:
            try:
                targets = json.loads(old['targets'] or '{}')
            except ValueError:
                targets = {}
        payload = _predict_body_from({
            'p1_id': old['p1_id'], 'p2_id': old['p2_id'], 'generation': gen,
            'recurrent': body.get('recurrent') or 'p1',
            'targets': targets, 'weights': body.get('weights') or {},
            'linkage': body.get('linkage') or [],
            'keep_plants': body.get('keep_plants'),
            'germination': body.get('germination'),
            'establishment': body.get('establishment'),
            'assay_reliability': body.get('assay_reliability'),
        }, conn, ctx['farm_id'])
        result = predict(payload)
        r1 = conn.execute('SELECT * FROM breeding_lines WHERE id=? AND farm_id=?',
                          (old['p1_id'], ctx['farm_id'])).fetchone() if old['p1_id'] else None
        r2 = conn.execute('SELECT * FROM breeding_lines WHERE id=? AND farm_id=?',
                          (old['p2_id'], ctx['farm_id'])).fetchone() if old['p2_id'] else None
        conn.execute('UPDATE breeding_crosses SET generation=?, targets=?, result=?, '
                     'parent_hash=? WHERE id=? AND farm_id=?',
                     (gen, _dump_json_strict(targets, '育种目标'),
                      _dump_json_strict(result, '推演快照'),
                      _hash(_line_sig(r1), _line_sig(r2)), cid, ctx['farm_id']))
        conn.commit()
        return _cross_out(conn.execute('SELECT * FROM breeding_crosses WHERE id=?',
                                       (cid,)).fetchone(), conn)
    finally:
        conn.close()


@router.delete('/breeding/crosses/{cid}')
def delete_cross(cid: str, ctx: dict = Depends(get_farm_ctx)):
    require_owner(ctx)
    conn = db.get_conn()
    try:
        cur = conn.execute('DELETE FROM breeding_crosses WHERE id=? AND farm_id=?',
                           (cid, ctx['farm_id']))
        if cur.rowcount == 0:
            raise HTTPException(404, '组合不存在')
        conn.execute('DELETE FROM breeding_selections WHERE farm_id=? AND cross_id=?',
                     (ctx['farm_id'], cid))
        conn.commit()
        return {'ok': True}
    finally:
        conn.close()


@router.post('/breeding/crosses/{cid}/to-experiment')
async def cross_to_experiment(cid: str, request: Request, ctx: dict = Depends(get_farm_ctx)):
    """稳定系 → 品比：在**现有田间试验模块**里建骨架（不另发明一套数据）。"""
    require_owner(ctx)
    body = await _json(request)
    conn = db.get_conn()
    try:
        c = _load_cross(conn, ctx['farm_id'], cid)
        name = _text(body, 'name', 80, required=False) or ('品比：' + c['name'])
        try:
            reps = int(body.get('reps') or 3)
        except (TypeError, ValueError):
            raise HTTPException(400, 'reps 必须是整数')
        if not (2 <= reps <= 10):
            raise HTTPException(400, '重复数需在 2~10 之间')
        try:
            area = float(body.get('area') or 10)
        except (TypeError, ValueError):
            raise HTTPException(400, '小区面积必须是数字')
        if not (0 < area <= 1000):
            raise HTTPException(400, '小区面积需在 0~1000 ㎡ 之间')
        eid = uuid.uuid4().hex
        conn.execute(
            'INSERT INTO experiments(id,farm_id,name,purpose,design,start_date,status,note,'
            'hypothesis) VALUES(?,?,?,?,?,?,?,?,?)',
            (eid, ctx['farm_id'], name, '品系比较', '随机区组',
             datetime.date.today().isoformat(), '计划中',
             '由育种组合「%s」生成' % c['name'],
             '候选稳定系在产量与目标性状上优于当前主栽品种'))
        tid = uuid.uuid4().hex
        conn.execute(
            'INSERT INTO experiment_treatments(id,farm_id,experiment_id,name,is_control,'
            'desc,reps,input_cost,note) VALUES(?,?,?,?,?,?,?,?,?)',
            (tid, ctx['farm_id'], eid, '对照（当前主栽）', 1, '本场主栽品种', reps, 0, ''))
        for r in range(1, reps + 1):
            conn.execute(
                'INSERT INTO experiment_plots(id,farm_id,experiment_id,treatment_id,code,'
                'location,note,sort_order,area,block,plants) VALUES(?,?,?,?,?,?,?,?,?,?,?)',
                (uuid.uuid4().hex, ctx['farm_id'], eid, tid, 'CK-%d' % r, '', '',
                 r, area, r, 0))
        conn.commit()
        return {'experiment_id': eid, 'treatment_id': tid, 'reps': reps,
                'note': '已建对照 + %d 个区组小区；把稳定系加为处理组即可开始观测' % reps}
    finally:
        conn.close()


# ---------------------------------------------------------------- 选择记录

@router.get('/breeding/selections')
def list_selections(cross_id: str = '', line_id: str = '', ctx: dict = Depends(get_farm_ctx)):
    sql = 'SELECT * FROM breeding_selections WHERE farm_id=?'
    args = [ctx['farm_id']]
    if cross_id:
        sql += ' AND cross_id=?'
        args.append(cross_id)
    if line_id:
        sql += ' AND line_id=?'
        args.append(line_id)
    sql += ' ORDER BY rowid DESC LIMIT 1000'
    conn = db.get_conn()
    try:
        return [dict(r) for r in conn.execute(sql, args).fetchall()]
    finally:
        conn.close()


@router.post('/breeding/selections')
async def create_selection(request: Request, ctx: dict = Depends(get_farm_ctx)):
    """选择记录：世代-家系-单株三级，带选/淘汰理由与标记结果。"""
    require_writer(ctx)
    body = await _json(request)
    conn = db.get_conn()
    try:
        cross_id = _text(body, 'cross_id', 64, required=False)
        line_id = _text(body, 'line_id', 64, required=False)
        if not cross_id and not line_id:
            raise HTTPException(400, '请至少关联一个杂交组合或材料')
        if cross_id:
            _load_cross(conn, ctx['farm_id'], cross_id)
        if line_id:
            _load_line(conn, ctx['farm_id'], line_id, '关联')
        sel = 1 if body.get('selected') in (1, True, '1', 'true', '选中') else 0
        sid = uuid.uuid4().hex
        now = datetime.datetime.now().isoformat(timespec='seconds')
        conn.execute(
            'INSERT INTO breeding_selections(id,farm_id,cross_id,line_id,year,generation,'
            'family_no,plant_no,selected,reason,marker_result,observed_by,observed_at,'
            'created_by,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
            (sid, ctx['farm_id'], cross_id, line_id,
             _text(body, 'year', 20, required=False),
             _text(body, 'generation', 40, required=False),
             _text(body, 'family_no', 40, required=False),
             _text(body, 'plant_no', 40, required=False),
             sel, _text(body, 'reason', 300, required=False),
             _text(body, 'marker_result', 200, required=False),
             ctx['user']['username'], now, ctx['user']['id'], now))
        conn.commit()
        return dict(conn.execute('SELECT * FROM breeding_selections WHERE id=?',
                                 (sid,)).fetchone())
    finally:
        conn.close()


@router.put('/breeding/selections/{sid}')
async def update_selection(sid: str, request: Request, ctx: dict = Depends(get_farm_ctx)):
    require_writer(ctx)
    body = await _json(request)
    conn = db.get_conn()
    try:
        if not conn.execute('SELECT 1 FROM breeding_selections WHERE id=? AND farm_id=?',
                            (sid, ctx['farm_id'])).fetchone():
            raise HTTPException(404, '记录不存在')
        sets, args = [], []
        for f, maxlen in (('year', 20), ('generation', 40), ('family_no', 40),
                          ('plant_no', 40), ('reason', 300), ('marker_result', 200)):
            if f in body:
                sets.append('%s=?' % f)
                args.append(_text(body, f, maxlen, required=False))
        if 'selected' in body:
            sets.append('selected=?')
            args.append(1 if body.get('selected') in (1, True, '1', 'true', '选中') else 0)
        if not sets:
            raise HTTPException(400, '没有需要更新的字段')
        conn.execute('UPDATE breeding_selections SET %s WHERE id=? AND farm_id=?'
                     % ','.join(sets), args + [sid, ctx['farm_id']])
        conn.commit()
        return dict(conn.execute('SELECT * FROM breeding_selections WHERE id=?',
                                 (sid,)).fetchone())
    finally:
        conn.close()


@router.delete('/breeding/selections/{sid}')
def delete_selection(sid: str, ctx: dict = Depends(get_farm_ctx)):
    require_writer(ctx)
    conn = db.get_conn()
    try:
        cur = conn.execute('DELETE FROM breeding_selections WHERE id=? AND farm_id=?',
                           (sid, ctx['farm_id']))
        if cur.rowcount == 0:
            raise HTTPException(404, '记录不存在')
        conn.commit()
        return {'ok': True}
    finally:
        conn.close()


# ---------------------------------------------------------------- 系谱

@router.get('/breeding/pedigree/{line_id}')
def pedigree(line_id: str, depth: int = 6, ctx: dict = Depends(get_farm_ctx)):
    """向上追溯：材料 → 产生它的组合（材料 parents.cross_id）→ 两亲本 → 递归。"""
    try:
        depth = min(max(int(depth or 6), 1), 12)
    except (TypeError, ValueError):
        raise HTTPException(400, 'depth 必须是整数')
    conn = db.get_conn()
    try:
        root = _load_line(conn, ctx['farm_id'], line_id, '')
        seen = set()

        def walk(row, level):
            if row is None or level > depth:
                return None
            node = {'id': row['id'], 'name': row['name'], 'code': row['code'] or '',
                    'generation': row['generation'] or '', 'role': row['role'] or '',
                    'level': level, 'sources': []}
            if row['id'] in seen:
                node['cycle'] = True
                return node
            seen.add(row['id'])
            try:
                meta = json.loads(row['parents'] or '{}')
            except ValueError:
                meta = {}
            cid = meta.get('cross_id') if isinstance(meta, dict) else None
            if cid:
                c = conn.execute('SELECT * FROM breeding_crosses WHERE id=? AND farm_id=?',
                                 (cid, ctx['farm_id'])).fetchone()
                if c:
                    item = {'cross_id': c['id'], 'cross_name': c['name'],
                            'generation': c['generation'], 'p1': None, 'p2': None}
                    if c['p1_id']:
                        item['p1'] = walk(conn.execute(
                            'SELECT * FROM breeding_lines WHERE id=? AND farm_id=?',
                            (c['p1_id'], ctx['farm_id'])).fetchone(), level + 1)
                    if c['p2_id']:
                        item['p2'] = walk(conn.execute(
                            'SELECT * FROM breeding_lines WHERE id=? AND farm_id=?',
                            (c['p2_id'], ctx['farm_id'])).fetchone(), level + 1)
                    node['sources'].append(item)
            return node

        return {'root': walk(root, 0),
                'note': '在材料里填 parents={"cross_id":"<组合ID>"} 即可自动展开系谱'}
    finally:
        conn.close()


# ---------------------------------------------------------------- 育种目标模板

def _goal_out(r):
    d = dict(r)
    for k, empty in (('targets', {}), ('weights', {}), ('linkage', [])):
        try:
            d[k] = json.loads(d.get(k) or ('[]' if empty == [] else '{}'))
        except ValueError:
            d[k] = empty
    # 需求 2026-12-01 M3：存量脏 weights 读取归一化，防 goals 列表序列化 500
    d['weights'] = _sanitize_weights(d.get('weights'))
    return d


@router.get('/breeding/goals')
def list_goals(ctx: dict = Depends(get_farm_ctx)):
    conn = db.get_conn()
    try:
        rows = conn.execute('SELECT * FROM breeding_goals WHERE farm_id=? ORDER BY rowid DESC',
                            (ctx['farm_id'],)).fetchall()
        return [_goal_out(r) for r in rows]
    finally:
        conn.close()


@router.post('/breeding/goals')
async def save_goal(request: Request, ctx: dict = Depends(get_farm_ctx)):
    require_writer(ctx)
    body = await _json(request)
    name = _text(body, 'name', 60, label='目标名称')
    targets = body.get('targets') or {}
    if not isinstance(targets, dict) or not targets:
        raise HTTPException(400, '请至少选一个目标性状')
    weights = _norm_weights(body.get('weights') or {})
    linkage = body.get('linkage') or []
    if not isinstance(linkage, list):
        raise HTTPException(400, 'linkage 必须是数组')
    _linkage_report(({}, {}), set(), linkage)   # 提前校验，避免存下算不出来的目标
    gid = uuid.uuid4().hex
    now = datetime.datetime.now().isoformat(timespec='seconds')
    conn = db.get_conn()
    try:
        if conn.execute('SELECT 1 FROM breeding_goals WHERE farm_id=? AND name=?',
                        (ctx['farm_id'], name)).fetchone():
            raise HTTPException(400, '已存在同名育种目标')
        conn.execute(
            'INSERT INTO breeding_goals(id,farm_id,name,targets,weights,linkage,note,'
            'created_by,created_at) VALUES(?,?,?,?,?,?,?,?,?)',
            (gid, ctx['farm_id'], name, _dump_json_strict(targets, '育种目标'),
             json.dumps(weights, ensure_ascii=False),
             json.dumps(linkage, ensure_ascii=False),
             _text(body, 'note', 500, required=False), ctx['user']['id'], now))
        conn.commit()
        return _goal_out(conn.execute('SELECT * FROM breeding_goals WHERE id=?',
                                      (gid,)).fetchone())
    finally:
        conn.close()


@router.delete('/breeding/goals/{gid}')
def delete_goal(gid: str, ctx: dict = Depends(get_farm_ctx)):
    require_owner(ctx)
    conn = db.get_conn()
    try:
        cur = conn.execute('DELETE FROM breeding_goals WHERE id=? AND farm_id=?',
                           (gid, ctx['farm_id']))
        if cur.rowcount == 0:
            raise HTTPException(404, '目标不存在')
        conn.commit()
        return {'ok': True}
    finally:
        conn.close()
