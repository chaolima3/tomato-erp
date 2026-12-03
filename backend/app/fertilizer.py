# -*- coding: utf-8 -*-
"""自制肥配方：化肥原料库 + 土培/水培配方编辑器。

核心口径：
- 配方原料用量按母液 mg/L（数值上等于 g/1000L）记录；
- 兑水倍数 dilution 表示 1 份母液兑到 N 倍最终液，成品浓度 = 原料浓度 / dilution；
- 土培按面积(亩) × 每亩用水(m³) 换算 kg/亩，超过 4 kg/亩/次提示；
- 目标含量是最终施用液 mg/L；水源 Ca/Mg 会从目标中扣除后再比较。

计量口径（全站统一）：
- **P、K、Ca、Mg 一律按氧化物 P₂O₅ / K₂O / CaO / MgO 计**，与化肥包装的 N-P₂O₅-K₂O 标注、
  以及国内教材/配方表一致；N、S 及微量元素按元素计。
- 引用文献若原文给的是元素值（如 UF/IFAS、Hoagland、山崎的 mmol/L 或 ppm 元素），
  文案里会明确标注「原文按元素计」，系统再统一折算成氧化物展示，避免两套数字并存。
- 折算系数：P₂O₅ = P × 2.291、K₂O = K × 1.205、CaO = Ca × 1.399、MgO = Mg × 1.658。
"""
import datetime
import json
import math
import sqlite3
import threading
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request

from . import db
from .deps import get_current_user, get_farm_ctx, require_owner, require_writer
from .fertilizer_material_profiles import MATERIAL_PROFILES

router = APIRouter(prefix='/api')

# 首次播种（内置原料/预设配方）在多个并发 GET 下会同时 INSERT，
# 输的一方触发 UNIQUE 约束 → 500。用进程级锁串行化首播。
_SEED_LOCK = threading.Lock()

NUTRIENTS = ('n', 'p', 'k', 'ca', 'mg', 's', 'fe', 'mn', 'zn', 'cu', 'b', 'mo')
MACRO = ('n', 'p', 'k', 'ca', 'mg', 's')
MICRO = ('fe', 'mn', 'zn', 'cu', 'b', 'mo')
NUTRIENT_LABELS = {
    'n': 'N 氮', 'p': 'P₂O₅ 磷', 'k': 'K₂O 钾', 'ca': 'CaO 钙',
    'mg': 'MgO 镁', 's': 'S 硫', 'fe': 'Fe 铁', 'mn': 'Mn 锰',
    'zn': 'Zn 锌', 'cu': 'Cu 铜', 'b': 'B 硼', 'mo': 'Mo 钼',
}
STAGES = ('苗期', '开花期', '坐果期', '膨果期', '采收期', '通用')
MODES = ('soil', 'hydroponic')
APPLY_METHODS = ('滴灌', '冲施', '叶面', '基施')
USE_TAGS = ('drip', 'fertigation', 'basal', 'foliar')
TARGET_MAX = {'n': 500, 'p': 300, 'k': 700, 'ca': 600, 'mg': 250, 's': 400,
              'fe': 20, 'mn': 10, 'zn': 10, 'cu': 5, 'b': 5, 'mo': 2}
SOIL_KG_LIMIT = 4.0
# 只在内置「原料」养分值/元数据变更时递增。
# 本轮只改了配方文案与口径，原料表未变，故保持 .4，避免启动时整行刷新原料、冲掉用户改过的含量。
BUILTIN_VERSION = '2026-11-06.4'

STAGE_TARGETS = {
    # 苗期 N 取 70 mg/L。两种权威口径的取舍：
    # - UF/IFAS HS796（Hochmuth & Hochmuth, 2024 Table 1）番茄定植到第 1 穗给 N 70，
    #   并说明"早期把 N 控制在 60~70 可避免徒长（bullish growth）"——这是番茄专用结论；
    # - 国内《无土栽培学》的"苗期用成株 1/2 剂量"套在园试（N 240）上正好是 120，
    #   但那是按通用作物推的，对番茄苗偏高。
    # 取 70：落在 UF/IFAS 的番茄专用区间，也仍在"1/4~1/2 剂量"（60~120）之内。
    # 其余元素仍按园试 1/2 剂量，只有氮下调，因为徒长主要由氮驱动。
    '苗期':   {'n': 70, 'p': 45, 'k': 160, 'ca': 120, 'mg': 40, 's': 50, 'fe': 2.5, 'mn': 0.8, 'zn': 0.4, 'cu': 0.08, 'b': 0.4, 'mo': 0.07},
    '开花期': {'n': 150, 'p': 60, 'k': 200, 'ca': 150, 'mg': 50, 's': 60, 'fe': 2.8, 'mn': 1.0, 'zn': 0.5, 'cu': 0.10, 'b': 0.5, 'mo': 0.08},
    '坐果期': {'n': 170, 'p': 70, 'k': 250, 'ca': 170, 'mg': 55, 's': 65, 'fe': 3.0, 'mn': 1.1, 'zn': 0.5, 'cu': 0.10, 'b': 0.5, 'mo': 0.08},
    '膨果期': {'n': 180, 'p': 75, 'k': 300, 'ca': 180, 'mg': 60, 's': 70, 'fe': 3.0, 'mn': 1.2, 'zn': 0.6, 'cu': 0.12, 'b': 0.6, 'mo': 0.09},
    '采收期': {'n': 150, 'p': 55, 'k': 280, 'ca': 170, 'mg': 60, 's': 70, 'fe': 2.8, 'mn': 1.1, 'zn': 0.5, 'cu': 0.10, 'b': 0.5, 'mo': 0.08},
    '通用':   {'n': 160, 'p': 60, 'k': 240, 'ca': 160, 'mg': 55, 's': 65, 'fe': 3.0, 'mn': 1.0, 'zn': 0.5, 'cu': 0.10, 'b': 0.5, 'mo': 0.08},
}

# 记水肥窗口的 EC 参考口径：番茄滴灌/基质栽培营养液实测值（mS/cm，25℃）。
# 区间与上方 STAGE_TARGETS 同源换算（苗期约为成株 1/2 剂量 → EC 同步下调），
# 并对齐《无土栽培学》与 UF-IFAS HS796 的番茄养分节奏：苗期 N 70 mg/L ≈ EC 1.0~2.0，
# 膨果 N 180 + K 300 ≈ EC 2.5~3.5。风险说明按"低于下限=养分供给不足、
# 高于上限=盐分胁迫（钙吸收受抑最关键）"的番茄生理口径写。
# 实测建议：测滴头出液 EC；基质栽培看回液，回液比进液高 0.5~1.0 属正常排盐；
# 夏季高温或老棚盐渍化时可整体下调 0.3~0.5。
STAGE_EC_RANGES = {
    '苗期':   {'min': 1.0, 'max': 2.0,
               'low': '养分不足：根量少、茎细叶薄，容易徒长成高脚苗，抗病性下降',
               'high': '盐分偏高：根尖受抑缓苗慢，叶缘焦枯，苗期合并盐害最难恢复'},
    '开花期': {'min': 1.5, 'max': 2.5,
               'low': '养分不足：花器发育弱，落花落果增多，花芽分化质量差',
               'high': '盐分偏高：容易徒长跑花，钙吸收受抑，后期脐腐病风险升高'},
    '坐果期': {'min': 2.0, 'max': 3.0,
               'low': '养分不足：坐果率低、果实膨大慢，易出现空心果',
               'high': '盐分偏高：坐果期对钙最敏感，脐腐病与叶缘焦枯风险明显上升'},
    '膨果期': {'min': 2.5, 'max': 3.5,
               'low': '养分不足：膨果速度下降、单果重上不去，产量直接受影响',
               'high': '盐分偏高：糖分虽升但产量下降，脐腐、萎蔫、根系褐变风险高'},
    '采收期': {'min': 2.0, 'max': 3.5,
               'low': '养分不足：植株早衰，后续穗果的产量与糖度同步下滑',
               'high': '盐分偏高：老棚盐渍化叠加易整株早衰，高温期建议下调 0.3~0.5'},
    '通用':   {'min': 1.5, 'max': 3.0,
               'low': '养分供给不足：植株长势弱、叶片小而薄，坐果与膨果速度下降，果实变小、风味偏淡',
               'high': '盐分胁迫：钙吸收受抑易发脐腐病，叶缘焦枯卷曲，高温天易萎蔫，严重时根系褐变、整株早衰'},
}


def _M(name, formula, category, state='固体', *, n=0, p=0, k=0, ca=0, mg=0, s=0,
       fe=0, mn=0, zn=0, cu=0, b=0, mo=0, n_no3=0, n_nh4=0, n_amide=0, cl=0, na=0,
       use_tags='fertigation', solubility='高', note=''):
    return {
        'name': name, 'formula': formula, 'category': category, 'state': state,
        'n': n, 'p': p, 'k': k, 'ca': ca, 'mg': mg, 's': s,
        'fe': fe, 'mn': mn, 'zn': zn, 'cu': cu, 'b': b, 'mo': mo,
        'n_no3': n_no3, 'n_nh4': n_nh4, 'n_amide': n_amide, 'cl': cl, 'na': na,
        'use_tags': use_tags, 'solubility': solubility, 'purity': 100,
        'source': '内置参考值，使用前按包装/检测报告核对', 'note': note,
    }


BUILTIN_MATERIALS = [
    _M('四水硝酸钙', 'Ca(NO₃)₂·4H₂O', '氮肥/钙肥', n=11.9, ca=23.7, n_no3=11.9,
       note='经典营养液配方（山崎/园试/华南农大等）的 354/945/590 mg/L 都是按这个盐计的'),
    _M('硝酸钙', '5Ca(NO₃)₂·NH₄NO₃·10H₂O', '氮肥/钙肥', n=15.5, ca=26.5, n_no3=12.9, n_nh4=2.6,
       note='市售 15.5-0-0+26.5CaO 复盐；硝态:铵态≈5:1（纯盐 NO₃-N 12.96、NH₄-N 2.59）'),
    _M('硝酸铵', 'NH₄NO₃', '氮肥', n=34, n_no3=17, n_nh4=17,
       note='农用 34-0-0（纯盐理论 35.0%）；硝态:铵态=1:1'),
    _M('尿素', 'CO(NH₂)₂', '氮肥', n=46, n_amide=46, use_tags='fertigation,foliar',
       note='46-0-0（纯盐理论 46.6%）'),
    _M('硫酸铵', '(NH₄)₂SO₄', '氮肥/硫肥', n=21, s=24, n_nh4=21),
    _M('氯化铵', 'NH₄Cl', '氮肥', n=25, n_nh4=25, cl=63,
       note='农用 25% N 规格（纯盐 N 26.2%、Cl 66.3%）'),
    _M('硝酸铵钙', 'CAN 27-0-0（石灰石填充）', '氮肥', n=27,
       n_no3=13.5, n_nh4=13.5,
       note='CAN 27-0-0 实测：硝态 13.5 + 铵态 13.5；标称 Ca 5.0% 来自石灰石填充（约 20%）、'
            '非水溶性，配方不按有效钙计入。≠ 5Ca(NO₃)₂·NH₄NO₃·10H₂O 复盐'),
    _M('碳酸氢铵', 'NH₄HCO₃', '氮肥', n=17, n_nh4=17, use_tags='basal', solubility='低',
       note='易挥发，不用于滴灌；只能基施并覆土'),
    _M('磷酸二氢铵(MAP)', 'NH₄H₂PO₄', '磷肥/氮肥', n=12, p=61, n_nh4=12,
       note='农用 12-61-0（纯盐 12.2-61.7）'),
    _M('磷酸氢二铵(DAP)', '(NH₄)₂HPO₄（商品 18-46-0）', '磷肥/氮肥', n=18, p=46, n_nh4=18,
       note='农用 18-46-0 保证值；纯 (NH₄)₂HPO₄ 理论 21.2-53.7，超标部分是包膜/杂质'),
    _M('磷酸二氢钾(MKP)', 'KH₂PO₄', '磷钾肥', p=52, k=34, use_tags='fertigation,foliar',
       note='农用 0-52-34（纯盐 0-52.2-34.6）'),
    _M('磷酸氢二钾(DKP)', 'K₂HPO₄', '磷钾肥', p=40, k=53,
       note='0-40-53 规格（纯盐 0-40.7-54.1）'),
    _M('过磷酸钙', 'Ca(H₂PO₄)₂+CaSO₄', '磷肥', p=16, ca=20, s=12,
       use_tags='basal', solubility='低', note='含游离酸和石膏，不适合滴灌'),
    _M('重过磷酸钙', 'Ca(H₂PO₄)₂·H₂O（商品 0-46-0）', '磷肥', p=46, ca=18,
       use_tags='basal', solubility='低',
       note='商品 TSP 0-46-0、CaO 约 18~21%（约 13~15% Ca）；纯磷酸一钙理论 0-60.6、CaO 24，'
            '差值来自磷矿杂质和石膏'),
    _M('磷酸', 'H₃PO₄（75%）', '磷肥/调酸', state='液体', p=54.3,
       use_tags='fertigation',
       note='75% H₃PO₄ 折 P₂O₅ 54.3%；85% 规格折 61.6%；密度约 1.58 g/mL'),
    _M('聚磷酸铵', '(NH₄)₃P₃O₁₀（商品 10-34-0）', '磷肥/氮肥', state='液体', n=10, p=34,
       note='液体 APP 标准规格 10-34-0；纯 (NH₄)₃P₃O₁₀ 理论 13.7-69.3'),
    _M('硝酸钾', 'KNO₃', '钾肥/氮肥', n=13.5, k=46, n_no3=13.5,
       note='13.5-0-46（纯盐 13.9-0-46.6）'),
    _M('硫酸钾', 'K₂SO₄', '钾肥/硫肥', k=50, s=17, use_tags='fertigation,foliar',
       note='农用合格品 50% K₂O（优等品 51%、纯盐 54.1%）；S 随 K₂O 按比例折算'),
    _M('氯化钾', 'KCl', '钾肥', k=60, cl=45.2,
       note='60% K₂O 规格；氯离子高，番茄忌氯或盐渍化土壤慎用'),
    _M('硫酸钾镁', 'K₂SO₄·2MgSO₄（钾镁肥）', '钾肥/镁肥', k=22, mg=11, s=22, use_tags='fertigation',
       note='GB/T 20937 钾镁肥：K₂O≥22%、MgO≥10~11%、S≥22%，总养分 55%；纯钾泻盐理论 22.7-19.4-23.2'),
    _M('硫酸镁', 'MgSO₄·7H₂O', '镁肥/硫肥', mg=16, s=13, use_tags='fertigation,foliar',
       note='七水硫酸镁，纯盐 MgO 16.4%、S 13.0%'),
    _M('硝酸镁', 'Mg(NO₃)₂·6H₂O', '镁肥/氮肥', n=11, mg=15, n_no3=11,
       note='六水硝酸镁，纯盐 N 10.9%、MgO 15.7%'),
    _M('氯化钙', 'CaCl₂（无水 94%）', '钙肥', ca=47.5, cl=60,
       note='按无水氯化钙 94% 计（纯 CaCl₂：CaO 50.5%、Cl 63.9）；'
            '二水 74% 规格请改为 CaO 38、Cl 48'),
    _M('石膏', 'CaSO₄·2H₂O', '钙肥/硫肥', ca=32, s=18,
       use_tags='basal', solubility='低', note='微溶，只能基施/改良土壤'),
    _M('石灰', 'CaCO₃', '钙肥/调酸', ca=50, use_tags='basal', solubility='低',
       note='按 90% CaCO₃ 商品计（纯 CaCO₃ 为 CaO 56%）；不溶于水，只能基施调酸'),
    _M('白云石粉', 'CaMg(CO₃)₂', '钙镁肥/调酸', ca=30, mg=20,
       use_tags='basal', solubility='低',
       note='纯白云石 CaO 30.4、MgO 21.9；不溶于水，只能基施调酸'),
    _M('复合肥15-15-15', 'N-P₂O₅-K₂O 15-15-15', '复合肥', n=15, p=15, k=15,
       use_tags='basal', solubility='低', note='普通复合肥含填充料，未必全水溶'),
    _M('复合肥20-20-20', 'N-P₂O₅-K₂O 20-20-20', '复合肥', n=20, p=20, k=20,
       use_tags='fertigation', solubility='高', note='需确认包装标注全水溶'),
    _M('复合肥12-6-24', 'N-P₂O₅-K₂O 12-6-24', '复合肥', n=12, p=6, k=24,
       use_tags='fertigation'),
    _M('复合肥15-5-25', 'N-P₂O₅-K₂O 15-5-25', '复合肥', n=15, p=5, k=25,
       use_tags='fertigation'),
    _M('水溶肥20-10-30', 'N-P₂O₅-K₂O 20-10-30', '水溶肥', n=20, p=10, k=30,
       use_tags='fertigation'),
    _M('水溶肥12-5-40', 'N-P₂O₅-K₂O 12-5-40', '水溶肥', n=12, p=5, k=40,
       use_tags='fertigation'),
    _M('EDTA铁', 'EDTA-Fe', '微量元素', fe=13, use_tags='fertigation,foliar'),
    _M('EDTA锰', 'EDTA-Mn', '微量元素', mn=13, use_tags='fertigation,foliar'),
    _M('EDTA锌', 'EDTA-Zn', '微量元素', zn=15, use_tags='fertigation,foliar'),
    _M('EDTA铜', 'EDTA-Cu', '微量元素', cu=15, use_tags='fertigation,foliar'),
    _M('EDDHA铁', 'Fe-EDDHA', '微量元素', fe=6, use_tags='fertigation,foliar',
       note='高 pH 土壤优先；6% Fe 规格'),
    _M('DTPA铁', 'DTPA-Fe', '微量元素', fe=10, use_tags='fertigation,foliar'),
    _M('硼砂', 'Na₂B₄O₇·10H₂O', '微量元素', b=11, na=12, use_tags='fertigation,foliar'),
    _M('硼酸', 'H₃BO₃', '微量元素', b=17.5, use_tags='fertigation,foliar'),
    _M('硫酸亚铁', 'FeSO₄·7H₂O', '微量元素', fe=20, s=11.5, use_tags='fertigation,foliar'),
    _M('硫酸锰', 'MnSO₄·H₂O', '微量元素', mn=32, s=19, use_tags='fertigation,foliar'),
    _M('硫酸锌', 'ZnSO₄·7H₂O', '微量元素', zn=23, s=11, use_tags='fertigation,foliar'),
    _M('硫酸铜', 'CuSO₄·5H₂O', '微量元素', cu=25, s=12.8, use_tags='fertigation,foliar'),
    _M('钼酸钠', 'Na₂MoO₄·2H₂O', '微量元素', mo=39, na=19, use_tags='fertigation,foliar'),
    _M('钼酸铵', '(NH₄)₆Mo₇O₂₄·4H₂O', '微量元素', mo=54, n=6.8, n_nh4=6.8,
       use_tags='fertigation,foliar', note='含 6.8% 铵态氮，但微肥用量极低，N 贡献可忽略'),
    _M('UAN-32', '尿素硝铵溶液 UAN-32', '氮肥', state='液体', n=32,
       n_no3=8, n_nh4=8, n_amide=16, use_tags='fertigation',
       note='含酰胺态氮，需提前或按 0.6 折算'),
    _M('硝酸钙镁', 'N 15.5-CaO 18-MgO 4', '氮肥/钙镁肥', n=15.5, ca=18, mg=4, n_no3=15.5),
    _M('氨基酸水溶肥', '氨基酸水溶肥（按包装）', '有机水溶肥', n=6, k=2,
       use_tags='fertigation,foliar', note='有机态养分，按产品标注调整'),
    _M('腐植酸水溶肥', '腐植酸水溶肥（按包装）', '有机水溶肥', n=2, p=1, k=8,
       use_tags='fertigation', note='按产品标注调整'),
    _M('腐植酸钾', '腐植酸钾（HA≥50%，K₂O≈10%）', '有机钾肥', k=10,
       use_tags='fertigation', note='有机钾，兼改良土壤；实际 K₂O 按包装标注调整'),
    _M('黄腐酸钾', '黄腐酸钾（FA≥50%，K₂O≈12%）', '有机钾肥', k=12,
       use_tags='fertigation,foliar', note='水溶性优于腐植酸钾，吸收快；按包装标注调整'),
    _M('海藻酸水溶肥', '海藻提取物水溶肥（按包装）', '有机水溶肥', n=2, k=3,
       use_tags='fertigation,foliar', note='主要价值在海藻酸/甜菜碱等活性物质，养分含量低'),
    _M('糖醇钙', '糖醇螯合钙（CaO≈10%）', '钙肥', state='液体', ca=10,
       use_tags='foliar', note='叶面吸收快，用于脐腐病预防；不可替代土壤补钙'),
    _M('糖醇硼', '糖醇螯合硼（B≈5%）', '微量元素', state='液体', b=5,
       use_tags='foliar', note='硼窗很窄，按包装推荐浓度，宁稀勿浓'),
    # ---- 基施型原料（不参与滴灌配方选择） ----
    _M('钙镁磷肥', 'Ca₃(PO₄)₂+CaSiO₃+MgSiO₃', '磷肥/钙镁肥', p=15, ca=28, mg=5,
       use_tags='basal', solubility='低', note='枸溶性磷，碱性，适合酸性土基施；不能滴灌'),
    _M('磷矿粉', '磷灰石粉', '磷肥', p=25, ca=30,
       use_tags='basal', solubility='低', note='难溶性磷，只能基施并靠土壤酸化缓慢释放'),
    _M('骨粉', '脱胶骨粉', '磷肥/钙肥', n=3, p=25, ca=30,
       use_tags='basal', solubility='低', note='缓效磷钙，需腐熟后基施'),
    _M('草木灰', 'K₂CO₃等（秸秆灰）', '钾肥/调碱', k=8, p=0.6, ca=1.7, mg=0.9,
       use_tags='basal', solubility='低', note='强碱性，忌与铵态氮/过磷酸钙混用；不能滴灌'),
    _M('硝硫基复合肥15-15-15', 'N-P₂O₅-K₂O 15-15-15（硝硫基）', '复合肥', n=15, p=15, k=15,
       n_no3=6, n_nh4=9, use_tags='basal', solubility='中',
       note='含硝态氮，肥效快；硫酸钾型、不含氯，适合番茄基施/追施'),
    _M('控释尿素', '包膜尿素（N≈44%）', '氮肥', n=44, n_amide=44,
       use_tags='basal', solubility='低', note='树脂/硫包膜缓释，一次基施；颗粒不能滴灌'),
    _M('商品有机肥', 'NY/T 525（有机质≥45%，总养分≥5%）', '有机肥', n=2, p=1.5, k=1.5,
       use_tags='basal', solubility='低', note='作基肥改良土壤；养分低，不能当追肥主力'),
    _M('菜籽饼肥', '菜籽饼（腐熟）', '有机肥', n=5, p=2, k=1.5,
       use_tags='basal', solubility='低', note='必须充分腐熟，否则烧根并招地下害虫'),
    _M('豆饼肥', '大豆饼（腐熟）', '有机肥', n=7, p=1.5, k=1.5,
       use_tags='basal', solubility='低', note='饼肥中氮最高，腐熟后作基肥或追肥'),
    _M('蚯蚓粪', '蚯蚓粪', '有机肥', n=1, p=1, k=0.8,
       use_tags='basal', solubility='低', note='温和不烧苗，适合育苗基质和基施改土'),
    # ---- 其他水溶原料 ----
    _M('硫硝酸铵', 'ASN（26-0-0+13S）', '氮肥/硫肥', n=26, s=13,
       n_nh4=19.5, n_no3=6.5, use_tags='fertigation',
       note='铵态:硝态≈3:1；同时补硫，吸湿性低于硝酸铵'),
    _M('硫酸钾钙镁', 'K₂Ca₂Mg(SO₄)₄·2H₂O 多卤石', '钾肥/钙镁硫肥', k=14, ca=17, mg=6, s=19,
       use_tags='fertigation', solubility='中',
       note='四合一低氯矿物肥，盐分指数低；释放较慢，适合基施/冲施'),
    _M('磷酸脲', 'CO(NH₂)₂·H₃PO₄', '磷肥/氮肥/调酸', n=17.7, p=44.9,
       use_tags='fertigation', note='酸性强(1% 溶液 pH≈1.9)，可降根际 pH 提高钙铁有效性'),
    _M('尿磷铵', '尿素磷酸铵（约 28-28-0）', '磷肥/氮肥', n=28, p=28,
       n_amide=10, n_nh4=18, use_tags='fertigation', note='高磷配方常用原料，全水溶'),
    _M('碳酸钾', 'K₂CO₃', '钾肥', k=68,
       use_tags='fertigation,foliar', note='无氯钾源但强碱性(1% 溶液 pH>11)，单用易沉淀，需配酸调 pH'),
    _M('亚磷酸钾', 'K₂HPO₃（亚磷酸态）', '钾肥/诱导抗病', state='液体', k=30,
       use_tags='fertigation,foliar',
       note='亚磷酸态磷通常不计入 P₂O₅ 当量，主要作用是诱导抗病；包装若标 P₂O₅ 请按包装改'),
    _M('水溶肥15-30-15', 'N-P₂O₅-K₂O 15-30-15', '水溶肥', n=15, p=30, k=15,
       use_tags='fertigation', note='高磷型，促根与花芽分化'),
    _M('水溶肥13-7-40', 'N-P₂O₅-K₂O 13-7-40', '水溶肥', n=13, p=7, k=40,
       use_tags='fertigation', note='高钾型，膨果转色期使用'),
]


