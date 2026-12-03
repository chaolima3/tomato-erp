export default {
  scope: { current: '当前茬', all: '全部数据', allChip: '全部数据（年度/跨茬）' },
  scopeHint: '{scope} · 亩均按{area}计算',
  area: { batch: '本茬实际种植面积 {area} 亩', farm: '农场面积 {area} 亩' },
  status: { active: '进行中', closed: '已结束' },
  chart: { wan: '万' },
  action: { exportCsv: '⬇ 导出收支 CSV' },
  stat: {
    expense: '累计支出', income: '累计收入', bookProfit: '账面净利润', ioRatio: '投入产出比',
    perMu: '亩均 {amount}', footBook: '收入 − 总开销（未扣剩余价值）', footIo: '收入 ÷ 支出'
  },
  dual: {
    cash: '实收 − 已付（现金口径）',
    book: '账面盈亏',
    fullCost: '完全成本净利润',
    hint: '账面 = 收入−总开销；完全成本 = 收入−(总开销−剩余价值)；现金 = 实收−已付现支出（赊账未收回的不计入，未收 ¥{amount}）'
  },
  cat: { title: '开销科目汇总', colCategory: '科目', colCount: '笔数', colAmount: '金额', colRatio: '占比' },
  month: {
    title: '按月收支汇总', chartHint: '柱状图为最近 12 个月',
    monthSuffix: '{m}月',
    barTitleOut: '{m} 支出 {amount}', barTitleIn: '{m} 收入 {amount}',
    summaryPrefix: '共 {n} 个月 · 合计支出', summaryMid: '· 合计收入', summarySuffix: '· 柱顶缩写 k=千、万=万',
    colMonth: '月份', colOut: '支出', colIn: '收入', colBalance: '结余'
  },
  empty: '暂无数据',
  batch: {
    title: '各茬对比', hint: '每一茬的投入产出',
    colName: '茬期', currentBadge: '当前', colStatus: '状态', colExpense: '总开销',
    colActualCost: '实际成本', colRemain: '剩余价值', colBookProfit: '账面盈亏',
    colCashProfit: '实收−已付', colCostPerMu: '亩均成本', colYield: '亩产(kg)',
    colGoodRate: '商品率', colIncome: '收入', colNetProfit: '净利润（完全成本）', colDates: '起止日期'
  },
  harvest: {
    title: '🧺 采收与商品率', hint: '本茬按等级统计',
    totalLabel: '累计采收', yieldLabel: '亩产', unitPerMu: 'kg/亩', goodRateLabel: '商品率', cullLabel: '次果',
    gradeTitle: '等级结构', dailyTitle: '日采收曲线（最近 14 个采收日）', empty: '暂无采收数据'
  },
  io: {
    title: '投入产出分析', cumYield: '累计产量', revenuePerMu: '亩均产值', costPerMu: '亩均成本',
    profitPerMu: '亩均利润', avgPrice: '平均售价', unitSold: '元/kg（按已售）'
  },
  variety: {
    unlabeled: '未标注品种',
    title: '各品种产出', hint: '本茬按品种统计产量与销售额',
    colVariety: '品种', colKg: '产量(kg)', colAmount: '销售额', colAvgPrice: '平均单价(元/kg)', colShare: '占收入比', empty: '暂无收入数据'
  },
  csv: {
    type: '类型', date: '日期', catVariety: '分类/品种', itemChannel: '事项/渠道',
    weight: '重量kg', price: '单价', amount: '金额', note: '备注',
    expense: '支出', income: '收入', filename: '番茄拱棚收支_'
  }
}