export default {
  hero: {
    hint1: '土培优先：先填面积和每亩用水，系统直接告诉你 <b>kg/亩/次</b>，超过 4 kg/亩会拦一下。水培示例只作参考，不能直接照搬。',
    hint2: '原料用量按母液 mg/L（=g/1000L）；兑水倍数 N 表示 1 份母液兑到 N 倍最终液。钙与磷/硫请分 A/B 桶。',
    new_soil: '＋ 新建土培配方',
    new_hydro: '＋ 水培参考',
    load_example: '载入土培示例'
  },
  readonly: {
    banner: '👀 你是只读成员：可以查看已发布配方和原料库，按「操作卡」执行；修改配方需要农场管理员。'
  },
  tab: {
    recipes: '配方库',
    materials: '原料库（{n}）'
  },
  search: {
    recipe: '搜索配方 / 阶段 / 土培或水培',
    material: '搜索原料 / 配方 / 类别'
  },
  count: {
    recipes: '共 {n} 个配方 · 带「权威配方」徽标的为公开发表的经典配方（只读），点「载入编辑器」调整后保存',
    materials: '当前显示 {shown} 种，内置 {builtin} 种；基施原料不能进滴灌，默认不显示在配方选择里。'
  },
  oxide: {
    note: '全站 P、K、Ca、Mg 统一按氧化物 <b>P₂O₅ / K₂O / CaO / MgO</b> 计（与化肥包装的 N-P₂O₅-K₂O 一致）；文献原文若给的是元素值，配方说明里会标注「原文按元素计」。EC 为按可溶盐粗估，通常比实测低 10~20%。'
  },
  mode: {
    all: '全部',
    soil: '土培配方',
    hydro: '水培配方'
  },
  note: {
    hydro: '下面都是水培/基质营养液，按最终液 mg/L 表示。要用在土培地里，请点「复制」后在编辑器把模式切到「土培冲施/滴灌」，填面积和每亩用水，系统会换算成 kg/亩。',
    soil: '下面是土培冲施/滴灌配方，结果按每亩每次 kg 计算；超过 4 kg/亩/次会提示。水培营养液不在此列。'
  },
  empty: {
    no_recipes: '还没有配方。',
    owner_hint: '先建一个土培配方，或载入示例再改。',
    reader_hint: '等农场管理员发布配方后，这里会出现。',
    new_soil: '新建土培配方',
    load_example: '载入土培示例（1 亩 6 m³）'
  },
  tag: {
    soil: '土培',
    hydro: '水培参考',
    hydro_pure: '水培',
    approved: '已发布',
    draft: '草稿',
    preset: '权威配方',
    builtin: '内置',
    basal: '基施',
    tank: '{t} 桶'
  },
  card: {
    per_mu: '每亩/次',
    mu_area: '{n} 亩 × {w} m³/亩',
    final_ec: '最终浓度 EC',
    total_input: '总投料',
    grade: '配料品位',
    dilution: '兑水 {n} 倍',
    more_detail: '查看试验背景与适用场景 →',
    more_warnings: '；更多 {n} 条',
    op_card: '操作卡',
    load_editor: '载入编辑器',
    edit: '编辑',
    copy: '复制',
    publish: '发布',
    unpublish: '停用',
    history: '历史',
    delete_short: '删'
  },
  mat: {
    name: '原料',
    profile_title: '点击查看原料档案：CAS / 来历背景 / 适用场景',
    formula: '化学式/规格',
    category: '类别',
    applicable: '适用',
    n_forms: 'N 形态 NO₃/NH₄/酰胺',
    micro_pct: '微量元素 %',
    solubility: '溶解性',
    action: '操作',
    show_basal: '显示基施原料',
    custom: '＋ 自定义原料'
  },
  edit: {
    title: '编辑配方',
    back: '← 返回',
    tip: '填写完成后点右下角"保存配方"；直接返回不会保留未保存的内容'
  },
  new: {
    title: '新建配方'
  },
  hydro_banner: '🧪 水培参考模式：这是营养液浓度思路，<b>不能直接按土培冲施</b>。土培请切到"土培"并填写面积/每亩用水。',
  form: {
    name: '配方名称',
    name_ph: '如：膨果期高钾冲施',
    stage: '生长阶段',
    mode: '模式',
    mode_soil: '土培冲施/滴灌',
    apply: '施用方式',
    water_l: '配制/最终水量（L）',
    dilution: '兑水倍数（1=直接）',
    area: '施用面积（亩）',
    water_per_mu: '每亩用水（m³）',
    plants: '每亩株数（可选）',
    freq_days: '间隔天数',
    tolerance: '目标容差（%）',
    note: '备注',
    note_ph: '如：膨果期滴灌，分两次施'
  },
  summary: {
    per_mu: '每亩每次',
    tank: '整罐',
    per_plant: '每株',
    per_plant_small: '按 {n} 株/亩',
    ec_est: 'EC 估算',
    soluble: '可溶盐 {v} g/L',
    final_ec: '最终 EC 估算'
  },
  target: {
    head: '目标含量（最终施用液 mg/L）',
    hint: '水源 Ca/Mg 会从目标扣除；S 不设目标，只显示实际值',
    use_stage: '用阶段参考值',
    micro_collapse: '收起微量元素',
    micro_expand: '展开微量元素（高级）',
    range: '范围 {min}~{max}',
    s_note: 'S 实际 {v} mg/L，由硫酸钾/硫酸镁等带入，不作为达标判定。'
  },
  context: {
    head: '水质 / 土壤本底（可选，高级）',
    collapse: '收起',
    expand: '展开',
    water_ca: '水源 CaO（mg/L）',
    water_mg: '水源 MgO（mg/L）',
    water_hco3: '水源 HCO₃⁻（mg/L）',
    water_ec: '水源 EC（mS/cm）',
    soil_p: '土壤速效 P（mg/kg，参考）',
    soil_k: '土壤速效 K（mg/kg，参考）',
    soil_ec: '土壤 EC（mS/cm，参考）',
    hint: '填了水源 Ca/Mg 后，目标会自动扣除水里的部分，避免重复加钙镁；土壤 P/K/EC 作为提醒参考，不自动扣减。'
  },
  editor: {
    head: '原料用量（母液 mg/L）',
    hint: '默认只显示可滴灌原料；调用量后自动重算',
    select_ph: '选择原料（可搜索）',
    material_opt: '{name}（{n}-{p}-{k}）',
    add: '添加原料',
    solve: '按目标反算',
    amount: '用量 mg/L',
    empty: '还没有添加原料；可以用「按目标反算」快速起一个配方。'
  },
  result: {
    head: '成品结果（最终施用液）',
    grade: '配料品位 {v}',
    total: '总投料 {v} g/L',
    soluble: '可溶盐 {v} g/L',
    stock: '母液 {v} g/L',
    target_range: '目标 {min}~{max}',
    s_only: 'S 硫（只显示）',
    from_mats: '由原料带入',
    amide_n: '酰胺态 N',
    nh4_pct: 'NH₄占比',
    tank_a: 'A 桶（钙/硝酸盐为主）',
    tank_b: 'B 桶（磷/硫/微肥为主）',
    none: '无',
    tank_total: '合计 {v} g',
    dry_head: '配料品位（相当于复合肥标号）',
    dry_tail: '（按原料总重，做干粉混配时看这个）'
  },
  common: {
    cancel: '取消',
    close: '关闭'
  },
  footer: {
    save: '保存配方'
  },
  matdlg: {
    title_edit: '编辑原料',
    title_new: '新增自定义原料',
    name: '原料名称',
    name_ph: '如：硝酸钙 / 某品牌水溶肥',
    formula: '化学式 / 规格',
    formula_ph: '如：Ca(NO₃)₂·4H₂O / 15-15-15',
    category_ph: '如：氮肥 / 复合肥 / 微量元素',
    state: '状态',
    solid: '固体',
    liquid: '液体',
    use_method: '适用方式',
    high: '高',
    mid: '中',
    low: '低',
    purity: '纯度 / 有效含量（%）',
    source: '依据 / 来源',
    source_ph: '包装标注 / 国标 / 检测报告',
    nutrient_hint: '养分含量填质量百分比；N 总量是合计，下面再拆硝态/铵态/酰胺态。没有的项填 0。',
    no3_n: '硝态 N（%）',
    nh4_n: '铵态 N（%）',
    amide_n: '酰胺态 N（%）',
    save: '保存原料'
  },
  detail: {
    title: '配方详情',
    source_label: '出处：'
  },
  opcard: {
    title: '配方操作卡',
    bg_title: '配方背景与适用场景',
    source: '出处：{v}',
    big_soil_small: '{n} 亩 × {w} m³/亩 · 共 {t} kg',
    big_hydro_small: '整罐 {t} kg / {l} L',
    step1: '1. A 桶、B 桶分别加水溶解，不要把钙和磷/硫先混在一起。',
    step2_dilute: '2. A/B 桶分别溶解后，母液加水到 {d} L，再兑水到 {f} L。',
    step2_direct: '2. A/B 桶分别溶解后，加水到 {f} L。',
    step3: '3. 施用：{m}；{freq}。',
    freq_days: '约每 {n} 天一次',
    freq_as_needed: '按需施用',
    step4: '4. 现配现用；先小面积试，观察 24 小时无药害/盐害再大面积用。',
    export_csv: '⬇ 导出 CSV',
    print: '打印 / 截图'
  },
  history: {
    title: '配方版本历史',
    version: '版本',
    by: '修改人',
    time: '时间',
    status: '状态',
    per_mu: '每亩 kg',
    empty: '暂无版本记录'
  },
  profile: {
    title: '{name} · 原料档案',
    solubility_v: '溶解性 {v}',
    builtin_ref: '内置参考值',
    cas: 'CAS 号',
    cas_custom: '—（自定义原料，可查包装）',
    nutrient_pct: '养分 %',
    background: '来历与背景',
    scenes: '适合的使用场景',
    empty_hint: '自定义原料暂无档案；可把包装上的 CAS 号和适用范围记到备注里。',
    empty: '还没有符合筛选条件的原料。',
  },
  cat: {
    all: '全部',
    nitrogen: '氮肥',
    phosphorus: '磷肥',
    potassium: '钾肥',
    calcium: '钙肥',
    magnesium: '镁肥',
    compound: '复合/水溶',
    micro: '微量元素',
    organic: '有机',
    other: '其他'
  },
  tagopt: {
    fertigation: '可滴灌/冲施',
    basal: '基施',
    foliar: '叶面',
    drip: '滴灌'
  },
  csv: {
    filename: '配方_{name}.csv',
    recipe: '配方',
    stage: '阶段',
    mode: '模式',
    status: '状态',
    version: '版本',
    area: '面积(亩)',
    water_per_mu: '每亩用水(m³)',
    per_mu: '每亩每次(kg)',
    tank: '整罐(kg)',
    ec_est: 'EC估算',
    grade: '配料品位',
    material: '原料',
    amount: '用量(mg/L)',
    ab_tank: 'A/B桶',
    result: '成品浓度',
    actual: '实际(mg/L)',
    target: '目标(mg/L)',
    min: '低限',
    max: '高限',
    grade_pct: '配料品位(%)',
    tank_a: 'A桶',
    tank_b: 'B桶',
    warnings: '警告'
  },
  msg: {
    stage_applied: '已套用该阶段参考目标',
    preview_failed: '预览计算失败',
    select_material: '请选择原料',
    amount_required: '请填写用量',
    basal_confirm: '这是基施类原料（如石灰/石膏/过磷酸钙/普通复合肥），不能进滴灌。仍要加入吗？',
    basal_title: '基施原料提醒',
    solve_partial: '已按目标反算；部分元素无法完全匹配，请看残差提示',
    solve_done: '已按目标反算原料用量',
    solve_failed: '反算失败',
    preset_loaded: '已载入权威配方；按自己的水质和阶段调整后保存为农场配方',
    example_name: '土培冲施示例（1 亩 × 6 m³，按目标反算）',
    example_note: '示例由目标反算，系统提示超过 4 kg/亩/次；请按你的土壤、品种和水量调整。',
    example_loaded: '已载入土培示例；请注意超量提示并按实际土壤调整',
    name_required: '请填写配方名称',
    items_required: '至少添加一种原料',
    over_limit_msg: '当前折合 {v} kg/亩/次，超过土培建议上限 4 kg/亩。仍要保存吗？',
    over_limit_title: '用量超限',
    over_limit_confirm: '仍要保存',
    over_limit_cancel: '返回调整',
    saved: '配方已保存，发布后长工可见',
    save_failed: '保存失败',
    copied: '已复制配方',
    published: '已发布，长工现在可以看到',
    unpublished: '已停用，长工不可见',
    preset_no_delete: '内置权威配方不能删除，请用"复制"生成自己的配方',
    delete_recipe_confirm: '确定删除配方「{name}」？版本历史也会删除。',
    delete_recipe_title: '删除配方',
    deleted: '已删除',
    my_adjust_suffix: '（我的调整）',
    copy_suffix: '（复制）',
    export_csv: '已导出配方 CSV',
    material_name_required: '请填写原料名称',
    material_saved: '原料已保存',
    delete_material_confirm: '确定删除自定义原料「{name}」？已保存配方会保留当时快照。',
    delete_material_title: '删除原料'
  }
}