def _material_values(m):
    return [float(m.get(k) or 0) for k in NUTRIENTS]


# 权威营养液配方（工作液 mg/L）。items 里的名字必须与 BUILTIN_MATERIALS 一致。
# 山崎/园试/华南农大/山东农大/荷兰/Cooper/Hoagland 原文标注的都是四水硝酸钙
# Ca(NO₃)₂·4H₂O，用“四水硝酸钙”；Yara/Nouryon 手册用市售 15.5-0-0 复盐，用“硝酸钙”。
# 微量元素统一按“元素目标”折成我们原料的盐量（如 Mn 0.5 → 一水硫酸锰 1.56）。
_MICRO_STD = [('EDTA铁', 22.3), ('硼酸', 2.86), ('硫酸锰', 1.56), ('硫酸锌', 0.22),
              ('硫酸铜', 0.08), ('钼酸钠', 0.03)]
_MICRO_HOAGLAND = [('EDTA铁', 22.3), ('硼酸', 2.86), ('硫酸锰', 1.56), ('硫酸锌', 0.22),
                   ('硫酸铜', 0.08), ('钼酸钠', 0.03)]
_MICRO_COOPER = [('EDTA铁', 14.6), ('硼酸', 1.71), ('硫酸锰', 6.19), ('硫酸锌', 0.43),
                 ('硫酸铜', 0.4), ('钼酸钠', 0.49)]
_MICRO_STEINER = [('EDTA铁', 10.3), ('硼酸', 2.46), ('硫酸锰', 1.94), ('硫酸锌', 0.48),
                  ('硫酸铜', 0.04), ('钼酸钠', 0.13)]
_MICRO_HEWITT = [('EDTA铁', 21.5), ('硼酸', 3.09), ('硫酸锰', 1.69), ('硫酸锌', 0.28),
                 ('硫酸铜', 0.26), ('钼酸钠', 0.1)]
_MICRO_NAALDWIJK = [('EDTA铁', 6.46), ('硼酸', 1.54), ('硫酸锰', 1.72), ('硫酸锌', 0.13),
                    ('硫酸铜', 0.16), ('钼酸钠', 0.87)]
_MICRO_YARA = [('EDTA铁', 6.46), ('硼酸', 1.85), ('硫酸锰', 1.72), ('硫酸锌', 1.42),
               ('硫酸铜', 0.19), ('钼酸钠', 0.12)]
# 土壤版手册给的是根区 1:2 浸提目标值（Fe 0.45、Mn 0.06、B 0.11、Zn 0.07、Cu 0.03、Mo 0.03），
# 折成肥料用量就是下面这一点点；土壤本底能提供大部分微量元素。
_MICRO_SOIL = [('EDTA铁', 3.5), ('硼酸', 0.62), ('硫酸锰', 0.17), ('硫酸锌', 0.28),
               ('硫酸铜', 0.13), ('钼酸钠', 0.07)]

