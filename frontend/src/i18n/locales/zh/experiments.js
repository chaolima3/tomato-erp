export default {
  msg: {
    fillExpName: '请填写试验名称',
    fillTrtName: '请填写处理组名称',
    fillPlotCode: '请填写小区编号',
    pickPlot: '请选择小区',
    fillDateValue: '请填写日期和数值',
    partialPhotoFail: '部分照片上传失败',
    saved: '已保存',
    saveFail: '保存失败',
    confirmRecycle: '确定把试验「{name}」移入回收站？会先自动导出一份完整 CSV 备份；处理组、小区、观测和照片都会保留，可在回收站恢复。',
    recycleTitle: '移入回收站',
    recycled: '已移入回收站，并已导出完整备份',
    restored: '已恢复试验',
    confirmHardDelete: '确定彻底删除试验「{name}」？处理组、小区、观测和照片会永久删除，无法恢复。',
    hardDeleteTitle: '彻底删除',
    hardDeleteBtn: '永久删除',
    hardDeleted: '已彻底删除',
    confirmDeleteTrt: '确定删除处理组「{name}」？其下小区与观测记录会一并删除。',
    deleteTitle: '删除确认',
    deleted: '已删除',
    addTrtFirst: '请先添加处理组',
    fillPrefixCount: '请填写编号前缀和数量',
    plotsGenerated: '小区已生成',
    confirmDeletePlot: '确定删除小区「{code}」？其观测记录会一并删除。',
    lockedWarn: '试验已完成，数据已锁定；请先改回进行中',
    generatedByReps: '已按重复数生成 {n} 个小区（区组=重复序号）',
    plotsComplete: '小区已齐全，无需生成',
    lockedNoShuffle: '试验已完成，不能重排',
    hasObsWarn: '已有观测数据，重排会让旧观测与小区顺序错位；请先导出并清空观测',
    needTwoPlots: '至少需要 2 个小区',
    confirmRandomize: '按区组内随机排列（每个区组内每个处理各一个小区），结果会保存 seed，可复现。',
    randomizeTitle: '随机排列',
    randomized: '已随机排列（seed {seed}，可复现）',
    confirmClone: '复制「{name}」的试验设计？会创建新的试验、处理组和小区，不复制观测数据。',
    cloneTitle: '复制设计',
    cloned: '已复制试验设计',
    genPlotsFirst: '请先生成小区',
    fillDateMetric: '请填写日期和指标',
    fillAtLeastOne: '至少填写一个小区的数值',
    batchObsSaved: '已录入 {n} 个小区',
    batchObsSkipped: '，{n} 条已存在已跳过',
    obsExported: '已导出观测 CSV',
    fullExported: '已导出完整试验 CSV',
    confirmDeleteObs: '确定删除这条观测记录？（关联照片一并删除）',
    improveDown: '降低 {v}%',
    improveUp: '升高 {v}%'
  },
  action: {
    new: '＋ 新建试验', addTrt: '＋ 处理组', genAllPlots: '生成全部小区', randomize: '随机排列',
    clone: '复制设计', edit: '编辑', delete: '删', recycle: '移入回收站',
    collapse: '收起', expand: '展开', viewResult: '查看结果', generate: '生成'
  },
  empty: '🧪还没有试验计划，点右上角「新建试验」开始设计对照试验',
  line: {
    purpose: '目的：{text}',
    hypothesis: '假设：{text}',
    seed: '随机化已留档：seed {seed}',
    locked: '🔒 已完成：处理组、小区、观测已锁定；改结论或重开请点「编辑」。',
    conclusion: '结论：{text}'
  },
  tag: { control: '对照组', experiment: '实验组' },
  trt: {
    reps: '重复 {n} 次',
    descPrefix: '做法：{text}',
    extraCost: '额外投入 {amount}/小区',
    plotsPrefix: '小区：{codes}',
    empty: '还没有处理组，点「＋处理组」添加对照组和实验组'
  },
  sec: {
    plotsTitle: '📌 小区（{n}）', genBtn: '批量生成', addBtn: '手动添加',
    obsTitle: '📝 观测记录（{n}）', obsAddBtn: '＋ 记观测', batchBtn: '批量录入',
    obsExportBtn: '导出观测 CSV', fullExportBtn: '导出完整 CSV',
    obsMore: '仅显示最近 8 条，共 {n} 条', cmpTitle: '📊 结果对比',
    obsMediaTitle: '观测照片'
  },
  table: {
    code: '编号', treatment: '处理', block: '区组', plants: '株数', location: '位置', area: '面积(㎡)',
    actions: '操作', date: '日期', plot: '小区', metric: '指标', value: '数值', photos: '照片', note: '备注'
  },
  agg: { latest: '最新值', sum: '累计和', avg: '平均值', auto: '按指标自动' },
  cmp: {
    modePh: '汇总方式', rangeSep: '至', startPh: '开始日期', endPh: '结束日期', pricePh: '单价 元/kg',
    priceHint: '单价用于估算亩收入/净收益',
    noData: '还没有观测数据，先「＋记观测」记录几个小区的数据',
    unitWarnPrefix: '⚠️ 指标单位不一致：',
    unitWarnItem: '{metric}（{units}） ',
    unitWarnSuffix: '，建议统一单位后再比较。',
    multiControlWarn: '⚠️ 检测到多个对照组，仅第一个对照组作为比较基准。',
    currentMetric: '当前指标：{metric}（{unit}）',
    noUnit: '无单位',
    dataRange: '· 数据日期 {from} ~ {to}',
    plotsPrefix: '各小区：{values}',
    sampleInfo: '· 样本 {n}/{total} 个小区',
    onePlotWarn: '只有 1 个小区有数据，无法估计误差；建议至少 3 次重复。',
    extraCostPerMu: '额外投入 {amount}/亩（{perPlot} 元/小区，按 {area}㎡ 折算）',
    yieldCost: '亩产 {yield} kg/亩 · 亩成本 {cost}',
    revenueNet: '· 亩收入 {revenue} · 净收益 {net}',
    vsControl: '· 比 CK 净增 {diff}/亩',
    modeNote: '汇总方式：{mode}；自动模式按指标字典（产量累计、单果重/病指取最新）。相对对照组的百分比已标注。',
    sigYes: '差异显著',
    sigNo: '差异不显著',
    baseline: '基准'
  },
  recycle: {
    title: '🗑️ 回收站（{n}）',
    deletedAt: ' · 删除于 {date}',
    restoreBtn: '恢复',
    hardDeleteBtn: '彻底删除'
  },
  dialog: {
    expEdit: '编辑试验', expNew: '新建试验',
    trtEdit: '编辑处理组', trtNew: '添加处理组',
    plotEdit: '编辑小区', plotNew: '添加小区',
    obsEdit: '编辑观测', obsNew: '记观测'
  },
  dlg: {
    exp: {
      nameLabel: '试验名称', namePh: '如：不同施肥量对番茄产量的影响',
      purposeLabel: '试验目的', purposePh: '如：找出最佳施肥量',
      hypothesisLabel: '试验假设（可选）', hypothesisPh: '如：增施钾肥能提高单果重和商品率',
      batchLabel: '关联茬期（可选）', noBatch: '不关联',
      designLabel: '设计方法', statusLabel: '状态',
      startLabel: '开始日期', endLabel: '结束日期',
      conclusionLabel: '结论 / 建议（可选）', conclusionPh: '试验结束后填写：哪个处理最好、是否值得推广',
      noteLabel: '备注（可选）'
    },
    trt: {
      nameLabel: '处理组名称', namePh: '如：对照组 / 处理1：低肥',
      typeLabel: '类型', descLabel: '具体做法', descPh: '如：不施肥 / 每株施50g复合肥',
      repsLabel: '重复次数', costLabel: '额外投入（元/小区，选填）', noteLabel: '备注（可选）'
    },
    plot: {
      treatmentLabel: '所属处理', codeLabel: '小区编号', codePh: '如：CK-1',
      locationLabel: '位置（可选）', locationPh: '如：3号畦东侧',
      blockLabel: '区组（随机区组用）', plantsLabel: '株数（可选）',
      areaLabel: '面积（㎡，选填）', noteLabel: '备注（可选）'
    },
    obs: {
      dateLabel: '日期', plotLabel: '小区', plotOption: '{code}（{trt}）',
      metricLabel: '指标', unitLabel: '单位', valueLabel: '数值', noteLabel: '备注（可选）',
      addPhotoBtn: '📷 添加照片', pickedPhotos: '已选 {n} 张'
    }
  },
  batchDlg: {
    title: '批量录入观测',
    dateLabel: '日期', metricLabel: '指标', unitLabel: '单位', noteLabel: '备注（可选）',
    hint: '只保存填写了数值的小区；留空表示本次未测。照片请用「＋记观测」单独补传。',
    noPlots: '该试验还没有小区'
  },
  genDlg: {
    title: '批量生成小区',
    treatmentLabel: '所属处理', prefixLabel: '编号前缀', prefixPh: '如：CK / T1', countLabel: '数量',
    hint: '将生成 {prefix}-1 ~ {prefix}-{count}（已存在的编号自动跳过），生成后可逐个补充位置信息。'
  },
  file: {
    obsPrefix: '试验_', obsSuffix: '_观测.csv',
    fullPrefix: '试验_', fullSuffix: '_完整.csv'
  },
  csv: {
    experiment: '试验', purpose: '目的', hypothesis: '假设', design: '设计', status: '状态',
    start: '开始', end: '结束', conclusion: '结论', note: '备注',
    treatment: '处理组', isControl: '是否对照', reps: '重复数', inputCost: '额外投入(元/小区)',
    method: '做法', yes: '是', no: '否',
    plot: '小区', block: '区组', plants: '株数', area: '面积(㎡)', location: '位置',
    date: '日期', metric: '指标', value: '数值', unit: '单位'
  },
  actions: { cancel: '取消', save: '保存' }
}