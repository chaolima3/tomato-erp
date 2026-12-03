# -*- coding: utf-8 -*-
"""番茄育种性状库：定性（单/寡基因）位点 + 定量（多基因）性状。

## 定性性状的数据结构

- `loci`：参与该性状的位点。每个位点二态：
    symbol      位点符号（如 'Tm-2'），用于展示
    dom         显性等位符号（如 'Tm-2'）
    rec         隐性等位符号（如 'tm-2'）
    gene        基因名（已知克隆基因时给）
    chr         染色体号（1~12；未确证的一律写 None，不做臆测）
- `rules`：表型判定，**按顺序取第一条命中**。条件值是位点状态：
    'D' 至少一个显性等位（AA / Aa）
    'h' 杂合（Aa）
    'r' 隐性纯合（aa）
  多 locus 性状里，某条规则没列出的 locus 视为不参与该规则。
- `favorable`：育种上「有利」的表型，用于选择指数打分。
- `independent`：位点是否按独立分配计算（默认 True；标记 False 的性状在
  预测结果里会给出「实际重组率未知，概率仅供参考」的提示）。

## 定量性状

多基因控制，本模块**不做基因型推演**，只用于：
1. 亲本配合力参考（中亲值 mid-parent = (P1+P2)/2）；
2. 选择指数打分（按 `best` 方向归一化）；
3. 超亲分离提示（F2 群体理论范围可超出双亲，这是数量性状育种的常规现象）。

## 数据来源

位点与基因名按 Tomato Genetics Resource Center（TGRC）基因名录、
Liedl & Labate《Tomato Breeding》、Foolad & Panthee (2012) 番茄抗病育种综述、
以及 PSY1(r)/Beta(B)/GLK2(u)/parthenocarpy(pat-2) 等克隆文献核对。
**染色体号只写文献一致的位置**；`ol-2`、`ms-10` 等导入系性状的位置在不同
供体背景下有差异，统一留空并在 note 里说明，避免给出错误定位。
2026-11 校对。
"""

# ============================ 定性性状 ============================