FORMULA_PRESETS = [
    # ---------------- 日本山崎系列（作物专用，按吸收比例设计） ----------------
    {
        'key': 'yamazaki_tomato',
        'name': '山崎番茄配方',
        'source': '日本山崎 1978；郭世荣、孙锦《无土栽培学》第三版，中国农业出版社 2018',
        'stage': '通用',
        'note': '山崎配方按番茄养分吸收比例设计，稳定性好，是最常用的番茄专用营养液。'
                '折算后 N 106、P₂O₅ 47、K₂O 186、CaO 84、MgO 39 mg/L，属偏低浓度配方，'
                '实测 EC 约 1.1~1.3 mS/cm（页面上的 EC 是按可溶盐粗估，会偏低一点）。'
                '连续使用要留意钙是否够；苗期可用 1/2 剂量，结果期 1.2~2.0 剂量。',
        'items': [('四水硝酸钙', 354), ('硝酸钾', 404), ('磷酸二氢铵(MAP)', 77), ('硫酸镁', 246)]
                 + _MICRO_STD,
    },
    {
        'key': 'yamazaki_cucumber',
        'name': '山崎黄瓜配方',
        'source': '日本山崎；郭世荣、孙锦《无土栽培学》第三版',
        'stage': '通用',
        'note': '山崎黄瓜配方，氮钾高于番茄版。折算后 N 194、P₂O₅ 70、K₂O 279、CaO 196、MgO 77，'
                'EC 约 1.7。适合黄瓜、西葫芦等葫芦科做对照。',
        'items': [('四水硝酸钙', 826), ('硝酸钾', 607), ('磷酸二氢铵(MAP)', 115), ('硫酸镁', 483)]
                 + _MICRO_STD,
    },
    {
        'key': 'yamazaki_pepper',
        'name': '山崎甜椒配方',
        'source': '日本山崎；郭世荣、孙锦《无土栽培学》第三版',
        'stage': '通用',
        'note': '山崎甜椒配方，钾高钙低（K₂O/CaO≈3.3），原方就偏钾。折算后 N 136、P₂O₅ 59、K₂O 279、'
                'CaO 84、MgO 30，EC 约 1.1。若发现脐腐/裂果，需另补钙或把 CaO 提到 140 以上。',
        'items': [('四水硝酸钙', 354), ('硝酸钾', 607), ('磷酸二氢铵(MAP)', 96), ('硫酸镁', 185)]
                 + _MICRO_STD,
    },
    {
        'key': 'yamazaki_eggplant',
        'name': '山崎茄子配方',
        'source': '日本山崎；郭世荣、孙锦《无土栽培学》第三版',
        'stage': '通用',
        'note': '山崎茄子配方，钾更高（K₂O/CaO≈3.9）。折算后 N 152、P₂O₅ 70、K₂O 326、CaO 84、MgO 39，'
                'EC 约 1.2。茄子与番茄同科，可作钾响应对比。',
        'items': [('四水硝酸钙', 354), ('硝酸钾', 708), ('磷酸二氢铵(MAP)', 115), ('硫酸镁', 246)]
                 + _MICRO_STD,
    },
    {
        'key': 'yamazaki_melon',
        'name': '山崎甜瓜配方',
        'source': '日本山崎；郭世荣、孙锦《无土栽培学》第三版',
        'stage': '通用',
        'note': '山崎甜瓜配方。折算后 N 199、P₂O₅ 93、K₂O 279、CaO 196、MgO 59，EC 约 1.7。'
                '甜瓜对 EC 敏感，坐果后建议提到 1.5~2.0 倍并逐周监测排液 EC。',
        'items': [('四水硝酸钙', 826), ('硝酸钾', 607), ('磷酸二氢铵(MAP)', 153), ('硫酸镁', 370)]
                 + _MICRO_STD,
    },
    # ---------------- 日本园试 / 国内高校 ----------------
    {
        'key': 'yuanshi_universal',
        'name': '园试通用配方',
        'source': '日本园试（堀 1966）；《无土栽培学》通用营养液',
        'stage': '通用',
        'note': '日本园艺试验场通用配方，适用叶菜、番茄、黄瓜等多数蔬菜。'
                '折算后 N 240、P₂O₅ 93、K₂O 372、CaO 224、MgO 79 mg/L，'
                'EC 约 1.2~2.0 mS/cm，苗期可降到 0.8~1.2。',
        'items': [('四水硝酸钙', 945), ('硝酸钾', 809), ('磷酸二氢铵(MAP)', 153), ('硫酸镁', 493)]
                 + _MICRO_STD,
    },
    {
        'key': 'scau_tomato',
        'name': '华南农业大学番茄配方',
        'source': '华南农业大学 1994 番茄营养液配方',
        'stage': '通用',
        'note': '华南农大番茄配方，钙用量低于山崎、磷源改用磷酸二氢钾，适合南方软水地区。'
                '折算后 N 125、P₂O₅ 71、K₂O 232、CaO 140、MgO 39 mg/L。'
                '原方微量元素用硫酸亚铁 13.9 + EDTA-2Na 18.6 自行络合，此处用 EDTA 铁等效替代。',
        'items': [('四水硝酸钙', 590), ('硝酸钾', 404), ('磷酸二氢钾(MKP)', 136), ('硫酸镁', 246)]
                 + _MICRO_STD,
    },
    {
        'key': 'scau_cucumber',
        'name': '华南农业大学黄瓜配方',
        'source': '华南农业大学黄瓜营养液配方',
        'stage': '通用',
        'note': '华南农大黄瓜配方，钾由硝酸钾+硫酸钾共同提供。折算后 N 198、P₂O₅ 94、K₂O 384、'
                'CaO 196、MgO 79，EC 约 1.9。',
        'items': [('四水硝酸钙', 826), ('硝酸钾', 607), ('硝酸铵', 53), ('磷酸二氢钾(MKP)', 181),
                  ('硫酸镁', 493), ('硫酸钾', 87)] + _MICRO_STD,
    },
    {
        'key': 'scau_watermelon',
        'name': '华南农业大学西瓜配方',
        'source': '华南农业大学 1978 西瓜营养液配方',
        'stage': '通用',
        'note': '华南农大西瓜配方，磷高钾中。折算后 N 160、P₂O₅ 130、K₂O 283、CaO 237、MgO 40，'
                'EC 约 1.7；钙磷都高，必须分 A/B 桶配。',
        'items': [('四水硝酸钙', 1000), ('硝酸钾', 300), ('磷酸二氢钾(MKP)', 250),
                  ('硫酸钾', 120), ('硫酸镁', 250)] + _MICRO_STD,
    },
    {
        'key': 'sdau_tomato_pepper',
        'name': '山东农业大学番茄/辣椒配方',
        'source': '山东农业大学；郭世荣、孙锦《无土栽培学》第三版',
        'stage': '通用',
        'note': '山东农大番茄、辣椒通用配方，高钙高镁（CaO 216、MgO 80 mg/L），'
                '适合北方硬水区，务必先在水质栏扣除水源 Ca/Mg 本底。',
        'items': [('四水硝酸钙', 910), ('硝酸钾', 238), ('磷酸二氢钾(MKP)', 185), ('硫酸镁', 500)]
                 + _MICRO_STD,
    },
    # ---------------- 国际经典配方 ----------------
    {
        'key': 'hoagland_1',
        'name': 'Hoagland & Arnon 1950（1 号，高钙）',
        'source': 'Hoagland & Arnon 1950, Circular 347, Univ. of California, Table 1',
        'stage': '通用',
        'note': 'Hoagland 1 号：N 209、P₂O₅ 71、K₂O 279、CaO 279、MgO 80 mg/L，钙高于 2 号，'
                '适合番茄、甜椒等需钙作物，也是实验室标准对照。'
                '原方铁源为酒石酸铁/Fe-EDDHA，此处用 EDTA 铁等效；育苗常降到 1/2 浓度。',
        'items': [('四水硝酸钙', 1178), ('硝酸钾', 506), ('磷酸二氢钾(MKP)', 136),
                  ('硫酸镁', 497)] + _MICRO_HOAGLAND,
    },
    {
        'key': 'hoagland_arnon_1950',
        'name': 'Hoagland & Arnon 1950（2 号）',
        'source': 'Hoagland & Arnon 1950, The water-culture method for growing plants without soil, '
                  'Circular 347, Univ. of California',
        'stage': '通用',
        'note': '实验室最通用的标准营养液（Google Scholar 引用 2 万+），N 208、P₂O₅ 70、K₂O 279、CaO 224、MgO 79 mg/L，'
                'N、K 浓度高，适合番茄等大株作物。原方铁源为酒石酸铁/Fe-EDDHA，此处用 EDTA 铁等效；'
                '育苗常把大量元素降到 1/2 浓度。',
        'items': [('四水硝酸钙', 944), ('硝酸钾', 606), ('磷酸二氢铵(MAP)', 115), ('硫酸镁', 493)]
                 + _MICRO_HOAGLAND,
    },
    {
        'key': 'knop_1865',
        'name': 'Knop 1865（首个水培配方）',
        'source': 'W. Knop 1865，最早的人工营养液配方；经后人补齐微量元素',
        'stage': '通用',
        'note': 'Knop 配方是水培的起点，只用 4 种盐，结构极简，磷偏高、钾偏低。'
                '折算后 N 153、P₂O₅ 130、K₂O 200、CaO 237、MgO 40，EC 约 1.5。'
                '原方无微量元素，此处按通用量补齐。',
        'items': [('四水硝酸钙', 1000), ('硝酸钾', 250), ('磷酸二氢钾(MKP)', 250),
                  ('硫酸镁', 250)] + _MICRO_STD,
    },
    {
        'key': 'steiner_1961',
        'name': 'Steiner 1961 通用配方',
        'source': 'A. A. Steiner 1961, universal nutrient solution（离子比恒定，可任意缩放 EC）',
        'stage': '通用',
        'note': 'Steiner 配方以固定离子比例著称，任何 EC 下养分比例不变，便于做浓度梯度试验。'
                '标准浓度折算后 N 167、P₂O₅ 70、K₂O 302、CaO 258、MgO 80、S 109，EC 约 1.9。',
        'items': [('四水硝酸钙', 1088), ('硝酸钾', 277), ('磷酸二氢钾(MKP)', 135),
                  ('硫酸镁', 498), ('硫酸钾', 258)] + _MICRO_STEINER,
    },
    {
        'key': 'hewitt_1966',
        'name': 'Hewitt 1966 通用配方',
        'source': 'E. J. Hewitt 1966, Sand and Water Culture Methods（Long Ashton 体系）',
        'stage': '通用',
        'note': '英国 Long Ashton 体系的平衡配方，磷相对高、钾偏低，常用于营养诊断试验。'
                '折算后 N 167、P₂O₅ 94、K₂O 182、CaO 224、MgO 58，EC 约 1.6。',
        'items': [('四水硝酸钙', 943), ('硝酸钾', 263), ('磷酸二氢钾(MKP)', 180),
                  ('硫酸镁', 365), ('硝酸铵', 58)] + _MICRO_HEWITT,
    },
    {
        'key': 'naaldwijk_cucumber',
        'name': 'Naaldwijk 荷兰温室黄瓜配方',
        'source': '荷兰 Naaldwijk 试验站（Wageningen）；经典温室黄瓜营养液',
        'stage': '通用',
        'note': '荷兰温室黄瓜标准液，硝态氮为主、含少量铵态氮。折算后 N 240、P₂O₅ 88、'
                'K₂O 371、CaO 224、MgO 55，EC 约 1.9。',
        'items': [('四水硝酸钙', 944), ('硝酸钾', 680), ('磷酸二氢钾(MKP)', 170),
                  ('硫酸镁', 345), ('硝酸铵', 104)] + _MICRO_NAALDWIJK,
    },
    {
        'key': 'nl_greenhouse_1989',
        'name': '荷兰温室园艺研究所 1989 番茄配方',
        'source': '荷兰温室园艺研究所（Naaldwijk）1989 番茄营养液',
        'stage': '通用',
        'note': '荷兰温室番茄配方，钾由硝酸钾+硫酸钾共同提供，硝态氮为主、铵态氮仅约 2%。'
                '折算后 N 212、P₂O₅ 108、K₂O 449、CaO 288、MgO 75 mg/L，EC 约 2.0~2.5 mS/cm。',
        'items': [('四水硝酸钙', 1216), ('硝酸铵', 42.1), ('磷酸二氢钾(MKP)', 208),
                  ('硫酸钾', 393), ('硝酸钾', 395), ('硫酸镁', 466)] + _MICRO_STD,
    },
    {
        'key': 'cooper_1979_nft',
        'name': 'Cooper 1979 NFT 番茄配方',
        'source': 'A. Cooper 1979, The ABC of NFT；公布离子组成为 N 201、P 60、K 302、Ca 172、Mg 51、S 68 mg/L（元素计）',
        'stage': '通用',
        'note': 'NFT 营养液膜栽培经典配方，磷明显高于其他配方（P₂O₅ 137）。'
                '按 Cooper 公布的元素浓度反算盐量，实测 N 201、P₂O₅ 137、K₂O 364、CaO 240、MgO 83、S 68，与原文献一致。'
                'P/K/Ca/Mg 一律按氧化物计。EC 约 2.3 mS/cm，pH 5.5~6.5。',
        'items': [('四水硝酸钙', 1014), ('硝酸钾', 596), ('磷酸二氢钾(MKP)', 264),
                  ('硫酸镁', 517)] + _MICRO_COOPER,
    },
    # ---------------- 美国 UF/IFAS HS796（分生育阶段） ----------------
    {
        'key': 'uf_ifas_stage1',
        'name': 'UF/IFAS HS796 番茄苗期（第 1 阶段）',
        'source': 'Hochmuth & Hochmuth, Nutrient Solution Formulation for Hydroponic Tomatoes in Florida, '
                  'UF/IFAS HS796（2024 修订）Table 1 第 1 阶段',
        'stage': '苗期',
        'note': 'UF/IFAS 番茄定植到第 1 穗的推荐值：N 70、P 50、K 120、Ca 150、Mg 40、S 50 mg/L（原文按元素计），'
                '刻意压低氮防徒长。原表假设灌溉水自带 40~60 ppm Ca，本配方把 Ca 全部计入肥料，'
                '所以本配方核算出 N 125、P₂O₅ 114、K₂O 142、CaO 210、MgO 65；请在水质栏填水源 Ca，实际配肥时按 N 70 的目标再减。',
        'items': [('四水硝酸钙', 884), ('硝酸钾', 147), ('磷酸二氢钾(MKP)', 220),
                  ('硫酸镁', 406), ('EDTA铁', 21.5), ('硼酸', 4.0), ('硫酸锰', 2.5),
                  ('硫酸锌', 1.3), ('硫酸铜', 0.8), ('钼酸钠', 0.13)],
    },
    {
        'key': 'uf_ifas_stage3',
        'name': 'UF/IFAS HS796 番茄第 3 阶段（2~3 穗）',
        'source': 'UF/IFAS HS796 Table 1 第 3 阶段',
        'stage': '坐果期',
        'note': 'UF/IFAS 第 3 阶段：N 100、P 50、K 150、Ca 150、Mg 40、S 50 mg/L（原文按元素计）。'
                '第 2 阶段 N 80、K 120；第 4 阶段 N 120、K 150、Mg 50、S 60。'
                '同样按“水源含 Ca”设计，肥料端 Ca 按 150 全额给。pH 5.8~6.2。',
        'items': [('四水硝酸钙', 884), ('硝酸钾', 225), ('磷酸二氢钾(MKP)', 220),
                  ('硫酸镁', 406), ('EDTA铁', 21.5), ('硼酸', 4.0), ('硫酸锰', 2.5),
                  ('硫酸锌', 1.3), ('硫酸铜', 0.8), ('钼酸钠', 0.13)],
    },
    {
        'key': 'uf_ifas_stage5',
        'name': 'UF/IFAS HS796 番茄结果期（第 5 阶段）',
        'source': 'Hochmuth & Hochmuth, Nutrient Solution Formulation for Hydroponic Tomatoes in Florida, '
                  'UF/IFAS HS796（2024 修订）Table 1 第 5 阶段',
        'stage': '采收期',
        'note': '佛罗里达大学推广体系番茄珍珠岩/岩棉/NFT 推荐值：N 150、P 50、K 200、Ca 150、Mg 50、'
                'S 60 mg/L（原文按元素计）。前 4 阶段 N 依次 70/80/100/120，K 依次 120/120/150/150，苗期控氮避免徒长。'
                '原表假设灌溉水自带 40~60 ppm Ca，本配方把 Ca 全部计入肥料，所以核算出 N 156、P₂O₅ 97、K₂O 238、CaO 210、MgO 81，N 会略高于 150；'
                '请在水质栏填水源 Ca。pH 5.8~6.2。',
        'items': [('四水硝酸钙', 884), ('硝酸钾', 379), ('磷酸二氢钾(MKP)', 186), ('硫酸镁', 507),
                  ('EDTA铁', 21.5), ('硼酸', 4.0), ('硫酸锰', 2.5), ('硫酸锌', 1.3),
                  ('硫酸铜', 0.8), ('钼酸钠', 0.13)],
    },
    # ---------------- Yara / Nouryon / SQM 温室作物手册 v5（2026） ----------------
    {
        'key': 'yara_tomato_inert',
        'name': 'Yara 温室番茄（惰性基质·结果期）',
        'source': 'van der Lugt et al. 2026, Nutrient Solutions for Greenhouse Crops v5, '
                  'Yara/Nouryon/SQM/Eurofins，番茄·惰性基质 A/B 桶配方',
        'stage': '膨果期',
        'note': '手册给出的 A/B 桶（1000 L、100 倍浓缩）用量直接折算为工作液 mg/L：'
                '硝酸钙 1060、硝酸钾 430、硫酸钾 350、氯化钙 60、磷酸二氢钾 170、硫酸镁 590、'
                '磷酸一铵 30。目标 N 226、P₂O₅ 107、K₂O 431、CaO 309、MgO 94、S 141。EC 约 2.6（实测按盐估算 2.3）。'
                '氯化钙用于压低硝酸钙带来的氮，同时补钙。',
        'items': [('硝酸钙', 1060), ('硝酸钾', 430), ('硫酸钾', 350), ('氯化钙', 60),
                  ('磷酸二氢钾(MKP)', 170), ('硫酸镁', 590), ('磷酸二氢铵(MAP)', 30)]
                 + _MICRO_YARA,
    },
    {
        'key': 'yara_tomato_organic',
        'name': 'Yara 温室番茄（有机基质·结果期）',
        'source': 'Nutrient Solutions for Greenhouse Crops v5（2026），番茄·有机基质',
        'stage': '膨果期',
        'note': '有机基质（椰糠/泥炭）版，比惰性基质少 10~20% 氮钾，避免基质矿化叠加。'
                '目标 N 220、P₂O₅ 104、K₂O 422、CaO 315、MgO 94、S 141，EC 约 2.2。',
        'items': [('硝酸钙', 1080), ('硝酸钾', 390), ('硫酸钾', 350), ('氯化钙', 60),
                  ('磷酸二氢钾(MKP)', 200), ('硫酸镁', 590)] + _MICRO_YARA,
    },
    {
        'key': 'yara_tomato_soil',
        'name': 'Yara 温室番茄（土壤栽培）',
        'source': 'Nutrient Solutions for Greenhouse Crops v5（2026），番茄·土壤',
        'stage': '膨果期',
        'note': '土壤栽培按 1:2 浸提目标值设计，肥料只补差额，因此浓度明显低于基质配方：'
                'N 143、P₂O₅ 37、K₂O 235、MgO 59、S 49，CaO 只补 114（其余靠土壤交换钙）。EC 约 1.2。'
                '土壤 EC 高于 1.4 时要先淋洗再追肥。',
        'items': [('硝酸钙', 430), ('硝酸钾', 510), ('硫酸镁', 370),
                  ('磷酸二氢铵(MAP)', 60)] + _MICRO_SOIL,
    },
    {
        'key': 'yara_cucumber_soil',
        'name': 'Yara 温室黄瓜（土壤栽培）',
        'source': 'Nutrient Solutions for Greenhouse Crops v5（2026），黄瓜·土壤 A/B 桶用量',
        'stage': '采收期',
        'note': '黄瓜土壤版：硝酸钙 430、硝酸钾 350（A 桶 240 + B 桶 110）、硫酸镁 250、'
                '磷酸一铵 60。目标 N 121、P₂O₅ 37、K₂O 161、CaO 114、MgO 40，EC 约 0.9。'
                '土壤钾本底高时按检测值再减硝酸钾。',
        'items': [('硝酸钙', 430), ('硝酸钾', 350), ('硫酸镁', 250),
                  ('磷酸二氢铵(MAP)', 60)] + _MICRO_SOIL,
    },
    {
        'key': 'yara_pepper_soil',
        'name': 'Yara 温室甜椒（土壤栽培）',
        'source': 'Nutrient Solutions for Greenhouse Crops v5（2026），甜椒·土壤 A/B 桶用量',
        'stage': '采收期',
        'note': '甜椒土壤版：硝酸钙 430、硝酸钾 410（A 270 + B 140）、硫酸镁 250、'
                '磷酸一铵 60。目标 N 129、P₂O₅ 37、K₂O 189、CaO 114、MgO 40，EC 约 1.0。'
                '甜椒需钙高，土壤交换钙不足时要额外补。',
        'items': [('硝酸钙', 430), ('硝酸钾', 410), ('硫酸镁', 250),
                  ('磷酸二氢铵(MAP)', 60)] + _MICRO_SOIL,
    },
    {
        'key': 'yara_eggplant_soil',
        'name': 'Yara 温室茄子（土壤栽培）',
        'source': 'Nutrient Solutions for Greenhouse Crops v5（2026），茄子·土壤 A/B 桶用量',
        'stage': '采收期',
        'note': '茄子土壤版与黄瓜同量：硝酸钙 430、硝酸钾 350、硫酸镁 250、磷酸一铵 60。'
                '目标 N 121、P₂O₅ 37、K₂O 161、CaO 114、MgO 40，EC 约 0.9。',
        'items': [('硝酸钙', 430), ('硝酸钾', 350), ('硫酸镁', 250),
                  ('磷酸二氢铵(MAP)', 60)] + _MICRO_SOIL,
    },
    {
        'key': 'yara_melon_soil',
        'name': 'Yara 温室甜瓜（土壤栽培）',
        'source': 'Nutrient Solutions for Greenhouse Crops v5（2026），甜瓜·土壤 A/B 桶用量',
        'stage': '采收期',
        'note': '甜瓜土壤版：硝酸钙 320、硝酸钾 400（A 210 + B 190）、硫酸镁 250、'
                '磷酸一铵 60。目标 N 111、P₂O₅ 37、K₂O 184、CaO 85、MgO 40，EC 约 0.9。',
        'items': [('硝酸钙', 320), ('硝酸钾', 400), ('硫酸镁', 250),
                  ('磷酸二氢铵(MAP)', 60)] + _MICRO_SOIL,
    },
    {
        'key': 'yara_cucumber_inert',
        'name': 'Yara 温室黄瓜（惰性基质）',
        'source': 'Nutrient Solutions for Greenhouse Crops v5（2026），黄瓜·惰性基质',
        'stage': '采收期',
        'note': '手册黄瓜惰性基质用量：硝酸钙 860、硝酸钾 730、磷酸二氢钾 110、硫酸镁 340、'
                '磷酸一铵 50。目标 N 238、P₂O₅ 88、K₂O 373、CaO 228、MgO 54、S 45，EC 约 1.8。',
        'items': [('硝酸钙', 860), ('硝酸钾', 730), ('磷酸二氢钾(MKP)', 110),
                  ('硫酸镁', 340), ('磷酸二氢铵(MAP)', 50)] + _MICRO_YARA,
    },
    {
        'key': 'yara_pepper_inert',
        'name': 'Yara 温室甜椒（惰性基质）',
        'source': 'Nutrient Solutions for Greenhouse Crops v5（2026），甜椒·惰性基质',
        'stage': '采收期',
        'note': '甜椒需钙高、钾中等：目标 N 236、P₂O₅ 88、K₂O 312、CaO 286、MgO 59、S 56，EC 约 1.9。'
                '手册额外用 4 kg 硫酸钾补硫，镁不足时改硝酸镁。',
        'items': [('硝酸钙', 1080), ('硝酸钾', 510), ('硫酸钾', 40),
                  ('磷酸二氢钾(MKP)', 170), ('硫酸镁', 370)] + _MICRO_YARA,
    },
    {
        'key': 'yara_eggplant_inert',
        'name': 'Yara 温室茄子（惰性基质）',
        'source': 'Nutrient Solutions for Greenhouse Crops v5（2026），茄子·惰性基质',
        'stage': '采收期',
        'note': '茄子镁需求高，手册用硝酸镁 26 kg 补镁。目标 N 236、P₂O₅ 87、K₂O 311、CaO 186、MgO 98，'
                'EC 约 1.8。',
        'items': [('硝酸钙', 700), ('硝酸钾', 640), ('磷酸二氢钾(MKP)', 50),
                  ('硫酸镁', 370), ('硝酸镁', 260), ('磷酸二氢铵(MAP)', 100)] + _MICRO_YARA,
    },
    {
        'key': 'yara_melon_inert',
        'name': 'Yara 温室甜瓜（惰性基质）',
        'source': 'Nutrient Solutions for Greenhouse Crops v5（2026），甜瓜·惰性基质',
        'stage': '采收期',
        'note': '甜瓜镁需求低，硝态氮为主。目标 N 237、P₂O₅ 88、K₂O 369、CaO 228、MgO 54，'
                'EC 约 1.8。',
        'items': [('硝酸钙', 860), ('硝酸钾', 720), ('磷酸二氢钾(MKP)', 110),
                  ('硫酸镁', 340), ('磷酸二氢铵(MAP)', 50)] + _MICRO_YARA,
    },
]

