export default {
  empty: '暂无预测数据，请先选择茬期',
  action: { refresh: '🔄 重新预测' },
  bar: {
    variety: '品种',
    allVarieties: '全部品种',
    targetYield: '目标单产（kg/亩）',
    saveRecalc: '保存并重算'
  },
  badge: {
    reference: '参考值（无历史样本）',
    lowSample: '样本仅 1 茬，可信度低',
    override: '按本茬目标单产',
    history: '历史 {count} 茬平均'
  },
  price: {
    history: '本棚历史成交均价',
    market: '当日市场批发价',
    reference: '参考价（无成交无行情）'
  },
  marketPrice: '北京批发价 {p500} 元/500g ≈ {perKg} 元/kg（{date}）',
  warnNoSample: '⚠ 当前没有任何历史产量样本：总产量数字只是行业参考值的换算，不是对你这个棚的预测。填入目标单产可获得可用计划。',
  samples: {
    label: '历史样本（{count} 茬）：',
    sep: '；',
    unnamed: '未命名茬',
    closed: '（已结束）',
    yieldUnit: 'kg/亩'
  },
  stat: {
    totalYield: '预计总产量',
    harvested: '已采收',
    yieldFoot: '目标/参考单产 {yield} kg/亩',
    remaining: '待采收',
    revenueFoot: '预计产值 {revenue}',
    avgPrice: '预计均价',
    priceUnit: '元/kg',
    priceFoot: '均价口径：{basis} · 采收启动 {date}'
  },
  plan: {
    title: '未来 8 周产量与销售计划',
    hint: '面积 {area} 亩 · 剩余 {remaining} kg',
    overAlert: '已超产 {kg} kg（已采收超过预计总产），请核对目标单产或采收记录。',
    emptyOver: '已超产，无剩余预测',
    emptyEnded: '本茬已结束或已无待采收产量',
    weekTitle: '{label}：{kg} kg · {revenue}',
    peakTag: '峰',
    peakWeek: '峰值周',
    totalPre: '8 周合计产量',
    revenuePre: '合计销售额',
    legend: '柱顶数字为当周预计产量，深色为峰值周',
    table: {
      week: '周次',
      yield: '预计产量(kg)',
      share: '产量占比',
      revenue: '预计销售额',
      advice: '销售建议'
    },
    advice: {
      peak: '高峰期：集中上市，提前锁定批发/商超渠道，注意分批采收',
      busy: '旺产期：保持渠道稳定出货，避免集中积压压价',
      steady: '平稳期：正常出货，可适度错峰补充高峰'
    }
  },
  summary: { total: '8 周合计' },
  note: {
    targetYield: 'Based on the target yield set for this batch, {yield} kg/亩',
    history: 'Based on the average yield of {count} historical batches ({batches})',
    noHistory: 'No historical yield yet: {yield} kg/亩 is only an industry reference, not a forecast for this greenhouse; please set a target yield below',
    priceHistory: 'avg price from this greenhouse\'s historical transactions',
    priceMarket: 'no transaction records for avg price, using today\'s market wholesale price',
    priceReference: 'avg price is a reference value (no transactions and no market data)',
    varietyShare: 'variety "{variety}" split by current yield share {share}%'
  },
  basis: {
    title: '预测口径',
    formula: '预计总产量 = 单产基数 × 面积 × 品种占比。单产基数优先级：本茬目标单产 > 历史茬平均 > 行业参考值（会明确标注）。',
    calc: '均价口径：{basis}。待采收量按 8 周曲线分配。实际受天气、病虫害和市场价格影响，建议每周用实际采收量校正。'
  },
  msg: { yieldSaved: '目标单产已保存，预测已更新' }
}