export default {
  msg: {
    batch_required: '请先创建茬期',
    date_required: '请选择日期',
    saved: '已保存',
    delete_confirm: '确定删除 {date} 的水肥记录？',
    delete_title: '删除确认',
    deleted: '已删除'
  },
  action: {
    new: '＋ 记水肥',
    edit: '编辑',
    delete: '删'
  },
  note: {
    soil: '🌱 土培番茄：以浇水、基肥/追肥、水肥一体和叶面肥为主。EC / pH 不是必填项，有便携仪器再记录；没有就按实际水量、肥料和墒情记。',
    recipes: '🧪 自制肥配方'
  },
  stat: {
    water: { label: '累计浇水', foot: '按单位分开汇总，不混加' },
    fert: { label: '累计用肥', foot: '固体肥按 kg 估算' },
    counts: { label: '浇水 / 施肥', unit: '次', foot: '本茬记录次数' },
    last: { label: '最近一次', fallback: '水肥', moisture: '墒情：{value}', none: '还没有记录' }
  },
  ec: {
    head: '🧪 高级水肥数据（土培可留空）：平均 EC',
    mid: '· 平均 pH',
    counts: '· EC {ec} 次 / pH {ph} 次',
    stage_head: '当前茬推算阶段：',
    stage_planted: '（定植 {date}）',
    range: '· 参考范围 {min}~{max} mS/cm',
    risk_high: '⚠ {value} 超过「{stage}」上限 {max}：{reason}',
    risk_low: '⚠ {value} 低于「{stage}」下限 {min}：{reason}',
    risk_ok: '✓ 在「{stage}」参考范围内',
    guide_title: '各阶段 EC 参考范围与风险说明',
    below_min: '低于下限：',
    above_max: '超过上限：'
  },
  common: {
    unknown: '未知'
  },
  calc: {
    title: '🧪 稀释计算器',
    hint: '叶面肥 / 水溶肥 / 农药通用',
    dilution: '稀释倍数',
    water: '水量（L）',
    amount: '用药/用肥量',
    hint_text: '例：稀释 1000 倍、15L 水 → 15ml 药液。配药时先少量水化开，再补足水量；打药后注意安全间隔期。'
  },
  npk: {
    title: '🌱 本茬养分汇总',
    hint: '按领用数量 × 库存养分含量估算',
    n: 'N 氮',
    p: 'P₂O₅ 磷',
    k: 'K₂O 钾',
    hint_text: '已统计 {count} 项标了养分含量的肥料。在「库存管理」编辑肥料可填 N/P/K 百分比。'
  },
  table: {
    title: '水肥记录',
    hint: '浇水、基肥/追肥、水肥一体化与叶面肥',
    hide_ec: '隐藏 EC/pH',
    show_ec: '显示 EC/pH',
    date: '日期',
    kind: '类型',
    method: '方式',
    water: '水量',
    fert: '用肥',
    fert_type: '肥料类型',
    formula: '肥料/配方',
    moisture: '墒情',
    note: '备注',
    actions: '操作'
  },
  empty: {
    hint: '还没有水肥记录，点右上角「记水肥」开始'
  },
  dialog: {
    create_title: '记水肥',
    edit_title: '编辑水肥记录',
    cancel: '取消',
    save: '保存'
  },
  form: {
    date: '日期',
    kind: '类型',
    method: '方式',
    moisture: '土壤墒情',
    water: '水量',
    fert_type: '肥料类型',
    fert_amount: '用肥量（kg）',
    formula: '肥料名称 / 配方',
    formula_ph: '如：复合肥 15-15-15 2kg/亩 / 腐熟有机肥 / 高钾水溶肥',
    note: '备注（可选）',
    note_ph: '如：追肥后浇小水 / 阴天少浇 / 叶面喷施',
    record_ec: '记录 EC / pH（可选，有便携仪器再填）',
    ec_hint: '土培不要求测 EC/pH；没有仪器留空即可，不影响水肥记录和 N/P/K 汇总。',
    ec_label: 'EC（mS/cm）',
    ph_label: 'pH',
    worker_hint: '土培番茄按实际浇水、肥料和墒情记录即可；EC/pH 由农场主按需补填。'
  }
}