# 文献目标（单位与系统口径一致：N/S 按元素，P/K/Ca/Mg 按氧化物 mg/L）。
# 关键修正：以前预设的 targets 直接由投料反推（_preset_ions），目标=实际、diff 恒为 0，
# 配方师永远看不到「配方与文献差多少」。现在目标取文献原值（note 中已标明来源），
# 无文献值的预设保持反推并在 basis 里如实标注 'derived'。
# UF/IFAS 原文按元素计（P 50、K 120、Ca 150、Mg 40），这里按系统口径折算：
# P₂O₅=P×2.291、K₂O=K×1.205、CaO=Ca×1.399、MgO=Mg×1.658。
LIT_TARGETS = {
    'yamazaki_tomato': {'n': 106, 'p': 47, 'k': 186, 'ca': 84, 'mg': 39},
    'yamazaki_cucumber': {'n': 194, 'p': 70, 'k': 279, 'ca': 196, 'mg': 77},
    'yamazaki_pepper': {'n': 136, 'p': 59, 'k': 279, 'ca': 84, 'mg': 30},
    'yamazaki_eggplant': {'n': 152, 'p': 70, 'k': 326, 'ca': 84, 'mg': 39},
    'yamazaki_melon': {'n': 199, 'p': 93, 'k': 279, 'ca': 196, 'mg': 59},
    'yuanshi_universal': {'n': 240, 'p': 93, 'k': 372, 'ca': 224, 'mg': 79},
    'scau_tomato': {'n': 125, 'p': 71, 'k': 232, 'ca': 140, 'mg': 39},
    'scau_cucumber': {'n': 198, 'p': 94, 'k': 384, 'ca': 196, 'mg': 79},
    'scau_watermelon': {'n': 160, 'p': 130, 'k': 283, 'ca': 237, 'mg': 40},
    'sdau_tomato_pepper': {'ca': 216, 'mg': 80},
    'hoagland_1': {'n': 209, 'p': 71, 'k': 279, 'ca': 279, 'mg': 80},
    'hoagland_arnon_1950': {'n': 208, 'p': 70, 'k': 279, 'ca': 224, 'mg': 79},
    'knop_1865': {'n': 153, 'p': 130, 'k': 200, 'ca': 237, 'mg': 40},
    'steiner_1961': {'n': 167, 'p': 70, 'k': 302, 'ca': 258, 'mg': 80, 's': 109},
    'hewitt_1966': {'n': 167, 'p': 94, 'k': 182, 'ca': 224, 'mg': 58},
    'naaldwijk_cucumber': {'n': 240, 'p': 88, 'k': 371, 'ca': 224, 'mg': 55},
    'nl_greenhouse_1989': {'n': 212, 'p': 108, 'k': 449, 'ca': 288, 'mg': 75},
    'cooper_1979_nft': {'n': 201, 'p': 137, 'k': 364, 'ca': 240, 'mg': 83, 's': 68},
    'uf_ifas_stage1': {'n': 70, 'p': 114, 'k': 145, 'ca': 210, 'mg': 66, 's': 50},
    'uf_ifas_stage3': {'n': 100, 'p': 114, 'k': 181, 'ca': 210, 'mg': 66, 's': 50},
    'uf_ifas_stage5': {'n': 150, 'p': 114, 'k': 241, 'ca': 210, 'mg': 83, 's': 60},
    'yara_tomato_inert': {'n': 226, 'p': 107, 'k': 431, 'ca': 309, 'mg': 94, 's': 141},
    'yara_tomato_organic': {'n': 220, 'p': 104, 'k': 422, 'ca': 315, 'mg': 94, 's': 141},
    'yara_tomato_soil': {'n': 143, 'p': 37, 'k': 235, 'ca': 114, 'mg': 59, 's': 49},
    'yara_cucumber_soil': {'n': 121, 'p': 37, 'k': 161, 'ca': 114, 'mg': 40},
    'yara_pepper_soil': {'n': 129, 'p': 37, 'k': 189, 'ca': 114, 'mg': 40},
    'yara_eggplant_soil': {'n': 121, 'p': 37, 'k': 161, 'ca': 114, 'mg': 40},
    'yara_melon_soil': {'n': 111, 'p': 37, 'k': 184, 'ca': 85, 'mg': 40},
    'yara_cucumber_inert': {'n': 238, 'p': 88, 'k': 373, 'ca': 228, 'mg': 54, 's': 45},
    'yara_pepper_inert': {'n': 236, 'p': 88, 'k': 312, 'ca': 286, 'mg': 59, 's': 56},
    'yara_eggplant_inert': {'n': 236, 'p': 87, 'k': 311, 'ca': 186, 'mg': 98},
    'yara_melon_inert': {'n': 237, 'p': 88, 'k': 369, 'ca': 228, 'mg': 54},
}
# UF/IFAS 原文按元素计的说明（前端展示口径来源）
LIT_TARGET_NOTES = {
    'uf_ifas_stage1': '文献原文按元素计：N 70、P 50、K 120、Ca 150、Mg 40、S 50 mg/L；'
                      'P/K/Ca/Mg 已按系统口径折算为 P₂O₅ 114、K₂O 145、CaO 210、MgO 66。',
    'uf_ifas_stage3': '文献原文按元素计：N 100、P 50、K 150、Ca 150、Mg 40、S 50 mg/L；已折算为氧化物口径。',
    'uf_ifas_stage5': '文献原文按元素计：N 150、P 50、K 200、Ca 150、Mg 50、S 60 mg/L；已折算为氧化物口径。',
}


def _preset_ions(items_snap):
    """按配方投料折算最终离子浓度（mg/L），供目标值使用。"""
    zero = {k: 0.0 for k in NUTRIENTS}
    profile = _profile(items_snap, zero, water_l=1000, mode='hydroponic', dilution=1)
    return {k: round(float(profile['actual'].get(k) or 0), 3) for k in NUTRIENTS}


# 预设的离子折算结果只取决于所用原料的养分值；用签名做进程内缓存，避免每次列表都重算 32 个配方。
# 注意：只能缓存「目标离子」，不能缓存投料快照 —— 快照里含各农场自己的 material_id，
# 缓存跨农场复用会把 A 农场的原料 id 发给 B 农场（保存配方时 400 / 载入编辑器丢原料）。
_PRESET_CACHE = {}


def _material_sig(m):
    return tuple(float(m.get(k) or 0) for k in NUTRIENTS) + (
        float(m.get('n_no3') or 0), float(m.get('n_nh4') or 0), float(m.get('n_amide') or 0))


def _preset_items(p, mats):
    items = []
    for name, amount in p['items']:
        m = mats.get(name)
        if not m:
            continue
        snap = _material_snapshot(m)
        snap['amount'] = amount
        items.append(snap)
    return items


def _preset_payload(p, mats):
    """返回（投料快照, 目标离子, 缺失原料, 目标口径）。

    目标优先取文献原值（LIT_TARGETS），配方师才能看到「配方 vs 文献」的差距；
    没有文献值的预设保持投料反推，basis 如实标 'derived'。
    """
    missing = [name for name, _ in p['items'] if name not in mats]
    items = _preset_items(p, mats)
    if p['key'] in LIT_TARGETS:
        return items, dict(LIT_TARGETS[p['key']]), missing, 'literature'
    if missing:
        return items, (_preset_ions(items) if items else {}), missing, 'derived'
    sig = tuple((name, _material_sig(mats[name])) for name, _ in p['items'])
    hit = _PRESET_CACHE.get(p['key'])
    if hit and hit[0] == sig:
        # 快照必须按当前农场重建，只有离子目标可以复用
        return _preset_items(p, mats), hit[1], [], 'derived'
    targets = _preset_ions(items)
    _PRESET_CACHE[p['key']] = (sig, targets)
    return items, targets, [], 'derived'


# 配方分类（用于前端筛选）：family = 体系来源，crop = 适用作物，mode = 适用场景
PRESET_META = {
    'yamazaki_tomato': ('山崎系列', '番茄', 'hydroponic'),
    'yamazaki_cucumber': ('山崎系列', '黄瓜', 'hydroponic'),
    'yamazaki_pepper': ('山崎系列', '甜椒', 'hydroponic'),
    'yamazaki_eggplant': ('山崎系列', '茄子', 'hydroponic'),
    'yamazaki_melon': ('山崎系列', '甜瓜', 'hydroponic'),
    'yuanshi_universal': ('园试/国内高校', '通用', 'hydroponic'),
    'scau_tomato': ('园试/国内高校', '番茄', 'hydroponic'),
    'scau_cucumber': ('园试/国内高校', '黄瓜', 'hydroponic'),
    'scau_watermelon': ('园试/国内高校', '西瓜', 'hydroponic'),
    'sdau_tomato_pepper': ('园试/国内高校', '番茄/辣椒', 'hydroponic'),
    'hoagland_1': ('国际经典', '通用', 'hydroponic'),
    'hoagland_arnon_1950': ('国际经典', '通用', 'hydroponic'),
    'knop_1865': ('国际经典', '通用', 'hydroponic'),
    'steiner_1961': ('国际经典', '通用', 'hydroponic'),
    'hewitt_1966': ('国际经典', '通用', 'hydroponic'),
    'naaldwijk_cucumber': ('国际经典', '黄瓜', 'hydroponic'),
    'nl_greenhouse_1989': ('国际经典', '番茄', 'hydroponic'),
    'cooper_1979_nft': ('国际经典', '番茄', 'hydroponic'),
    'uf_ifas_stage1': ('UF/IFAS 分阶段', '番茄', 'hydroponic'),
    'uf_ifas_stage3': ('UF/IFAS 分阶段', '番茄', 'hydroponic'),
    'uf_ifas_stage5': ('UF/IFAS 分阶段', '番茄', 'hydroponic'),
    'yara_tomato_inert': ('Yara 温室手册', '番茄', 'hydroponic'),
    'yara_tomato_organic': ('Yara 温室手册', '番茄', 'hydroponic'),
    'yara_tomato_soil': ('Yara 温室手册', '番茄', 'soil'),
    'yara_cucumber_soil': ('Yara 温室手册', '黄瓜', 'soil'),
    'yara_pepper_soil': ('Yara 温室手册', '甜椒', 'soil'),
    'yara_eggplant_soil': ('Yara 温室手册', '茄子', 'soil'),
    'yara_melon_soil': ('Yara 温室手册', '甜瓜', 'soil'),
    'yara_cucumber_inert': ('Yara 温室手册', '黄瓜', 'hydroponic'),
    'yara_pepper_inert': ('Yara 温室手册', '甜椒', 'hydroponic'),
    'yara_eggplant_inert': ('Yara 温室手册', '茄子', 'hydroponic'),
    'yara_melon_inert': ('Yara 温室手册', '甜瓜', 'hydroponic'),
}