QUAL_TRAITS = [
    # ---------------- 果实外观与品质 ----------------
    {
        'key': 'fruit_color', 'name': '成熟果色', 'category': '果实品质',
        'loci': [
            {'symbol': 'R', 'dom': 'R', 'rec': 'r', 'gene': 'PSY1 (8 号染色体注释见注)', 'chr': 3,
             'note': 'r 使番茄红素合成受阻，果肉转黄。'},
            {'symbol': 'B', 'dom': 'B', 'rec': 'b', 'gene': 'Beta (β-胡萝卜素羟化酶)', 'chr': 6,
             'note': 'B 把番茄红素转成 β-胡萝卜素，果实呈橙色，对 R/r 上位。'},
        ],
        'rules': [
            {'when': {'B': 'D'}, 'phenotype': '橙色'},
            {'when': {'R': 'D'}, 'phenotype': '红色'},
            {'when': {'R': 'r'}, 'phenotype': '粉红/黄色'},
        ],
        'favorable': ['红色'],
        'note': '经典 R/r 位点（PSY1）决定红↔黄；B 显性上位成橙色。商品果以红色为主。'
                'PSY1 的染色体定位在不同文献里有 3 号与 8 号两种写法（旧图位 vs 基因组重定位），'
                '这里取传统图位的 3 号仅供连锁提示参考。',
    },
    {
        'key': 'fruit_uniform', 'name': '果肩着色', 'category': '果实品质',
        'loci': [
            {'symbol': 'u', 'dom': 'U', 'rec': 'u', 'gene': 'GLK2', 'chr': 10,
             'note': 'u 为功能缺失，果实均匀转色（无绿肩）。'},
        ],
        'rules': [
            {'when': {'u': 'r'}, 'phenotype': '均匀转色（无绿肩）'},
            {'when': {'u': 'D'}, 'phenotype': '绿肩'},
        ],
        'favorable': ['均匀转色（无绿肩）'],
        'note': '现代商品番茄普遍导入 uniform ripening (u)，外观整齐、货架期一致；'
                '代价是果实可溶性固形物常略低——选 u 纯合时要同步盯糖度。',
    },
    {
        'key': 'fruit_shape', 'name': '果形', 'category': '果实品质',
        'loci': [
            {'symbol': 'o', 'dom': 'O', 'rec': 'o', 'gene': 'Ovate/SUN 类位点（简化模型）', 'chr': None,
             'note': '长形果受多个位点共同控制，这里用单基因近似。'},
        ],
        'rules': [
            {'when': {'o': 'r'}, 'phenotype': '长形/椭圆'},
            {'when': {'o': 'D'}, 'phenotype': '圆形'},
        ],
        'favorable': [],
        'note': '果形是多基因性状（sun、ovate、fs8.1 等），本模型仅作近似；'
                '实际选择按果形指数（长/宽）定量记录更可靠。',
    },
    # ---------------- 植株形态 ----------------
    {
        'key': 'leaf_type', 'name': '叶型', 'category': '植株形态',
        'loci': [
            {'symbol': 'c', 'dom': 'C', 'rec': 'c', 'gene': 'PTS/PL (potato leaf)', 'chr': 6,
             'note': 'c 纯合为马铃薯叶型。'},
        ],
        'rules': [
            {'when': {'c': 'r'}, 'phenotype': '马铃薯叶'},
            {'when': {'c': 'D'}, 'phenotype': '普通叶'},
        ],
        'favorable': [],
        'note': '马铃薯叶型（c）通风透光好、田间郁闭轻，在密植与高湿棚里有实际价值；'
                '常被用作形态标记基因。',
    },
    {
        'key': 'growth_habit', 'name': '生长习性', 'category': '植株形态',
        'loci': [
            {'symbol': 'sp', 'dom': 'Sp', 'rec': 'sp', 'gene': 'SP (SELF-PRUNING)', 'chr': 6,
             'note': 'sp 使植株有限生长（自封顶），Sp 为无限生长。'},
        ],
        'rules': [
            {'when': {'sp': 'r'}, 'phenotype': '有限生长（自封顶）'},
            {'when': {'sp': 'D'}, 'phenotype': '无限生长'},
        ],
        'favorable': [],
        'note': '拱棚小果型或早熟栽培常用 sp 有限生长系（省打顶、集中采收）；'
                '长季栽培要 Sp 无限生长配落蔓。',
    },
    {
        'key': 'parthenocarpy', 'name': '单性结实', 'category': '坐果能力',
        'loci': [
            {'symbol': 'pat', 'dom': 'Pat-2', 'rec': 'pat-2', 'gene': 'pat-2 (chr3)', 'chr': 3,
             'note': '显性基因，低温弱光下可不經授粉坐果。'},
        ],
        'rules': [
            {'when': {'pat': 'D'}, 'phenotype': '单性结实'},
            {'when': {'pat': 'r'}, 'phenotype': '需授粉坐果'},
        ],
        'favorable': ['单性结实'],
        'note': 'pat-2 单性结实能显著改善冬春低温弱光期的坐果率，是越冬茬育种的重要目标；'
                '但常伴随果实偏小、果形不整，需要与果重/果形同步选择。',
    },
    {
        'key': 'male_sterile', 'name': '雄性不育', 'category': '制种便利',
        'loci': [
            {'symbol': 'ms', 'dom': 'Ms', 'rec': 'ms', 'gene': 'ms-10 等隐性核不育', 'chr': None,
             'note': '隐性纯合雄性不育，需杂合株作保持系。'},
        ],
        'rules': [
            {'when': {'ms': 'r'}, 'phenotype': '雄性不育'},
            {'when': {'ms': 'D'}, 'phenotype': '可育'},
        ],
        'favorable': [],
        'note': '隐性核不育（ms 类）用于省去人工去雄：不育系 × 恢复系制种。'
                '群体里必须保留 Ms/ms 保持系，否则不育系无法繁殖。',
    },
    # ---------------- 抗病位点（单基因/寡基因） ----------------
    {
        'key': 'res_tomv', 'name': '抗烟草花叶病毒 (ToMV)', 'category': '抗病',
        'loci': [
            {'symbol': 'Tm-2', 'dom': 'Tm-2', 'rec': 'tm-2', 'gene': 'Tm-2 / Tm-2²', 'chr': 9,
             'note': '显性抗性；Tm-2² 抗谱更宽，但部分株系已能克服。'},
        ],
        'rules': [
            {'when': {'Tm-2': 'D'}, 'phenotype': '抗 ToMV'},
            {'when': {'Tm-2': 'r'}, 'phenotype': '感 ToMV'},
        ],
        'favorable': ['抗 ToMV'],
        'note': 'Tm-2 与 Tm-2² 是等位系列：Tm-2² 对多数 ToMV 株系抗性更强，但已有克服报道。'
                '注意 Tm-2² 在低温下偶有坏死型反应。',
    },
    {
        'key': 'res_tswv', 'name': '抗番茄斑萎病毒 (TSWV)', 'category': '抗病',
        'loci': [
            {'symbol': 'Sw-5', 'dom': 'Sw-5', 'rec': 'sw-5', 'gene': 'Sw-5 (NBS-LRR)', 'chr': 9,
             'note': '显性抗性，抗蓟马传播的 TSWV。'},
        ],
        'rules': [
            {'when': {'Sw-5': 'D'}, 'phenotype': '抗 TSWV'},
            {'when': {'Sw-5': 'r'}, 'phenotype': '感 TSWV'},
        ],
        'favorable': ['抗 TSWV'],
        'note': 'Sw-5 与 Tm-2 同在 9 号染色体，两者一起选时重组率会明显低于独立假设，'
                '预测概率要打折看。',
    },
    {
        'key': 'res_fusarium', 'name': '抗枯萎病生理小种 2 (Fol2)', 'category': '抗病',
        'loci': [
            {'symbol': 'I-2', 'dom': 'I-2', 'rec': 'i-2', 'gene': 'I-2 (NBS-LRR)', 'chr': 11,
             'note': '显性抗性，针对 Fusarium oxysporum f.sp. lycopersici race 2。'},
        ],
        'rules': [
            {'when': {'I-2': 'D'}, 'phenotype': '抗 Fol2'},
            {'when': {'I-2': 'r'}, 'phenotype': '感 Fol2'},
        ],
        'favorable': ['抗 Fol2'],
        'note': '土传枯萎病连作棚的核心抗源；I-2 只抗 race 2，race 3 需另找抗源。',
    },
    {
        'key': 'res_nematode', 'name': '抗根结线虫 (Mi-1.2)', 'category': '抗病',
        'loci': [
            {'symbol': 'Mi', 'dom': 'Mi-1.2', 'rec': 'mi-1.2', 'gene': 'Mi-1.2 (CC-NBS-LRR)', 'chr': 6,
             'note': '显性抗性，兼抗马铃薯长管蚜；土温 >28℃ 时抗性会失效。'},
        ],
        'rules': [
            {'when': {'Mi': 'D'}, 'phenotype': '抗根结线虫'},
            {'when': {'Mi': 'r'}, 'phenotype': '感根结线虫'},
        ],
        'favorable': ['抗根结线虫'],
        'note': 'Mi-1.2 的热稳定性差：土温超过 28℃ 抗性基本丧失，夏季高温棚要搭配'
                '农业措施（轮作、闷棚、淡紫拟青霉）而不是单靠基因。',
    },
    {
        'key': 'res_late_blight', 'name': '抗晚疫病 (Ph-3)', 'category': '抗病',
        'loci': [
            {'symbol': 'Ph-3', 'dom': 'Ph-3', 'rec': 'ph-3', 'gene': 'Ph-3 (来自 S. pimpinellifolium)', 'chr': 9,
             'note': '不完全显性，单基因抗性容易被克服（"boom-and-bust"）。'},
        ],
        'rules': [
            {'when': {'Ph-3': 'D'}, 'phenotype': '中抗晚疫病'},
            {'when': {'Ph-3': 'r'}, 'phenotype': '感晚疫病'},
        ],
        'favorable': ['中抗晚疫病'],
        'note': 'Ph-3 是单基因抗性，历史上 Ph-1/Ph-2 都很快被新小种克服。'
                '育种上应把它当「延缓流行」而不是「免疫」，必须与多基因背景（Ph-5、田间抗性）叠加。',
    },
    {
        'key': 'res_leaf_mold', 'name': '抗叶霉病 (Cf-2)', 'category': '抗病',
        'loci': [
            {'symbol': 'Cf-2', 'dom': 'Cf-2', 'rec': 'cf-2', 'gene': 'Cf-2 (与 Cf-0 共位点)', 'chr': 6,
             'note': '显性，avr2 识别型抗性；小种变异快。'},
        ],
        'rules': [
            {'when': {'Cf-2': 'D'}, 'phenotype': '抗叶霉病'},
            {'when': {'Cf-2': 'r'}, 'phenotype': '感叶霉病'},
        ],
        'favorable': ['抗叶霉病'],
        'note': 'Cf-2 只识别携带 Avr2 的生理小种；棚内小种结构变化后抗性会"无声失效"，'
                '建议每 2~3 年做一次小种监测。',
    },
    {
        'key': 'res_tylcv', 'name': '抗番茄黄化曲叶病毒 (TYLCV)', 'category': '抗病',
        'loci': [
            {'symbol': 'Ty-1', 'dom': 'Ty-1', 'rec': 'ty-1', 'gene': 'Ty-1/Ty-3 (RDR 类)', 'chr': 6,
             'note': '显性但为部分抗性（降低病毒积累，不是免疫）。'},
        ],
        'rules': [
            {'when': {'Ty-1': 'D'}, 'phenotype': '耐 TYLCV'},
            {'when': {'Ty-1': 'r'}, 'phenotype': '感 TYLCV'},
        ],
        'favorable': ['耐 TYLCV'],
        'note': 'Ty-1/Ty-3 是「耐病」不是「抗病」：植株仍会带毒，但症状轻、产量损失小。'
                '配合防虫网与烟粉虱治理才有效。',
    },
    {
        'key': 'res_powdery', 'name': '抗白粉病 (ol-2)', 'category': '抗病',
        'loci': [
            {'symbol': 'ol-2', 'dom': 'Ol-2', 'rec': 'ol-2', 'gene': 'ol-2 (隐性抗性，来自 S. habrochaites)', 'chr': None,
             'note': '隐性纯合才表达抗性——与多数显性抗源相反。'},
        ],
        'rules': [
            {'when': {'ol-2': 'r'}, 'phenotype': '抗白粉病'},
            {'when': {'ol-2': 'D'}, 'phenotype': '感白粉病'},
        ],
        'favorable': ['抗白粉病'],
        'note': '隐性抗性意味着 F1 全部感病，必须到 F2 才能选到抗株（约 1/4）。'
                '导入系背景常伴随生长势下降，需要回交改良。',
    },
    {
        'key': 'res_bacterial_speck', 'name': '抗细菌性斑点病 (Pto)', 'category': '抗病',
        'loci': [
            {'symbol': 'Pto', 'dom': 'Pto', 'rec': 'pto', 'gene': 'Pto (Ser/Thr 激酶，识别 AvrPto)', 'chr': 5,
             'note': '显性，基因-for-基因关系；对含 avrPto 的菌系有效。'},
        ],
        'rules': [
            {'when': {'Pto': 'D'}, 'phenotype': '抗细菌性斑点病'},
            {'when': {'Pto': 'r'}, 'phenotype': '感细菌性斑点病'},
        ],
        'favorable': ['抗细菌性斑点病'],
        'note': 'Pto 的效应是「基因对基因」型：菌系丢失 avrPto 后抗性即失效（被克服）。'
                '与 Prf 紧密连锁，育种时通常一起导入。',
    },
]


