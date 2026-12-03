export default {
  msg: {
    area_basis_planted: '按实际种植面积 {n} 亩',
    area_basis_farm: '按农场面积 {n} 亩',
    batch_required: '请先创建茬期',
    date_weight_required: '请填写日期和采收重量',
    safety_owner: '本茬有用药未过安全间隔期，请确认后再提交或勾选“强制提交”',
    safety_worker: '本茬有用药未过安全间隔期，需要农场主确认后才能采收',
    saved_with_income: '已保存并生成销售收入',
    saved_unsold: '已保存（未售/未填单价，仅记产量）',
    save_failed: '保存失败',
    delete_confirm: '确定删除 {date} 的采收记录？',
    delete_title: '删除确认',
    deleted: '已删除'
  },
  action: {
    new: '＋ 记采收',
    edit: '编辑',
    delete: '删'
  },
  safety: {
    title: '⛔ 安全间隔期提醒',
    hint: '本茬还有用药未到可采收日期',
    unlabeled: '未标注',
    treated_on: '用药 {date} · 可采收'
  },
  common: {
    owner: '农场主'
  },
  stat: {
    total: { label: '累计采收', foot: '亩产 {yield} kg/亩（{basis}）' },
    good_rate: { label: '商品率', foot: '精品+统货 / 总采收' },
    premium: { label: '精品果', foot: '占比 {pct}%' },
    culls: { label: '次果', foot: '可另作处理' }
  },
  grade: {
    title: '等级结构'
  },
  daily: {
    title: '日采收曲线',
    hint: '最近 14 个有记录的日期',
    empty: '暂无采收数据',
    bar_title: '{date}：{kg} kg',
    summary_days: '{n} 天合计采收',
    summary_peak: '峰值',
    peak_date: '（{date}）',
    summary_peak_day: '深色柱为峰值日'
  },
  table: {
    title: '采收明细',
    hint: '按品种和等级记录，用于商品率与亩产分析',
    no_variety: '未分品种',
    no_price: '未填单价',
    forced_badge: '⚠强采',
    forced_title: '由 {by} 强制提交',
    date: '日期',
    variety: '品种',
    grade: '等级',
    weight: '重量(kg)',
    unit_price: '单价(元/kg)',
    channel: '去向/渠道',
    settle: '结算',
    customer: '客户',
    sales: '销售',
    income_generated: '已生成',
    income_pending: '未生成',
    note: '备注',
    actions: '操作'
  },
  empty: {
    hint: '还没有采收记录，点右上角「记采收」开始'
  },
  dialog: {
    create_title: '记采收',
    edit_title: '编辑采收记录',
    cancel: '取消',
    save: '保存'
  },
  form: {
    date: '日期',
    variety: '品种',
    variety_ph: '不区分品种',
    grade: '等级',
    weight: '重量（kg）',
    price: '单价（元/kg，选填）',
    settle: '结算方式',
    settle_cash: '现结（自动记收入）',
    settle_credit: '赊账（记应收）',
    settle_unsold: '未售（只记产量）',
    customer: '客户',
    customer_ph: '如：老王 / 某商超',
    channel: '去向/渠道',
    channel_ph: '如：批发市场 / 自销',
    hint_owner: '现结/赊账会按 重量 × 单价 自动生成一条销售收入；未售可之后再补。',
    hint_worker: '长工只记产量和等级，价格与结算由农场主补填，避免重复记账。',
    safety_inline: '⚠️ 本茬还有用药未过安全间隔期：',
    safety_ok_on: '（可采 {date}）',
    force_confirm: '我已核对药剂标签，确认强制提交',
    force_worker_hint: '长工不能自行强采，请联系农场主确认。',
    note: '备注（可选）'
  }
}