# 配方的试验背景与最佳使用场景（每张卡片点开就能看到）
PRESET_DESC = {
    'yamazaki_tomato':
        '山崎肯哉以日本园试配方为基础，用番茄做材料，按“养分吸收量 ÷ 吸水量”得到的表观吸收浓度来定各元素比例。'
        '所以它的绝对浓度偏低（EC 约 1.1~1.3），但比例贴合番茄真实吸收，连续补液时不易累积失衡。\n'
        '最佳场景：NFT / 深液流（DFT）/ 岩棉等循环或半循环水培，长季番茄从定植到拉秧。\n'
        '用法：苗期 1/2 剂量，第 1 穗坐果后升到 1.2 倍，盛果期 1.6~2.0 倍并逐周测排液 EC。\n'
        '注意：CaO 只有约 84 mg/L（≈Ca 60），循环系统长期使用要盯脐腐；高温强光季节建议整体加浓而不是只加钾。',
    'yamazaki_cucumber':
        '山崎黄瓜配方，同为山崎肯哉按吸收比例法推出，氮钾都高于番茄版（N 194、K₂O 279）。'
        '黄瓜连续坐果、单株需水量大，浓度必须跟上，否则易出现“花打顶”和弯瓜。\n'
        '最佳场景：深液流、岩棉、椰糠条栽培的温室黄瓜，采收期长。\n'
        '用法：定植到根瓜坐住用 1/2~2/3 剂量，结瓜盛期用全量到 1.3 倍，EC 控制在 1.7~2.2。\n'
        '注意：原方不含硫酸钾，硫靠硫酸镁带入；若用氯化钾替代会让番茄敏感期氯偏高。',
    'yamazaki_pepper':
        '山崎甜椒配方，钾高钙低（K/Ca≈3.3），是山崎系列里最“偏钾”的配方之一。'
        '甜椒果实需钾量大，但钙供应不足时会先牺牲果实硬度。\n'
        '最佳场景：短季甜椒、彩椒的营养生长到门椒期；温室基质栽培。\n'
        '用法：开花前 1/2 剂量，坐果后全量，转色期可再提钾 10~20%。\n'
        '注意：长季彩椒（采收 6 个月以上）建议把 CaO 补到 140~170（≈Ca 100~120），否则脐腐风险高；'
        '本系统会提示 K/Ca 比偏高。',
    'yamazaki_eggplant':
        '山崎茄子配方，钾是山崎系列最高（K₂O 326、K₂O/CaO≈3.9），因为茄子对茄、四门斗连续结果，'
        '每批果都带走大量钾。\n'
        '最佳场景：温室基质或水培茄子，门茄坐住之后进入盛果期。\n'
        '用法：门茄开花前用 1/2 剂量，对茄坐住后到 1.5 倍，采果期维持全量到 1.3 倍。\n'
        '注意：与甜椒一样，钙偏低，长期栽培需单独补钙；茄子对镁也敏感，出现叶脉间黄化先查镁。',
    'yamazaki_melon':
        '山崎甜瓜配方，氮钾都较高（N 199、K₂O 279），适合甜瓜快速膨果。\n'
        '最佳场景：网纹甜瓜、厚皮甜瓜的基质栽培；果实膨大期最关键。\n'
        '用法：伸蔓期 1/2~2/3 剂量，坐果后全量，网纹形成期提高到 1.3~1.6 倍并控水提糖。\n'
        '注意：甜瓜对 EC 很敏感，EC>2.5 容易出现“发酵果”和僵果；采收前 7~10 天降 EC 提糖度。',
    'yuanshi_universal':
        '日本园艺试验场（堀 1966）通过分析植株各元素吸收量制定的通用配方，日本叫“园试标准液”。'
        '特点是元素齐全、比例均衡、不挑作物，是日本无土栽培用得最广的基础液。\n'
        '最佳场景：第一次做水培、想先跑通全流程；叶菜（生菜、菠菜）、果菜（番茄、黄瓜、甜椒）都能直接用；'
        '也常作为新配方的对照基准。\n'
        '用法：EC 1.2~2.0；苗期降到 0.8~1.2，结果期用全量。用雨水或 RO 水（EC<0.3）配制。\n'
        '注意：浓度偏高（N 240），小苗直接用会徒长；叶菜连续采收要定期换液，避免钠累积。',
    'scau_tomato':
        '华南农业大学 1994 年针对南方气候提出的番茄配方。相比山崎版，CaO 从 84 提到约 140（≈Ca 60→100）、'
        '磷源改用磷酸二氢钾，整体浓度更适合南方高温、蒸发量大、水质偏软的条件。\n'
        '最佳场景：华南、西南地区的简易水培与椰糠基质栽培；夏季高温棚。\n'
        '用法：EC 约 1.2，高温季节按 1.2~1.5 倍加浓补偿蒸腾；每 2~3 天补液一次。\n'
        '注意：原方微量铁是硫酸亚铁 13.9 + EDTA-2Na 18.6 自行络合，本系统用等量 EDTA 铁替代；'
        '自己配时若直接用硫酸亚铁，pH>6.5 会失效。',
    'scau_cucumber':
        '华南农业大学黄瓜配方，比其他黄瓜配方多了硝酸铵 53 mg/L，硝态铵态混合供氮；'
        '钾由硝酸钾 + 硫酸钾双源提供，硫也更充足。\n'
        '最佳场景：南方温室黄瓜长季栽培，特别是需要兼顾果实品质（干物质、口感）的场景。\n'
        '用法：EC 约 1.9，结瓜期全量；高温强光时可到 2.2。\n'
        '注意：含铵态氮，低温弱光期（<15℃）要减半，否则铵积累伤根、抑制钙镁吸收。',
    'scau_watermelon':
        '华南农业大学 1978 年西瓜配方，特点是磷特别高（P₂O₅ 约 130），钾中等，钙也高。'
        '西瓜根系对磷需求集中在伸蔓到坐果阶段，高磷有利于花芽分化和根系扩展。\n'
        '最佳场景：嫁接西瓜水培/基质栽培；也适合作为瓜类苗期配方。\n'
        '用法：伸蔓期起用全量，膨瓜期把钾再提 20%，同时降氮防止“疯秧”。\n'
        '注意：钙和磷都高（CaO 237、P₂O₅ 130），必须分 A/B 桶，否则一定沉淀；膨瓜期 EC 控制在 2.0 以内。',
    'sdau_tomato_pepper':
        '山东农业大学番茄、辣椒通用配方，钙镁特别高（CaO 216、MgO 80，≈Ca 154、Mg 48），'
        '针对北方硬水、土壤钙镁本底高但有效性差的老棚设计。\n'
        '最佳场景：华北日光温室土壤栽培搭配滴灌，或硬水地区基质栽培。\n'
        '用法：务必先测水源 Ca/Mg，在水质栏填入本底值，系统会自动从目标里扣掉；'
        '否则钙会严重超量，反而拮抗钾和硼。\n'
        '注意：原方若用四水硝酸钙 910，实际 CaO 约 216；用市售 15.5-0-0 复盐请按 CaO 折算。',
    'hoagland_1':
        'Hoagland & Arnon 1 号液，1938 年提出、1950 年修订，钙给到 200 mg/L，是两套 Hoagland 里钙更高的版本。'
        '它同时是植物营养学的标准对照液，被引两万余次。\n'
        '最佳场景：番茄、甜椒、茄子等需钙作物；科研上的“标准处理”；钙胁迫/脐腐机理研究。\n'
        '用法：全量 EC 约 2.0；育苗常用 1/2 大量元素浓度。\n'
        '注意：原方铁源为酒石酸铁或 Fe-EDDHA，本系统用 EDTA 铁等效；'
        '高 pH（>6.5）水源需改用 EDDHA 铁，否则铁会沉淀。',
    'hoagland_arnon_1950':
        'Hoagland 2 号液，是把 1 号的硝酸钙减少、铵态氮提高后的版本（N 208、CaO 224），'
        '最常被引用的水培标准液。经常被用来做营养液配方的“母本”。\n'
        '最佳场景：番茄等大株作物的水培与砂培；缺素诊断；与山崎/园试做对照。\n'
        '用法：全量 EC 约 2.0；育苗降到 1/2。\n'
        '注意：原方有“用硝酸盐配”和“用铵盐配”两种做法，氮形态不同 pH 变化差别很大；'
        '本系统按混合铵态呈现，若你全用硝态请把 n_nh4 调低。',
    'knop_1865':
        'Knop 1865 是历史上第一个系统的人工营养液配方，只用 4 种盐：硝酸钙、硝酸钾、'
        '磷酸二氢钾、硫酸镁，被公认为水培的起点。\n'
        '最佳场景：教学演示“植物无需土壤也能生长”；验证大量元素必需性；'
        '或作为理解离子平衡的最简模型。\n'
        '用法：按原方 1 g/L 硝酸钙 + 各 0.25 g/L 其余三种；现代使用时需另行补微量元素（原方没有）。\n'
        '注意：磷偏高（P₂O₅ 130）、钾偏低（K₂O 200），不适合长季果菜生产；'
        '只适合短期试验，长期用会出现钾不足。',
    'steiner_1961':
        'Steiner 1961 提出的“通用营养液”方法：先固定阴阳离子比例，再按需要的总离子浓度缩放。'
        '好处是改变 EC 时元素比例完全不变，非常适合做浓度梯度试验。\n'
        '最佳场景：研究 EC 对产量/品质的影响；需要“只改浓度不改比例”的对照试验；'
        '也可作为通用生产液使用。\n'
        '用法：标准浓度 EC 约 2.0（本系统实测 1.9）；做梯度时按 0.6/0.8/1.0/1.2 倍等比缩放。\n'
        '注意：硫很高（S 109），硫酸根会抬高 EC；高硬水地区要相应减少硫酸镁。',
    'hewitt_1966':
        'Hewitt 1966 的 Long Ashton 体系配方，英国经典研究用液。磷相对高、钾偏低，'
        '是为“保证任何元素都不成为限制因子”的平衡设计。\n'
        '最佳场景：营养诊断与缺素/毒害试验；微量元素研究；短期盆栽与砂培。\n'
        '用法：EC 约 1.6，全量使用；砂培时注意先冲洗石英砂。\n'
        '注意：钾只有约 151，果菜长期用会钾不足；本系统会提示 K/Ca 偏离常规区间。',
    'naaldwijk_cucumber':
        '荷兰 Naaldwijk 试验站（现 Wageningen BU Greenhouse Horticulture）的黄瓜标准液，'
        '是荷兰岩棉黄瓜生产的基础配方，后被商业营养液体系广泛沿用。\n'
        '最佳场景：荷兰式岩棉/椰糠黄瓜，高频率滴灌（每天 10~20 次），带排液回收。\n'
        '用法：EC 约 1.9~2.2；回收系统要按排液比例扣减，并监测钠累积。\n'
        '注意：含少量铵态氮用于稳 pH；pH 目标 5.5，靠酸而不是靠加铵来压。',
    'nl_greenhouse_1989':
        '荷兰温室园艺研究所 1989 年番茄配方，是欧洲长季番茄（10~11 个月）栽培的经典液。'
        '特点是高钙高钾、铵态氮只占 2% 左右，pH 稳定、果实硬度好。\n'
        '最佳场景：岩棉/椰糠长季番茄，冬季弱光+夏季强光的完整周期。\n'
        '用法：EC 2.0~2.5；冬季降到 2.0 保根系活力，夏季可到 2.5~3.0。\n'
        '注意：钾 373、钙 206 都高，必须严格分 A/B 桶；回收液钠超过 8 mmol/L 就要弃液。',
    'cooper_1979_nft':
        'Cooper 1979《The ABC of NFT》里的 NFT 专用液，磷给到 60 mg/L，是同类配方里最高的。'
        '原因是 NFT 根系只在薄薄一层液膜里，缓冲极小，磷必须保证随时可吸收。\n'
        '最佳场景：NFT（营养液膜技术）番茄；也适用于根垫很薄的浅液流系统。\n'
        '用法：EC 约 2.3，pH 5.5~6.5；流速保持 1~2 L/min 让液膜覆盖全部根系。\n'
        '注意：高磷会固定锌铁，长期用建议把锌提到 0.3、铁用 DTPA/EDDHA；'
        '停电超过 30 分钟根系就会缺氧，NFT 必须有备用泵。',
    'uf_ifas_stage1':
        '佛罗里达大学 IFAS 的番茄分阶段方案第一阶段（定植到第 1 穗坐住）。'
        '刻意把氮压到 70 mg/L、钾到 120，就是为了防止早期徒长（bullish growth）——'
        '徒长会让茎出现裂纹和凹槽，成为软腐病的入口，还会导致畸形果和大量脐腐。\n'
        '最佳场景：珍珠岩、岩棉、NFT 番茄的定植后前 3~5 周。\n'
        '用法：严格按 N 70 执行，宁可略稀；每周升一档到第 2 阶段（N 80、K₂O 145）。\n'
        '注意：原表假设灌溉水自带 Ca 40~60 mg/L，本系统把 Ca 全算进肥料，'
        '所以看到 N 会到 125；请在水质栏填水源 Ca，或自行把硝酸钙减到 Ca 目标 150 以下。',
    'uf_ifas_stage3':
        'IFAS 分阶段方案第 3 阶段（第 2 穗到第 3 穗坐住），N 100、K₂O 180，'
        '在“控旺”和“供果”之间过渡。这个阶段是脐腐和裂果的高发期，钙钾平衡最关键。\n'
        '最佳场景：珍珠岩/岩棉/NFT 番茄，第 2~3 穗开花坐果期。\n'
        '用法：与第 2 阶段（N 80、K₂O 145）衔接，每穗坐住后升一档；到第 4 阶段 Mg/S 也提高。\n'
        '注意：钾升得太快会拮抗钙，出现脐腐时先降钾或加硝酸钙，而不是继续加钾。',
    'uf_ifas_stage5':
        'IFAS 分阶段方案第 5 阶段（第 5 穗到拉秧），N 150、K₂O 240，是产量冲刺期的推荐值。'
        '整套方案的核心思想是“早期控氮、后期补钾”，避免佛罗里达高温高湿下的徒长与病害。\n'
        '最佳场景：珍珠岩/岩棉/NFT 番茄的采收中后期。\n'
        '用法：EC 约 1.7~2.0，pH 5.8~6.2；每采收一批按排液 EC 微调。\n'
        '注意：同第 1 阶段，Ca 已全额计入肥料；水质有钙时请填入本底，否则氮会偏高。',
    'yara_tomato_inert':
        'Yara/Nouryon/SQM/Eurofins 联合手册《Nutrient Solutions for Greenhouse Crops》第 5 版（2026）'
        '的番茄惰性基质配方，直接给出 A/B 桶 1000 L、100 倍浓缩的实物用量。'
        '特点是用氯化钙 60 mg/L 来“压氮补钙”——硝酸钙给多了氮会超，所以用氯化钙补剩余钙。\n'
        '最佳场景：岩棉、珍珠岩、浮石等惰性基质的现代温室番茄，配高频率滴灌和排液回收。\n'
        '用法：EC 目标 2.6（按盐估算约 2.3）；pH 5.5；A 桶放钙盐和铁螯合物，B 桶放磷硫和微肥。\n'
        '注意：氯离子约 43 mg/L，番茄可耐受但在盐渍化水源地区要核减；'
        'K₂O 431 偏高，务必分桶防止与钙沉淀。',
    'yara_tomato_organic':
        '同一手册的有机基质（椰糠/泥炭）版番茄配方。有机基质本身会矿化释放氮钾，'
        '所以肥料端比惰性基质低 10~20%，避免“基质矿化 + 肥料”双重供氮导致徒长。\n'
        '最佳场景：椰糠条、泥炭袋栽培的温室番茄；尤其连茬使用、基质已开始分解的情况。\n'
        '用法：EC 约 2.2，比惰性基质低 0.1~0.3；新椰糠要先缓冲（洗盐+补钙）。\n'
        '注意：椰糠钾高，容易干扰镁吸收，出现老叶脉间黄化要查镁而不是加氮。',
    'yara_tomato_soil':
        '同一手册的土壤栽培版。这里的数字是“肥料端还需要补多少”，'
        '因为土壤本身能提供大量钙和部分钾，所以浓度明显低于基质配方（N 143、CaO 仅 114）。\n'
        '最佳场景：温室土壤栽培 + 滴灌追肥，已做过土壤检测、有 1:2 浸提数据的田块。\n'
        '用法：先测土壤 EC、速效磷钾，把本底填进“水质/土壤本底”，系统会从目标里扣；'
        '土壤 EC>1.4 时先淋洗再追肥。\n'
        '注意：这是唯一按“土壤”场景标注的番茄配方，直接拿去配水培液会严重缺钙。',
    'yara_cucumber_inert':
        '同一手册的黄瓜惰性基质配方。黄瓜需氮高、坐果密，N 238、K₂O 373，'
        '但不额外加硫酸钾，硫靠硫酸镁带入。\n'
        '最佳场景：岩棉/椰糠温室黄瓜，采收期每天采果。\n'
        '用法：EC 约 1.8（目标 2.2）；结果期每天 12~20 次滴灌，保持 20% 排液。\n'
        '注意：黄瓜对钠敏感（根区上限 8 mmol/L），回收系统要盯紧钠。',
    'yara_cucumber_soil':
        '同一手册的黄瓜土壤版，直接给 A/B 桶实物用量。土壤能提供钙和部分钾，所以肥料端'
        '只有 N 121、K₂O 161、CaO 114。\n'
        '最佳场景：已做过土壤检测的温室黄瓜地，滴灌追肥。\n'
        '用法：每亩每次约 3.3 kg 肥料；土壤 EC 高于 1.4 先淋洗；速效钾超过 200 mg/kg 时减硝酸钾。\n'
        '注意：这是追肥量，不含基肥；连作老棚要额外关注钠和 EC 累积。',
    'yara_pepper_soil':
        '同一手册的甜椒土壤版。甜椒需钙在果菜里排前列，但土壤版只给 CaO 114，'
        '因为假设土壤交换钙充足——这个假设在沙土或新棚往往不成立。\n'
        '最佳场景：壤土/黏壤土温室甜椒，土壤交换钙 >1500 mg/kg 的地块。\n'
        '用法：每亩每次约 3.5 kg；若出现脐腐且土壤钙低，把硝酸钙提到 600~700。\n'
        '注意：沙质土、pH<5.5 的酸性土不要直接用这个土壤版。',
    'yara_eggplant_soil':
        '同一手册的茄子土壤版，用量与黄瓜土壤版一致。茄子对镁需求高，土壤本底不足时'
        '要把硫酸镁从 250 提到 370~450。\n'
        '最佳场景：温室茄子土壤栽培，对茄坐住后的追肥期。\n'
        '用法：每亩每次约 3.3 kg；每采收 2~3 批追一次，配合土壤 EC 监测。\n'
        '注意：茄子连作黄萎病重，营养液不能替代轮作或嫁接。',
    'yara_melon_soil':
        '同一手册的甜瓜土壤版，硝酸钙降到 320、硝酸钾升到 400，整体更偏钾，'
        '适合膨瓜期提糖。\n'
        '最佳场景：温室甜瓜土壤栽培，网纹形成到成熟期。\n'
        '用法：每亩每次约 3.1 kg；成熟前 10 天停肥控水提糖。\n'
        '注意：甜瓜对 EC 敏感，土壤 EC 超过 1.5 就先淋洗再追肥。',
    'yara_pepper_inert':
        '同一手册的甜椒惰性基质配方。甜椒是“高钙作物”，CaO 给到 286（≈Ca 204），'
        '因为果实表皮薄、钙不足立刻脐腐；K₂O 则控制在中等的 312，避免钾压钙。\n'
        '最佳场景：岩棉/椰糠彩椒长季栽培，采收期 6 个月以上。\n'
        '用法：EC 约 1.9；坐果期保持钙水平，不要为了增甜盲目提钾。\n'
        '注意：手册额外用 4 kg 硫酸钾补硫；缺镁时把硫酸镁换成硝酸镁。',
    'yara_eggplant_inert':
        '同一手册的茄子惰性基质配方。茄子对镁需求特别高（MgO 98，≈Mg 59），'
        '所以手册用硝酸镁 26 kg 额外补镁，同时 CaO 只给 186——茄子对钙的耐受不如甜椒。\n'
        '最佳场景：岩棉/椰糠温室茄子，对茄坐住后的盛果期。\n'
        '用法：EC 约 1.8；硝酸镁既补镁又补氮，计算时注意氮会一起上去。\n'
        '注意：镁钙比偏高，长期用要监测钙是否被拮抗（叶缘坏死）。',
    'yara_melon_inert':
        '同一手册的甜瓜惰性基质配方。甜瓜镁需求很低（MgO 54，≈Mg 33），'
        '所以硫酸镁只用 340，硫也随之降到 45；氮钾偏高支持快速膨果（N 237、K₂O 369）。\n'
        '最佳场景：网纹甜瓜、厚皮甜瓜的岩棉/椰糠栽培。\n'
        '用法：EC 约 1.8；网纹形成期到采收前控水提糖，EC 可升到 2.2~2.5。\n'
        '注意：镁给得少，若水源是 RO 水且不补镁，后期易出现老叶黄化。',
}


def _ensure_builtins(conn, farm_id):
    """按名称逐条播种/补元数据。

    builtin_version 与当前版本一致时，只补元数据、不动养分值（保留用户修改）；
    版本落后说明是内置数据修订，此时整行刷新，把校正后的元素含量写进库。
    """
    now = datetime.datetime.now().isoformat(timespec='seconds')
    refreshed = 0
    for m in BUILTIN_MATERIALS:
        row = conn.execute('SELECT * FROM fertilizer_materials WHERE farm_id=? AND name=?',
                           (farm_id, m['name'])).fetchone()
        vals = _material_values(m)
        meta = (float(m.get('n_no3') or 0), float(m.get('n_nh4') or 0),
                float(m.get('n_amide') or 0), float(m.get('cl') or 0), float(m.get('na') or 0),
                m.get('use_tags') or 'fertigation', float(m.get('purity') or 100),
                m.get('solubility') or '高', m.get('source') or '', BUILTIN_VERSION)
        if not row:
            conn.execute(
                'INSERT INTO fertilizer_materials('
                'id,farm_id,name,formula,category,state,n,p,k,ca,mg,s,fe,mn,zn,cu,b,mo,'
                'n_no3,n_nh4,n_amide,cl,na,use_tags,purity,solubility,source,builtin_version,'
                'note,builtin,created_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1,?)',
                (uuid.uuid4().hex, farm_id, m['name'], m.get('formula', ''), m.get('category', '其他'),
                 m.get('state', '固体'), *vals, *meta, m.get('note', ''), now))
        elif row['builtin']:
            stale = row['builtin_version'] != BUILTIN_VERSION
            vals_changed = any(abs(float(row[k] or 0) - vals[i]) > 1e-6
                               for i, k in enumerate(NUTRIENTS))
            if stale and (vals_changed or row['formula'] != m.get('formula', '')
                          or (row['note'] or '') != m.get('note', '')):
                conn.execute(
                    'UPDATE fertilizer_materials SET n=?,p=?,k=?,ca=?,mg=?,s=?,fe=?,mn=?,zn=?,'
                    'cu=?,b=?,mo=?,n_no3=?,n_nh4=?,n_amide=?,cl=?,na=?,use_tags=?,purity=?,'
                    'solubility=?,source=?,builtin_version=?,formula=?,category=?,note=? '
                    'WHERE id=? AND farm_id=?',
                    (*vals, *meta, m.get('formula', ''), m.get('category', '其他'),
                     m.get('note', ''), row['id'], farm_id))
                refreshed += 1
            # 版本已是最新时不再做任何写回：用户手动改过的内置原料
            # （cl/purity/use_tags/ solubility…）必须保留，否则每次 GET 都会把修改抹掉。
            # 以前这里还有一条 meta_old != meta 就全量重置的分支，只读成员打开页面也会触发。
    conn.commit()
    return refreshed


def preset_recipe_id(farm_id, key):
    """内置配方 id 必须按农场隔离：id 是全局主键，跨农场同名会 INSERT 冲突。"""
    return 'preset_%s_%s' % (str(farm_id)[:8], key)


def _is_preset_rid(rid):
    return str(rid or '').startswith('preset_')


async def _json_body_obj(request):
    """解析配方请求体；非 JSON 对象直接 400（之前 body=[] / "x" 会 500）"""
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(400, '请求体不是合法的 JSON')
    if not isinstance(body, dict):
        raise HTTPException(400, '请求体必须是 JSON 对象')
    return body


def _ensure_preset_recipes(conn, farm_id):
    """把内置权威配方播种成“已发布”配方，farm 内幂等。"""
    now = datetime.datetime.now().isoformat(timespec='seconds')
    mats = {r['name']: dict(r) for r in conn.execute(
        'SELECT * FROM fertilizer_materials WHERE farm_id=? AND deleted_at IS NULL',
        (farm_id,)).fetchall()}
    for p in FORMULA_PRESETS:
        rid = preset_recipe_id(farm_id, p['key'])
        row = conn.execute('SELECT * FROM fertilizer_recipes WHERE id=? AND farm_id=?',
                           (rid, farm_id)).fetchone()
        if row and row['created_by'] != '系统内置':
            continue
        snaps, targets, _missing, _basis = _preset_payload(p, mats)
        if not snaps:
            continue
        note = p['note'] + '\n来源：' + p['source']
        if p['key'] in LIT_TARGET_NOTES:
            note += '\n' + LIT_TARGET_NOTES[p['key']]
        targets_json = json.dumps(targets, ensure_ascii=False)
        _, _, pmode = PRESET_META.get(p['key'], ('', '', 'hydroponic'))
        soil = pmode == 'soil'
        common = (p['name'], p['stage'], 2500 if soil else 1000)
        area = 1 if soil else 0
        water_m3 = 2.5 if soil else 0
        plants = 2200 if soil else 0
        days = 7 if soil else 0
        if row:
            same = (row['name'] == common[0] and row['stage'] == common[1]
                    and (row['mode'] or 'soil') == pmode
                    and abs(float(row['area_mu'] or 0) - area) < 1e-9
                    and (row['targets'] or '') == targets_json and (row['note'] or '') == note)
            if not same:
                conn.execute(
                    'UPDATE fertilizer_recipes SET name=?,stage=?,water_l=?,mode=?,targets=?,'
                    'note=?,apply_method=?,area_mu=?,water_per_mu_m3=?,plants_per_mu=?,'
                    'frequency_days=?,updated_at=? WHERE id=? AND farm_id=?',
                    (*common, pmode, targets_json, note, '冲施' if soil else '滴灌',
                     area, water_m3, plants, days, now, rid, farm_id))
                _replace_items(conn, farm_id, rid, snaps)
            continue
        conn.execute(
            'INSERT INTO fertilizer_recipes('
            'id,farm_id,name,stage,water_l,targets,mode,area_mu,water_per_mu_m3,dilution,'
            'plants_per_mu,frequency_days,apply_method,tolerance_pct,context,version,status,'
            'updated_by,updated_at,note,created_by,created_at,approved_by,approved_at) '
            'VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1,\'approved\',?,?,?,?,?,?,?)',
            (rid, farm_id, *common, targets_json, pmode,
             area, water_m3, 1, plants, days,
             '冲施' if soil else '滴灌', 15, json.dumps(_context({}), ensure_ascii=False),
             '系统内置', now, note, '系统内置', now, '系统内置', now))
        _replace_items(conn, farm_id, rid, snaps)
    conn.commit()


def _row_dict(row):
    return dict(row) if row else None


def _get_material(conn, farm_id, material_id):
    # 软删除的原料仍可用于旧配方保存/复制；列表页不展示。
    # 非字符串 ID（dict/list）以前会被直接绑进 SQL 参数 → 500（审计 16.2 #19）。
    if not isinstance(material_id, str) or not material_id.strip():
        raise HTTPException(400, '原料标识格式不正确')
    return conn.execute('SELECT * FROM fertilizer_materials WHERE id=? AND farm_id=?',
                        (material_id.strip(), farm_id)).fetchone()