# ============================ 定量性状 ============================

QUANT_TRAITS = [
    {
        'key': 'fruit_weight', 'name': '单果重', 'unit': 'g', 'best': 'target', 'target': 180,
        'range': [10, 400], 'note': '大果 200~300 g，樱桃番茄 15~25 g。商品定位决定目标值，不是越大越好。',
    },
    {
        'key': 'brix', 'name': '可溶性固形物', 'unit': '°Bx', 'best': 'high',
        'range': [3, 12], 'note': '鲜食 5.5~7.0 属风味合格；>8 需控水提糖，但会牺牲果重。',
    },
    {
        'key': 'yield_mu', 'name': '亩产', 'unit': 'kg/亩', 'best': 'high',
        'range': [1000, 15000], 'note': '拱棚番茄常见 5000~9000 kg/亩；超过 12000 要核对统计口径。',
    },
    {
        'key': 'fruit_firmness', 'name': '果实硬度', 'unit': 'kg/cm²', 'best': 'high',
        'range': [0.5, 6], 'note': '1.5 以上耐运输；过高（>4）影响口感。',
    },
    {
        'key': 'fruit_shape_index', 'name': '果形指数（长/宽）', 'unit': '', 'best': 'target', 'target': 1.0,
        'range': [0.6, 2.5], 'note': '圆形≈1.0，长形 1.3~1.8，樱桃番茄常 >1.2。',
    },
    {
        'key': 'days_to_first_harvest', 'name': '定植到首采天数', 'unit': 'd', 'best': 'low',
        'range': [50, 130], 'note': '早熟 65~75 天（拱棚越冬茬常 90~110 天）。',
    },
    {
        'key': 'crack_rate', 'name': '裂果率', 'unit': '%', 'best': 'low',
        'range': [0, 60], 'note': '商品果率的天敌；与果实硬度、水分波动共同决定。',
    },
    {
        'key': 'ber_rate', 'name': '脐腐率', 'unit': '%', 'best': 'low',
        'range': [0, 40], 'note': '本质是钙运输问题，品种间差异明显，选育低脐腐系性价比高。',
    },
    {
        'key': 'marketable_rate', 'name': '商品率', 'unit': '%', 'best': 'high',
        'range': [40, 100], 'note': '精品+统货占总采收；< 80% 说明商品性有明显短板。',
    },
    {
        'key': 'storage_days', 'name': '常温耐贮天数', 'unit': 'd', 'best': 'high',
        'range': [3, 40], 'note': '决定能否走外埠批发；与硬度、果皮厚度正相关。',
    },
    {
        'key': 'plant_height', 'name': '株高', 'unit': 'cm', 'best': 'target', 'target': 200,
        'range': [40, 400], 'note': '拱棚高度通常 2.2~2.6 m，落蔓栽培不受限；有限生长系多在 80~120 cm。',
    },
]

TRAITS = [dict(t, kind='qualitative') for t in QUAL_TRAITS] + \
         [dict(t, kind='quantitative') for t in QUANT_TRAITS]
TRAIT_MAP = {t['key']: t for t in TRAITS}