def _text_field(body, key, default='', label=None):
    """取文本字段；int/dict 等非字符串一律 400（以前 .strip() 会抛 AttributeError）"""
    v = body.get(key)
    if v is None:
        return default
    if not isinstance(v, str):
        raise HTTPException(400, '%s应为文本' % (label or key))
    return v.strip() or default


def _tags(m):
    return [x.strip() for x in str(m.get('use_tags') or 'fertigation').split(',') if x.strip()]


def _is_fertigation(m):
    tags = _tags(m)
    return 'fertigation' in tags or 'drip' in tags


def _targets(stage, supplied):
    base = dict(STAGE_TARGETS.get(stage) or STAGE_TARGETS['通用'])
    # 列表型目标以前被静默忽略，用户以为用了自定义目标（审计 16.3）
    if supplied is not None and not isinstance(supplied, dict):
        raise HTTPException(400, '目标值必须是对象，例如 {"n": 160, "k": 240}')
    if isinstance(supplied, dict):
        for k in NUTRIENTS:
            if k not in supplied or supplied[k] in (None, ''):
                continue
            if isinstance(supplied[k], dict):
                v = supplied[k].get('target', supplied[k].get('min', supplied[k].get('max')))
            else:
                v = supplied[k]
            try:
                v = float(v)
            except (TypeError, ValueError):
                raise HTTPException(400, '目标含量必须是数字')
            if not math.isfinite(v):
                raise HTTPException(400, '目标含量必须是有限数字')
            if v < 0:
                raise HTTPException(400, '目标含量不能为负数')
            if v > TARGET_MAX.get(k, 1000):
                raise HTTPException(400, '目标 %s 超过合理上限 %s，请核对单位' %
                                    (NUTRIENT_LABELS.get(k, k), TARGET_MAX.get(k, 1000)))
            base[k] = round(v, 4)
    return base


def _context(body):
    raw = body.get('context') if isinstance(body.get('context'), dict) else {}
    allowed = ('water_ca', 'water_mg', 'water_hco3', 'water_ec', 'soil_p', 'soil_k', 'soil_ec')
    out = {}
    for k in allowed:
        v = raw.get(k)
        if v in (None, ''):
            out[k] = 0.0
            continue
        try:
            out[k] = max(float(v), 0)
        except (TypeError, ValueError):
            raise HTTPException(400, '水质/土壤本底必须是数字')
        if not math.isfinite(out[k]):
            raise HTTPException(400, '水质/土壤本底必须是有限数字')
    return out


def _range(target, key, tolerance_pct):
    if key == 's':
        return None
    tol = max(float(tolerance_pct or 15), 0) / 100.0
    if key in MICRO:
        tol = max(tol, 0.30)
    return {'min': round(target * (1 - tol), 3), 'max': round(target * (1 + tol), 3)}


def _profile(items, targets, *, water_l, mode='soil', area_mu=0, water_per_mu_m3=0,
             dilution=1, plants_per_mu=0, frequency_days=0, tolerance_pct=15,
             context=None, apply_method='滴灌'):
    context = context or {}
    dilution = max(float(dilution or 1), 1.0)
    water_l = max(float(water_l or 0), 0.0)
    stock_actual = {k: 0.0 for k in NUTRIENTS}
    forms = {'n_no3': 0.0, 'n_nh4': 0.0, 'n_amide': 0.0}
    cl = 0.0
    na = 0.0
    total_stock_mg = 0.0
    soluble_stock_mg = 0.0
    out_items = []
    for it in items:
        amount = float(it.get('amount') or 0)
        # 有效成分：标称含量 × 纯度。以前 purity 只存不用，74% 的氯化钙会按 100% 计算，超量投肥。
        purity = float(it.get('purity') or 100) / 100.0
        purity = min(max(purity, 0.0), 1.0)
        effective = amount * purity
        total_stock_mg += amount
        tags = str(it.get('use_tags') or 'fertigation')
        if 'fertigation' in tags or 'drip' in tags:
            soluble_stock_mg += effective
        contribution = {}
        for k in NUTRIENTS:
            v = effective * float(it.get(k) or 0) / 100.0
            stock_actual[k] += v
            contribution[k] = round(v / dilution, 3)
        for f in forms:
            forms[f] += effective * float(it.get(f) or 0) / 100.0
        cl += effective * float(it.get('cl') or 0) / 100.0
        na += effective * float(it.get('na') or 0) / 100.0
        item = dict(it)
        item['contribution'] = contribution
        item['grams_tank'] = round(amount * water_l / 1000.0 / dilution, 2)
        out_items.append(item)

    actual = {k: round(stock_actual[k] / dilution, 3) for k in NUTRIENTS}
    actual_cl = round(cl / dilution, 3)
    actual_na = round(na / dilution, 3)
    n_forms = {k: round(v / dilution, 3) for k, v in forms.items()}
    n_forms['other'] = round(max(actual['n'] - sum(n_forms.values()), 0), 3)
    total_mg_l = total_stock_mg / dilution
    total_g_l = total_mg_l / 1000.0
    soluble_g_l = (soluble_stock_mg / dilution) / 1000.0
    ec_est = round(soluble_g_l * 0.85, 2)
    targets_eff = dict(targets)
    targets_eff['ca'] = max(float(targets.get('ca') or 0) - float(context.get('water_ca') or 0), 0)
    targets_eff['mg'] = max(float(targets.get('mg') or 0) - float(context.get('water_mg') or 0), 0)
    targets_eff = {k: round(float(targets_eff.get(k) or 0), 4) for k in NUTRIENTS}
    ranges = {k: _range(targets_eff[k], k, tolerance_pct) for k in NUTRIENTS}
    diff = {k: round(actual[k] - targets_eff[k], 3) for k in NUTRIENTS}
    ratio = {}
    for k in NUTRIENTS:
        if k == 's' or targets_eff[k] <= 0:
            ratio[k] = None
        else:
            ratio[k] = round(actual[k] / targets_eff[k], 3)

    dry_percent = {k: (round(stock_actual[k] / total_stock_mg * 100, 3) if total_stock_mg > 0 else 0)
                   for k in NUTRIENTS}
    grade_text = '%s-%s-%s' % (
        ('%.1f' % dry_percent['n']).rstrip('0').rstrip('.'),
        ('%.1f' % dry_percent['p']).rstrip('0').rstrip('.'),
        ('%.1f' % dry_percent['k']).rstrip('0').rstrip('.'))

    per_mu_water_l = float(water_per_mu_m3 or 0) * 1000.0
    per_mu_kg = total_stock_mg * float(water_per_mu_m3 or 0) / 1000.0 / dilution
    g_per_plant = (per_mu_kg * 1000.0 / float(plants_per_mu)) if float(plants_per_mu or 0) > 0 else 0
    total_g_tank = total_stock_mg * water_l / 1000.0 / dilution
    total_kg_tank = total_g_tank / 1000.0
    # 按面积配方的整棚用量：与 per_mu_kg 同口径，避免“整罐”和“每亩”对不上
    total_kg_plot = (per_mu_kg * float(area_mu or 0)) if float(area_mu or 0) > 0 else total_kg_tank

    tanks = {'a': {'items': [], 'total_g': 0.0}, 'b': {'items': [], 'total_g': 0.0}}
    for it in out_items:
        name = str(it.get('material_name') or '')
        cat = str(it.get('category') or '')
        tags = str(it.get('use_tags') or '')
        is_b = ('磷' in name or '硫酸' in name or '微量元素' in cat or
                'EDTA' in name or 'EDDHA' in name or 'DTPA' in name or
                '硼' in name or '钼' in name or '磷酸' in name or '硫酸' in cat)
        if 'basal' in tags and 'fertigation' not in tags:
            is_b = True
        key = 'b' if is_b else 'a'
        gram = it['grams_tank']
        tanks[key]['items'].append({'material_name': name, 'amount': it['amount'], 'grams_tank': gram})
        tanks[key]['total_g'] = round(tanks[key]['total_g'] + gram, 2)

    warnings = []
    if mode == 'soil' and (float(area_mu or 0) <= 0 or float(water_per_mu_m3 or 0) <= 0):
        warnings.append('还没填施用面积或每亩用水量，无法判断每亩实际用肥量。')
    if mode == 'soil' and per_mu_kg > SOIL_KG_LIMIT:
        warnings.append('按当前面积/水量折合 %.2f kg/亩/次，超过土培建议上限 %.0f kg/亩，请减量或加大水量。'
                        % (per_mu_kg, SOIL_KG_LIMIT))
    if total_g_l > 3:
        warnings.append('成品总投料约 %.2f g/L，盐分较高；先小面积试，避免烧根。' % total_g_l)
    if ec_est > (3.5 if mode == 'hydroponic' else 3.0):
        warnings.append('估算 EC 约 %.2f mS/cm，偏高；请稀释或减少用量。' % ec_est)
    if actual_cl > 150:
        warnings.append('氯离子约 %.0f mg/L，偏高；番茄敏感期慎用含氯化肥。' % actual_cl)
    if actual_na > 100:
        warnings.append('钠离子约 %.0f mg/L，偏高；注意盐渍化。' % actual_na)
    if actual['n'] > 0 and n_forms['n_nh4'] / actual['n'] > 0.15:
        warnings.append('铵态氮占总氮 %.0f%%，偏高；低温/苗期易拮抗钙镁，建议降低铵态比例。'
                        % (n_forms['n_nh4'] / actual['n'] * 100))
    if n_forms['n_amide'] > 0:
        warnings.append('含酰胺态氮（尿素/碳铵），需提前 3~7 天或按 0.6 折算；不要与碱性农药混。')
    if actual['ca'] > 0:
        ca_total = actual['ca'] + float(context.get('water_ca') or 0)
        mg_total = actual['mg'] + float(context.get('water_mg') or 0)
        k_ca = actual['k'] / ca_total if ca_total > 0 else 0
        mg_ca = mg_total / ca_total if ca_total > 0 else 0
        if k_ca > 2.5 or k_ca < 1.0:
            warnings.append('K₂O/CaO 比约 %.2f，偏离番茄常用 1.0~1.7，注意钙钾拮抗。' % k_ca)
        if mg_ca > 0.6 or mg_ca < 0.2:
            warnings.append('MgO/CaO 比约 %.2f，偏离番茄常用 0.2~0.6，注意镁钙平衡。' % mg_ca)
        # 阈值按元素口径定的（Ca×S>35000、Ca×P>30000），换成氧化物后要同比例缩放：
        # CaO = Ca×1.399，P₂O₅ = P×2.291、S 不变 → 35000/1.399≈25000、30000/(1.399×2.291)≈9360
        if actual['ca'] * actual['s'] > 25000 or actual['ca'] * actual['p'] > 9360:
            warnings.append('钙与磷/硫浓度较高，可能生成沉淀：务必分 A/B 桶，先分别溶解，稀释后混合。')
    if any('basal' in _tags(it) and not _is_fertigation(it) for it in items):
        warnings.append('配方含基施类原料（石灰/石膏/过磷酸钙/普通复合肥等），不能直接进滴灌；请改用可溶原料。')
    if float(context.get('water_hco3') or 0) > 200:
        warnings.append('水源 HCO₃⁻ 约 %.0f mg/L，偏硬；建议酸化或监测 pH，避免钙镁沉淀。'
                        % float(context.get('water_hco3')))
    if float(context.get('water_ec') or 0) > 1.5:
        warnings.append('水源 EC 约 %.2f mS/cm，偏高；计算施肥量时要扣除水源盐分。'
                        % float(context.get('water_ec')))
    if float(context.get('soil_p') or 0) > 60:
        warnings.append('土壤速效磷约 %.0f mg/kg，偏高；目标磷可适当下调，避免固定锌铁。'
                        % float(context.get('soil_p')))
    if float(context.get('soil_k') or 0) > 200:
        warnings.append('土壤速效钾约 %.0f mg/kg，偏高；目标钾可适当下调。'
                        % float(context.get('soil_k')))
    if float(context.get('soil_ec') or 0) > 1.5:
        warnings.append('土壤 EC 约 %.2f mS/cm，偏高；先确认是否盐渍化，再决定冲施量。'
                        % float(context.get('soil_ec')))

    return {
        'items': out_items,
        'actual': actual,
        'stock_actual': {k: round(v, 3) for k, v in stock_actual.items()},
        'targets': {k: round(float(targets.get(k) or 0), 4) for k in NUTRIENTS},
        'targets_effective': targets_eff,
        'ranges': ranges,
        'diff': diff,
        'ratio': ratio,
        'n_forms': n_forms,
        'cl': actual_cl,
        'na': actual_na,
        'dry_percent': dry_percent,
        'grade_text': grade_text,
        'total_mg_l': round(total_mg_l, 3),
        'total_g_l': round(total_g_l, 4),
        'stock_g_l': round(total_stock_mg / 1000.0, 4),
        'soluble_salt_g_l': round(soluble_g_l, 4),
        'ec_est': ec_est,
        'total_g_tank': round(total_g_tank, 2),
        'total_kg_tank': round(total_kg_tank, 4),
        'per_mu_water_l': round(per_mu_water_l, 2),
        'per_mu_kg': round(per_mu_kg, 2),
        'total_kg_plot': round(total_kg_plot, 2),
        'g_per_plant': round(g_per_plant, 2),
        'over_soil_limit': bool(mode == 'soil' and per_mu_kg > SOIL_KG_LIMIT),
        'tanks': tanks,
        'context': context,
        'warnings': warnings,
        'water_l': water_l,
        'mode': mode,
        'dilution': dilution,
        'area_mu': float(area_mu or 0),
        'water_per_mu_m3': float(water_per_mu_m3 or 0),
        'plants_per_mu': float(plants_per_mu or 0),
        'frequency_days': float(frequency_days or 0),
        'tolerance_pct': float(tolerance_pct or 15),
        'apply_method': apply_method,
    }


def _material_snapshot(mat):
    out = {'material_id': mat['id'], 'material_name': mat['name'],
           'category': mat['category'] or '', 'use_tags': mat['use_tags'] or 'fertigation',
           'solubility': mat['solubility'] or '高',
           # 纯度必须随快照走：_profile 用它把标称含量折成有效成分，
           # 漏传会让 74% 的氯化钙按 100% 计算（多投 26%）。
           'purity': float(mat['purity'] or 100) if 'purity' in mat.keys() else 100.0}
    for k in NUTRIENTS:
        out[k] = mat[k] or 0
    for k in ('n_no3', 'n_nh4', 'n_amide', 'cl', 'na'):
        out[k] = mat[k] or 0
    return out


def _recipe_out(recipe, items, water_l=None, compact=False):
    targets = json.loads(recipe['targets'] or '{}') if isinstance(recipe['targets'], str) else (recipe['targets'] or {})
    context = json.loads(recipe['context'] or '{}') if isinstance(recipe['context'], str) else (recipe['context'] or {})
    profile = _profile(
        items, targets, water_l=water_l if water_l is not None else recipe['water_l'],
        mode=recipe['mode'] or 'soil', area_mu=recipe['area_mu'] or 0,
        water_per_mu_m3=recipe['water_per_mu_m3'] or 0, dilution=recipe['dilution'] or 1,
        plants_per_mu=recipe['plants_per_mu'] or 0, frequency_days=recipe['frequency_days'] or 0,
        tolerance_pct=recipe['tolerance_pct'] or 15, context=context,
        apply_method=recipe['apply_method'] or '滴灌')
    rid = recipe['id'] or ''
    # 新格式：preset_<farm8>_<key>；兼容旧格式 preset_<key>
    key = ''
    if rid.startswith('preset_'):
        rest = rid[len('preset_'):]
        key = rest.split('_', 1)[1] if '_' in rest else rest
    family, crop, preset_mode = PRESET_META.get(key, ('', '', ''))
    preset = next((p for p in FORMULA_PRESETS if p['key'] == key), None) if key else None
    compact_items = [{'material_id': it.get('material_id'), 'material_name': it.get('material_name'),
                      'amount': it.get('amount')} for it in items]
    # 预设配方的文献目标与差距：让「配方 vs 文献」可读，目标不再等于实际
    lit = LIT_TARGETS.get(key)
    lit_gap = None
    if lit:
        lit_gap = {k: round((float(profile['actual'].get(k) or 0) - float(tv)) / float(tv) * 100, 1)
                   for k, tv in lit.items() if float(tv or 0) > 0}
    if compact:
        for k in ('items', 'stock_actual', 'ranges', 'ratio', 'diff', 'targets_effective',
                  'dry_percent', 'per_mu_water_l'):
            profile.pop(k, None)
    else:
        profile['items'] = items
    return {
        'id': recipe['id'], 'name': recipe['name'], 'stage': recipe['stage'],
        'mode': recipe['mode'] or 'soil', 'water_l': recipe['water_l'],
        'area_mu': recipe['area_mu'] or 0, 'water_per_mu_m3': recipe['water_per_mu_m3'] or 0,
        'dilution': recipe['dilution'] or 1, 'plants_per_mu': recipe['plants_per_mu'] or 0,
        'frequency_days': recipe['frequency_days'] or 0,
        'apply_method': recipe['apply_method'] or '滴灌',
        'tolerance_pct': recipe['tolerance_pct'] or 15, 'note': recipe['note'] or '',
        'version': recipe['version'] or 1, 'status': recipe['status'] or 'draft',
        'approved_version': recipe['approved_version'],
        'created_by': recipe['created_by'] or '', 'created_at': recipe['created_at'] or '',
        'updated_by': recipe['updated_by'] or '', 'updated_at': recipe['updated_at'] or '',
        'approved_by': recipe['approved_by'] or '', 'approved_at': recipe['approved_at'] or '',
        'is_preset': bool(key), 'family': family, 'crop': crop,
        'description': PRESET_DESC.get(key, ''), 'source': (preset or {}).get('source', ''),
        'lit_targets': lit, 'lit_gap_pct': lit_gap,
        'lit_note': LIT_TARGET_NOTES.get(key, ''),
        'targets_basis': ('literature' if lit else ('derived' if key else 'custom')),
        'items': compact_items,
        'profile': profile,
        'context': context,
    }


def _items(conn, farm_id, recipe_id):
    return [dict(r) for r in conn.execute(
        'SELECT * FROM fertilizer_recipe_items WHERE farm_id=? AND recipe_id=? ORDER BY rowid',
        (farm_id, recipe_id)).fetchall()]


def _validate_material_name(conn, farm_id, name, exclude_id=''):
    row = conn.execute('SELECT 1 FROM fertilizer_materials WHERE farm_id=? AND name=? AND id<>?',
                       (farm_id, name, exclude_id)).fetchone()
    if row:
        raise HTTPException(400, '原料名称已存在')


def _material_from_body(body):
    name = (body.get('name') or '').strip()
    if not name:
        raise HTTPException(400, '请填写原料名称')
    vals = {}
    for k in NUTRIENTS:
        v = body.get(k)
        if v in (None, ''):
            vals[k] = 0.0
            continue
        try:
            vals[k] = float(v)
        except (TypeError, ValueError):
            raise HTTPException(400, '养分含量必须是数字')
        if vals[k] < 0 or vals[k] > 100:
            raise HTTPException(400, '养分含量必须在 0~100% 之间')
    if sum(vals.values()) > 100.5:
        raise HTTPException(400, 'N/P₂O₅/K₂O/CaO/MgO/S/微量元素合计不能超过 100%，请核对')
    forms = {}
    for k in ('n_no3', 'n_nh4', 'n_amide'):
        raw = body.get(k)
        try:
            forms[k] = max(float(raw), 0) if raw not in (None, '') else 0.0
        except (TypeError, ValueError):
            raise HTTPException(400, '氮形态含量必须是数字')
        if forms[k] > 100:
            raise HTTPException(400, '氮形态含量不能超过 100%')
    if sum(forms.values()) > float(vals['n'] or 0) + 0.5:
        raise HTTPException(400, '硝态+铵态+酰胺态氮之和不能超过总氮')
    cl = body.get('cl')
    na = body.get('na')
    try:
        cl = max(float(cl), 0) if cl not in (None, '') else 0.0
        na = max(float(na), 0) if na not in (None, '') else 0.0
    except (TypeError, ValueError):
        raise HTTPException(400, 'Cl/Na 含量必须是数字')
    if cl > 100 or na > 100:
        raise HTTPException(400, 'Cl/Na 含量不能超过 100%')
    tags_raw = body.get('use_tags') or 'fertigation'
    if isinstance(tags_raw, list):
        tags = [str(x).strip() for x in tags_raw if str(x).strip()]
    else:
        tags = [x.strip() for x in str(tags_raw).split(',') if x.strip()]
    tags = [x for x in tags if x in USE_TAGS] or ['fertigation']
    sol = (body.get('solubility') or '高').strip()
    if sol not in ('高', '中', '低'):
        sol = '高'
    purity = body.get('purity')
    try:
        purity = max(min(float(purity if purity not in (None, '') else 100), 100), 0)
    except (TypeError, ValueError):
        purity = 100
    return {
        'name': name, 'vals': vals, 'forms': forms, 'cl': cl, 'na': na,
        'use_tags': ','.join(dict.fromkeys(tags)), 'solubility': sol, 'purity': purity,
        'formula': (body.get('formula') or '').strip(),
        'category': (body.get('category') or '其他').strip(),
        'state': (body.get('state') or '固体').strip(),
        'source': _text_field(body, 'source', '自定义'),
        'note': _text_field(body, 'note'),
    }


def _insert_version(conn, farm_id, rid, version, snapshot, user_id):
    conn.execute(
        'INSERT INTO fertilizer_recipe_versions(id,farm_id,recipe_id,version,snapshot,updated_by,created_at) '
        'VALUES(?,?,?,?,?,?,?)',
        (uuid.uuid4().hex, farm_id, rid, version,
         json.dumps(snapshot, ensure_ascii=False), user_id,
         datetime.datetime.now().isoformat(timespec='seconds')))


def _snapshot(recipe_row, items, profile):
    return {
        'recipe': {k: recipe_row[k] for k in recipe_row.keys()
                   if k in ('id', 'name', 'stage', 'mode', 'water_l', 'area_mu', 'water_per_mu_m3',
                            'dilution', 'plants_per_mu', 'frequency_days', 'apply_method',
                            'tolerance_pct', 'note', 'version', 'status', 'created_by', 'created_at')},
        'items': [{k: it.get(k) for k in ('material_id', 'material_name', 'amount', 'unit',
                                          'n', 'p', 'k', 'ca', 'mg', 's', 'fe', 'mn', 'zn', 'cu', 'b', 'mo',
                                          'n_no3', 'n_nh4', 'n_amide', 'cl', 'na', 'use_tags', 'solubility')}
                  for it in items],
        'profile': profile,
    }


def _str_field(body, key, default='', label=None):
    """取字符串字段；非字符串（数字/对象/列表）直接 400，避免 .strip() 抛 AttributeError"""
    v = body.get(key)
    if v is None or v == '':
        return default
    if not isinstance(v, str):
        raise HTTPException(400, '%s必须是文本' % (label or key))
    return v.strip()


def _parse_recipe_body(body):
    name = _str_field(body, 'name', label='配方名称')
    if not name:
        raise HTTPException(400, '请填写配方名称')
    if len(name) > 80:
        raise HTTPException(400, '配方名称不能超过 80 个字符')
    stage = _str_field(body, 'stage', '通用', label='生长阶段')
    if stage not in STAGES:
        raise HTTPException(400, '生长阶段不合法')
    mode = _str_field(body, 'mode', 'soil', label='模式')
    if mode not in MODES:
        raise HTTPException(400, '模式只能是土培或水培参考')
    method = _str_field(body, 'apply_method', '滴灌', label='施用方式')
    if method not in APPLY_METHODS:
        raise HTTPException(400, '施用方式不合法')

    def positive(key, default, minimum=0, maximum=10000000):
        """数值标量：有限 + 下限 + 上限。

        审计 2026-11-30 M2：以前只有 isfinite 无上限，water_l=1e308 与
        amount=1e308 相乘得 inf，响应序列化直接 500。
        """
        try:
            v = float(body.get(key) if body.get(key) not in (None, '') else default)
        except (TypeError, ValueError):
            raise HTTPException(400, '%s 必须是数字' % key)
        if not math.isfinite(v):
            raise HTTPException(400, '%s 必须是有限数字' % key)
        if v < minimum:
            raise HTTPException(400, '%s 不能小于 %s' % (key, minimum))
        if v > maximum:
            raise HTTPException(400, '%s 过大（最多 %s）' % (key, maximum))
        return v

    water_l = positive('water_l', 1000, 0.1)
    area_mu = positive('area_mu', 0, 0)
    water_per_mu_m3 = positive('water_per_mu_m3', 0, 0)
    dilution = positive('dilution', 1, 1)
    plants_per_mu = positive('plants_per_mu', 0, 0)
    frequency_days = positive('frequency_days', 0, 0)
    tolerance_pct = positive('tolerance_pct', 15, 5)
    if tolerance_pct > 60:
        raise HTTPException(400, '目标容差不能超过 60%')
    targets = _targets(stage, body.get('targets'))
    context = _context(body)
    items = body.get('items') or []
    if not isinstance(items, list):
        raise HTTPException(400, '配方原料必须是列表')
    return {'name': name, 'stage': stage, 'mode': mode, 'apply_method': method,
            'water_l': water_l, 'area_mu': area_mu, 'water_per_mu_m3': water_per_mu_m3,
            'dilution': dilution, 'plants_per_mu': plants_per_mu,
            'frequency_days': frequency_days, 'tolerance_pct': tolerance_pct,
            'targets': targets, 'context': context, 'items': items,
            'note': _text_field(body, 'note')}


def _replace_items(conn, farm_id, recipe_id, items):
    conn.execute('DELETE FROM fertilizer_recipe_items WHERE farm_id=? AND recipe_id=?',
                 (farm_id, recipe_id))
    for it in items:
        if not isinstance(it, dict):
            raise HTTPException(400, '配方原料格式不正确')
        try:
            amount = float(it.get('amount') or 0)
        except (TypeError, ValueError):
            raise HTTPException(400, '原料用量必须是数字')
        if not math.isfinite(amount):
            raise HTTPException(400, '原料用量必须是有限数字')
        if amount > 10000000:
            raise HTTPException(400, '原料用量过大（最多 10000000）')
        if amount <= 0:
            continue
        mat = _get_material(conn, farm_id, it.get('material_id'))
        if not mat:
            raise HTTPException(400, '原料不存在或不属于当前农场')
        snap = _material_snapshot(mat)
        conn.execute(
            'INSERT INTO fertilizer_recipe_items('
            'id,farm_id,recipe_id,material_id,material_name,amount,unit,'
            'n,p,k,ca,mg,s,fe,mn,zn,cu,b,mo,n_no3,n_nh4,n_amide,cl,na,use_tags,solubility,purity) '
            'VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
            (uuid.uuid4().hex, farm_id, recipe_id, snap['material_id'], snap['material_name'],
             amount, 'mg/L', *[snap[k] for k in NUTRIENTS],
             snap['n_no3'], snap['n_nh4'], snap['n_amide'], snap['cl'], snap['na'],
             snap['use_tags'], snap['solubility'], snap.get('purity', 100)))


def _active_materials(conn, farm_id):
    return [dict(r) for r in conn.execute(
        'SELECT * FROM fertilizer_materials WHERE farm_id=? AND deleted_at IS NULL '
        'ORDER BY builtin DESC, category, name', (farm_id,)).fetchall()]


def _solve(targets, materials, context, dilution=1):
    """贪心反算：Ca→P→Mg→K→N→微肥；S 只显示。返回 stock 用量。"""
    by_name = {m['name']: m for m in materials}
    usable = [m for m in materials if _is_fertigation(m)]
    chosen = []

    def add(mat, final_amount):
        if mat and final_amount > 0:
            chosen.append((mat, final_amount * dilution))

    def first(names, pred=None):
        # 名称命中也必须满足 pred（该养分 > 0），否则 0% 含量会导致后面积 0 除法 500
        for n in names:
            m = by_name.get(n)
            if m and _is_fertigation(m) and (pred is None or pred(m)):
                return m
        for m in usable:
            if pred and pred(m):
                return m
        return None

    def add_by(mat, need, key):
        if not mat:
            return
        pct = float(mat.get(key) or 0) / 100.0
        if pct <= 0 or need <= 0:
            return
        add(mat, need / pct)

    def current(k):
        total = 0.0
        for m, amt in chosen:
            total += amt * float(m.get(k) or 0) / 100.0
        return total / dilution

    ca_need = max(float(targets.get('ca') or 0) - float(context.get('water_ca') or 0), 0)
    ca_mat = first(['硝酸钙', '硝酸钙镁', '硝酸铵钙', '硫酸钾钙镁'],
                   lambda m: float(m.get('ca') or 0) > 0)
    add_by(ca_mat, ca_need, 'ca')
    p_need = float(targets.get('p') or 0)
    p_mat = first(['磷酸二氢钾(MKP)', '磷酸二氢铵(MAP)', '尿磷铵', '磷酸脲'],
                  lambda m: float(m.get('p') or 0) > 0)
    add_by(p_mat, p_need, 'p')
    mg_need = max(float(targets.get('mg') or 0) - float(context.get('water_mg') or 0), 0)
    mg_mat = first(['硫酸镁', '硝酸镁'], lambda m: float(m.get('mg') or 0) > 0)
    add_by(mg_mat, mg_need, 'mg')
    k_need = max(float(targets.get('k') or 0) - current('k'), 0)
    k_mat = first(['硫酸钾', '硝酸钾', '硫酸钾钙镁', '碳酸钾'],
                  lambda m: float(m.get('k') or 0) > 0 and float(m.get('cl') or 0) == 0)
    add_by(k_mat, k_need, 'k')
    n_need = max(float(targets.get('n') or 0) - current('n'), 0)
    n_mat = first(['硝酸铵', '硫硝酸铵', '尿素', 'UAN-32'],
                  lambda m: float(m.get('n') or 0) > 0 and float(m.get('p') or 0) == 0)
    add_by(n_mat, n_need, 'n')

    micro_choice = {
        'fe': ['EDDHA铁', 'DTPA铁', 'EDTA铁', '硫酸亚铁'],
        'mn': ['EDTA锰', '硫酸锰'],
        'zn': ['EDTA锌', '硫酸锌'],
        'cu': ['EDTA铜', '硫酸铜'],
        'b': ['硼酸', '硼砂'],
        'mo': ['钼酸钠', '钼酸铵'],
    }
    for k in MICRO:
        need = float(targets.get(k) or 0)
        if need <= 0:
            continue
        mat = first(micro_choice[k], lambda m, kk=k: float(m.get(kk) or 0) > 0)
        add_by(mat, need, k)

    items = []
    for mat, stock_amount in chosen:
        snap = _material_snapshot(mat)
        snap['amount'] = round(stock_amount, 3)
        items.append(snap)
    profile = _profile(items, targets, water_l=1000, mode='soil', dilution=dilution,
                       context=context)
    residual = {k: round(profile['targets_effective'][k] - profile['actual'][k], 3)
                for k in NUTRIENTS if k != 's'}
    return items, profile, residual


@router.get('/fertilizer_stages')
def fertilizer_stages(ctx: dict = Depends(get_farm_ctx)):
    ranges = {s: {k: _range(v, k, 15) for k, v in STAGE_TARGETS[s].items()} for s in STAGES}
    return {'stages': list(STAGES), 'targets': STAGE_TARGETS, 'ranges': ranges,
            'nutrients': list(NUTRIENTS), 'labels': NUTRIENT_LABELS,
            'macro': list(MACRO), 'micro': list(MICRO), 'target_max': TARGET_MAX,
            'modes': list(MODES), 'apply_methods': list(APPLY_METHODS),
            'use_tags': list(USE_TAGS), 'soil_limit': SOIL_KG_LIMIT}


@router.get('/fertigation_ec_guide')
def fertigation_ec_guide(user: dict = Depends(get_current_user)):
    """记水肥窗口的 EC 阶段参考：各阶段正常范围与超/欠风险说明（需求 2026-11-30）。

    静态农业参考数据，不依赖农场上下文——viewer/editor 记水肥时同样可见。
    """
    return {'stages': [{'stage': s, **STAGE_EC_RANGES[s]} for s in STAGES]}


@router.get('/fertilizer_presets')
def fertilizer_presets(ctx: dict = Depends(get_farm_ctx)):
    """权威营养液配方：返回可直接载入编辑器的原料清单与折算出的目标离子浓度。"""
    conn = db.get_conn()
    try:
        _ensure_builtins(conn, ctx['farm_id'])
        mats = {r['name']: dict(r) for r in conn.execute(
            'SELECT * FROM fertilizer_materials WHERE farm_id=? AND deleted_at IS NULL',
            (ctx['farm_id'],)).fetchall()}
    finally:
        conn.close()
    out = []
    for p in FORMULA_PRESETS:
        items, targets, missing, basis = _preset_payload(p, mats)
        family, crop, preset_mode = PRESET_META.get(p['key'], ('其他', '通用', 'hydroponic'))
        ec = _profile(items, {k: 0.0 for k in NUTRIENTS}, water_l=1000, mode='hydroponic',
                      dilution=1)['ec_est'] if items else 0
        out.append({
            'key': p['key'], 'name': p['name'], 'source': p['source'],
            'stage': p['stage'], 'note': p['note'], 'targets': targets,
            'targets_basis': basis,
            'lit_note': LIT_TARGET_NOTES.get(p['key'], ''),
            'family': family, 'crop': crop, 'preset_mode': preset_mode,
            'description': PRESET_DESC.get(p['key'], ''), 'ec': ec,
            'items': [{'material_id': i['material_id'], 'material_name': i['material_name'],
                       'amount': i['amount']} for i in items],
            'missing': missing,
        })
    return out



def _seed_once(conn, farm_id):
    """幂等播种内置原料 + 预设配方。首次播种用锁串行，避免并发 INSERT 撞唯一约束。"""
    with _SEED_LOCK:
        _ensure_builtins(conn, farm_id)
        try:
            _ensure_preset_recipes(conn, farm_id)
        except sqlite3.IntegrityError:
            # 历史库里可能残留旧格式 preset_* 行；播种失败不应让原料列表 500
            conn.rollback()


@router.get('/fertilizer_materials')
def list_materials(ctx: dict = Depends(get_farm_ctx)):
    conn = db.get_conn()
    try:
        _seed_once(conn, ctx['farm_id'])
        rows = conn.execute('SELECT * FROM fertilizer_materials WHERE farm_id=? AND deleted_at IS NULL '
                            'ORDER BY builtin DESC, category, name', (ctx['farm_id'],)).fetchall()
    finally:
        conn.close()
    out = [_row_dict(r) for r in rows]
    # 内置原料补充档案（CAS/来历背景/适用场景）：静态资料随响应注入，不进库、不受用户编辑影响
    for r in out:
        prof = MATERIAL_PROFILES.get(r.get('name') or '')
        if prof:
            r['cas'] = prof['cas']
            r['background'] = prof['background']
            r['scenes'] = prof['scenes']
    return out


@router.post('/fertilizer_materials')
async def create_material(request: Request, ctx: dict = Depends(get_farm_ctx)):
    require_owner(ctx)
    body = await _json_body_obj(request)
    data = _material_from_body(body)
    conn = db.get_conn()
    try:
        _validate_material_name(conn, ctx['farm_id'], data['name'])
        mid = uuid.uuid4().hex
        conn.execute(
            'INSERT INTO fertilizer_materials('
            'id,farm_id,name,formula,category,state,n,p,k,ca,mg,s,fe,mn,zn,cu,b,mo,'
            'n_no3,n_nh4,n_amide,cl,na,use_tags,purity,solubility,source,note,builtin,created_at) '
            'VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,0,?)',
            (mid, ctx['farm_id'], data['name'], data['formula'], data['category'], data['state'],
             *[data['vals'][k] for k in NUTRIENTS], data['forms']['n_no3'], data['forms']['n_nh4'],
             data['forms']['n_amide'], data['cl'], data['na'], data['use_tags'], data['purity'],
             data['solubility'], data['source'], data['note'],
             datetime.datetime.now().isoformat(timespec='seconds')))
        conn.commit()
    finally:
        conn.close()
    return {'id': mid}


@router.put('/fertilizer_materials/{mid}')
async def update_material(mid: str, request: Request, ctx: dict = Depends(get_farm_ctx)):
    require_owner(ctx)
    body = await _json_body_obj(request)
    data = _material_from_body(body)
    conn = db.get_conn()
    try:
        row = _get_material(conn, ctx['farm_id'], mid)
        if not row or row['deleted_at']:
            raise HTTPException(404, '原料不存在')
        if row['builtin'] and data['name'] != row['name']:
            raise HTTPException(400, '内置原料名称不可改；需要新规格请新增自定义原料')
        _validate_material_name(conn, ctx['farm_id'], data['name'], mid)
        conn.execute(
            'UPDATE fertilizer_materials SET name=?,formula=?,category=?,state=?,'
            'n=?,p=?,k=?,ca=?,mg=?,s=?,fe=?,mn=?,zn=?,cu=?,b=?,mo=?,'
            'n_no3=?,n_nh4=?,n_amide=?,cl=?,na=?,use_tags=?,purity=?,solubility=?,source=?,note=? '
            'WHERE id=? AND farm_id=?',
            (data['name'], data['formula'], data['category'], data['state'],
             *[data['vals'][k] for k in NUTRIENTS], data['forms']['n_no3'], data['forms']['n_nh4'],
             data['forms']['n_amide'], data['cl'], data['na'], data['use_tags'], data['purity'],
             data['solubility'], data['source'], data['note'], mid, ctx['farm_id']))
        conn.commit()
    finally:
        conn.close()
    return {'ok': True}


@router.delete('/fertilizer_materials/{mid}')
def delete_material(mid: str, ctx: dict = Depends(get_farm_ctx)):
    require_owner(ctx)
    conn = db.get_conn()
    try:
        row = _get_material(conn, ctx['farm_id'], mid)
        if not row or row['deleted_at']:
            raise HTTPException(404, '原料不存在')
        if row['builtin']:
            raise HTTPException(400, '内置原料不能删除；可直接编辑养分含量')
        conn.execute('UPDATE fertilizer_materials SET deleted_at=? WHERE id=? AND farm_id=?',
                     (datetime.datetime.now().isoformat(timespec='seconds'), mid, ctx['farm_id']))
        conn.commit()
    finally:
        conn.close()
    return {'ok': True}


@router.post('/fertilizer_preview')
async def preview_recipe(request: Request, ctx: dict = Depends(get_farm_ctx)):
    require_writer(ctx)
    body = await _json_body_obj(request)
    body = dict(body)
    body['name'] = body.get('name') or '预览'
    body['stage'] = body.get('stage') or '通用'
    data = _parse_recipe_body(body)
    conn = db.get_conn()
    try:
        _ensure_builtins(conn, ctx['farm_id'])
        items = []
        for it in data['items']:
            if not isinstance(it, dict):
                raise HTTPException(400, '配方原料格式不正确')
            try:
                amount = float(it.get('amount') or 0)
            except (TypeError, ValueError):
                raise HTTPException(400, '原料用量必须是数字')
            if not math.isfinite(amount):
                raise HTTPException(400, '原料用量必须是有限数字')
            if amount > 10000000:
                raise HTTPException(400, '原料用量过大（最多 10000000）')
            if amount <= 0:
                continue
            mat = _get_material(conn, ctx['farm_id'], it.get('material_id'))
            if not mat:
                raise HTTPException(400, '原料不存在或不属于当前农场')
            snap = _material_snapshot(mat)
            snap['amount'] = amount
            snap['unit'] = 'mg/L'
            items.append(snap)
        profile = _profile(items, data['targets'], water_l=data['water_l'],
                           mode=data['mode'], area_mu=data['area_mu'],
                           water_per_mu_m3=data['water_per_mu_m3'], dilution=data['dilution'],
                           plants_per_mu=data['plants_per_mu'], frequency_days=data['frequency_days'],
                           tolerance_pct=data['tolerance_pct'], context=data['context'],
                           apply_method=data['apply_method'])
    finally:
        conn.close()
    return {'profile': profile, 'targets': data['targets'], 'context': data['context']}


@router.post('/fertilizer_solve')
async def solve_recipe(request: Request, ctx: dict = Depends(get_farm_ctx)):
    require_owner(ctx)
    body = await _json_body_obj(request)
    body = dict(body)
    body['name'] = body.get('name') or '反算'
    body['stage'] = body.get('stage') or '通用'
    data = _parse_recipe_body(body)
    conn = db.get_conn()
    try:
        _ensure_builtins(conn, ctx['farm_id'])
        mats = _active_materials(conn, ctx['farm_id'])
        items, _, _ = _solve(data['targets'], mats, data['context'], data['dilution'])
    finally:
        conn.close()
    profile = _profile(items, data['targets'], water_l=data['water_l'], mode=data['mode'],
                       area_mu=data['area_mu'], water_per_mu_m3=data['water_per_mu_m3'],
                       dilution=data['dilution'], plants_per_mu=data['plants_per_mu'],
                       frequency_days=data['frequency_days'], tolerance_pct=data['tolerance_pct'],
                       context=data['context'], apply_method=data['apply_method'])
    residual = {k: round(profile['targets_effective'][k] - profile['actual'][k], 3)
                for k in NUTRIENTS if k != 's'}
    return {'items': items, 'profile': profile, 'residual': residual}


@router.get('/fertilizer_recipes')
def list_recipes(ctx: dict = Depends(get_farm_ctx)):
    conn = db.get_conn()
    try:
        _seed_once(conn, ctx['farm_id'])
        if ctx['role'] == 'owner':
            rows = conn.execute('SELECT * FROM fertilizer_recipes WHERE farm_id=? ORDER BY rowid DESC',
                                (ctx['farm_id'],)).fetchall()
        else:
            rows = conn.execute("SELECT * FROM fertilizer_recipes WHERE farm_id=? AND status='approved' "
                                'ORDER BY rowid DESC', (ctx['farm_id'],)).fetchall()
        all_items = {}
        for r in conn.execute(
                'SELECT * FROM fertilizer_recipe_items WHERE farm_id=? ORDER BY rowid',
                (ctx['farm_id'],)).fetchall():
            all_items.setdefault(r['recipe_id'], []).append(dict(r))
        out = [_recipe_out(r, all_items.get(r['id'], []), compact=True) for r in rows]
    finally:
        conn.close()
    return out


@router.get('/fertilizer_recipes/{rid}/versions')
def recipe_versions(rid: str, ctx: dict = Depends(get_farm_ctx)):
    require_owner(ctx)
    conn = db.get_conn()
    try:
        rows = conn.execute('SELECT * FROM fertilizer_recipe_versions WHERE farm_id=? AND recipe_id=? '
                            'ORDER BY version DESC', (ctx['farm_id'], rid)).fetchall()
    finally:
        conn.close()
    out = []
    for r in rows:
        try:
            snap = json.loads(r['snapshot'] or '{}')
        except Exception:
            snap = {}
        out.append({'id': r['id'], 'version': r['version'], 'updated_by': r['updated_by'],
                    'created_at': r['created_at'], 'snapshot': snap})
    return out


@router.get('/fertilizer_recipes/{rid}')
def get_recipe(rid: str, ctx: dict = Depends(get_farm_ctx)):
    conn = db.get_conn()
    try:
        row = conn.execute('SELECT * FROM fertilizer_recipes WHERE id=? AND farm_id=?',
                           (rid, ctx['farm_id'])).fetchone()
        if not row:
            raise HTTPException(404, '配方不存在')
        if ctx['role'] != 'owner' and (row['status'] or 'draft') != 'approved':
            raise HTTPException(403, '该配方尚未发布')
        out = _recipe_out(row, _items(conn, ctx['farm_id'], rid))
    finally:
        conn.close()
    return out


@router.post('/fertilizer_recipes')
async def create_recipe(request: Request, ctx: dict = Depends(get_farm_ctx)):
    require_owner(ctx)
    body = await _json_body_obj(request)
    data = _parse_recipe_body(body)
    conn = db.get_conn()
    try:
        _ensure_builtins(conn, ctx['farm_id'])
        rid = uuid.uuid4().hex
        now = datetime.datetime.now().isoformat(timespec='seconds')
        conn.execute(
            'INSERT INTO fertilizer_recipes('
            'id,farm_id,name,stage,water_l,targets,mode,area_mu,water_per_mu_m3,dilution,'
            'plants_per_mu,frequency_days,apply_method,tolerance_pct,context,version,status,'
            'updated_by,updated_at,note,created_by,created_at) '
            'VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,1,\'draft\',?,?,?,?,?)',
            (rid, ctx['farm_id'], data['name'], data['stage'], data['water_l'],
             json.dumps(data['targets'], ensure_ascii=False), data['mode'], data['area_mu'],
             data['water_per_mu_m3'], data['dilution'], data['plants_per_mu'],
             data['frequency_days'], data['apply_method'], data['tolerance_pct'],
             json.dumps(data['context'], ensure_ascii=False), ctx['user']['username'], now,
             data['note'], ctx['user']['id'], now))
        _replace_items(conn, ctx['farm_id'], rid, data['items'])
        conn.commit()
        row = conn.execute('SELECT * FROM fertilizer_recipes WHERE id=?', (rid,)).fetchone()
        items = _items(conn, ctx['farm_id'], rid)
        out = _recipe_out(row, items)
        _insert_version(conn, ctx['farm_id'], rid, 1, _snapshot(row, items, out['profile']),
                        ctx['user']['username'])
        conn.commit()
    finally:
        conn.close()
    return out


@router.put('/fertilizer_recipes/{rid}')
async def update_recipe(rid: str, request: Request, ctx: dict = Depends(get_farm_ctx)):
    require_owner(ctx)
    body = await _json_body_obj(request)
    data = _parse_recipe_body(body)
    conn = db.get_conn()
    try:
        row = conn.execute('SELECT * FROM fertilizer_recipes WHERE id=? AND farm_id=?',
                           (rid, ctx['farm_id'])).fetchone()
        if not row:
            raise HTTPException(404, '配方不存在')
        if _is_preset_rid(rid):
            raise HTTPException(400, '内置权威配方不能直接改；请先“复制”成自己的配方再调')
        _ensure_builtins(conn, ctx['farm_id'])
        base_version = int(row['version'] or 1)
        expected = body.get('version')
        if expected not in (None, '') and int(expected) != base_version:
            raise HTTPException(409, '配方已被他人修改，请刷新后重试')
        version = base_version + 1
        now = datetime.datetime.now().isoformat(timespec='seconds')
        # 乐观锁：WHERE 带上旧版本号，两个并发编辑只有一个能写成功
        cur = conn.execute(
            'UPDATE fertilizer_recipes SET name=?,stage=?,water_l=?,targets=?,mode=?,area_mu=?,'
            'water_per_mu_m3=?,dilution=?,plants_per_mu=?,frequency_days=?,apply_method=?,'
            'tolerance_pct=?,context=?,version=?,status=\'draft\',updated_by=?,updated_at=?,'
            'approved_by=NULL,approved_at=NULL,approved_version=NULL,note=? WHERE id=? AND farm_id=? AND version=?',
            (data['name'], data['stage'], data['water_l'],
             json.dumps(data['targets'], ensure_ascii=False), data['mode'], data['area_mu'],
             data['water_per_mu_m3'], data['dilution'], data['plants_per_mu'],
             data['frequency_days'], data['apply_method'], data['tolerance_pct'],
             json.dumps(data['context'], ensure_ascii=False), version, ctx['user']['username'], now,
             data['note'], rid, ctx['farm_id'], base_version))
        if cur.rowcount == 0:
            raise HTTPException(409, '配方已被他人修改，请刷新后重试')
        _replace_items(conn, ctx['farm_id'], rid, data['items'])
        conn.commit()
        row = conn.execute('SELECT * FROM fertilizer_recipes WHERE id=?', (rid,)).fetchone()
        items = _items(conn, ctx['farm_id'], rid)
        out = _recipe_out(row, items)
        _insert_version(conn, ctx['farm_id'], rid, version, _snapshot(row, items, out['profile']),
                        ctx['user']['username'])
        conn.commit()
    finally:
        conn.close()
    return out


# 审批门禁：这些 profile 警告属于「不该发布」的专业风险，命中即拒绝 approve
_APPROVAL_BLOCK_WARNINGS = ('沉淀', '铵态氮占总氮', '氯离子约', '钠离子约', '估算 EC 约')
# 铵态氮占总氮的硬上限（低温/苗期拮抗钙镁）
_APPROVAL_NH4_MAX = 0.20


def _approval_gate(conn, farm_id, recipe):
    """发布前强制校验实际配方（以前 approve 只查存在性，单料 N=1.55 vs 目标 500 也能过）。"""
    items = _items(conn, farm_id, recipe['id'])
    targets = json.loads(recipe['targets'] or '{}') if isinstance(recipe['targets'], str) else (recipe['targets'] or {})
    context = json.loads(recipe['context'] or '{}') if isinstance(recipe['context'], str) else (recipe['context'] or {})
    profile = _profile(
        items, targets, water_l=recipe['water_l'], mode=recipe['mode'] or 'soil',
        area_mu=recipe['area_mu'] or 0, water_per_mu_m3=recipe['water_per_mu_m3'] or 0,
        dilution=recipe['dilution'] or 1, plants_per_mu=recipe['plants_per_mu'] or 0,
        frequency_days=recipe['frequency_days'] or 0, tolerance_pct=recipe['tolerance_pct'] or 15,
        context=context, apply_method=recipe['apply_method'] or '滴灌')
    problems = []
    # 1) 养分达标：非 S 离子实际浓度必须落在容差区间内（微量元素容差自动放宽到 ≥30%）
    for k in NUTRIENTS:
        rng = (profile.get('ranges') or {}).get(k)
        act = float(profile['actual'].get(k) or 0)
        tgt = float(profile['targets_effective'].get(k) or 0)
        if not rng:
            continue
        # 审计3 P2-5：目标>0 但实际=0（缺整类养分，甚至配方项被删空）以前被
        # act<=0 短路跳过，缺 N/缺 K 的空配方也能批准下发。只有「目标也是 0」
        # 时实际为 0 才是正常（该养分本来就不要）。
        if tgt <= 0 and act <= 0:
            continue
        if act < rng['min'] - 1e-9 or act > rng['max'] + 1e-9:
            problems.append('%s 实际 %.2f vs 目标 %.2f mg/L（超出 ±%s%% 容差）'
                            % (NUTRIENT_LABELS.get(k, k), act, tgt, profile.get('tolerance_pct')))
    # 2) 土培每次亩用量硬上限
    if profile.get('over_soil_limit'):
        problems.append('按当前面积/水量折合 %.2f kg/亩/次，超过土培上限 %.0f kg/亩'
                        % (profile.get('per_mu_kg') or 0, SOIL_KG_LIMIT))
    # 3) 铵态氮比例
    n_total = float(profile['actual'].get('n') or 0)
    n_nh4 = float((profile.get('n_forms') or {}).get('n_nh4') or 0)
    if n_total > 0 and n_nh4 / n_total > _APPROVAL_NH4_MAX:
        problems.append('铵态氮占总氮 %.0f%%，超过 %.0f%% 上限（低温/苗期拮抗钙镁）'
                        % (n_nh4 / n_total * 100, _APPROVAL_NH4_MAX * 100))
    # 4) 严重专业警告：沉淀 / 高氯 / 高钠 / EC 偏高 / 基施原料进滴灌
    for w in profile.get('warnings') or []:
        if any(tag in w for tag in _APPROVAL_BLOCK_WARNINGS) or '基施类原料' in w:
            problems.append(w)
    if problems:
        raise HTTPException(400, '不能发布：' + '；'.join(problems[:4]) +
                            ('等 %d 项未达标' % len(problems) if len(problems) > 4 else ''))
    return profile


@router.post('/fertilizer_recipes/{rid}/approve')
def approve_recipe(rid: str, ctx: dict = Depends(get_farm_ctx)):
    require_owner(ctx)
    conn = db.get_conn()
    try:
        row = conn.execute('SELECT * FROM fertilizer_recipes WHERE id=? AND farm_id=?',
                           (rid, ctx['farm_id'])).fetchone()
        if not row:
            raise HTTPException(404, '配方不存在')
        # 内置配方由系统按文献播种发布（不经端点），不参加用户配方门禁
        ver = int(row['version'] or 1)
        if not _is_preset_rid(rid):
            _approval_gate(conn, ctx['farm_id'], dict(row))
        now = datetime.datetime.now().isoformat(timespec='seconds')
        # 审计 2026-12-02 P2-7：门禁校验与落库之间存在 TOCTOU 窗口——并发
        # update_recipe 提交新内容（version+1、status 回 draft）后，不带版本
        # 条件的 UPDATE 会把「没过门禁的新内容」标成 approved。以读到的
        # version 作乐观锁，被并发修改即 409 请重试。
        cur = conn.execute(
            "UPDATE fertilizer_recipes SET status='approved',approved_by=?,approved_at=?,"
            'approved_version=? WHERE id=? AND farm_id=? AND version=?',
            (ctx['user']['username'], now, ver, rid, ctx['farm_id'], ver))
        if cur.rowcount == 0:
            raise HTTPException(409, '配方刚被其他会话修改，请刷新后重新审批')
        conn.commit()
    finally:
        conn.close()
    return {'ok': True, 'approved_version': ver}


@router.post('/fertilizer_recipes/{rid}/unapprove')
def unapprove_recipe(rid: str, ctx: dict = Depends(get_farm_ctx)):
    require_owner(ctx)
    conn = db.get_conn()
    try:
        if conn.execute('SELECT 1 FROM fertilizer_recipes WHERE id=? AND farm_id=?',
                        (rid, ctx['farm_id'])).fetchone() is None:
            raise HTTPException(404, '配方不存在')
        # 内置配方取消发布后不会再被播种逻辑恢复，会永久对成员隐身
        if _is_preset_rid(rid):
            raise HTTPException(400, '内置权威配方不支持取消发布')
        conn.execute("UPDATE fertilizer_recipes SET status='draft',approved_by=NULL,approved_at=NULL,"
                     'approved_version=NULL WHERE id=? AND farm_id=?', (rid, ctx['farm_id']))
        conn.commit()
    finally:
        conn.close()
    return {'ok': True}


@router.delete('/fertilizer_recipes/{rid}')
def delete_recipe(rid: str, ctx: dict = Depends(get_farm_ctx)):
    require_owner(ctx)
    conn = db.get_conn()
    try:
        row = conn.execute('SELECT id FROM fertilizer_recipes WHERE id=? AND farm_id=?',
                           (rid, ctx['farm_id'])).fetchone()
        if not row:
            raise HTTPException(404, '配方不存在')
        if _is_preset_rid(rid):
            raise HTTPException(400, '内置权威配方不能删除；需要修改请先“复制”成自己的配方')
        conn.execute('DELETE FROM fertilizer_recipe_items WHERE farm_id=? AND recipe_id=?',
                     (ctx['farm_id'], rid))
        conn.execute('DELETE FROM fertilizer_recipe_versions WHERE farm_id=? AND recipe_id=?',
                     (ctx['farm_id'], rid))
        conn.execute('DELETE FROM fertilizer_recipes WHERE id=? AND farm_id=?', (rid, ctx['farm_id']))
        conn.commit()
    finally:
        conn.close()
    return {'ok': True}
